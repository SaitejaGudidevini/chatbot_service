import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import type { PasswordLoginResponse } from '../types/api'

export function useLogin() {
  const login = useAuthStore((s) => s.login)

  return useMutation({
    mutationFn: (password: string) =>
      api.postPublic<PasswordLoginResponse>(API.AUTH_LOGIN, { password }),
    onSuccess: (data) => {
      login(data)
    },
  })
}
