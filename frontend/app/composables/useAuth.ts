import type {
  CurrentUser,
  LoginPayload,
  LoginResponse,
  RegisterPayload,
} from '~/types/auth'
import {
  clearAccessToken,
  getAccessToken,
  setAccessToken,
} from '~/utils/sessionToken'

// SPA-режим (ssr: false), поэтому состояние живёт в одном экземпляре приложения.
let pendingMe: Promise<void> | null = null

export function useAuth() {
  const { apiFetch } = useApi()
  const user = useState<CurrentUser | null>('auth:user', () => null)
  const ready = useState<boolean>('auth:ready', () => false)

  async function fetchMe(force = false): Promise<void> {
    if (ready.value && !force) {
      return
    }
    if (pendingMe && !force) {
      return pendingMe
    }

    if (!getAccessToken()) {
      user.value = null
      ready.value = true
      pendingMe = null
      return
    }

    pendingMe = (async () => {
      try {
        user.value = await apiFetch<CurrentUser>('/auth/me')
      } catch {
        clearAccessToken()
        user.value = null
      } finally {
        ready.value = true
        pendingMe = null
      }
    })()
    return pendingMe
  }

  async function login(payload: LoginPayload): Promise<void> {
    const response = await apiFetch<LoginResponse>('/auth/login', {
      method: 'POST',
      body: payload,
    })
    setAccessToken(response.access_token)
    await fetchMe(true)
  }

  async function register(payload: RegisterPayload): Promise<void> {
    await apiFetch('/auth/register', {
      method: 'POST',
      body: payload,
    })
    await login({ identifier: payload.identifier, password: payload.password })
  }

  async function logout(): Promise<void> {
    try {
      await apiFetch('/auth/logout', { method: 'POST' })
    } catch {
      // Сессия могла уже истечь — для клиента это всё равно успешный выход.
    } finally {
      clearAccessToken()
      user.value = null
      ready.value = true
    }
  }

  return { user, ready, fetchMe, login, register, logout }
}
