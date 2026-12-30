import { useInfiniteQuery } from '@tanstack/react-query'
import { searchFeed } from '../services/feedApi'
import type { FeedFilters } from '../types'

export function useFeed(topic: string, filters: FeedFilters) {
  return useInfiniteQuery({
    queryKey: ['feed', topic.toLowerCase(), filters.source, filters.sort, filters.period],
    queryFn: ({ pageParam, signal }) => searchFeed(topic, filters, pageParam, signal),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (page) => page.next_cursor ?? undefined,
    enabled: topic !== '',
    select: ({ pages }) => ({
      tags: pages[0]?.tags ?? [],
      // Live sources can shift between pages and repeat an item.
      items: [...new Map(pages.flatMap((page) => page.items).map((i) => [i.id, i])).values()],
      // The first page always covers every requested source.
      issues: (pages[0]?.sources ?? []).filter((source) => source.state !== 'ok'),
    }),
  })
}
