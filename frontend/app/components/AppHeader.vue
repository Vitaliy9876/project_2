<script setup lang="ts">
const GARLAND_STORAGE_KEY = 'vk20:garland-enabled'
const GARLAND_BULBS = Array.from({ length: 12 }, (_, index) => index + 1)

const { user, logout } = useAuth()
const route = useRoute()
const resolveMedia = useMediaUrl()
const loggingOut = ref(false)
const garlandEnabled = ref(true)

const primaryIdentity = computed(
  () => user.value?.display_name || user.value?.identities[0]?.identifier || 'Профиль',
)

onMounted(() => {
  try {
    const stored = window.localStorage.getItem(GARLAND_STORAGE_KEY)
    if (stored === 'off') garlandEnabled.value = false
  } catch {
    // localStorage может быть недоступен — оставляем гирлянду включённой.
  }
})

function toggleGarland() {
  garlandEnabled.value = !garlandEnabled.value
  try {
    window.localStorage.setItem(GARLAND_STORAGE_KEY, garlandEnabled.value ? 'on' : 'off')
  } catch {
    // Настройка просто не сохранится между визитами.
  }
}

async function handleLogout() {
  if (loggingOut.value) return
  loggingOut.value = true
  try {
    await logout()
    await navigateTo('/login')
  } finally {
    loggingOut.value = false
  }
}
</script>

<template>
  <header class="site-header" :class="{ 'garland-on': garlandEnabled }">
    <div v-if="garlandEnabled" class="header-garland" aria-hidden="true">
      <svg
        class="garland-wire"
        viewBox="0 0 1200 24"
        preserveAspectRatio="none"
        focusable="false"
      >
        <path
          d="M0 3 Q 50 21 100 3 T 200 3 T 300 3 T 400 3 T 500 3 T 600 3 T 700 3 T 800 3 T 900 3 T 1000 3 T 1100 3 T 1200 3"
          fill="none"
          stroke="#2f7d4f"
          stroke-width="2.5"
          stroke-linecap="round"
          vector-effect="non-scaling-stroke"
        />
      </svg>
      <span class="garland-bulbs">
        <span
          v-for="number in GARLAND_BULBS"
          :key="number"
          class="garland-bulb"
          :class="`garland-bulb-${((number - 1) % 5) + 1}`"
          :style="{
            left: `${((number - 0.5) / GARLAND_BULBS.length) * 100}%`,
            animationDelay: `${((number - 1) % 6) * 0.28}s`,
          }"
        />
      </span>
    </div>

    <div class="container header-inner">
      <NuxtLink to="/" class="brand" aria-label="VK 2.0 — на главную">
        <span class="brand-mark">VK</span>
        <span class="brand-text">2.0</span>
      </NuxtLink>

      <nav class="main-nav" aria-label="Основная навигация">
        <NuxtLink to="/" class="nav-link" :class="{ active: route.path === '/' }">
          Главная
        </NuxtLink>
        <NuxtLink
          v-if="user"
          to="/feed"
          class="nav-link"
          :class="{ active: route.path === '/feed' }"
        >
          Лента
        </NuxtLink>
        <NuxtLink
          v-if="user"
          to="/friends"
          class="nav-link"
          :class="{ active: route.path === '/friends' }"
        >
          Друзья
        </NuxtLink>
        <NuxtLink
          v-if="user"
          to="/messages"
          class="nav-link"
          :class="{ active: route.path === '/messages' }"
        >
          Сообщения
        </NuxtLink>
        <NuxtLink
          v-if="user"
          to="/profile"
          class="nav-link"
          :class="{ active: route.path === '/profile' }"
        >
          Мой профиль
        </NuxtLink>
      </nav>

      <div class="header-actions">
        <button
          type="button"
          class="garland-toggle"
          :class="{ active: garlandEnabled }"
          :aria-pressed="garlandEnabled"
          :title="garlandEnabled ? 'Выключить гирлянду' : 'Включить гирлянду'"
          @click="toggleGarland"
        >
          <span aria-hidden="true">💡</span>
          <span class="sr-only">Гирлянда на шапке</span>
        </button>
        <template v-if="user">
          <NuxtLink
            to="/profile"
            class="header-user"
            :title="`Мой профиль: ${primaryIdentity}`"
            aria-label="Перейти в мой профиль"
          >
            <span class="header-avatar" aria-hidden="true">
              <img
                v-if="user.avatar_url"
                :src="resolveMedia(user.avatar_url)"
                alt=""
                class="header-avatar-img"
              />
              <template v-else>{{ primaryIdentity.slice(0, 1).toUpperCase() }}</template>
            </span>
            <span class="header-user-name">{{ primaryIdentity }}</span>
          </NuxtLink>
          <button
            type="button"
            class="btn btn-ghost btn-sm"
            :disabled="loggingOut"
            @click="handleLogout"
          >
            {{ loggingOut ? 'Выходим…' : 'Выйти' }}
          </button>
        </template>
        <template v-else>
          <NuxtLink to="/login" class="btn btn-ghost btn-sm">Войти</NuxtLink>
          <NuxtLink to="/register" class="btn btn-primary btn-sm">Регистрация</NuxtLink>
        </template>
      </div>
    </div>
  </header>
</template>
