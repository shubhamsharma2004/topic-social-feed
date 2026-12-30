import { ExternalLink, MessageSquare, X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { FeedItem } from '@/features/social-feed/types'
import { SourceTag } from '@/features/social-feed/components/SourceTag'
import { stats, timeAgo } from '@/features/social-feed/utils/format'
import styles from './ContentDetails.module.css'

interface ContentDetailsProps {
  item: FeedItem
  onClose: () => void
}

export function ContentDetails({ item, onClose }: ContentDetailsProps) {
  const ref = useRef<HTMLDialogElement>(null)

  // A modal <dialog> traps focus, closes on Escape and restores focus by itself.
  // Closing always goes through the element, whose close event then calls onClose.
  useEffect(() => {
    if (!ref.current?.open) ref.current?.showModal()
  }, [])

  const hasDiscussion = item.discussion_url && item.discussion_url !== item.url
  return (
    <dialog ref={ref} className={styles.dialog} aria-labelledby="details-title" onClose={onClose}>
      <div className={styles.content}>
        <div className={styles.top}>
          <SourceTag source={item.source} />
          <button
            type="button"
            className={styles.close}
            aria-label="Close"
            onClick={() => ref.current?.close()}
          >
            <X size={20} aria-hidden />
          </button>
        </div>
        {item.video_id && (
          <iframe
            className={styles.video}
            src={`https://www.youtube-nocookie.com/embed/${encodeURIComponent(item.video_id)}`}
            title={item.title}
            allow="encrypted-media; picture-in-picture; fullscreen"
            referrerPolicy="strict-origin-when-cross-origin"
          />
        )}
        <h2 id="details-title">{item.title}</h2>
        <p className={styles.meta}>
          {item.author} · {timeAgo(item.published_at)}
          <br />
          {stats(item)}
        </p>
        {item.summary && <p className={styles.summary}>{item.summary}</p>}
        <p className={styles.links}>
          <a className={styles.primary} href={item.url} target="_blank" rel="noopener noreferrer">
            <ExternalLink size={17} aria-hidden />
            {item.video_id ? 'Watch on YouTube' : hasDiscussion ? 'Read the article' : 'Open on Hacker News'}
          </a>
          {hasDiscussion && (
            <a href={item.discussion_url!} target="_blank" rel="noopener noreferrer">
              <MessageSquare size={17} aria-hidden />
              Read the discussion
            </a>
          )}
        </p>
      </div>
    </dialog>
  )
}
