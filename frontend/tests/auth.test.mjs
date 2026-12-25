import test from 'node:test'
import assert from 'node:assert/strict'
import { isRole, roleHome } from '../src/auth/roleHome.ts'
import { isCurrentUser, isLoginTokens, validateRegistration } from '../src/auth/sessionValidation.ts'

test('all three server roles have distinct landing routes', () => {
  assert.deepEqual(roleHome, {
    Citizen: '/citizen',
    DepartmentOfficer: '/officer',
    SystemAdministrator: '/admin',
  })
  assert.equal(isRole('admin'), false)
})

test('registration rejects whitespace-only name, short password and mismatched confirmation', () => {
  assert.match(validateRegistration('   ', 'test1234', 'test1234'), /full name/)
  assert.match(validateRegistration('Demo Citizen', 'short', 'short'), /8 characters/)
  assert.match(validateRegistration('Demo Citizen', 'test1234', 'test4321'), /do not match/)
  assert.equal(validateRegistration('Demo Citizen', 'test1234', 'test1234'), '')
})

test('unknown roles and malformed current-user responses are rejected', () => {
  assert.equal(isCurrentUser({ id: 1, name: 'Demo', email: 'demo@example.com', role: 'Owner' }), false)
  assert.equal(isCurrentUser(null), false)
  assert.equal(isCurrentUser({ id: 1, name: 'Demo', email: 'demo@example.com', role: 'Citizen', department: null }), true)
})

test('login requires both access and refresh tokens', () => {
  assert.equal(isLoginTokens({ access: 'example-token', refresh: '' }), false)
  assert.equal(isLoginTokens('unexpected response'), false)
  assert.equal(isLoginTokens({ access: 'test-access', refresh: 'test-refresh' }), true)
})
