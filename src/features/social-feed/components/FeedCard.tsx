import { ExternalLink, Play } from 'lucide-react'
import type { FeedItem } from '../types'
import { siteName, stats, timeAgo } from '../utils/format'
import styles from './FeedCard.module.css'
import { SourceTag } from './SourceTag'

interface FeedCardProps {
  item: FeedItem
  onOpen: (item: FeedItem) => void
}

export function FeedCard({ item, onOpen }: FeedCardProps) {
  const isVideo = item.video_id !== null
  const title = (
    <h3 className={styles.title}>
      <button type="button" onClick={() => onOpen(item)}>
        {item.title}
      </button>
    </h3>
  )

  return (
    <li className={styles.card}>
      {/* Stories have no image, so the headline fills the same space a thumbnail would. */}
      {!isVideo && <div className={styles.headline}>{title}</div>}
      {item.thumbnail_url && (
        <div className={styles.media}>
          <img src={item.thumbnail_url} alt="" loading="lazy" />
          <span className={styles.play}>
            <Play size={20} fill="currentColor" aria-hidden />
          </span>
        </div>
      )}
      <div className={styles.text}>
        <p className={styles.meta}>
          <SourceTag source={item.source} />
          <time dateTime={item.published_at}>{timeAgo(item.published_at)}</time>
        </p>
        {isVideo && title}
        {item.summary && <p className={styles.summary}>{item.summary}</p>}
        <div className={styles.foot}>
          <div>
            <p className={styles.author}>{item.author}</p>
            <p>{isVideo ? stats(item) : `${siteName(item.url)} · ${stats(item)}`}</p>
          </div>
          <a
            className={styles.original}
            href={item.url}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={`View original: ${item.title}`}
            title="View original"
          >
            <ExternalLink size={18} aria-hidden />
          </a>
        </div>
      </div>
    </li>
  )
}
