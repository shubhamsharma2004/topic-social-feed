import { Newspaper } from 'lucide-react'
import { useState } from 'react'
import { ContentDetails } from '@/features/content-details/components/ContentDetails'
import { Feed } from '@/features/social-feed/components/Feed'
import type { FeedFilters as Filters, FeedItem } from '@/features/social-feed/types'
import { FeedFilters } from '@/features/source-filters/components/FeedFilters'
import { TopicSearch } from '@/features/topic-discovery/components/TopicSearch'
import styles from './App.module.css'

export function App() {
  const [topic, setTopic] = useState('')
  const [filters, setFilters] = useState<Filters>({ source: null, sort: 'relevance', period: 'month' })
  const [openItem, setOpenItem] = useState<FeedItem | null>(null)

  return (
    <div className={styles.page} data-view={topic ? 'feed' : 'start'}>
      <header className={styles.header}>
        <h1 className={styles.brand}>
          <Newspaper size={26} aria-hidden />
          Topic Feed
        </h1>
        {!topic && (
          <div className={styles.intro}>
            <h2>Your topics, from every side</h2>
            <p>Enter one or more topics to see recent YouTube videos and Hacker News stories together.</p>
          </div>
        )}
        <TopicSearch topic={topic} onSearch={setTopic} />
      </header>

      {topic && (
        <main className={styles.main}>
          <div className={styles.toolbar}>
            <h2>{topic}</h2>
            <FeedFilters value={filters} onChange={setFilters} />
          </div>
          <Feed topic={topic} filters={filters} onOpen={setOpenItem} />
        </main>
      )}

      {openItem && <ContentDetails item={openItem} onClose={() => setOpenItem(null)} />}
    </div>
  )
}
