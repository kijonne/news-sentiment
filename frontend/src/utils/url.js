// Проверка внешних веб-ссылок перед рендерингом в href.
// Разрешаем только http/https; javascript:, data:, file: и прочие схемы отклоняются.

export function isHttpUrl(value) {
  if (!value || typeof value !== 'string') return false
  try {
    const parsed = new URL(value)
    return parsed.protocol === 'http:' || parsed.protocol === 'https:'
  } catch {
    return false
  }
}

// Возвращает исходный URL, если он безопасен, иначе undefined.
export function safeHref(value) {
  return isHttpUrl(value) ? value : undefined
}