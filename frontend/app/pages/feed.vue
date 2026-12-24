<script setup lang="ts">
import type {
  FeedComment,
  FeedCommentListResponse,
  FeedPost,
  FeedResponse,
  PostLikeResult,
} from '~/types/social'
import { errorText, formatPostDate } from '~/utils/social'

definePageMeta({ middleware: 'auth' })

useHead({ title: 'Лента — VK 2.0' })

const MAX_POST_LENGTH = 1000
const MAX_COMMENT_LENGTH = 1000
const FEED_LIMIT = 50

const { user } = useAuth()
const { apiFetch } = useApi()

const posts = ref<FeedPost[]>([])
const filter = ref<'all' | 'friends'>('all')
const loading = ref(true)
const loadError = ref('')

const text = ref('')
const posting = ref(false)
const composerError = ref('')

const deletingId = ref<string | null>(null)
const busyLikeId = ref<string | null>(null)
const notice = ref('')
const actionError = ref('')

const commentsOpen = ref<Record<string, boolean>>({})
const commentsLoaded = ref<Record<string, boolean>>({})
const commentsLoadingId = ref<string | null>(null)
const commentsByPost = ref<Record<string, FeedComment[]>>({})
const commentsLoadError = ref<Record<string, string>>({})
const commentDrafts = ref<Record<string, string>>({})
const commentSendingId = ref<string | null>(null)
const commentDeletingId = ref<string | null>(null)
const commentActionError = ref<Record<string, string>>({})

const displayName = computed(
  () => user.value?.display_name || user.value?.identities[0]?.identifier || 'Студент',
)
const canPost = computed(
  () => !posting.value && text.value.trim().length > 0 && text.value.length <= MAX_POST_LENGTH,
)

function profileLink(userId: string): string {
  return userId === user.value?.user_id ? '/profile' : `/users/${userId}`
}

function resetCommentsState() {
  commentsOpen.value = {}
  commentsLoaded.value = {}
  commentsLoadingId.value = null
  commentsByPost.value = {}
  commentsLoadError.value = {}
  commentDrafts.value = {}
  commentSendingId.value = null
  commentDeletingId.value = null
  commentActionError.value = {}
}

async function loadFeed() {
  loading.value = true
  loadError.value = ''
  resetCommentsState()
  const friendsQuery = filter.value === 'friends' ? '&friends_only=true' : ''
  try {
    const response = await apiFetch<FeedResponse>(
      `/feed?limit=${FEED_LIMIT}${friendsQuery}`,
    )
    posts.value = response.items
  } catch (error) {
    loadError.value = errorText(error, 'Не удалось загрузить ленту. Попробуйте ещё раз.')
  } finally {
    loading.value = false
  }
}

function selectFilter(value: 'all' | 'friends') {
  if (filter.value === value) return
  filter.value = value
  notice.value = ''
  actionError.value = ''
  void loadFeed()
}

async function handleCreate() {
  composerError.value = ''
  notice.value = ''
  actionError.value = ''

  const trimmed = text.value.trim()
  if (!trimmed) {
    composerError.value = 'Напишите текст записи'
    return
  }
  if (trimmed.length > MAX_POST_LENGTH) {
    composerError.value = `Текст записи не должен превышать ${MAX_POST_LENGTH} символов`
    return
  }

  posting.value = true
  try {
    const created = await apiFetch<FeedPost>('/feed/posts', {
      method: 'POST',
      body: { text: trimmed },
    })
    text.value = ''
    posts.value = [created, ...posts.value].slice(0, FEED_LIMIT)
    notice.value = 'Запись опубликована'
  } catch (error) {
    composerError.value = errorText(error, 'Не удалось опубликовать запись. Попробуйте ещё раз.')
  } finally {
    posting.value = false
  }
}

async function handleDelete(post: FeedPost) {
  if (deletingId.value) return
  deletingId.value = post.id
  notice.value = ''
  actionError.value = ''
  try {
    await apiFetch(`/feed/posts/${post.id}`, { method: 'DELETE' })
    posts.value = posts.value.filter((item) => item.id !== post.id)
    delete commentsOpen.value[post.id]
    delete commentsLoaded.value[post.id]
    delete commentsByPost.value[post.id]
    notice.value = 'Запись удалена'
  } catch (error) {
    actionError.value = errorText(error, 'Не удалось удалить запись. Попробуйте ещё раз.')
  } finally {
    deletingId.value = null
  }
}

async function toggleLike(post: FeedPost) {
  if (busyLikeId.value) return
  busyLikeId.value = post.id
  notice.value = ''
  actionError.value = ''
  try {
    const result = await apiFetch<PostLikeResult>(`/feed/posts/${post.id}/like`, {
      method: post.liked_by_me ? 'DELETE' : 'POST',
    })
    post.likes_count = result.likes_count
    post.liked_by_me = result.liked_by_me
  } catch (error) {
    actionError.value = errorText(error, 'Не удалось изменить лайк. Попробуйте ещё раз.')
  } finally {
    busyLikeId.value = null
  }
}

async function loadComments(postId: string) {
  commentsLoadingId.value = postId
  commentsLoadError.value[postId] = ''
  try {
    const response = await apiFetch<FeedCommentListResponse>(
      `/feed/posts/${postId}/comments`,
    )
    commentsByPost.value[postId] = response.items
    commentsLoaded.value[postId] = true
    if (commentDrafts.value[postId] === undefined) commentDrafts.value[postId] = ''
  } catch (error) {
    commentsLoadError.value[postId] = errorText(
      error,
      'Не удалось загрузить комментарии. Попробуйте ещё раз.',
    )
  } finally {
    if (commentsLoadingId.value === postId) commentsLoadingId.value = null
  }
}

function toggleComments(post: FeedPost) {
  const next = !commentsOpen.value[post.id]
  commentsOpen.value[post.id] = next
  if (next && !commentsLoaded.value[post.id] && commentsLoadingId.value !== post.id) {
    if (commentDrafts.value[post.id] === undefined) commentDrafts.value[post.id] = ''
    void loadComments(post.id)
  }
}

function canSendComment(postId: string): boolean {
  const draft = commentDrafts.value[postId] ?? ''
  return (
    commentSendingId.value !== postId &&
    draft.trim().length > 0 &&
    draft.length <= MAX_COMMENT_LENGTH
  )
}

async function handleCreateComment(post: FeedPost) {
  if (commentSendingId.value) return
  const postId = post.id
  const trimmed = (commentDrafts.value[postId] ?? '').trim()
  commentActionError.value[postId] = ''

  if (!trimmed) {
    commentActionError.value[postId] = 'Напишите текст комментария'
    return
  }
  if (trimmed.length > MAX_COMMENT_LENGTH) {
    commentActionError.value[postId] = `Комментарий не должен превышать ${MAX_COMMENT_LENGTH} символов`
    return
  }

  commentSendingId.value = postId
  try {
    const created = await apiFetch<FeedComment>(`/feed/posts/${postId}/comments`, {
      method: 'POST',
      body: { text: trimmed },
    })
    commentsByPost.value[postId] = [...(commentsByPost.value[postId] ?? []), created]
    commentDrafts.value[postId] = ''
    post.comments_count = (post.comments_count ?? 0) + 1
  } catch (error) {
    commentActionError.value[postId] = errorText(
      error,
      'Не удалось отправить комментарий. Попробуйте ещё раз.',
    )
  } finally {
    commentSendingId.value = null
  }
}

async function handleDeleteComment(post: FeedPost, comment: FeedComment) {
  if (commentDeletingId.value) return
  const postId = post.id
  commentDeletingId.value = comment.id
  commentActionError.value[postId] = ''
  try {
    await apiFetch(`/feed/posts/${postId}/comments/${comment.id}`, { method: 'DELETE' })
    commentsByPost.value[postId] = (commentsByPost.value[postId] ?? []).filter(
      (item) => item.id !== comment.id,
    )
    post.comments_count = Math.max(0, (post.comments_count ?? 0) - 1)
  } catch (error) {
    commentActionError.value[postId] = errorText(
      error,
      'Не удалось удалить комментарий. Попробуйте ещё раз.',
    )
  } finally {
    commentDeletingId.value = null
  }
}

onMounted(() => {
  void loadFeed()
})
</script>

<template>
  <section class="social-page container">
    <header class="page-heading">
      <div>
        <span class="eyebrow">Лента</span>
        <h1>Что нового у студентов</h1>
        <p class="page-heading-lead">
          Публикуй короткие записи, ставь лайки, комментируй и переходи в
          профили авторов. Во вкладке «Только друзья» видны только твои записи
          и записи друзей.
        </p>
      </div>
      <div class="page-heading-actions">
        <NuxtLink to="/friends" class="btn btn-secondary btn-sm">Друзья</NuxtLink>
        <NuxtLink to="/profile" class="btn btn-ghost btn-sm">Мой профиль</NuxtLink>
      </div>
    </header>

    <div class="feed-layout">
      <div class="feed-column">
      <form class="panel composer" @submit.prevent="handleCreate">
        <div class="composer-head">
          <UserAvatar :name="displayName" :src="user?.avatar_url" size="md" />
          <div class="composer-author">
            <span class="composer-title">Новая запись</span>
            <span class="composer-sub">{{ displayName }}</span>
          </div>
        </div>

        <label class="sr-only" for="feed-post-text">Текст записи</label>
        <textarea
          id="feed-post-text"
          v-model="text"
          class="input composer-textarea"
          name="text"
          rows="4"
          :maxlength="MAX_POST_LENGTH"
          placeholder="Поделись новостями, мыслями или планами на день…"
          :disabled="posting"
        />

        <div class="composer-foot">
          <span
            class="char-counter"
            :class="{ 'char-counter-warn': text.length > MAX_POST_LENGTH - 100 }"
          >
            {{ text.length }} / {{ MAX_POST_LENGTH }}
          </span>
          <button type="submit" class="btn btn-primary" :disabled="!canPost">
            {{ posting ? 'Публикуем…' : 'Опубликовать' }}
          </button>
        </div>

        <p v-if="composerError" class="form-error" role="alert">
          {{ composerError }}
        </p>
      </form>

      <div class="feed-toolbar">
        <div class="segmented feed-tabs" role="tablist" aria-label="Фильтр ленты">
          <button
            type="button"
            role="tab"
            class="segmented-item"
            :class="{ active: filter === 'all' }"
            :aria-selected="filter === 'all'"
            :disabled="loading"
            @click="selectFilter('all')"
          >
            Все записи
          </button>
          <button
            type="button"
            role="tab"
            class="segmented-item"
            :class="{ active: filter === 'friends' }"
            :aria-selected="filter === 'friends'"
            :disabled="loading"
            @click="selectFilter('friends')"
          >
            Только друзья
          </button>
        </div>
        <span v-if="!loading && !loadError" class="feed-count">
          Записей: {{ posts.length }}
        </span>
      </div>

      <p v-if="notice" class="page-alert page-alert-success" role="status">
        {{ notice }}
      </p>
      <p v-if="actionError" class="page-alert page-alert-error" role="alert">
        {{ actionError }}
      </p>

      <div v-if="loading" class="panel empty-state">Загружаем ленту…</div>

      <div v-else-if="loadError" class="panel empty-state">
        <p class="empty-title">Лента не загрузилась</p>
        <p class="empty-text">{{ loadError }}</p>
        <button type="button" class="btn btn-secondary btn-sm" @click="loadFeed">
          Повторить
        </button>
      </div>

      <div v-else-if="!posts.length" class="panel empty-state">
        <p class="empty-title">
          {{ filter === 'friends' ? 'В ленте друзей пока пусто' : 'Пока нет ни одной записи' }}
        </p>
        <p class="empty-text">
          {{
            filter === 'friends'
              ? 'Добавь друзей или напиши первую запись — она появится и здесь.'
              : 'Напиши первую запись — она сразу появится в ленте.'
          }}
        </p>
        <NuxtLink
          v-if="filter === 'friends'"
          to="/friends"
          class="btn btn-secondary btn-sm"
        >
          Перейти к друзьям
        </NuxtLink>
      </div>

      <div v-else class="post-list">
        <article
          v-for="(post, index) in posts"
          :key="post.id"
          class="post-card"
          :style="{ '--i': index }"
        >
          <div class="post-head">
            <NuxtLink
              :to="profileLink(post.author.id)"
              class="post-avatar-link"
              :aria-label="`Профиль: ${post.author.display_name}`"
            >
              <UserAvatar :name="post.author.display_name" :src="post.author.avatar_url" size="md" />
            </NuxtLink>
            <div class="post-author">
              <NuxtLink :to="profileLink(post.author.id)" class="post-author-name post-author-link">
                {{ post.author.display_name }}
              </NuxtLink>
              <span class="post-meta">
                <time :datetime="post.created_at">{{ formatPostDate(post.created_at) }}</time>
              </span>
            </div>
            <button
              v-if="post.author.id === user?.user_id"
              type="button"
              class="btn btn-ghost btn-sm post-delete"
              :disabled="deletingId === post.id"
              @click="handleDelete(post)"
            >
              {{ deletingId === post.id ? 'Удаляем…' : 'Удалить' }}
            </button>
          </div>

          <p class="post-text">{{ post.text }}</p>

          <div class="post-actions">
            <button
              type="button"
              class="post-action post-like"
              :class="{ active: post.liked_by_me }"
              :aria-pressed="post.liked_by_me"
              :disabled="busyLikeId === post.id"
              :title="post.liked_by_me ? 'Убрать лайк' : 'Поставить лайк'"
              @click="toggleLike(post)"
            >
              <span class="post-action-icon" aria-hidden="true">
                <AppIcon name="heart" :size="17" :filled="post.liked_by_me" />
              </span>
              <span>Нравится</span>
              <span class="post-action-count">{{ post.likes_count }}</span>
            </button>
            <button
              type="button"
              class="post-action"
              :class="{ active: commentsOpen[post.id] }"
              :aria-expanded="Boolean(commentsOpen[post.id])"
              :aria-controls="`post-comments-${post.id}`"
              @click="toggleComments(post)"
            >
              <span class="post-action-icon" aria-hidden="true">
                <AppIcon name="comment" :size="17" />
              </span>
              <span>Комментарии</span>
              <span class="post-action-count">{{ post.comments_count }}</span>
            </button>
          </div>

          <section
            v-if="commentsOpen[post.id]"
            :id="`post-comments-${post.id}`"
            class="post-comments"
            aria-label="Комментарии к записи"
          >
            <div v-if="commentsLoadingId === post.id" class="comments-placeholder">
              Загружаем комментарии…
            </div>

            <div v-else-if="commentsLoadError[post.id]" class="comments-placeholder">
              <p>{{ commentsLoadError[post.id] }}</p>
              <button
                type="button"
                class="btn btn-secondary btn-sm"
                @click="loadComments(post.id)"
              >
                Повторить
              </button>
            </div>

            <template v-else>
              <p v-if="!commentsByPost[post.id]?.length" class="comments-empty">
                Комментариев пока нет. Будь первым!
              </p>
              <ul v-else class="comment-list">
                <li
                  v-for="(comment, commentIndex) in commentsByPost[post.id]"
                  :key="comment.id"
                  class="comment-item"
                  :style="{ '--ci': commentIndex }"
                >
                  <NuxtLink
                    :to="profileLink(comment.author.id)"
                    class="comment-avatar-link"
                    :aria-label="`Профиль: ${comment.author.display_name}`"
                  >
                    <UserAvatar
                      :name="comment.author.display_name"
                      :src="comment.author.avatar_url"
                      size="sm"
                    />
                  </NuxtLink>
                  <div class="comment-body">
                    <div class="comment-head">
                      <NuxtLink
                        :to="profileLink(comment.author.id)"
                        class="comment-author"
                      >
                        {{ comment.author.display_name }}
                      </NuxtLink>
                      <span class="comment-meta">
                        <time :datetime="comment.created_at">
                          {{ formatPostDate(comment.created_at) }}
                        </time>
                      </span>
                      <button
                        v-if="comment.author.id === user?.user_id"
                        type="button"
                        class="comment-delete"
                        :disabled="commentDeletingId === comment.id"
                        @click="handleDeleteComment(post, comment)"
                      >
                        {{ commentDeletingId === comment.id ? 'Удаляем…' : 'Удалить' }}
                      </button>
                    </div>
                    <p class="comment-text">{{ comment.text }}</p>
                  </div>
                </li>
              </ul>

              <p
                v-if="commentActionError[post.id]"
                class="form-error comment-error"
                role="alert"
              >
                {{ commentActionError[post.id] }}
              </p>

              <form class="comment-form" @submit.prevent="handleCreateComment(post)">
                <label class="sr-only" :for="`post-comment-input-${post.id}`">
                  Текст комментария
                </label>
                <input
                  :id="`post-comment-input-${post.id}`"
                  v-model="commentDrafts[post.id]"
                  class="input comment-input"
                  type="text"
                  name="comment"
                  autocomplete="off"
                  :maxlength="MAX_COMMENT_LENGTH"
                  placeholder="Написать комментарий…"
                  :disabled="commentSendingId === post.id"
                />
                <button
                  type="submit"
                  class="btn btn-primary btn-sm"
                  :disabled="!canSendComment(post.id)"
                >
                  {{ commentSendingId === post.id ? 'Отправляем…' : 'Отправить' }}
                </button>
              </form>
            </template>
          </section>
        </article>
      </div>
      </div>

      <aside class="feed-side" aria-label="О ленте">
        <div class="panel feed-profile-card">
          <NuxtLink to="/profile" class="feed-profile-link">
            <UserAvatar :name="displayName" :src="user?.avatar_url" size="lg" />
            <div class="feed-profile-info">
              <span class="feed-profile-name">{{ displayName }}</span>
              <span class="feed-profile-sub">Твой профиль</span>
            </div>
          </NuxtLink>
          <p class="feed-profile-text">
            Добавь фото и имя, чтобы друзья узнавали тебя в ленте, комментариях и чатах.
          </p>
          <div class="feed-profile-actions">
            <NuxtLink to="/profile" class="btn btn-secondary btn-sm">Профиль</NuxtLink>
            <NuxtLink to="/friends" class="btn btn-ghost btn-sm">Друзья</NuxtLink>
          </div>
        </div>

        <div class="panel feed-tips-card">
          <h2 class="feed-side-title">Как сделать ленту живее</h2>
          <ul class="feed-tips">
            <li>
              <span class="feed-tip-icon feed-tip-icon-rose" aria-hidden="true">
                <AppIcon name="heart" :size="15" :filled="true" />
              </span>
              <span>Ставь лайки — авторам приятно</span>
            </li>
            <li>
              <span class="feed-tip-icon feed-tip-icon-blue" aria-hidden="true">
                <AppIcon name="comment" :size="15" />
              </span>
              <span>Оставляй комментарии и отвечай на них</span>
            </li>
            <li>
              <span class="feed-tip-icon feed-tip-icon-orange" aria-hidden="true">
                <AppIcon name="camera" :size="15" />
              </span>
              <span>Добавь фото профиля в настройках</span>
            </li>
            <li>
              <span class="feed-tip-icon feed-tip-icon-purple" aria-hidden="true">
                <AppIcon name="users" :size="15" />
              </span>
              <span>Загляни во вкладку «Только друзья»</span>
            </li>
          </ul>
        </div>
      </aside>
    </div>
  </section>
</template>
