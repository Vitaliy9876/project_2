<script setup lang="ts">
import type { LoginPayload } from '~/types/auth'

definePageMeta({ middleware: 'guest' })

useHead({ title: 'Вход — VK 2.0' })

const DEMO_IDENTIFIER = 'angelinchik@university.ru'
const DEMO_PASSWORD = 'vk20demo'

const { login } = useAuth()
const route = useRoute()

const identifier = ref('')
const password = ref('')
const errorMessage = ref('')
const submitting = ref(false)

function resolveRedirectTarget(): string {
  const redirect = route.query.redirect
  return typeof redirect === 'string' &&
    redirect.startsWith('/') &&
    !redirect.startsWith('//')
    ? redirect
    : '/profile'
}

async function finishLogin(payload: LoginPayload) {
  if (submitting.value) return
  submitting.value = true
  try {
    await login(payload)
    await navigateTo(resolveRedirectTarget())
  } catch (error) {
    errorMessage.value =
      error instanceof Error ? error.message : 'Не удалось войти. Попробуйте ещё раз.'
  } finally {
    submitting.value = false
  }
}

async function handleSubmit() {
  errorMessage.value = ''

  if (!identifier.value.trim() || !password.value) {
    errorMessage.value = 'Введите почту, телефон или логин и пароль'
    return
  }

  await finishLogin({
    identifier: identifier.value.trim(),
    password: password.value,
  })
}

async function handleDemoLogin() {
  errorMessage.value = ''
  await finishLogin({
    identifier: DEMO_IDENTIFIER,
    password: DEMO_PASSWORD,
  })
}
</script>

<template>
  <section class="auth-page container">
    <div class="auth-shell">
      <AuthAside />
      <div class="auth-card">
      <span class="eyebrow">С возвращением</span>
      <h1>Вход в VK 2.0</h1>
      <p class="auth-lead">
        Используй почту, номер телефона или логин, указанные при регистрации.
      </p>

      <form class="form" novalidate @submit.prevent="handleSubmit">
        <div class="field">
          <label for="login-identifier">Почта, телефон или логин</label>
          <input
            id="login-identifier"
            v-model="identifier"
            class="input"
            type="text"
            name="identifier"
            autocomplete="username"
            placeholder="student@university.ru"
            maxlength="255"
            :disabled="submitting"
          />
        </div>

        <div class="field">
          <label for="login-password">Пароль</label>
          <input
            id="login-password"
            v-model="password"
            class="input"
            type="password"
            name="password"
            autocomplete="current-password"
            placeholder="Твой пароль"
            maxlength="256"
            :disabled="submitting"
          />
        </div>

        <p v-if="errorMessage" class="form-error" role="alert">
          {{ errorMessage }}
        </p>

        <button type="submit" class="btn btn-primary btn-block" :disabled="submitting">
          {{ submitting ? 'Входим…' : 'Войти' }}
        </button>
      </form>

      <div class="demo-login">
        <div class="demo-login-head">
          <span class="demo-badge">Демо</span>
          <span>Хочешь сразу посмотреть, как всё устроено?</span>
        </div>
        <p class="demo-login-text">
          Войди как Ангелинчик — её запись о ламинировании ресниц уже собрала 24 лайка,
          а в ленте есть живые записи, друзья и чаты.
        </p>
        <button
          type="button"
          class="btn btn-secondary btn-block"
          :disabled="submitting"
          @click="handleDemoLogin"
        >
          {{ submitting ? 'Входим…' : 'Войти как Ангелинчик' }}
        </button>
      </div>

      <p class="auth-switch">
        Впервые здесь?
        <NuxtLink to="/register">Создать аккаунт</NuxtLink>
      </p>
      </div>
    </div>
  </section>
</template>
