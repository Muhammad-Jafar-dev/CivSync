export type Role = 'Citizen' | 'DepartmentOfficer' | 'SystemAdministrator'

export type CurrentUser = {
  id: number
  name: string
  email: string
  role: Role
  department: unknown
}
