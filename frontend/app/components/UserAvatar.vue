<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    name: string
    src?: string | null
    size?: 'sm' | 'md' | 'lg'
  }>(),
  { size: 'md', src: null },
)

const resolveMedia = useMediaUrl()

const initials = computed(() => {
  const normalized = props.name.trim()
  if (!normalized) return '?'
  return normalized.slice(0, 2).toUpperCase()
})

const imageUrl = computed(() => resolveMedia(props.src))
</script>

<template>
  <span class="user-avatar" :class="`user-avatar-${props.size}`" aria-hidden="true">
    <img v-if="imageUrl" :src="imageUrl" alt="" class="user-avatar-img" />
    <template v-else>{{ initials }}</template>
  </span>
</template>
