export function resolveMediaPath(apiBase: string, path: string | null | undefined): string {
  if (!path) return ''
  if (/^(https?:)?\/\//i.test(path) || path.startsWith('data:') || path.startsWith('blob:')) {
    return path
  }
  const origin = apiBase.replace(/\/+$/, '').replace(/\/api\/v\d+$/, '')
  return `${origin}${path.startsWith('/') ? path : `/${path}`}`
}

/**
 * Превращает относительный путь /media/... с backend в абсолютный URL для <img>.
 */
export function useMediaUrl() {
  const config = useRuntimeConfig()
  const apiBase = String(config.public.apiBase ?? '')
  return (path: string | null | undefined) => resolveMediaPath(apiBase, path)
}
