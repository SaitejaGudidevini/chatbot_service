import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface AuthState {
  adminKey: string
  clientKey: string
  clientId: string
  clientName: string
  sessionId: string
  isLoggedIn: () => boolean
  login: (data: {
    admin_api_key: string
    client_api_key: string
    client_id: string
    client_name: string
  }) => void
  logout: () => void
  setSessionId: (id: string) => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      adminKey: '',
      clientKey: '',
      clientId: '',
      clientName: '',
      sessionId: 'web-ui-1',
      isLoggedIn: () => !!get().clientKey && !!get().adminKey,
      login: (data) =>
        set({
          adminKey: data.admin_api_key,
          clientKey: data.client_api_key,
          clientId: data.client_id,
          clientName: data.client_name,
        }),
      logout: () =>
        set({
          adminKey: '',
          clientKey: '',
          clientId: '',
          clientName: '',
        }),
      setSessionId: (id) => set({ sessionId: id }),
    }),
    {
      name: 'starship-auth',
    },
  ),
)
