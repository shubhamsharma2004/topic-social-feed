/** Mirrors backend/features/unified_feed/schemas.py. */
export type SourceId = 'hacker_news' | 'youtube'
export type SortOrder = 'relevance' | 'recent' | 'popular'

export type Period = 'week' | 'month' | 'year' | 'any'

export interface FeedItem {
  id: string
  source: SourceId
  title: string
  url: string
  author: string
  published_at: string
  popularity: number
  comments: number | null
  summary: string | null
  thumbnail_url: string | null
  discussion_url: string | null
  video_id: string | null
}

export interface SourceReport {
  id: SourceId
  label: string
  state: 'ok' | 'failed' | 'not_configured'
  message: string | null
}

export interface FeedPage {
  /** The topic as searched, without filler words. */
  tags: string[]
  items: FeedItem[]
  sources: SourceReport[]
  next_cursor: string | null
}

export interface FeedFilters {
  source: SourceId | null
  sort: SortOrder
  period: Period
}
