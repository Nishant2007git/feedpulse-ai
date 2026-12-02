<?php
// ============================================================
// 404.php — Branded Page Not Found Screen
// ============================================================
require_once __DIR__ . '/config/app.php';
http_response_code(404);
$pageTitle = '404 Page Not Found — ' . APP_NAME;
$pageDescription = 'The requested page could not be found on FeedPulse AI.';
$pageRobots = 'noindex, nofollow';
require_once __DIR__ . '/includes/header.php';
?>

<div class="row justify-content-center text-center my-5 py-4">
  <div class="col-12 col-md-8 col-lg-6">
    <div class="fp-glass-card p-4 p-md-5">
      <div class="d-inline-flex p-4 rounded-circle mb-4" style="background: rgba(6, 182, 212, 0.14); color: #22d3ee;">
        <i class="bi bi-compass display-1"></i>
      </div>
      <div class="font-monospace text-info fw-bold small mb-2">ERROR 404</div>
      <h1 class="display-6 fw-bold mb-2">Page Not Found</h1>
      <p class="text-secondary mb-4">
        The route or resource you are looking for does not exist or may have been moved.
      </p>
      <div class="d-flex flex-wrap justify-content-center gap-3">
        <a href="<?= APP_URL ?>/" class="fp-btn fp-btn-primary">
          <i class="bi bi-house-door"></i> Return to Home
        </a>
        <?php if (!isset($_SESSION['user_id'])): ?>
          <a href="<?= APP_URL ?>/login.php" class="fp-btn fp-btn-glass">
            <i class="bi bi-box-arrow-in-right"></i> Sign In
          </a>
        <?php endif; ?>
      </div>
    </div>
  </div>
</div>

<?php require_once __DIR__ . '/includes/footer.php'; ?>
