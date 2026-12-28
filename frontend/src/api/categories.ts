import { api } from './client.ts'

export type Category = { id: number; name: string; description: string }

// Validate the actual list contract; never fall back to simulated categories.
export function parseCategoryList(data: unknown): Category[] {
  if (!Array.isArray(data)) throw new Error('Invalid category list response')
  const seen = new Set<number>()
  return data.map(item => {
    if (!item || typeof item !== 'object'
      || !Number.isSafeInteger(item.id) || item.id <= 0
      || typeof item.name !== 'string' || !item.name.trim()
      || typeof item.description !== 'string' || seen.has(item.id)) {
      throw new Error('Invalid category list response')
    }
    seen.add(item.id)
    return { id: item.id, name: item.name, description: item.description }
  })
}

export async function getCategories(signal?: AbortSignal): Promise<Category[]> {
  const { data } = await api.get<unknown>('/configuration/categories/', { timeout: 10000, signal })
  return parseCategoryList(data)
}
