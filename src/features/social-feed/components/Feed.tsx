import { Notice } from '@/shared/components/Notice'
import { useFeed } from '../hooks/useFeed'
import type { FeedFilters, FeedItem } from '../types'
import styles from './Feed.module.css'
import { FeedCard } from './FeedCard'

interface FeedProps {
  topic: string
  filters: FeedFilters
  onOpen: (item: FeedItem) => void
}

export function Feed({ topic, filters, onOpen }: FeedProps) {
  const feed = useFeed(topic, filters)
  const { data, error } = feed

  if (feed.isLoading) {
    return (
      <div role="status" className={styles.list}>
        <span className="visually-hidden">Loading posts about {topic}</span>
        {Array.from({ length: 6 }, (_, index) => (
          <div key={index} className={styles.skeleton} />
        ))}
      </div>
    )
  }
  if (!data) {
    if (!error) return null
    return <Notice tone="error" title={error.message} onRetry={() => void feed.refetch()} />
  }

  const failed = data.issues.some((source) => source.state === 'failed')
  return (
    <div className={styles.feed}>
      {data.issues.length > 0 && (
        <Notice
          title={data.issues.map((source) => source.message).join(' ')}
          onRetry={failed ? () => void feed.refetch() : undefined}
        >
          {data.items.length > 0 && 'Showing posts from the other source.'}
        </Notice>
      )}
      {data.items.length === 0 && data.issues.length === 0 && (
        <Notice title={`No posts found about “${topic}”`}>
          Try a longer period, a broader topic, or check the spelling.
        </Notice>
      )}
      <p className={styles.tags}>
        <span className="visually-hidden">Searched for: </span>
        {data.tags.map((tag) => (
          <span key={tag}>#{tag}</span>
        ))}
      </p>
      <ul className={styles.list}>
        {data.items.map((item) => (
          <FeedCard key={item.id} item={item} onOpen={onOpen} />
        ))}
      </ul>
      {feed.isFetchNextPageError && error && <Notice tone="error" title={error.message} />}
      {feed.hasNextPage && (
        <button
          type="button"
          className={styles.more}
          disabled={feed.isFetchingNextPage}
          onClick={() => void feed.fetchNextPage()}
        >
          {feed.isFetchingNextPage ? 'Loading…' : 'Load more'}
        </button>
      )}
    </div>
  )
}
