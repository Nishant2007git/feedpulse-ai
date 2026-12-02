<?php
// ============================================================
// includes/header.php — Shared layout header & navigation
// ============================================================
if (session_status() === PHP_SESSION_NONE) session_start();
require_once __DIR__ . '/../config/app.php';
require_once __DIR__ . '/../includes/functions.php';

// Security Headers
if (!headers_sent()) {
    header('X-Frame-Options: SAMEORIGIN');
    header('X-Content-Type-Options: nosniff');
    header('Referrer-Policy: strict-origin-when-cross-origin');
    header("Permissions-Policy: geolocation=(), microphone=(), camera=()");
}

$isLoggedIn = isset($_SESSION['user_id']);
$userRole = $_SESSION['role'] ?? 'guest';
$userName = $_SESSION['name'] ?? 'User';
$pageTitle = $pageTitle ?? APP_NAME . ' — Campus Intelligence';
$pageDescription = $pageDescription ?? 'FeedPulse AI bridges students, faculty, and campus leadership with real-time NLP sentiment analysis, guaranteed SLA resolution timelines, and automated multi-tier escalation.';
$requestPath = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
$canonicalUrl = $canonicalUrl ?? rtrim(APP_URL, '/') . ($requestPath === '/' ? '/' : $requestPath);
$robotsDirective = $pageRobots ?? ($isLoggedIn ? 'noindex, nofollow' : 'index, follow');
?>
<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="<?= escAttr($pageDescription) ?>">
  <meta name="robots" content="<?= escAttr($robotsDirective) ?>">
  <link rel="canonical" href="<?= escAttr($canonicalUrl) ?>">

  <!-- Social Sharing / Open Graph -->
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="<?= escAttr(APP_NAME) ?>">
  <meta property="og:title" content="<?= escAttr($pageTitle) ?>">
  <meta property="og:description" content="<?= escAttr($pageDescription) ?>">
  <meta property="og:url" content="<?= escAttr($canonicalUrl) ?>">
  <meta property="og:image" content="<?= APP_URL ?>/assets/img/icon-512.png">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="<?= escAttr($pageTitle) ?>">
  <meta name="twitter:description" content="<?= escAttr($pageDescription) ?>">

  <!-- PWA & Favicons -->
  <meta name="theme-color" content="#06b6d4">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
  <meta name="apple-mobile-web-app-title" content="FeedPulse AI">
  <link rel="icon" href="<?= APP_URL ?>/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" sizes="192x192" href="<?= APP_URL ?>/assets/img/icon-192.png">
  <link rel="manifest" href="<?= APP_URL ?>/manifest.json">
  <link rel="apple-touch-icon" href="<?= APP_URL ?>/assets/img/icon-192.png">

  <title><?= escHtml($pageTitle) ?></title>

  <!-- Modern Typography Preconnect -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700;800&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">

  <!-- Bootstrap 5 CSS -->
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
  <!-- Bootstrap Icons -->
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">

  <?php if (!empty($load3D)): ?>
  <!-- Three.js for 3D Interactive WebGL Hero -->
  <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js" defer></script>
  <?php endif; ?>

  <!-- FeedPulse Master Design System v3.0 -->
  <link rel="stylesheet" href="<?= APP_URL ?>/assets/css/feedpulse.css">
</head>
<body data-base-url="<?= APP_URL ?>">

  <!-- Contained Ambient Floating Orbs (prevents mobile horizontal overflow) -->
  <div class="fp-orb-bg" aria-hidden="true">
    <div class="orb orb-1"></div>
    <div class="orb orb-2"></div>
    <div class="orb orb-3"></div>
  </div>

  <!-- Top Glass Navigation -->
  <header class="fp-navbar">
    <div class="d-flex align-items-center justify-content-between gap-2">
      <div class="d-flex align-items-center gap-3 min-w-0">
        <a href="<?= APP_URL ?>/" class="fp-brand" aria-label="FeedPulse AI Home">
          <span class="fp-brand-icon">
            <i class="bi bi-soundwave" style="font-size: 1.35rem;"></i>
          </span>
          <span class="fp-brand-text">Feed<span style="color: var(--fp-blue-400);">Pulse</span> <span class="fp-brand-ai-tag">AI</span></span>
        </a>

        <?php if ($isLoggedIn): ?>
          <nav class="d-none d-md-flex align-items-center gap-2 ms-2" aria-label="Primary Navigation">
            <?php if ($userRole === 'student'): ?>
              <a href="<?= APP_URL ?>/student/dashboard.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-grid-1x2"></i> Dashboard</a>
              <a href="<?= APP_URL ?>/student/submit-feedback.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-chat-heart"></i> Give Feedback</a>
              <a href="<?= APP_URL ?>/student/new-complaint.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-exclamation-octagon"></i> Log Complaint</a>
              <a href="<?= APP_URL ?>/student/my-complaints.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-card-checklist"></i> My Tickets</a>
            <?php elseif ($userRole === 'staff'): ?>
              <a href="<?= APP_URL ?>/staff/dashboard.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-speedometer2"></i> Staff Desk</a>
              <a href="<?= APP_URL ?>/staff/complaints.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-inbox-fill"></i> Assigned Complaints</a>
            <?php elseif (in_array($userRole, ['admin', 'super_admin'])): ?>
              <a href="<?= APP_URL ?>/admin/dashboard.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-shield-check"></i> Command Center</a>
              <a href="<?= APP_URL ?>/admin/complaints.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-ticket-detailed"></i> All Tickets</a>
              <a href="<?= APP_URL ?>/admin/feedback-moderation.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-funnel"></i> Moderation</a>
              <a href="<?= APP_URL ?>/admin/analytics.php" class="fp-btn fp-btn-glass fp-nav-pill"><i class="bi bi-graph-up-arrow"></i> AI Analytics</a>
            <?php endif; ?>
          </nav>
        <?php else: ?>
          <nav class="d-none d-lg-flex align-items-center gap-4 ms-3" aria-label="Primary Navigation">
            <a href="<?= APP_URL ?>/#features" class="fp-nav-link text-secondary text-decoration-none small fw-semibold">Features</a>
            <a href="<?= APP_URL ?>/#how-it-works" class="fp-nav-link text-secondary text-decoration-none small fw-semibold">Workflow</a>
            <a href="<?= APP_URL ?>/#roles" class="fp-nav-link text-secondary text-decoration-none small fw-semibold">Campus Roles</a>
            <a href="<?= APP_URL ?>/#live-demo" class="fp-nav-link text-secondary text-decoration-none small fw-semibold d-flex align-items-center gap-1"><span class="pulse-dot"></span> Live AI Demo</a>
          </nav>
        <?php endif; ?>
      </div>

      <!-- Right Controls -->
      <div class="d-flex align-items-center gap-2 flex-shrink-0">
        <!-- Theme Toggle -->
        <button id="fp-theme-toggle" type="button" class="fp-btn fp-btn-glass fp-icon-btn" title="Toggle Theme" aria-label="Toggle Theme">
          <i class="bi bi-moon-stars"></i>
        </button>

        <?php if ($isLoggedIn): ?>
          <!-- Notification Bell -->
          <div class="position-relative">
            <a href="<?= APP_URL ?>/notifications.php" class="fp-btn fp-btn-glass fp-icon-btn position-relative" title="Notifications" aria-label="Notifications">
              <i class="bi bi-bell"></i>
              <span id="notif-badge" class="badge rounded-pill bg-danger position-absolute" style="top: -4px; right: -4px; font-size: 0.65rem; display: none;">0</span>
            </a>
          </div>

          <!-- User Profile Dropdown -->
          <div class="dropdown d-none d-sm-block">
            <button class="fp-btn fp-btn-glass dropdown-toggle" type="button" data-bs-toggle="dropdown" aria-expanded="false" style="padding: 0.45rem 0.85rem; border-radius: 12px;">
              <i class="bi bi-person-circle text-info"></i>
              <span class="d-none d-lg-inline fw-semibold"><?= escHtml($userName) ?></span>
              <span class="badge bg-secondary ms-1" style="font-size: 0.65rem;"><?= ucfirst($userRole) ?></span>
            </button>
            <ul class="dropdown-menu dropdown-menu-end dropdown-menu-dark" style="background: var(--fp-bg-surface-elevated); border: 1px solid var(--fp-border-glass); border-radius: var(--fp-radius-md); box-shadow: var(--fp-shadow-card);">
              <li><a class="dropdown-item" href="<?= APP_URL ?>/profile.php"><i class="bi bi-person me-2"></i> Profile &amp; Security</a></li>
              <li><hr class="dropdown-divider" style="border-color: var(--fp-border-glass);"></li>
              <li><a class="dropdown-item text-danger" href="<?= APP_URL ?>/logout.php"><i class="bi bi-box-arrow-right me-2"></i> Logout</a></li>
            </ul>
          </div>
        <?php else: ?>
          <a href="<?= APP_URL ?>/login.php" class="fp-btn fp-btn-glass d-none d-sm-inline-flex" style="padding: 0.5rem 1rem;">Sign In</a>
          <a href="<?= APP_URL ?>/register.php" class="fp-btn fp-btn-primary d-none d-sm-inline-flex" style="padding: 0.5rem 1.1rem;">Register</a>
        <?php endif; ?>

        <!-- Mobile Hamburger Menu Toggle -->
        <button id="fp-mobile-toggle"
                type="button"
                class="fp-btn fp-btn-glass fp-icon-btn <?= $isLoggedIn ? 'd-md-none' : 'd-lg-none' ?>"
                data-bs-toggle="collapse"
                data-bs-target="#fp-mobile-menu"
                aria-controls="fp-mobile-menu"
                aria-expanded="false"
                aria-label="Toggle Navigation Menu">
          <i class="bi bi-list fs-5"></i>
        </button>
      </div>
    </div>

    <!-- Mobile Navigation Drawer -->
    <div id="fp-mobile-menu" class="collapse <?= $isLoggedIn ? 'd-md-none' : 'd-lg-none' ?> mt-3 pt-3 border-top border-secondary border-opacity-25">
      <nav class="d-flex flex-column gap-2" aria-label="Mobile Navigation">
        <?php if ($isLoggedIn): ?>
          <div class="d-flex align-items-center justify-content-between px-2 py-1 mb-1 rounded" style="background: rgba(255,255,255,0.03);">
            <span class="small fw-semibold text-light"><i class="bi bi-person-circle text-info me-2"></i><?= escHtml($userName) ?></span>
            <span class="badge bg-secondary" style="font-size: 0.65rem;"><?= ucfirst($userRole) ?></span>
          </div>
          <?php if ($userRole === 'student'): ?>
            <a href="<?= APP_URL ?>/student/dashboard.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-grid-1x2"></i> Dashboard</a>
            <a href="<?= APP_URL ?>/student/submit-feedback.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-chat-heart"></i> Give Feedback</a>
            <a href="<?= APP_URL ?>/student/new-complaint.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-exclamation-octagon"></i> Log Complaint</a>
            <a href="<?= APP_URL ?>/student/my-complaints.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-card-checklist"></i> My Tickets</a>
            <a href="<?= APP_URL ?>/student/my-feedback.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-chat-dots"></i> My Feedback</a>
          <?php elseif ($userRole === 'staff'): ?>
            <a href="<?= APP_URL ?>/staff/dashboard.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-speedometer2"></i> Staff Desk</a>
            <a href="<?= APP_URL ?>/staff/complaints.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-inbox-fill"></i> Assigned Complaints</a>
          <?php elseif (in_array($userRole, ['admin', 'super_admin'])): ?>
            <a href="<?= APP_URL ?>/admin/dashboard.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-shield-check"></i> Command Center</a>
            <a href="<?= APP_URL ?>/admin/complaints.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-ticket-detailed"></i> All Tickets</a>
            <a href="<?= APP_URL ?>/admin/feedback-moderation.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-funnel"></i> Moderation</a>
            <a href="<?= APP_URL ?>/admin/analytics.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-graph-up-arrow"></i> AI Analytics</a>
            <a href="<?= APP_URL ?>/admin/users.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-people"></i> Users</a>
          <?php endif; ?>
          <a href="<?= APP_URL ?>/profile.php" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-person"></i> Profile &amp; Security</a>
          <a href="<?= APP_URL ?>/logout.php" class="fp-btn fp-btn-danger justify-content-start fp-mobile-link"><i class="bi bi-box-arrow-right"></i> Logout</a>
        <?php else: ?>
          <a href="<?= APP_URL ?>/#features" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-stars"></i> Features</a>
          <a href="<?= APP_URL ?>/#how-it-works" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-arrow-repeat"></i> Workflow</a>
          <a href="<?= APP_URL ?>/#roles" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><i class="bi bi-people"></i> Campus Roles</a>
          <a href="<?= APP_URL ?>/#live-demo" class="fp-btn fp-btn-glass justify-content-start fp-mobile-link"><span class="pulse-dot"></span> Live AI Demo</a>
          <div class="d-grid gap-2 mt-1" style="grid-template-columns: 1fr 1fr;">
            <a href="<?= APP_URL ?>/login.php" class="fp-btn fp-btn-glass fp-mobile-link">Sign In</a>
            <a href="<?= APP_URL ?>/register.php" class="fp-btn fp-btn-primary fp-mobile-link">Register</a>
          </div>
        <?php endif; ?>
      </nav>
    </div>
  </header>

  <!-- Main Container -->
  <main class="flex-grow-1 position-relative" style="z-index: 1;">
    <div class="container-xl py-4">
      <?= renderFlash() ?>
