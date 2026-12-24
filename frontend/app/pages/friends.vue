<script setup lang="ts">
import type { ChatDetails } from '~/types/chat'
import type {
  FriendItem,
  FriendListResponse,
  FriendRequestCreated,
  FriendRequestItem,
  FriendRequestListResponse,
  SocialUser,
  UserSearchResponse,
} from '~/types/social'
import { errorText, formatDay } from '~/utils/social'

definePageMeta({ middleware: 'auth' })

useHead({ title: 'Друзья — VK 2.0' })

const { apiFetch } = useApi()

const friends = ref<FriendItem[]>([])
const incoming = ref<FriendRequestItem[]>([])
const outgoing = ref<FriendRequestItem[]>([])

const loading = ref(true)
const loadError = ref('')
const notice = ref('')
const actionError = ref('')
const busyKey = ref<string | null>(null)

const searchQuery = ref('')
const searched = ref(false)
const searching = ref(false)
const searchError = ref('')
const searchResults = ref<SocialUser[]>([])

async function loadAll(showLoader = true) {
  if (showLoader) loading.value = true
  loadError.value = ''
  try {
    const [friendsResponse, incomingResponse, outgoingResponse] = await Promise.all([
      apiFetch<FriendListResponse>('/friends'),
      apiFetch<FriendRequestListResponse>('/friends/requests/incoming'),
      apiFetch<FriendRequestListResponse>('/friends/requests/outgoing'),
    ])
    friends.value = friendsResponse.items
    incoming.value = incomingResponse.items
    outgoing.value = outgoingResponse.items
  } catch (error) {
    loadError.value = errorText(
      error,
      'Не удалось загрузить список друзей. Попробуйте ещё раз.',
    )
  } finally {
    if (showLoader) loading.value = false
  }
}

async function handleSearch() {
  notice.value = ''
  actionError.value = ''
  searchError.value = ''

  const query = searchQuery.value.trim()
  if (!query) {
    searchError.value = 'Введите имя, email, телефон, логин или их часть'
    searched.value = false
    searchResults.value = []
    return
  }

  searching.value = true
  try {
    const response = await apiFetch<UserSearchResponse>(
      `/auth/users/search?q=${encodeURIComponent(query)}&limit=20`,
    )
    searchResults.value = response.items
    searched.value = true
  } catch (error) {
    searched.value = false
    searchResults.value = []
    searchError.value = errorText(error, 'Не удалось выполнить поиск. Попробуйте ещё раз.')
  } finally {
    searching.value = false
  }
}

async function sendRequest(target: SocialUser) {
  if (busyKey.value) return
  busyKey.value = `send:${target.user_id}`
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch<FriendRequestCreated>('/friends/requests', {
      method: 'POST',
      body: { user_id: target.user_id },
    })
    searchResults.value = searchResults.value.filter(
      (item) => item.user_id !== target.user_id,
    )
    notice.value = `Заявка отправлена: ${target.display_name}`
    await loadAll(false)
  } catch (error) {
    actionError.value = errorText(error, 'Не удалось отправить заявку. Попробуйте ещё раз.')
  } finally {
    busyKey.value = null
  }
}

async function acceptRequest(request: FriendRequestItem) {
  if (busyKey.value) return
  busyKey.value = `accept:${request.id}`
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch(`/friends/requests/${request.id}/accept`, { method: 'POST' })
    notice.value = `Теперь вы друзья с ${request.user.display_name}`
    await loadAll(false)
  } catch (error) {
    actionError.value = errorText(error, 'Не удалось принять заявку. Попробуйте ещё раз.')
  } finally {
    busyKey.value = null
  }
}

async function declineRequest(request: FriendRequestItem) {
  if (busyKey.value) return
  busyKey.value = `decline:${request.id}`
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch(`/friends/requests/${request.id}/decline`, { method: 'POST' })
    notice.value = `Заявка от ${request.user.display_name} отклонена`
    await loadAll(false)
  } catch (error) {
    actionError.value = errorText(error, 'Не удалось отклонить заявку. Попробуйте ещё раз.')
  } finally {
    busyKey.value = null
  }
}

async function cancelRequest(request: FriendRequestItem) {
  if (busyKey.value) return
  busyKey.value = `cancel:${request.id}`
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch(`/friends/requests/${request.id}`, { method: 'DELETE' })
    notice.value = `Заявка для ${request.user.display_name} отменена`
    await loadAll(false)
  } catch (error) {
    actionError.value = errorText(error, 'Не удалось отменить заявку. Попробуйте ещё раз.')
  } finally {
    busyKey.value = null
  }
}

async function removeFriend(friend: FriendItem) {
  if (busyKey.value) return
  busyKey.value = `remove:${friend.user.user_id}`
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch(`/friends/${friend.user.user_id}`, { method: 'DELETE' })
    notice.value = `${friend.user.display_name} удалён из друзей`
    await loadAll(false)
  } catch (error) {
    actionError.value = errorText(error, 'Не удалось удалить из друзей. Попробуйте ещё раз.')
  } finally {
    busyKey.value = null
  }
}

async function openChatWith(friend: FriendItem) {
  if (busyKey.value) return
  busyKey.value = `chat:${friend.user.user_id}`
  notice.value = ''
  actionError.value = ''
  try {
    const chat = await apiFetch<ChatDetails>('/chats/direct', {
      method: 'POST',
      body: { user_id: friend.user.user_id },
    })
    await navigateTo(`/messages?chat=${chat.id}`)
  } catch (error) {
    actionError.value = errorText(error, 'Не удалось открыть чат. Попробуйте ещё раз.')
  } finally {
    busyKey.value = null
  }
}

onMounted(() => {
  void loadAll()
})
</script>

<template>
  <section class="social-page container">
    <header class="page-heading">
      <div>
        <span class="eyebrow">Друзья</span>
        <h1>Твои люди в VK 2.0</h1>
        <p class="page-heading-lead">
          Найди однокурсников по имени, email, телефону или логину, отправь заявку и
          подтверди встречные. После этого записи друзей появятся во вкладке
          «Только друзья» в ленте.
        </p>
      </div>
      <div class="page-heading-actions">
        <NuxtLink to="/feed" class="btn btn-secondary btn-sm">Моя лента</NuxtLink>
        <NuxtLink to="/messages" class="btn btn-secondary btn-sm">Сообщения</NuxtLink>
        <NuxtLink to="/profile" class="btn btn-ghost btn-sm">Мой профиль</NuxtLink>
      </div>
    </header>

    <section class="panel search-panel">
      <div class="panel-head">
        <div>
          <h2 class="panel-title">Найти пользователя</h2>
          <p class="panel-subtitle">
            Поиск идёт по имени, email, телефону или логину. Себя в результатах не показываем.
          </p>
        </div>
      </div>

      <form class="search-form" role="search" @submit.prevent="handleSearch">
        <label class="sr-only" for="friends-search">Имя, email, телефон или логин</label>
        <input
          id="friends-search"
          v-model="searchQuery"
          class="input"
          type="search"
          name="query"
          autocomplete="off"
          placeholder="Например, Анна или student@university.ru"
          maxlength="100"
          :disabled="searching"
        />
        <button type="submit" class="btn btn-primary" :disabled="searching">
          {{ searching ? 'Ищем…' : 'Найти' }}
        </button>
      </form>

      <p v-if="searchError" class="form-error" role="alert">
        {{ searchError }}
      </p>

      <div v-if="searched && !searching" class="search-results">
        <p v-if="!searchResults.length" class="panel-empty">
          Никого не нашли. Проверь написание или попробуй другую часть имени, email или логина.
        </p>
        <ul v-else class="user-list">
          <li
            v-for="(result, index) in searchResults"
            :key="result.user_id"
            class="user-row user-row-animated"
            :style="{ '--i': index }"
          >
            <NuxtLink
              :to="`/users/${result.user_id}`"
              class="user-main user-link"
              :title="`Открыть профиль: ${result.display_name}`"
            >
              <UserAvatar :name="result.display_name" :src="result.avatar_url" size="md" />
              <div class="user-info">
                <span class="user-name">{{ result.display_name }}</span>
                <span class="user-sub">Студент VK 2.0</span>
              </div>
            </NuxtLink>
            <button
              type="button"
              class="btn btn-primary btn-sm"
              :disabled="busyKey === `send:${result.user_id}`"
              @click="sendRequest(result)"
            >
              {{ busyKey === `send:${result.user_id}` ? 'Отправляем…' : 'Добавить в друзья' }}
            </button>
          </li>
        </ul>
      </div>
    </section>

    <p v-if="notice" class="page-alert page-alert-success" role="status">
      {{ notice }}
    </p>
    <p v-if="actionError" class="page-alert page-alert-error" role="alert">
      {{ actionError }}
    </p>

    <div v-if="loading" class="panel empty-state">Загружаем друзей…</div>

    <div v-else-if="loadError" class="panel empty-state">
      <p class="empty-title">Не получилось загрузить данные</p>
      <p class="empty-text">{{ loadError }}</p>
      <button type="button" class="btn btn-secondary btn-sm" @click="loadAll()">
        Повторить
      </button>
    </div>

    <div v-else class="friends-layout">
      <section class="panel friends-panel">
        <div class="panel-head">
          <div>
            <h2 class="panel-title">Мои друзья</h2>
            <p class="panel-subtitle">
              {{ friends.length ? `В друзьях: ${friends.length}` : 'Пока никого' }}
            </p>
          </div>
        </div>

        <p v-if="!friends.length" class="panel-empty">
          Здесь появятся принятые заявки. Найди однокурсников через поиск выше.
        </p>
        <ul v-else class="user-list">
          <li
            v-for="(friend, index) in friends"
            :key="friend.friendship_id"
            class="user-row user-row-animated"
            :style="{ '--i': index }"
          >
            <NuxtLink
              :to="`/users/${friend.user.user_id}`"
              class="user-main user-link"
              :title="`Открыть профиль: ${friend.user.display_name}`"
            >
              <UserAvatar :name="friend.user.display_name" :src="friend.user.avatar_url" size="md" />
              <div class="user-info">
                <span class="user-name">{{ friend.user.display_name }}</span>
                <span class="user-sub">В друзьях с {{ formatDay(friend.since) }}</span>
              </div>
            </NuxtLink>
            <div class="friend-actions">
              <button
                type="button"
                class="btn btn-primary btn-sm"
                :disabled="busyKey === `chat:${friend.user.user_id}`"
                @click="openChatWith(friend)"
              >
                {{ busyKey === `chat:${friend.user.user_id}` ? 'Открываем…' : 'Написать' }}
              </button>
              <button
                type="button"
                class="btn btn-secondary btn-sm"
                :disabled="busyKey === `remove:${friend.user.user_id}`"
                @click="removeFriend(friend)"
              >
                {{ busyKey === `remove:${friend.user.user_id}` ? 'Удаляем…' : 'Удалить' }}
              </button>
            </div>
          </li>
        </ul>
      </section>

      <div class="friends-side">
        <section class="panel requests-panel">
          <div class="panel-head">
            <div>
              <h2 class="panel-title">Входящие заявки</h2>
              <p class="panel-subtitle">
                {{ incoming.length ? `Ждут ответа: ${incoming.length}` : 'Новых заявок нет' }}
              </p>
            </div>
          </div>

          <p v-if="!incoming.length" class="panel-empty">
            Когда кто-то захочет добавить тебя в друзья, заявка появится здесь.
          </p>
          <ul v-else class="user-list">
            <li
              v-for="(request, index) in incoming"
              :key="request.id"
              class="user-row user-row-stack user-row-animated"
              :style="{ '--i': index }"
            >
              <NuxtLink
                :to="`/users/${request.user.user_id}`"
                class="user-main user-link"
                :title="`Открыть профиль: ${request.user.display_name}`"
              >
                <UserAvatar :name="request.user.display_name" :src="request.user.avatar_url" size="sm" />
                <div class="user-info">
                  <span class="user-name">{{ request.user.display_name }}</span>
                  <span class="user-sub">{{ formatDay(request.created_at) }}</span>
                </div>
              </NuxtLink>
              <div class="request-actions">
                <button
                  type="button"
                  class="btn btn-primary btn-sm"
                  :disabled="busyKey !== null"
                  @click="acceptRequest(request)"
                >
                  {{ busyKey === `accept:${request.id}` ? 'Принимаем…' : 'Принять' }}
                </button>
                <button
                  type="button"
                  class="btn btn-secondary btn-sm"
                  :disabled="busyKey !== null"
                  @click="declineRequest(request)"
                >
                  {{ busyKey === `decline:${request.id}` ? 'Отклоняем…' : 'Отклонить' }}
                </button>
              </div>
            </li>
          </ul>
        </section>

        <section class="panel requests-panel">
          <div class="panel-head">
            <div>
              <h2 class="panel-title">Исходящие заявки</h2>
              <p class="panel-subtitle">
                {{ outgoing.length ? `Отправлено: ${outgoing.length}` : 'Ты пока никого не добавлял' }}
              </p>
            </div>
          </div>

          <p v-if="!outgoing.length" class="panel-empty">
            Отправленные заявки появятся здесь — их можно отменить до принятия.
          </p>
          <ul v-else class="user-list">
            <li
              v-for="(request, index) in outgoing"
              :key="request.id"
              class="user-row user-row-stack user-row-animated"
              :style="{ '--i': index }"
            >
              <NuxtLink
                :to="`/users/${request.user.user_id}`"
                class="user-main user-link"
                :title="`Открыть профиль: ${request.user.display_name}`"
              >
                <UserAvatar :name="request.user.display_name" :src="request.user.avatar_url" size="sm" />
                <div class="user-info">
                  <span class="user-name">{{ request.user.display_name }}</span>
                  <span class="user-sub">{{ formatDay(request.created_at) }}</span>
                </div>
              </NuxtLink>
              <div class="request-actions">
                <button
                  type="button"
                  class="btn btn-secondary btn-sm"
                  :disabled="busyKey === `cancel:${request.id}`"
                  @click="cancelRequest(request)"
                >
                  {{ busyKey === `cancel:${request.id}` ? 'Отменяем…' : 'Отменить' }}
                </button>
              </div>
            </li>
          </ul>
        </section>
      </div>
    </div>
  </section>
</template>
