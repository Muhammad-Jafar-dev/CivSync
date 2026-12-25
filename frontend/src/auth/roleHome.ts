import type { Role } from '../types'

export const roleHome: Record<Role, string> = {
  Citizen: '/citizen',
  DepartmentOfficer: '/officer',
  SystemAdministrator: '/admin',
}

export function isRole(value: unknown): value is Role {
  return value === 'Citizen' || value === 'DepartmentOfficer' || value === 'SystemAdministrator'
}
