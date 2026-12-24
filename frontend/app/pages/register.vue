<script setup lang="ts">
import type { IdentityType } from '~/types/auth'

definePageMeta({ middleware: 'guest' })

useHead({ title: 'Регистрация — VK 2.0' })

const { register } = useAuth()

const identityOptions: Array<{ value: IdentityType; label: string }> = [
  { value: 'email', label: 'Email' },
  { value: 'phone', label: 'Телефон' },
  { value: 'username', label: 'Логин' },
]

const placeholders: Record<IdentityType, string> = {
  email: 'student@university.ru',
  phone: '+7 999 123-45-67',
  username: 'student_2026',
}

const autocomplete: Record<IdentityType, string> = {
  email: 'email',
  phone: 'tel',
  username: 'username',
}

const hints: Record<IdentityType, string> = {
  email: 'Например, student@university.ru',
  phone: 'Российские номера можно вводить с 8 или +7',
  username: 'От 3 до 32 символов: латинские буквы, цифры и «_», начинается с буквы',
}

const identityType = ref<IdentityType>('email')
const displayName = ref('')
const identifier = ref('')
const password = ref('')
const passwordRepeat = ref('')
const errorMessage = ref('')
const submitting = ref(false)

const identifierPlaceholder = computed(() => placeholders[identityType.value])
const identifierAutocomplete = computed(() => autocomplete[identityType.value])
const identifierHint = computed(() => hints[identityType.value])

function selectIdentityType(value: IdentityType) {
  if (submitting.value) return
  identityType.value = value
  errorMessage.value = ''
}

async function handleSubmit() {
  errorMessage.value = ''

  if (!identifier.value.trim()) {
    errorMessage.value = 'Укажи почту, телефон или логин'
    return
  }
  if (displayName.value.trim().length > 80) {
    errorMessage.value = 'Имя не должно превышать 80 символов'
    return
  }
  if (password.value.length < 8) {
    errorMessage.value = 'Пароль должен содержать минимум 8 символов'
    return
  }
  if (password.value.length > 128) {
    errorMessage.value = 'Пароль должен содержать не более 128 символов'
    return
  }
  if (password.value !== passwordRepeat.value) {
    errorMessage.value = 'Пароли не совпадают'
    return
  }

  submitting.value = true
  try {
    const name = displayName.value.trim()
    await register({
      identity_type: identityType.value,
      identifier: identifier.value.trim(),
      password: password.value,
      ...(name ? { display_name: name } : {}),
    })
    await navigateTo('/profile')
  } catch (error) {
    errorMessage.value =
      error instanceof Error
        ? error.message
        : 'Не удалось создать аккаунт. Попробуйте ещё раз.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <section class="auth-page container">
    <div class="auth-shell">
      <AuthAside />
      <div class="auth-card">
      <span class="eyebrow">Новый аккаунт</span>
      <h1>Регистрация в VK 2.0</h1>
      <p class="auth-lead">
        Расскажи немного о себе и выбери, как удобнее входить.
      </p>

      <form class="form" novalidate @submit.prevent="handleSubmit">
        <div class="field">
          <label for="register-name">Как тебя зовут</label>
          <input
            id="register-name"
            v-model="displayName"
            class="input"
            type="text"
            name="name"
            autocomplete="name"
            placeholder="Например, Анна Волкова"
            maxlength="80"
            :disabled="submitting"
          />
          <small class="field-hint">Это имя увидят друзья в ленте, комментариях и чатах</small>
        </div>

        <div class="field">
          <span class="field-label">Способ входа</span>
          <div class="segmented" role="tablist" aria-label="Способ входа">
            <button
              v-for="option in identityOptions"
              :key="option.value"
              type="button"
              role="tab"
              class="segmented-item"
              :class="{ active: identityType === option.value }"
              :aria-selected="identityType === option.value"
              :disabled="submitting"
              @click="selectIdentityType(option.value)"
            >
              {{ option.label }}
            </button>
          </div>
        </div>

        <div class="field">
          <label for="register-identifier">
            {{ identityOptions.find((option) => option.value === identityType)?.label }}
          </label>
          <input
            id="register-identifier"
            v-model="identifier"
            class="input"
            type="text"
            name="identifier"
            :autocomplete="identifierAutocomplete"
            :placeholder="identifierPlaceholder"
            maxlength="255"
            :disabled="submitting"
          />
          <small class="field-hint">{{ identifierHint }}</small>
        </div>

        <div class="field">
          <label for="register-password">Пароль</label>
          <input
            id="register-password"
            v-model="password"
            class="input"
            type="password"
            name="password"
            autocomplete="new-password"
            placeholder="Минимум 8 символов"
            maxlength="128"
            :disabled="submitting"
          />
        </div>

        <div class="field">
          <label for="register-password-repeat">Повтори пароль</label>
          <input
            id="register-password-repeat"
            v-model="passwordRepeat"
            class="input"
            type="password"
            name="password-repeat"
            autocomplete="new-password"
            placeholder="Ещё раз"
            maxlength="128"
            :disabled="submitting"
          />
        </div>

        <p v-if="errorMessage" class="form-error" role="alert">
          {{ errorMessage }}
        </p>

        <button type="submit" class="btn btn-primary btn-block" :disabled="submitting">
          {{ submitting ? 'Создаём аккаунт…' : 'Зарегистрироваться' }}
        </button>
      </form>

      <p class="auth-switch">
        Уже есть аккаунт?
        <NuxtLink to="/login">Войти</NuxtLink>
      </p>
      </div>
    </div>
  </section>
</template>
