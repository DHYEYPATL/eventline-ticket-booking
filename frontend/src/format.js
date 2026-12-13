export const currency = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
export const localDate = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
export const day = new Intl.DateTimeFormat('en-IN', { day: '2-digit' })
export const month = new Intl.DateTimeFormat('en-IN', { month: 'short' })

export function dateFilter(value, end = false) {
  if (!value) return ''
  const [year, month, day] = value.split('-').map(Number)
  return new Date(year, month - 1, day, ...(end ? [23, 59, 59, 999] : [0, 0])).toISOString()
}

export function filterQuery(values) {
  const query = new URLSearchParams()
  for (const [key, raw] of Object.entries(values)) {
    const value = raw.trim()
    if (!value) continue
    query.set(key, ['date_from', 'date_to'].includes(key) ? dateFilter(value, key === 'date_to') : value)
  }
  return query
}

export function describeError(payload) {
  if (typeof payload?.detail === 'string') return payload.detail
  if (Array.isArray(payload?.detail)) {
    return payload.detail.map(error => {
      const field = error.loc?.at(-1)?.toString().replaceAll('_', ' ')
      return field ? `${field}: ${error.msg}` : error.msg
    }).join(' • ')
  }
  return 'Something went wrong. Please try again.'
}

export function canBook(event, now) {
  return event.seats_available > 0 && Date.parse(event.starts_at) > now
}

export function localInputTime(iso) {
  const date = new Date(iso)
  const pad = n => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}
