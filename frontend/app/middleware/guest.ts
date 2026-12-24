export default defineNuxtRouteMiddleware(async () => {
  const { ready, user, fetchMe } = useAuth()

  if (!ready.value) {
    await fetchMe()
  }
  if (user.value) {
    return navigateTo('/profile')
  }
})
