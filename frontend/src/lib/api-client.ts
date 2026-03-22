import { useAuthStore } from '../stores/auth-store'

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (res.status === 401 || res.status === 403) {
    useAuthStore.getState().logout()
    throw new ApiError(res.status, 'Session expired')
  }
  if (!res.ok) {
    let message = `Server error (${res.status})`
    try {
      const data = await res.json()
      if (data.detail) message = data.detail
    } catch {
      // use default message
    }
    throw new ApiError(res.status, message)
  }
  return res.json() as Promise<T>
}

function authHeaders(type: 'admin' | 'client' = 'client'): Record<string, string> {
  const { adminKey, clientKey } = useAuthStore.getState()
  const token = type === 'admin' ? adminKey : clientKey
  return {
    Authorization: `Bearer ${token}`,
  }
}

export const api = {
  get<T>(url: string, auth: 'admin' | 'client' = 'client'): Promise<T> {
    return fetch(url, { headers: authHeaders(auth) }).then((r) => handleResponse<T>(r))
  },

  post<T>(url: string, body?: unknown, auth: 'admin' | 'client' = 'client'): Promise<T> {
    return fetch(url, {
      method: 'POST',
      headers: {
        ...authHeaders(auth),
        'Content-Type': 'application/json',
      },
      body: body ? JSON.stringify(body) : undefined,
    }).then((r) => handleResponse<T>(r))
  },

  put<T>(url: string, body: unknown, auth: 'admin' | 'client' = 'client'): Promise<T> {
    return fetch(url, {
      method: 'PUT',
      headers: {
        ...authHeaders(auth),
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    }).then((r) => handleResponse<T>(r))
  },

  patch<T>(url: string, body: unknown, auth: 'admin' | 'client' = 'client'): Promise<T> {
    return fetch(url, {
      method: 'PATCH',
      headers: {
        ...authHeaders(auth),
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    }).then((r) => handleResponse<T>(r))
  },

  upload<T>(url: string, file: File, auth: 'admin' | 'client' = 'admin'): Promise<T> {
    const form = new FormData()
    form.append('file', file)
    return fetch(url, {
      method: 'POST',
      headers: authHeaders(auth),
      body: form,
    }).then((r) => handleResponse<T>(r))
  },

  /** POST without auth (for login) */
  postPublic<T>(url: string, body: unknown): Promise<T> {
    return fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then((r) => handleResponse<T>(r))
  },
}

export { ApiError }
