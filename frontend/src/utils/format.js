const numberFormatter = new Intl.NumberFormat('ru-RU')
const compactFormatter = new Intl.NumberFormat('ru-RU', {
  maximumFractionDigits: 1,
})

export const formatNumber = (value) => numberFormatter.format(Math.round(Number(value) || 0))

export const formatDecimal = (value, digits = 1) =>
  new Intl.NumberFormat('ru-RU', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Number(value) || 0)

export const formatPercent = (value, digits = 1) =>
  `${new Intl.NumberFormat('ru-RU', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Number(value) || 0)}%`

export const formatSigned = (value, digits = 1) => {
  const numeric = Number(value) || 0
  const sign = numeric > 0 ? '+' : numeric < 0 ? '-' : ''
  return `${sign}${new Intl.NumberFormat('ru-RU', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Math.abs(numeric))}`
}

export const formatSignedPercent = (value, digits = 1) =>
  `${formatSigned(value, digits)}%`

export const formatSignedPoints = (value, digits = 1) =>
  `${formatSigned(value, digits)} п.п.`

export const formatCompact = (value) => compactFormatter.format(Number(value) || 0)

export const getSentiment = (score) => {
  const numeric = Number(score)
  if (!Number.isFinite(numeric)) return 'neutral'
  if (numeric > 0.1) return 'positive'
  if (numeric < -0.1) return 'negative'
  return 'neutral'
}

// Тональность карточки: 0.00 — всегда нейтраль (балл 0 не может быть
// позитивным/негативным, даже если легаси-метка этому противоречит).
// Для ненулевого балла берём готовую метку статьи (sentiment_label).
export const getArticleSentiment = (article) => {
  const rawScore = article?.sentiment_score ?? article?.sentimentScore
  const numeric = Number(rawScore)
  if (Number.isFinite(numeric) && numeric === 0) return 'neutral'
  const label = article?.sentiment_label || article?.sentimentLabel
  if (label === 'positive' || label === 'negative' || label === 'neutral') return label
  return getSentiment(rawScore)
}

export const getSentimentLabel = (sentiment) => {
  if (sentiment === 'positive') return 'Позитивный'
  if (sentiment === 'negative') return 'Негативный'
  return 'Нейтральный'
}

export const getSentimentValue = (score) => {
  const numeric = Number(score)
  if (!Number.isFinite(numeric)) return 0
  return numeric
}

const TOPIC_RULES = [
  { tag: 'ИИ', patterns: [/ии\b/i, /нейросет/i, /искусственн/i, /технолог/i, /стартап/i, /it\b/i] },
  { tag: 'Нефть', patterns: [/нефт/i, /нефтя/i, /сырьё/i, /топлив/i] },
  { tag: 'Инвестиции', patterns: [/инвест/i, /рынк/i, /акци/i, /облигац/i, /фондов/i] },
  { tag: 'Ставки ЦБ', patterns: [/ставк/i, /цб\b/i, /инфляц/i, /ключев/i, /регулятор/i] },
  { tag: 'Бизнес', patterns: [/бизнес/i, /компани/i, /выручк/i, /прибыл/i, /сделк/i] },
  { tag: 'Политика', patterns: [/выбор/i, /президент/i, /парламент/i, /госдум/i, /санкц/i] },
]

export const getTopicTag = (title) => {
  if (!title) return null
  for (const rule of TOPIC_RULES) {
    if (rule.patterns.some((pattern) => pattern.test(title))) return rule.tag
  }
  return null
}
