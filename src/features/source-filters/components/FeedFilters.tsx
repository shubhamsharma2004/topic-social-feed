import type { FeedFilters as Filters, SortOrder, SourceId } from '@/features/social-feed/types'
import { SOURCE_LABELS } from '@/features/social-feed/utils/format'
import styles from './FeedFilters.module.css'

const SOURCES: { id: SourceId | null; label: string }[] = [
  { id: null, label: 'All' },
  { id: 'youtube', label: SOURCE_LABELS.youtube },
  { id: 'hacker_news', label: SOURCE_LABELS.hacker_news },
]

const SORT_LABELS: Record<SortOrder, string> = {
  relevance: 'Most relevant',
  recent: 'Newest',
  popular: 'Most popular',
}

interface FeedFiltersProps {
  value: Filters
  onChange: (filters: Filters) => void
}

export function FeedFilters({ value, onChange }: FeedFiltersProps) {
  return (
    <div className={styles.filters}>
      <div className={styles.sources} role="group" aria-label="Source">
        {SOURCES.map(({ id, label }) => (
          <button
            key={label}
            type="button"
            aria-pressed={value.source === id}
            onClick={() => onChange({ ...value, source: id })}
          >
            {label}
          </button>
        ))}
      </div>
      <label className={styles.sort}>
        <span className="visually-hidden">Sort by</span>
        <select
          value={value.sort}
          onChange={(event) => onChange({ ...value, sort: event.target.value as SortOrder })}
        >
          {Object.entries(SORT_LABELS).map(([id, label]) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </select>
      </label>
    </div>
  )
}
