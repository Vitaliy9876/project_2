const IDENTITY_LABELS: Record<string, string> = {
  email: 'Email',
  phone: 'Телефон',
  username: 'Логин',
}

export function identityLabel(identityType: string | undefined): string {
  if (!identityType) return 'Аккаунт'
  return IDENTITY_LABELS[identityType] ?? identityType
}

export function formatPostDate(value: string | undefined): string {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function errorText(error: unknown, fallback: string): string {
  return error instanceof Error && error.message.trim() ? error.message : fallback
}

export function formatDay(value: string | undefined): string {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date)
}
