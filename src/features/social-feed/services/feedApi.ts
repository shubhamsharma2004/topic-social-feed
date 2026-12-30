import { apiGet } from '@/shared/api/client'
import type { FeedFilters, FeedPage } from '../types'

export function searchFeed(
  topic: string,
  filters: FeedFilters,
  cursor: string | undefined,
  signal?: AbortSignal,
): Promise<FeedPage> {
  return apiGet<FeedPage>(
    '/feed/search',
    {
      q: topic,
      source: filters.source ?? undefined,
      sort: filters.sort,
      period: filters.period,
      cursor,
    },
    signal,
  )
}
