import { useState } from 'react'
import { ContentDetails } from '@/features/content-details/components/ContentDetails'
import { Feed } from '@/features/social-feed/components/Feed'
import type { FeedFilters as Filters, FeedItem } from '@/features/social-feed/types'
import { FeedFilters } from '@/features/source-filters/components/FeedFilters'
import { TopicSearch } from '@/features/topic-discovery/components/TopicSearch'
import { Notice } from '@/shared/components/Notice'
import styles from './App.module.css'

export function App() {
  const [topic, setTopic] = useState('')
  const [filters, setFilters] = useState<Filters>({ source: null, sort: 'relevance' })
  const [openItem, setOpenItem] = useState<FeedItem | null>(null)

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1>Topic Feed</h1>
        <p>Follow any topic across YouTube and Hacker News.</p>
      </header>

      <main className={styles.main}>
        <TopicSearch topic={topic} onSearch={setTopic} />
        {topic ? (
          <>
            <div className={styles.toolbar}>
              <h2>{topic}</h2>
              <FeedFilters value={filters} onChange={setFilters} />
            </div>
            <Feed topic={topic} filters={filters} onOpen={setOpenItem} />
          </>
        ) : (
          <Notice title="Pick a topic to start">
            Search for anything, or choose one of the suggestions above.
          </Notice>
        )}
      </main>

      {openItem && <ContentDetails item={openItem} onClose={() => setOpenItem(null)} />}
    </div>
  )
}
