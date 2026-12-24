<script setup lang="ts">
import type { AvatarResponse, ProfileUpdateResponse } from '~/types/auth'
import { errorText } from '~/utils/social'

definePageMeta({ middleware: 'auth' })

useHead({ title: 'Мой профиль — VK 2.0' })

const MAX_NAME_LENGTH = 80
const MAX_AVATAR_SIZE_BYTES = 5 * 1024 * 1024
const ALLOWED_AVATAR_TYPES = ['image/jpeg', 'image/png', 'image/webp']

const { user, logout, fetchMe } = useAuth()
const { apiFetch } = useApi()
const resolveMedia = useMediaUrl()

const loggingOut = ref(false)
const profileNotice = ref('')

const uploadingAvatar = ref(false)
const removingAvatar = ref(false)
const avatarError = ref('')
const avatarNotice = ref('')
const fileInput = ref<HTMLInputElement | null>(null)

const nameDraft = ref('')
const savingName = ref(false)
const nameError = ref('')
const nameNotice = ref('')

const identityLabels: Record<string, string> = {
  email: 'Email',
  phone: 'Телефон',
  username: 'Логин',
}

const displayName = computed(
  () => user.value?.display_name || user.value?.identities[0]?.identifier || 'Студент',
)
const initials = computed(() => displayName.value.trim().slice(0, 2).toUpperCase() || '?')
const avatarSrc = computed(() => resolveMedia(user.value?.avatar_url))
const memberSince = computed(() => formatDate(user.value?.created_at))
const canSaveName = computed(() => {
  const trimmed = nameDraft.value.trim()
  return (
    !savingName.value &&
    trimmed.length > 0 &&
    trimmed.length <= MAX_NAME_LENGTH &&
    trimmed !== displayName.value
  )
})

watch(
  displayName,
  (value, previous) => {
    if (!nameDraft.value || nameDraft.value === previous) nameDraft.value = value
  },
  { immediate: true },
)

function formatDate(value: string | undefined): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date)
}

function triggerFilePicker() {
  if (uploadingAvatar.value || removingAvatar.value) return
  fileInput.value?.click()
}

async function handleFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return

  avatarError.value = ''
  avatarNotice.value = ''
  profileNotice.value = ''

  if (!ALLOWED_AVATAR_TYPES.includes(file.type)) {
    avatarError.value = 'Выберите фото в формате JPG, PNG или WebP'
    return
  }
  if (file.size > MAX_AVATAR_SIZE_BYTES) {
    avatarError.value = 'Фото слишком большое — максимальный размер 5 МБ'
    return
  }

  uploadingAvatar.value = true
  try {
    const buffer = await file.arrayBuffer()
    await apiFetch<AvatarResponse>('/auth/me/avatar', {
      method: 'POST',
      body: buffer,
      headers: { 'Content-Type': file.type },
    })
    await fetchMe(true)
    avatarNotice.value = 'Фото профиля обновлено'
  } catch (error) {
    avatarError.value = errorText(error, 'Не удалось загрузить фото. Попробуйте ещё раз.')
  } finally {
    uploadingAvatar.value = false
  }
}

async function handleRemoveAvatar() {
  if (removingAvatar.value || uploadingAvatar.value) return
  removingAvatar.value = true
  avatarError.value = ''
  avatarNotice.value = ''
  profileNotice.value = ''
  try {
    await apiFetch('/auth/me/avatar', { method: 'DELETE' })
    await fetchMe(true)
    avatarNotice.value = 'Фото профиля удалено'
  } catch (error) {
    avatarError.value = errorText(error, 'Не удалось удалить фото. Попробуйте ещё раз.')
  } finally {
    removingAvatar.value = false
  }
}

async function handleSaveName() {
  if (savingName.value) return
  nameError.value = ''
  nameNotice.value = ''
  profileNotice.value = ''

  const trimmed = nameDraft.value.trim()
  if (!trimmed) {
    nameError.value = 'Введите имя'
    return
  }
  if (trimmed.length > MAX_NAME_LENGTH) {
    nameError.value = `Имя не должно превышать ${MAX_NAME_LENGTH} символов`
    return
  }
  if (trimmed === displayName.value) {
    nameDraft.value = trimmed
    return
  }

  savingName.value = true
  try {
    const result = await apiFetch<ProfileUpdateResponse>('/auth/me', {
      method: 'PATCH',
      body: { display_name: trimmed },
    })
    await fetchMe(true)
    nameDraft.value = result.display_name ?? trimmed
    nameNotice.value = 'Имя сохранено'
  } catch (error) {
    nameError.value = errorText(error, 'Не удалось сохранить имя. Попробуйте ещё раз.')
  } finally {
    savingName.value = false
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
  <section v-if="user" class="profile-page container">
    <div class="profile-cover">
      <span class="profile-cover-badge">Мой профиль</span>
    </div>

    <div class="profile-card">
      <div class="profile-head">
        <div class="profile-avatar profile-avatar-photo">
          <img v-if="avatarSrc" :src="avatarSrc" alt="Фото профиля" class="profile-avatar-img" />
          <span v-else aria-hidden="true">{{ initials }}</span>
          <button
            type="button"
            class="profile-avatar-edit"
            :disabled="uploadingAvatar || removingAvatar"
            :title="avatarSrc ? 'Изменить фото' : 'Загрузить фото'"
            :aria-label="avatarSrc ? 'Изменить фото профиля' : 'Загрузить фото профиля'"
            @click="triggerFilePicker"
          >
            <span aria-hidden="true">
              <span v-if="uploadingAvatar">…</span>
              <AppIcon v-else name="camera" :size="14" />
            </span>
          </button>
          <input
            ref="fileInput"
            class="sr-only"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            @change="handleFileChange"
          />
        </div>
        <div class="profile-title">
          <h1>{{ displayName }}</h1>
          <p class="profile-status">На сайте с {{ memberSince }}</p>
        </div>
        <button
          type="button"
          class="btn btn-secondary profile-logout"
          :disabled="loggingOut"
          @click="handleLogout"
        >
          {{ loggingOut ? 'Выходим…' : 'Выйти из аккаунта' }}
        </button>
      </div>

      <div class="profile-photo-actions">
        <button
          type="button"
          class="btn btn-secondary btn-sm"
          :disabled="uploadingAvatar || removingAvatar"
          @click="triggerFilePicker"
        >
          {{ uploadingAvatar ? 'Загружаем фото…' : avatarSrc ? 'Изменить фото' : 'Загрузить фото' }}
        </button>
        <button
          v-if="avatarSrc"
          type="button"
          class="btn btn-ghost btn-sm profile-photo-remove"
          :disabled="uploadingAvatar || removingAvatar"
          @click="handleRemoveAvatar"
        >
          {{ removingAvatar ? 'Удаляем…' : 'Удалить фото' }}
        </button>
        <span class="profile-photo-hint">JPG, PNG или WebP · до 5 МБ</span>
      </div>

      <p v-if="avatarError" class="form-error profile-form-msg" role="alert">
        {{ avatarError }}
      </p>
      <p v-if="avatarNotice" class="page-alert page-alert-success profile-notice" role="status">
        {{ avatarNotice }}
      </p>
      <p v-if="profileNotice" class="page-alert page-alert-success profile-notice" role="status">
        {{ profileNotice }}
      </p>

      <div class="profile-section">
        <h2>Имя профиля</h2>
        <p class="profile-section-lead">
          Так тебя видят друзья, авторы записей и собеседники в чатах.
        </p>
        <form class="profile-name-form" @submit.prevent="handleSaveName">
          <label class="sr-only" for="profile-name">Имя профиля</label>
          <input
            id="profile-name"
            v-model="nameDraft"
            class="input"
            type="text"
            name="display_name"
            autocomplete="name"
            :maxlength="MAX_NAME_LENGTH"
            placeholder="Как тебя зовут"
            :disabled="savingName"
          />
          <button type="submit" class="btn btn-primary btn-sm" :disabled="!canSaveName">
            {{ savingName ? 'Сохраняем…' : 'Сохранить' }}
          </button>
        </form>
        <p v-if="nameError" class="form-error profile-form-msg" role="alert">
          {{ nameError }}
        </p>
        <p v-if="nameNotice" class="form-success profile-form-msg" role="status">
          {{ nameNotice }}
        </p>
      </div>

      <div class="profile-section">
        <h2>Контакты</h2>
        <p class="profile-section-lead">
          Способы связи, привязанные к аккаунту. Их видят только там, где это нужно для входа.
        </p>
        <ul class="identity-list">
          <li
            v-for="identity in user.identities"
            :key="identity.identifier"
            class="identity-item"
          >
            <span class="identity-type">
              {{ identityLabels[identity.identity_type] ?? identity.identity_type }}
            </span>
            <span class="identity-value">{{ identity.identifier }}</span>
          </li>
        </ul>
      </div>

      <div class="profile-section">
        <h2>Лента, друзья и сообщения</h2>
        <p class="profile-section-lead">
          Публикуй записи в ленте, ставь лайки и комментируй, открывай публичные
          профили однокурсников, находи друзей и общайся в личных или групповых чатах.
        </p>
        <div class="profile-actions">
          <NuxtLink to="/feed" class="btn btn-primary btn-sm">Открыть ленту</NuxtLink>
          <NuxtLink to="/friends" class="btn btn-secondary btn-sm">Перейти к друзьям</NuxtLink>
          <NuxtLink to="/messages" class="btn btn-secondary btn-sm">Сообщения</NuxtLink>
        </div>
      </div>
    </div>
  </section>
</template>
