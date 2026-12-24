<template>
  <div class="app-shell">
    <AppHeader />
    <main class="app-main">
      <slot />
    </main>
    <footer class="site-footer">
      <div class="container footer-inner">
        <div class="footer-brand">
          <span class="brand-mark footer-brand-mark" aria-hidden="true">VK</span>
          <span>VK 2.0 — социальная сеть для студентов</span>
        </div>
        <span class="footer-year">2026</span>
      </div>
    </footer>
  </div>
</template>
