import type { FeedFilters as Filters, SortOrder, SourceId } from '@/features/social-feed/types'
import { SOURCE_LABELS } from '@/features/social-feed/utils/format'
import styles from './FeedFilters.module.css'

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
      <label>
        From
        <select
          value={value.source ?? ''}
          onChange={(event) =>
            onChange({ ...value, source: (event.target.value || null) as SourceId | null })
          }
        >
          <option value="">All sources</option>
          {Object.entries(SOURCE_LABELS).map(([id, label]) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Sort by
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
