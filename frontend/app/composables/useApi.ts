import type { FetchError, FetchOptions } from 'ofetch'
import { ApiError } from '~/utils/apiError'
import { getAccessToken } from '~/utils/sessionToken'

type ApiFetchOptions = Omit<FetchOptions, 'method'> & {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
}

/**
 * Тонкая обёртка над $fetch: единый base URL, Bearer-токен и человекочитаемые ошибки.
 */
export function useApi() {
  const config = useRuntimeConfig()
  const baseURL = String(config.public.apiBase).replace(/\/+$/, '')

  async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
    const headers = new Headers(options.headers as HeadersInit | undefined)
    const token = getAccessToken()
    if (token && !headers.has('Authorization')) {
      headers.set('Authorization', `Bearer ${token}`)
    }

    try {
      return await $fetch<T>(`${baseURL}${path}`, {
        ...options,
        headers,
      })
    } catch (error) {
      const fetchError = error as FetchError
      const detail = (fetchError.data as { detail?: unknown } | undefined)?.detail
      const status = fetchError.status ?? fetchError.response?.status

      if (typeof detail === 'string' && detail.length > 0) {
        throw new ApiError(detail, status)
      }
      if (Array.isArray(detail) && detail.length > 0) {
        throw new ApiError('Проверьте правильность заполнения полей', status)
      }
      throw new ApiError('Не удалось выполнить запрос. Попробуйте ещё раз.', status)
    }
  }

  return { apiFetch }
}
