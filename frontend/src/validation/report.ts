import type { ReportDraft } from '../types/workflow'
import type { Category } from '../api/categories'

// Both the preview and real draft use the same description/location rules.
export function validateReportFields(draft: Pick<ReportDraft, 'description' | 'pin'>): string {
  const length = draft.description.trim().length
  if (length < 10 || length > 1000) return 'Description must contain 10 to 1000 characters.'
  const pin = draft.pin
  if (!pin || !Number.isFinite(pin.lat) || !Number.isFinite(pin.lng) || Math.abs(pin.lat) > 90 || Math.abs(pin.lng) > 180) return 'Select a valid location on the map.'
  return ''
}

// Use the exact loaded option, not a guessed or hard-coded database ID.
export function selectedCategoryId(value: string, options: readonly Category[]): number | null {
  return options.find(option => String(option.id) === value)?.id ?? null
}

export function validateLiveDraft(draft: ReportDraft, options: readonly Category[]):
  { error: string; categoryId: number | null } {
  const categoryId = selectedCategoryId(draft.category, options)
  if (categoryId === null) return { error: 'Select an available category.', categoryId: null }
  const error = validateReportFields(draft)
  return { error, categoryId: error ? null : categoryId }
}
