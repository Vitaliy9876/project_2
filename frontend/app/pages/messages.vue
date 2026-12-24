<script setup lang="ts">
import type {
  ChatDetails,
  ChatListResponse,
  ChatMessage,
  ChatMessageListResponse,
  ChatSummary,
} from '~/types/chat'
import type { SocialUser, UserSearchResponse } from '~/types/social'
import { errorText, formatPostDate } from '~/utils/social'

definePageMeta({ middleware: 'auth' })

useHead({ title: 'Сообщения — VK 2.0' })

const MAX_MESSAGE_LENGTH = 2000
const MAX_GROUP_TITLE_LENGTH = 100
const MESSAGE_POLL_INTERVAL_MS = 5000

const { user } = useAuth()
const { apiFetch } = useApi()
const resolveMedia = useMediaUrl()
const route = useRoute()
const router = useRouter()

const chats = ref<ChatSummary[]>([])
const chatsLoading = ref(true)
const chatsError = ref('')

const activeChatId = ref<string | null>(null)
const activeChat = ref<ChatDetails | null>(null)
const messages = ref<ChatMessage[]>([])
const messagesLoading = ref(false)
const messagesError = ref('')

const draft = ref('')
const sending = ref(false)
const composerError = ref('')
const messageListRef = ref<HTMLElement | null>(null)

const modalMode = ref<'direct' | 'group' | null>(null)
const searchQuery = ref('')
const searching = ref(false)
const searched = ref(false)
const searchResults = ref<SocialUser[]>([])
const searchError = ref('')
const busyUserId = ref<string | null>(null)

const groupTitle = ref('')
const selectedMembers = ref<SocialUser[]>([])
const creating = ref(false)
const modalError = ref('')

let pollTimer: ReturnType<typeof setInterval> | null = null
let activeRequestId = 0

const activeSummary = computed(
  () => chats.value.find((chat) => chat.id === activeChatId.value) ?? null,
)
const activeTitle = computed(
  () => activeChat.value?.title ?? activeSummary.value?.title ?? 'Чат',
)
const isGroupChat = computed(() => activeChat.value?.kind === 'group')
const directPartner = computed(() => {
  const chat = activeChat.value
  if (!chat || chat.kind !== 'direct') return null
  return chat.members.find((member) => member.user_id !== user.value?.user_id) ?? null
})
const selectedIds = computed(
  () => new Set(selectedMembers.value.map((member) => member.user_id)),
)
const canSend = computed(
  () =>
    !sending.value &&
    draft.value.trim().length > 0 &&
    draft.value.length <= MAX_MESSAGE_LENGTH,
)
const canCreateGroup = computed(
  () =>
    !creating.value &&
    groupTitle.value.trim().length > 0 &&
    groupTitle.value.length <= MAX_GROUP_TITLE_LENGTH &&
    selectedMembers.value.length >= 2,
)

function chatAvatarLetter(title: string): string {
  const normalized = title.trim()
  return normalized ? normalized.slice(0, 1).toUpperCase() : 'Ч'
}

function profileLink(userId: string): string {
  return userId === user.value?.user_id ? '/profile' : `/users/${userId}`
}

function isSelected(userId: string): boolean {
  return selectedIds.value.has(userId)
}

async function loadChats(showLoader = true, silent = false) {
  if (showLoader) chatsLoading.value = true
  if (!silent) chatsError.value = ''
  try {
    const response = await apiFetch<ChatListResponse>('/chats')
    chats.value = response.items
  } catch (error) {
    if (!silent) {
      chatsError.value = errorText(
        error,
        'Не удалось загрузить список чатов. Попробуйте ещё раз.',
      )
    }
  } finally {
    if (showLoader) chatsLoading.value = false
  }
}

function isNearBottom(): boolean {
  const element = messageListRef.value
  if (!element) return true
  return element.scrollHeight - element.scrollTop - element.clientHeight < 120
}

async function scrollToBottom() {
  await nextTick()
  const element = messageListRef.value
  if (element) element.scrollTop = element.scrollHeight
}

async function fetchActiveChat(chatId: string, options: { silent: boolean }) {
  const requestId = ++activeRequestId
  if (!options.silent) {
    messagesLoading.value = true
    messagesError.value = ''
  }
  try {
    const [details, history] = await Promise.all([
      apiFetch<ChatDetails>(`/chats/${chatId}`),
      apiFetch<ChatMessageListResponse>(`/chats/${chatId}/messages?limit=100`),
    ])
    if (requestId !== activeRequestId || activeChatId.value !== chatId) return

    const wasNearBottom = isNearBottom()
    const previousLastId = messages.value.at(-1)?.id
    activeChat.value = details
    messages.value = history.items
    const nextLastId = history.items.at(-1)?.id

    if (!options.silent || (nextLastId !== previousLastId && wasNearBottom)) {
      await scrollToBottom()
    }
  } catch (error) {
    if (requestId !== activeRequestId) return
    if (!options.silent) {
      activeChat.value = null
      messages.value = []
      messagesError.value = errorText(
        error,
        'Не удалось загрузить переписку. Попробуйте ещё раз.',
      )
    }
  } finally {
    if (requestId === activeRequestId && !options.silent) {
      messagesLoading.value = false
    }
  }
}

async function openChat(chatId: string, updateUrl = true) {
  activeChatId.value = chatId
  activeChat.value = null
  messages.value = []
  composerError.value = ''
  if (updateUrl) {
    void router.replace({ path: '/messages', query: { chat: chatId } })
  }
  await fetchActiveChat(chatId, { silent: false })
}

function selectChat(chatId: string) {
  if (chatId === activeChatId.value) return
  void openChat(chatId)
}

function closeActiveChat() {
  activeRequestId += 1
  activeChatId.value = null
  activeChat.value = null
  messages.value = []
  messagesError.value = ''
  messagesLoading.value = false
  composerError.value = ''
  void router.replace({ path: '/messages' })
}

function updateSummaryWithMessage(message: ChatMessage) {
  const existing = chats.value.find((chat) => chat.id === message.chat_id)
  if (!existing) return
  existing.last_message = message
  existing.updated_at = message.created_at
  chats.value = [...chats.value].sort((a, b) =>
    b.updated_at.localeCompare(a.updated_at),
  )
}

async function sendMessage() {
  composerError.value = ''
  if (sending.value) return
  const chatId = activeChatId.value
  if (!chatId) return

  const trimmed = draft.value.trim()
  if (!trimmed) {
    composerError.value = 'Напишите текст сообщения'
    return
  }
  if (trimmed.length > MAX_MESSAGE_LENGTH) {
    composerError.value = `Сообщение не должно превышать ${MAX_MESSAGE_LENGTH} символов`
    return
  }

  sending.value = true
  try {
    const created = await apiFetch<ChatMessage>(`/chats/${chatId}/messages`, {
      method: 'POST',
      body: { text: trimmed },
    })
    if (activeChatId.value === chatId) {
      messages.value = [...messages.value, created]
      updateSummaryWithMessage(created)
      await scrollToBottom()
    }
    draft.value = ''
    void loadChats(false, true)
  } catch (error) {
    composerError.value = errorText(
      error,
      'Не удалось отправить сообщение. Попробуйте ещё раз.',
    )
  } finally {
    sending.value = false
  }
}

function handleComposerKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault()
    void sendMessage()
  }
}

function openModal(mode: 'direct' | 'group') {
  modalMode.value = mode
  modalError.value = ''
  searchQuery.value = ''
  searchResults.value = []
  searched.value = false
  searchError.value = ''
  groupTitle.value = ''
  selectedMembers.value = []
}

function closeModal() {
  if (creating.value || busyUserId.value) return
  modalMode.value = null
  modalError.value = ''
}

async function handleUserSearch() {
  searchError.value = ''
  modalError.value = ''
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
    searchError.value = errorText(
      error,
      'Не удалось выполнить поиск. Попробуйте ещё раз.',
    )
  } finally {
    searching.value = false
  }
}

async function startDirect(target: SocialUser) {
  if (busyUserId.value) return
  busyUserId.value = target.user_id
  modalError.value = ''
  try {
    const chat = await apiFetch<ChatDetails>('/chats/direct', {
      method: 'POST',
      body: { user_id: target.user_id },
    })
    modalMode.value = null
    await loadChats(false, true)
    await openChat(chat.id)
  } catch (error) {
    modalError.value = errorText(
      error,
      'Не удалось открыть личный чат. Попробуйте ещё раз.',
    )
  } finally {
    busyUserId.value = null
  }
}

function toggleMember(target: SocialUser) {
  if (selectedIds.value.has(target.user_id)) {
    selectedMembers.value = selectedMembers.value.filter(
      (member) => member.user_id !== target.user_id,
    )
    return
  }
  selectedMembers.value = [...selectedMembers.value, target]
}

function removeSelected(userId: string) {
  selectedMembers.value = selectedMembers.value.filter(
    (member) => member.user_id !== userId,
  )
}

async function createGroup() {
  if (creating.value) return
  modalError.value = ''

  const title = groupTitle.value.trim()
  if (!title) {
    modalError.value = 'Придумайте название группового чата'
    return
  }
  if (title.length > MAX_GROUP_TITLE_LENGTH) {
    modalError.value = `Название не должно превышать ${MAX_GROUP_TITLE_LENGTH} символов`
    return
  }
  if (selectedMembers.value.length < 2) {
    modalError.value = 'Выберите минимум двух участников'
    return
  }

  creating.value = true
  try {
    const chat = await apiFetch<ChatDetails>('/chats/groups', {
      method: 'POST',
      body: {
        title,
        member_ids: selectedMembers.value.map((member) => member.user_id),
      },
    })
    modalMode.value = null
    await loadChats(false, true)
    await openChat(chat.id)
  } catch (error) {
    modalError.value = errorText(
      error,
      'Не удалось создать групповой чат. Попробуйте ещё раз.',
    )
  } finally {
    creating.value = false
  }
}

async function pollUpdates() {
  if (typeof document !== 'undefined' && document.visibilityState === 'hidden') {
    return
  }
  await loadChats(false, true)
  const chatId = activeChatId.value
  if (chatId) await fetchActiveChat(chatId, { silent: true })
}

onMounted(async () => {
  await loadChats()
  const queryChat = typeof route.query.chat === 'string' ? route.query.chat : ''
  if (queryChat) {
    await openChat(queryChat, false)
  } else {
    const firstChat = chats.value[0]
    if (firstChat && window.matchMedia('(min-width: 861px)').matches) {
      await openChat(firstChat.id, false)
    }
  }
  pollTimer = setInterval(() => {
    void pollUpdates()
  }, MESSAGE_POLL_INTERVAL_MS)
})

onBeforeUnmount(() => {
  if (pollTimer) clearInterval(pollTimer)
  activeRequestId += 1
})
</script>

<template>
  <section class="social-page container messages-page">
    <header class="page-heading">
      <div>
        <span class="eyebrow">Сообщения</span>
        <h1>Личные и групповые чаты</h1>
        <p class="page-heading-lead">
          Пиши однокурсникам напрямую или собирай друзей в групповой чат.
          История переписки сохраняется, а новые сообщения подгружаются сами.
        </p>
      </div>
      <div class="page-heading-actions">
        <button type="button" class="btn btn-primary btn-sm" @click="openModal('direct')">
          Новый чат
        </button>
        <button type="button" class="btn btn-secondary btn-sm" @click="openModal('group')">
          Создать группу
        </button>
      </div>
    </header>

    <div class="chat-layout" :class="{ 'has-active': activeChatId }">
      <aside class="panel chat-sidebar" aria-label="Список чатов">
        <div class="chat-sidebar-head">
          <h2 class="panel-title">Мои чаты</h2>
          <span v-if="!chatsLoading && !chatsError" class="chat-count">
            {{ chats.length }}
          </span>
        </div>

        <div class="chat-sidebar-actions">
          <button type="button" class="btn btn-primary btn-sm" @click="openModal('direct')">
            + Личный чат
          </button>
          <button type="button" class="btn btn-secondary btn-sm" @click="openModal('group')">
            + Группа
          </button>
        </div>

        <div v-if="chatsLoading" class="panel-empty">Загружаем чаты…</div>

        <div v-else-if="chatsError" class="panel-empty">
          <p class="empty-title">Чаты не загрузились</p>
          <p class="empty-text">{{ chatsError }}</p>
          <button type="button" class="btn btn-secondary btn-sm" @click="loadChats()">
            Повторить
          </button>
        </div>

        <div v-else-if="!chats.length" class="panel-empty">
          Пока нет переписок. Начни личный чат или создай группу — они появятся здесь.
        </div>

        <ul v-else class="chat-list">
          <li v-for="chat in chats" :key="chat.id">
            <button
              type="button"
              class="chat-item"
              :class="{ active: chat.id === activeChatId }"
              :aria-current="chat.id === activeChatId ? 'true' : undefined"
              @click="selectChat(chat.id)"
            >
              <span
                class="chat-item-avatar"
                :class="{ 'chat-item-avatar-group': chat.kind === 'group' }"
                aria-hidden="true"
              >
                <img
                  v-if="chat.kind === 'direct' && chat.avatar_url"
                  :src="resolveMedia(chat.avatar_url)"
                  alt=""
                  class="chat-avatar-img"
                />
                <template v-else>{{ chatAvatarLetter(chat.title) }}</template>
              </span>
              <span class="chat-item-body">
                <span class="chat-item-top">
                  <span class="chat-item-title">{{ chat.title }}</span>
                  <time class="chat-item-time" :datetime="chat.updated_at">
                    {{ formatPostDate(chat.updated_at) }}
                  </time>
                </span>
                <span class="chat-item-preview">
                  <template v-if="chat.last_message">
                    <template
                      v-if="
                        chat.kind === 'group' &&
                        chat.last_message.sender.id !== user?.user_id
                      "
                    >
                      {{ chat.last_message.sender.display_name }}:
                    </template>
                    {{ chat.last_message.text }}
                  </template>
                  <template v-else>
                    {{ chat.kind === 'group' ? 'Групповой чат' : 'Сообщений пока нет' }}
                  </template>
                </span>
              </span>
            </button>
          </li>
        </ul>
      </aside>

      <section class="panel chat-conversation" aria-label="Переписка">
        <template v-if="activeChatId">
          <header class="chat-header">
            <button
              type="button"
              class="btn btn-ghost btn-sm chat-back"
              @click="closeActiveChat"
            >
              ← Чаты
            </button>
            <span
              class="chat-header-avatar"
              :class="{ 'chat-item-avatar-group': isGroupChat }"
              aria-hidden="true"
            >
              <img
                v-if="directPartner?.avatar_url && !isGroupChat"
                :src="resolveMedia(directPartner.avatar_url)"
                alt=""
                class="chat-avatar-img"
              />
              <template v-else>{{ chatAvatarLetter(activeTitle) }}</template>
            </span>
            <div class="chat-header-info">
              <NuxtLink
                v-if="directPartner && !isGroupChat"
                :to="profileLink(directPartner.user_id)"
                class="chat-header-title chat-header-link"
                :title="`Открыть профиль: ${activeTitle}`"
              >
                {{ activeTitle }}
              </NuxtLink>
              <h2 v-else class="chat-header-title">{{ activeTitle }}</h2>
              <p class="chat-header-sub">
                <template v-if="isGroupChat">
                  Групповой чат · участников: {{ activeChat?.members.length ?? 0 }}
                </template>
                <template v-else>Личный чат</template>
              </p>
            </div>
            <span v-if="isGroupChat" class="chat-kind-badge">Группа</span>
          </header>

          <div ref="messageListRef" class="chat-messages">
            <div v-if="messagesLoading" class="chat-placeholder">
              Загружаем сообщения…
            </div>

            <div v-else-if="messagesError" class="chat-placeholder">
              <p class="empty-title">Переписка не загрузилась</p>
              <p class="empty-text">{{ messagesError }}</p>
              <button
                type="button"
                class="btn btn-secondary btn-sm"
                @click="openChat(activeChatId, false)"
              >
                Повторить
              </button>
            </div>

            <div v-else-if="!messages.length" class="chat-placeholder">
              <p class="empty-title">Сообщений пока нет</p>
              <p class="empty-text">Напиши первым — сообщение появится здесь.</p>
            </div>

            <div v-else class="message-list">
              <div
                v-for="(message, index) in messages"
                :key="message.id"
                class="message-row"
                :class="{ 'message-row-own': message.sender.id === user?.user_id }"
                :style="{ '--mi': index }"
              >
                <UserAvatar
                  :name="message.sender.display_name"
                  :src="message.sender.avatar_url"
                  size="sm"
                />
                <div class="message-bubble">
                  <div class="message-meta">
                    <NuxtLink
                      :to="profileLink(message.sender.id)"
                      class="message-sender message-sender-link"
                      :title="`Открыть профиль: ${message.sender.display_name}`"
                    >
                      {{ message.sender.display_name }}
                    </NuxtLink>
                    <time class="message-time" :datetime="message.created_at">
                      {{ formatPostDate(message.created_at) }}
                    </time>
                  </div>
                  <p class="message-text">{{ message.text }}</p>
                </div>
              </div>
            </div>
          </div>

          <form class="chat-composer" @submit.prevent="sendMessage">
            <p v-if="composerError" class="form-error chat-composer-error" role="alert">
              {{ composerError }}
            </p>
            <div class="chat-composer-row">
              <label class="sr-only" for="chat-message-text">Текст сообщения</label>
              <textarea
                id="chat-message-text"
                v-model="draft"
                class="input chat-composer-input"
                name="text"
                rows="1"
                :maxlength="MAX_MESSAGE_LENGTH"
                placeholder="Напишите сообщение…"
                :disabled="sending"
                @keydown="handleComposerKeydown"
              />
              <button type="submit" class="btn btn-primary" :disabled="!canSend">
                {{ sending ? 'Отправляем…' : 'Отправить' }}
              </button>
            </div>
            <div class="chat-composer-hint">
              <span>Enter — отправить, Shift+Enter — новая строка</span>
              <span
                class="char-counter"
                :class="{ 'char-counter-warn': draft.length > MAX_MESSAGE_LENGTH - 200 }"
              >
                {{ draft.length }} / {{ MAX_MESSAGE_LENGTH }}
              </span>
            </div>
          </form>
        </template>

        <div v-else class="chat-empty">
          <div class="chat-empty-icon" aria-hidden="true">
            <AppIcon name="comment" :size="38" />
          </div>
          <p class="empty-title">Выберите чат</p>
          <p class="empty-text">
            Открой переписку в списке слева или начни новый личный либо групповой чат.
          </p>
          <div class="chat-empty-actions">
            <button type="button" class="btn btn-primary btn-sm" @click="openModal('direct')">
              Новый чат
            </button>
            <button
              type="button"
              class="btn btn-secondary btn-sm"
              @click="openModal('group')"
            >
              Создать группу
            </button>
          </div>
        </div>
      </section>
    </div>

    <div v-if="modalMode" class="modal-backdrop" @click.self="closeModal">
      <div
        class="panel chat-modal"
        role="dialog"
        aria-modal="true"
        :aria-label="modalMode === 'direct' ? 'Новый личный чат' : 'Новый групповой чат'"
      >
        <div class="chat-modal-head">
          <div>
            <span class="eyebrow">Сообщения</span>
            <h2>{{ modalMode === 'direct' ? 'Начать личный чат' : 'Создать групповой чат' }}</h2>
          </div>
          <button
            type="button"
            class="btn btn-ghost btn-sm"
            aria-label="Закрыть"
            :disabled="creating || busyUserId !== null"
            @click="closeModal"
          >
            ✕
          </button>
        </div>

        <div v-if="modalMode === 'group'" class="chat-modal-field">
          <label class="field-label" for="group-title">Название группы</label>
          <input
            id="group-title"
            v-model="groupTitle"
            class="input"
            type="text"
            name="title"
            :maxlength="MAX_GROUP_TITLE_LENGTH"
            placeholder="Например, Проект по базам данных"
            :disabled="creating"
          />
          <div v-if="selectedMembers.length" class="selected-members">
            <span
              v-for="member in selectedMembers"
              :key="member.user_id"
              class="selected-chip"
            >
              {{ member.display_name }}
              <button
                type="button"
                class="selected-chip-remove"
                :aria-label="`Убрать ${member.display_name}`"
                :disabled="creating"
                @click="removeSelected(member.user_id)"
              >
                ×
              </button>
            </span>
          </div>
          <p class="chat-modal-hint">
            Выберите минимум двух участников. Вы станете организатором чата.
          </p>
        </div>

        <form class="search-form chat-modal-search" role="search" @submit.prevent="handleUserSearch">
          <label class="sr-only" for="chat-user-search">Имя, email, телефон или логин</label>
          <input
            id="chat-user-search"
            v-model="searchQuery"
            class="input"
            type="search"
            name="query"
            autocomplete="off"
            maxlength="100"
            placeholder="Имя, email, телефон или логин"
            :disabled="searching || creating || busyUserId !== null"
          />
          <button
            type="submit"
            class="btn btn-primary"
            :disabled="searching || creating || busyUserId !== null"
          >
            {{ searching ? 'Ищем…' : 'Найти' }}
          </button>
        </form>

        <p v-if="searchError" class="form-error chat-modal-error" role="alert">
          {{ searchError }}
        </p>

        <div v-if="searched && !searching" class="search-results chat-modal-results">
          <p v-if="!searchResults.length" class="panel-empty">
            Никого не нашли. Проверь написание имени, email или логина.
          </p>
          <ul v-else class="user-list">
            <li
              v-for="result in searchResults"
              :key="result.user_id"
              class="user-row"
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
                v-if="modalMode === 'direct'"
                type="button"
                class="btn btn-primary btn-sm"
                :disabled="busyUserId !== null"
                @click="startDirect(result)"
              >
                {{ busyUserId === result.user_id ? 'Открываем…' : 'Написать' }}
              </button>
              <button
                v-else
                type="button"
                class="btn btn-sm"
                :class="isSelected(result.user_id) ? 'btn-secondary' : 'btn-primary'"
                :disabled="creating"
                @click="toggleMember(result)"
              >
                {{ isSelected(result.user_id) ? 'Убрать' : 'Добавить' }}
              </button>
            </li>
          </ul>
        </div>

        <p v-if="modalError" class="form-error chat-modal-error" role="alert">
          {{ modalError }}
        </p>

        <div v-if="modalMode === 'group'" class="chat-modal-footer">
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="creating"
            @click="closeModal"
          >
            Отмена
          </button>
          <button
            type="button"
            class="btn btn-primary"
            :disabled="!canCreateGroup"
            @click="createGroup"
          >
            {{
              creating
                ? 'Создаём…'
                : `Создать группу${selectedMembers.length ? ` (${selectedMembers.length})` : ''}`
            }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
