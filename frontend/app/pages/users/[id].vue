<script setup lang="ts">
import type { ChatDetails } from '~/types/chat'
import type {
  FriendRequestCreated,
  FriendResponse,
  FriendshipStatus,
  PublicUserProfile,
} from '~/types/social'
import { ApiError } from '~/utils/apiError'
import { errorText, formatDay } from '~/utils/social'

definePageMeta({ middleware: 'auth' })

useHead({ title: 'Профиль — VK 2.0' })

const route = useRoute()
const { user } = useAuth()
const { apiFetch } = useApi()
const resolveMedia = useMediaUrl()

const targetId = computed(() => String(route.params.id ?? ''))

const profile = ref<PublicUserProfile | null>(null)
const relation = ref<FriendshipStatus | null>(null)
const loading = ref(true)
const notFound = ref(false)
const loadError = ref('')

const busyAction = ref<string | null>(null)
const notice = ref('')
const actionError = ref('')

const initials = computed(() => {
  const normalized = profile.value?.display_name.trim() ?? ''
  return normalized ? normalized.slice(0, 2).toUpperCase() : '?'
})
const memberSince = computed(() => formatDay(profile.value?.created_at))
const avatarSrc = computed(() => resolveMedia(profile.value?.avatar_url))
const relationTitle = computed(() => {
  const current = relation.value
  if (!current) return ''
  switch (current.status) {
    case 'friends':
      return current.since
        ? `Вы друзья с ${formatDay(current.since)}`
        : 'Вы друзья'
    case 'outgoing_pending':
      return 'Заявка в друзья отправлена и ждёт ответа'
    case 'incoming_pending':
      return 'Этот пользователь хочет добавить вас в друзья'
    case 'none':
      return 'Вы пока не друзья'
    default:
      return ''
  }
})

async function loadProfile() {
  const id = targetId.value
  const myId = user.value?.user_id
  if (myId && id === myId) {
    await navigateTo('/profile', { replace: true })
    return
  }

  loading.value = true
  notFound.value = false
  loadError.value = ''
  notice.value = ''
  actionError.value = ''
  profile.value = null
  relation.value = null

  try {
    const [profileResponse, statusResponse] = await Promise.all([
      apiFetch<PublicUserProfile>(`/auth/users/${id}`),
      apiFetch<FriendshipStatus>(`/friends/status/${id}`),
    ])
    if (targetId.value !== id) return
    profile.value = profileResponse
    relation.value = statusResponse
  } catch (error) {
    if (targetId.value !== id) return
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) {
      notFound.value = true
    } else {
      loadError.value = errorText(
        error,
        'Не удалось загрузить профиль. Попробуйте ещё раз.',
      )
    }
  } finally {
    if (targetId.value === id) loading.value = false
  }
}

async function sendRequest() {
  if (!profile.value || busyAction.value) return
  busyAction.value = 'send'
  notice.value = ''
  actionError.value = ''
  try {
    const created = await apiFetch<FriendRequestCreated>('/friends/requests', {
      method: 'POST',
      body: { user_id: profile.value.user_id },
    })
    relation.value = {
      user_id: profile.value.user_id,
      status: 'outgoing_pending',
      friendship_id: created.id,
      since: created.created_at,
    }
    notice.value = 'Заявка в друзья отправлена'
  } catch (error) {
    actionError.value = errorText(
      error,
      'Не удалось отправить заявку. Попробуйте ещё раз.',
    )
  } finally {
    busyAction.value = null
  }
}

async function cancelRequest() {
  if (!profile.value || busyAction.value) return
  const friendshipId = relation.value?.friendship_id
  if (!friendshipId) return
  busyAction.value = 'cancel'
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch(`/friends/requests/${friendshipId}`, { method: 'DELETE' })
    relation.value = {
      user_id: profile.value.user_id,
      status: 'none',
      friendship_id: null,
      since: null,
    }
    notice.value = 'Заявка отменена'
  } catch (error) {
    actionError.value = errorText(
      error,
      'Не удалось отменить заявку. Попробуйте ещё раз.',
    )
  } finally {
    busyAction.value = null
  }
}

async function acceptRequest() {
  if (!profile.value || busyAction.value) return
  const friendshipId = relation.value?.friendship_id
  if (!friendshipId) return
  busyAction.value = 'accept'
  notice.value = ''
  actionError.value = ''
  try {
    const accepted = await apiFetch<FriendResponse>(
      `/friends/requests/${friendshipId}/accept`,
      { method: 'POST' },
    )
    relation.value = {
      user_id: profile.value.user_id,
      status: 'friends',
      friendship_id: accepted.friendship_id,
      since: accepted.since,
    }
    notice.value = 'Теперь вы друзья'
  } catch (error) {
    actionError.value = errorText(
      error,
      'Не удалось принять заявку. Попробуйте ещё раз.',
    )
  } finally {
    busyAction.value = null
  }
}

async function declineRequest() {
  if (!profile.value || busyAction.value) return
  const friendshipId = relation.value?.friendship_id
  if (!friendshipId) return
  busyAction.value = 'decline'
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch(`/friends/requests/${friendshipId}/decline`, { method: 'POST' })
    relation.value = {
      user_id: profile.value.user_id,
      status: 'none',
      friendship_id: null,
      since: null,
    }
    notice.value = 'Заявка отклонена'
  } catch (error) {
    actionError.value = errorText(
      error,
      'Не удалось отклонить заявку. Попробуйте ещё раз.',
    )
  } finally {
    busyAction.value = null
  }
}

async function removeFriend() {
  if (!profile.value || busyAction.value) return
  busyAction.value = 'remove'
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch(`/friends/${profile.value.user_id}`, { method: 'DELETE' })
    relation.value = {
      user_id: profile.value.user_id,
      status: 'none',
      friendship_id: null,
      since: null,
    }
    notice.value = 'Пользователь удалён из друзей'
  } catch (error) {
    actionError.value = errorText(
      error,
      'Не удалось удалить из друзей. Попробуйте ещё раз.',
    )
  } finally {
    busyAction.value = null
  }
}

async function openChat() {
  if (!profile.value || busyAction.value) return
  busyAction.value = 'chat'
  notice.value = ''
  actionError.value = ''
  try {
    const chat = await apiFetch<ChatDetails>('/chats/direct', {
      method: 'POST',
      body: { user_id: profile.value.user_id },
    })
    await navigateTo(`/messages?chat=${chat.id}`)
  } catch (error) {
    actionError.value = errorText(
      error,
      'Не удалось открыть чат. Попробуйте ещё раз.',
    )
  } finally {
    busyAction.value = null
  }
}

watch(targetId, () => {
  void loadProfile()
})

onMounted(() => {
  void loadProfile()
})
</script>

<template>
  <section v-if="profile" class="profile-page public-profile-page container">
    <div class="profile-cover">
      <span class="profile-cover-badge">Профиль студента</span>
    </div>

    <div class="profile-card">
      <div class="profile-head">
        <div class="profile-avatar profile-avatar-photo">
          <img
            v-if="avatarSrc"
            :src="avatarSrc"
            :alt="`Фото профиля: ${profile.display_name}`"
            class="profile-avatar-img"
          />
          <span v-else aria-hidden="true">{{ initials }}</span>
        </div>
        <div class="profile-title">
          <h1>{{ profile.display_name }}</h1>
          <p class="profile-status">На сайте с {{ memberSince || 'недавно' }}</p>
        </div>
      </div>

      <p
        v-if="relationTitle"
        class="public-profile-relation"
        :class="`public-profile-relation-${relation?.status}`"
      >
        {{ relationTitle }}
      </p>

      <div class="profile-actions public-profile-actions">
        <button
          v-if="relation?.status === 'none' || !relation"
          type="button"
          class="btn btn-primary btn-sm"
          :disabled="busyAction !== null"
          @click="sendRequest"
        >
          {{ busyAction === 'send' ? 'Отправляем…' : 'Добавить в друзья' }}
        </button>

        <button
          v-else-if="relation.status === 'outgoing_pending'"
          type="button"
          class="btn btn-secondary btn-sm"
          :disabled="busyAction !== null"
          @click="cancelRequest"
        >
          {{ busyAction === 'cancel' ? 'Отменяем…' : 'Отменить заявку' }}
        </button>

        <template v-else-if="relation.status === 'incoming_pending'">
          <button
            type="button"
            class="btn btn-primary btn-sm"
            :disabled="busyAction !== null"
            @click="acceptRequest"
          >
            {{ busyAction === 'accept' ? 'Принимаем…' : 'Принять заявку' }}
          </button>
          <button
            type="button"
            class="btn btn-secondary btn-sm"
            :disabled="busyAction !== null"
            @click="declineRequest"
          >
            {{ busyAction === 'decline' ? 'Отклоняем…' : 'Отклонить' }}
          </button>
        </template>

        <button
          v-else-if="relation.status === 'friends'"
          type="button"
          class="btn btn-secondary btn-sm"
          :disabled="busyAction !== null"
          @click="removeFriend"
        >
          {{ busyAction === 'remove' ? 'Удаляем…' : 'Удалить из друзей' }}
        </button>

        <button
          type="button"
          class="btn btn-sm"
          :class="
            relation?.status === 'friends' || relation?.status === 'incoming_pending'
              ? 'btn-primary'
              : 'btn-secondary'
          "
          :disabled="busyAction !== null"
          @click="openChat"
        >
          {{ busyAction === 'chat' ? 'Открываем чат…' : 'Написать' }}
        </button>
      </div>

      <p v-if="notice" class="page-alert page-alert-success public-profile-alert" role="status">
        {{ notice }}
      </p>
      <p v-if="actionError" class="page-alert page-alert-error public-profile-alert" role="alert">
        {{ actionError }}
      </p>

      <div class="profile-section">
        <h2>О пользователе</h2>
        <p class="profile-section-lead">
          {{ profile.display_name }} — студент в VK 2.0. Личные сообщения и записи
          друзей — во вкладке «Только друзья» в ленте.
        </p>
        <div class="profile-actions">
          <NuxtLink to="/friends" class="btn btn-secondary btn-sm">Мои друзья</NuxtLink>
          <NuxtLink to="/feed" class="btn btn-ghost btn-sm">Открыть ленту</NuxtLink>
        </div>
      </div>
    </div>
  </section>

  <section v-else class="profile-page container">
    <div v-if="loading" class="panel empty-state">Загружаем профиль…</div>

    <div v-else-if="notFound" class="panel empty-state">
      <p class="empty-title">Пользователь не найден</p>
      <p class="empty-text">
        Возможно, ссылка устарела или аккаунт был удалён. Попробуйте найти
        однокурсника через поиск в разделе «Друзья».
      </p>
      <NuxtLink to="/friends" class="btn btn-primary btn-sm">К друзьям</NuxtLink>
    </div>

    <div v-else class="panel empty-state">
      <p class="empty-title">Профиль не загрузился</p>
      <p class="empty-text">{{ loadError }}</p>
      <button type="button" class="btn btn-secondary btn-sm" @click="loadProfile">
        Повторить
      </button>
    </div>
  </section>
</template>
