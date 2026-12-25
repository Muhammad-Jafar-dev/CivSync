import type { CurrentUser } from '../types'
import { isRole } from './roleHome.ts'

export function validateRegistration(name: string, password: string, confirm: string): string {
  if (!name.trim()) return 'Please enter your full name.'
  if (!password.trim()) return 'Password cannot be blank.'
  if (password.length < 8) return 'Use at least 8 characters for your password.'
  if (password !== confirm) return 'Passwords do not match.'
  return ''
}

export function isCurrentUser(value: unknown): value is CurrentUser {
  if (!value || typeof value !== 'object') return false
  const user = value as Partial<CurrentUser>
  return typeof user.id === 'number' && Number.isSafeInteger(user.id) && user.id > 0 && typeof user.name === 'string' &&
    !!user.name.trim() && typeof user.email === 'string' && !!user.email.trim() && isRole(user.role)
}

export function isLoginTokens(value: unknown): value is { access: string; refresh: string } {
  if (!value || typeof value !== 'object') return false
  const tokens = value as { access?: unknown; refresh?: unknown }
  return typeof tokens.access === 'string' && tokens.access.trim().length > 0 &&
    typeof tokens.refresh === 'string' && tokens.refresh.trim().length > 0
}
