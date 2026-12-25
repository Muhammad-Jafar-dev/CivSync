import axios from 'axios'
import { api } from './client'
import type { CurrentUser } from '../types'
import { isCurrentUser, isLoginTokens } from '../auth/sessionValidation'

export type RegisterInput = { name: string; email: string; password: string }
export type LoginInput = { email: string; password: string }
export type RegisteredUser = { id: number; name: string; email: string; role: 'Citizen' }
export type LoginTokens = { access: string; refresh: string }

export async function register(input: RegisterInput) {
  const response = await api.post<RegisteredUser>('/auth/register/', { name: input.name, email: input.email, password: input.password }, { timeout: 10000 })
  if (response.status !== 201 || !isCurrentUser(response.data) || response.data?.role !== 'Citizen') {
    throw new Error('Unexpected registration response')
  }
  return response.data
}

export async function login(input: LoginInput) {
  const { data } = await api.post<LoginTokens>('/auth/login/', input, { timeout: 10000 })
  if (!isLoginTokens(data)) {
    throw new Error('Unexpected login response')
  }
  return data
}

// Only display expected API validation fields; never display raw server HTML or stack traces.
export function authError(error: unknown) {
  if (!axios.isAxiosError(error)) return 'Unexpected server response. Please try again later.'
  if (!error.response) return 'Unable to reach the server. Please check your connection and try again.'
  const { status, data } = error.response
  if (status === 429) return 'Too many attempts. Please wait before trying again.'
  if (status === 404) return 'Authentication service is not available yet.'
  if (status === 401) return 'Email or password is incorrect.'
  if (status === 400 && data && typeof data === 'object') {
    const messages = ['name', 'email', 'password', 'non_field_errors', 'detail'].flatMap((field) => {
      const value = data[field]
      return typeof value === 'string' ? [value] : Array.isArray(value) ? value.filter((item) => typeof item === 'string') : []
    })
    if (messages.length) return messages.join(' ')
    return 'Please check your details and try again.'
  }
  return 'Authentication is temporarily unavailable. Please try again later.'
}

export async function currentUser(): Promise<CurrentUser> {
  const { data } = await api.get<CurrentUser>('/auth/me/', { timeout: 10000 })
  if (!isCurrentUser(data)) {
    throw new Error('Unexpected current user response')
  }
  return data
}
