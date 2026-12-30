import type { FeedItem } from '../types'
import { SOURCE_LABELS, stats, timeAgo } from '../utils/format'
import styles from './FeedCard.module.css'

interface FeedCardProps {
  item: FeedItem
  onOpen: (item: FeedItem) => void
}

export function FeedCard({ item, onOpen }: FeedCardProps) {
  return (
    <li className={styles.card}>
      <div className={styles.text}>
        <p className={styles.meta}>
          <span className={styles.source}>{SOURCE_LABELS[item.source]}</span>
          <span>{item.author}</span>
          <time dateTime={item.published_at}>{timeAgo(item.published_at)}</time>
        </p>
        <h3 className={styles.title}>
          <button type="button" onClick={() => onOpen(item)}>
            {item.title}
          </button>
        </h3>
        {item.summary && <p className={styles.summary}>{item.summary}</p>}
        <p className={styles.meta}>{stats(item)}</p>
      </div>
      {item.thumbnail_url && (
        <img className={styles.thumbnail} src={item.thumbnail_url} alt="" loading="lazy" />
      )}
    </li>
  )
}
