<?php
// ============================================================
// config/session.php — Database-backed PHP Session Handler
// Ensures sessions & CSRF tokens persist across serverless containers,
// with dirty-check caching to skip redundant DB writes on read-only hits.
// ============================================================

class DbSessionHandler implements SessionHandlerInterface {
    private ?PDO $pdo = null;
    private int $ttl = 1800;
    private array $loadedHashes = [];
    private array $loadedTimes = [];

    public function open(string $path, string $name): bool {
        require_once __DIR__ . '/database.php';
        $this->pdo = getDB();
        $this->ttl = defined('SESSION_TIMEOUT') ? (int) SESSION_TIMEOUT : 1800;
        return true;
    }

    public function close(): bool {
        return true;
    }

    public function read(string $id): string|false {
        if (!$this->pdo) return '';
        $minTime = time() - $this->ttl;
        try {
            $stmt = $this->pdo->prepare('SELECT data, updated_at FROM php_sessions WHERE id = ? AND updated_at >= ? LIMIT 1');
            $stmt->execute([$id, $minTime]);
            $row = $stmt->fetch(PDO::FETCH_ASSOC);
            $data = $row ? (string) $row['data'] : '';
            if ($row) {
                $this->loadedHashes[$id] = sha1($data);
                $this->loadedTimes[$id] = (int) $row['updated_at'];
            }
            return $data;
        } catch (PDOException $e) {
            if ($e->getCode() === '42S02' || str_contains($e->getMessage(), 'php_sessions')) {
                $this->ensureTable();
                return '';
            }
            error_log('[FeedPulse Session Read Error] ' . $e->getMessage());
            return '';
        }
    }

    public function write(string $id, string $data): bool {
        if (!$this->pdo) return false;
        $now = time();

        // Skip DB write if session data is unchanged and was refreshed < 5 mins ago
        if (
            isset($this->loadedHashes[$id])
            && $this->loadedHashes[$id] === sha1($data)
            && ($now - ($this->loadedTimes[$id] ?? 0)) < 300
        ) {
            return true;
        }

        // Skip writing completely empty sessions for anonymous visitors
        if ($data === '' && !isset($this->loadedHashes[$id])) {
            return true;
        }

        try {
            $stmt = $this->pdo->prepare('REPLACE INTO php_sessions (id, data, updated_at) VALUES (?, ?, ?)');
            return $stmt->execute([$id, $data, $now]);
        } catch (PDOException $e) {
            if ($e->getCode() === '42S02' || str_contains($e->getMessage(), 'php_sessions')) {
                $this->ensureTable();
                $stmt = $this->pdo->prepare('REPLACE INTO php_sessions (id, data, updated_at) VALUES (?, ?, ?)');
                return $stmt->execute([$id, $data, $now]);
            }
            error_log('[FeedPulse Session Write Error] ' . $e->getMessage());
            return false;
        }
    }

    public function destroy(string $id): bool {
        unset($this->loadedHashes[$id], $this->loadedTimes[$id]);
        if (!$this->pdo) return true;
        try {
            $stmt = $this->pdo->prepare('DELETE FROM php_sessions WHERE id = ?');
            return $stmt->execute([$id]);
        } catch (Throwable $e) {
            return true;
        }
    }

    public function gc(int $max_lifetime): int|false {
        if (!$this->pdo) return 0;
        try {
            $stmt = $this->pdo->prepare('DELETE FROM php_sessions WHERE updated_at < ?');
            $stmt->execute([time() - $max_lifetime]);
            return $stmt->rowCount();
        } catch (Throwable $e) {
            return 0;
        }
    }

    private function ensureTable(): void {
        if (!$this->pdo) return;
        $this->pdo->exec(
            'CREATE TABLE IF NOT EXISTS php_sessions (
                id VARCHAR(128) NOT NULL PRIMARY KEY,
                data MEDIUMTEXT NOT NULL,
                updated_at INT UNSIGNED NOT NULL,
                INDEX idx_updated_at (updated_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci'
        );
    }
}
