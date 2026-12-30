import type { FeedItem } from '../types'

const compact = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 })
const relative = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })

const UNITS: [Intl.RelativeTimeFormatUnit, number][] = [
  ['year', 31_536_000],
  ['month', 2_592_000],
  ['day', 86_400],
  ['hour', 3_600],
  ['minute', 60],
]

export function timeAgo(iso: string, now = Date.now()): string {
  const seconds = (new Date(iso).getTime() - now) / 1000
  for (const [unit, size] of UNITS) {
    if (Math.abs(seconds) >= size) return relative.format(Math.trunc(seconds / size), unit)
  }
  return 'just now'
}

function count(value: number, noun: string): string {
  return `${compact.format(value)} ${noun}${value === 1 ? '' : 's'}`
}

export function stats(item: FeedItem): string {
  const parts = [count(item.popularity, item.source === 'youtube' ? 'view' : 'point')]
  if (item.comments !== null) parts.push(count(item.comments, 'comment'))
  return parts.join(' · ')
}

export const SOURCE_LABELS = { hacker_news: 'Hacker News', youtube: 'YouTube' } as const

export function siteName(url: string): string {
  return URL.canParse(url) ? new URL(url).hostname.replace(/^www\./, '') : ''
}
