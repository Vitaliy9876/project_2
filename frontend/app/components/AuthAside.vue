<template>
  <aside class="auth-aside" aria-hidden="true">
    <div class="auth-aside-brand">
      <span class="brand-mark">VK</span>
      <span class="brand-text auth-aside-brand-text">2.0</span>
    </div>

    <div class="auth-aside-copy">
      <span class="auth-aside-badge">Студенческая социальная сеть</span>
      <h2>Твой университет<br />в одном месте</h2>
      <p>
        Профиль с фото, живая лента, друзья и чаты — всё, чтобы быть на связи
        с однокурсниками.
      </p>

      <ul class="auth-aside-list">
        <li>
          <span class="auth-aside-icon"><AppIcon name="camera" :size="16" /></span>
          Профиль с фото и именем
        </li>
        <li>
          <span class="auth-aside-icon"><AppIcon name="zap" :size="16" /></span>
          Лента с лайками и комментариями
        </li>
        <li>
          <span class="auth-aside-icon"><AppIcon name="users" :size="16" /></span>
          Друзья и заявки
        </li>
        <li>
          <span class="auth-aside-icon"><AppIcon name="comment" :size="16" /></span>
          Личные и групповые чаты
        </li>
      </ul>
    </div>

    <div class="auth-aside-foot">VK 2.0 · 2026</div>
  </aside>
</template>
