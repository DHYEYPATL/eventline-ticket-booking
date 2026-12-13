import { describeError } from './format.js'

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

export function createClient(token, onExpired) {
  return async function api(path, options = {}) {
    let response
    try {
      response = await fetch(`/api${path}`, {
        method: options.method ?? 'GET',
        headers: {
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
          ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        },
        body: options.body ? JSON.stringify(options.body) : undefined,
        signal: options.signal,
      })
    } catch (error) {
      if (error.name === 'AbortError') throw error
      throw new Error('Could not reach Eventline. Check your connection and try again.')
    }
    if (response.status === 204) return null
    const data = await response.json().catch(() => null)
    if (!response.ok) {
      if (response.status === 401 && token) onExpired()
      throw new ApiError(response.status, describeError(data))
    }
    return data
  }
}
