<script setup lang="ts">
const { user } = useAuth()

useHead({
  title: 'VK 2.0 — студенческая социальная сеть',
})

const features = [
  {
    number: '01',
    icon: 'camera',
    title: 'Профиль с фото',
    text: 'Загрузи фото и укажи имя — тебя будет легко узнать в ленте, комментариях, друзьях и чатах.',
    status: 'Работает',
    ready: true,
  },
  {
    number: '02',
    icon: 'users',
    title: 'Друзья рядом',
    text: 'Находи однокурсников по имени или контактам, отправляй заявки и собирай свой круг общения.',
    status: 'Работает',
    ready: true,
  },
  {
    number: '03',
    icon: 'zap',
    title: 'Живая лента',
    text: 'Делись новостями, ставь лайки, комментируй записи и переходи в профили авторов.',
    status: 'Работает',
    ready: true,
  },
  {
    number: '04',
    icon: 'mail',
    title: 'Сообщения и группы',
    text: 'Личные переписки и групповые чаты: обсуждай учёбу и планы в одном месте.',
    status: 'Работает',
    ready: true,
  },
] as const
</script>

<template>
  <div class="home-page">
    <section class="hero">
      <div class="container hero-grid">
        <div class="hero-copy">
          <span class="eyebrow">Студенческая социальная сеть</span>
          <h1>Твой университет — в одном месте</h1>
          <p class="hero-lead">
            VK 2.0 — социальная сеть для студентов. Создай аккаунт, добавь фото,
            находи однокурсников, делись новостями в ленте и общайся в личных
            и групповых чатах.
          </p>
          <div class="hero-actions">
            <template v-if="user">
              <NuxtLink to="/feed" class="btn btn-primary btn-lg">
                Открыть ленту
              </NuxtLink>
              <NuxtLink to="/messages" class="btn btn-secondary btn-lg">
                Сообщения
              </NuxtLink>
              <NuxtLink to="/profile" class="btn btn-ghost btn-lg">
                Мой профиль
              </NuxtLink>
            </template>
            <template v-else>
              <NuxtLink to="/register" class="btn btn-primary btn-lg">
                Создать аккаунт
              </NuxtLink>
              <NuxtLink to="/login" class="btn btn-secondary btn-lg">
                У меня уже есть аккаунт
              </NuxtLink>
            </template>
          </div>
          <ul class="hero-points">
            <li>Профиль с фото и именем</li>
            <li>Заявки в друзья и список друзей</li>
            <li>Лента с лайками, комментариями и публичными профилями</li>
            <li>Личные переписки, групповые чаты и гирлянда на шапке</li>
          </ul>
        </div>

        <div class="hero-visual" aria-hidden="true">
          <div class="mock-window">
            <div class="mock-topbar">
              <span class="mock-logo">VK 2.0</span>
              <span class="mock-pill">твой кампус онлайн</span>
            </div>
            <div class="mock-profile">
              <div class="mock-avatar">А</div>
              <div class="mock-lines">
                <span class="mock-line mock-line-strong" />
                <span class="mock-line mock-line-short" />
              </div>
            </div>
            <div class="mock-feed">
              <div class="mock-post">
                <div class="mock-post-head">
                  <span class="mock-dot" />
                  <span class="mock-line mock-line-mid" />
                </div>
                <span class="mock-line" />
                <span class="mock-line mock-line-short" />
              </div>
              <div class="mock-post mock-post-soft">
                <div class="mock-post-head">
                  <span class="mock-dot mock-dot-light" />
                  <span class="mock-line mock-line-mid" />
                </div>
                <span class="mock-line" />
              </div>
            </div>
            <div class="mock-badge">Лента, друзья, чаты и гирлянда уже с тобой</div>
          </div>
          <div class="hero-float hero-float-like">
            <span class="hero-float-heart"><AppIcon name="heart" :size="14" filled /></span>
            <span>24</span>
          </div>
          <div class="hero-float hero-float-msg">
            <span class="hero-float-avatar">К</span>
            <span>Привет! 👋</span>
          </div>
          <div class="hero-float hero-float-spark"><AppIcon name="sparkles" :size="18" /></div>
        </div>
      </div>
    </section>

    <section class="container section">
      <div class="section-heading">
        <span class="eyebrow">Что уже работает</span>
        <h2>Всё для общения — уже здесь</h2>
        <p>
          Личный профиль с фото и именем, поиск однокурсников и заявки в друзья,
          живая лента с лайками и комментариями, личные и групповые чаты. А гирлянду
          на шапке можно включать и выключать одной кнопкой.
        </p>
      </div>

      <div class="feature-grid">
        <article
          v-for="(item, index) in features"
          :key="item.number"
          class="feature-card"
          :class="{ 'feature-card-upcoming': !item.ready }"
          :style="{ '--i': index }"
        >
          <div class="feature-top">
            <div class="feature-mark">
              <span class="feature-icon" aria-hidden="true">
                <AppIcon :name="item.icon" :size="24" />
              </span>
              <span class="feature-number">{{ item.number }}</span>
            </div>
            <span class="status-badge" :class="item.ready ? 'status-ready' : 'status-soon'">
              {{ item.status }}
            </span>
          </div>
          <h3>{{ item.title }}</h3>
          <p>{{ item.text }}</p>
        </article>
      </div>
    </section>

    <section class="container section cta-section">
      <div class="cta-band">
        <div class="cta-copy">
          <span class="eyebrow cta-eyebrow">Готов к общению?</span>
          <h2>{{ user ? 'Твоя лента уже ждёт новых записей' : 'Присоединяйся к студентам VK 2.0' }}</h2>
          <p>
            {{
              user
                ? 'Загляни в ленту, поставь лайки друзьям и начни новый разговор в чате.'
                : 'Создай профиль, добавь фото, найди друзей и делись моментами из студенческой жизни.'
            }}
          </p>
        </div>
        <NuxtLink :to="user ? '/feed' : '/register'" class="btn btn-light btn-lg">
          {{ user ? 'Открыть ленту' : 'Создать аккаунт' }}
        </NuxtLink>
      </div>
    </section>
  </div>
</template>
