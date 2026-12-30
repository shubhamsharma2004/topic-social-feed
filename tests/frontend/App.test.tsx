import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Fragment, StrictMode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { App } from '@/app/App'
import { QueryProvider } from '@/app/providers/QueryProvider'
import type { FeedItem, FeedPage, SourceReport } from '@/features/social-feed/types'
import { timeAgo } from '@/features/social-feed/utils/format'

const STORY: FeedItem = {
  id: 'hn:1',
  source: 'hacker_news',
  title: 'A story',
  url: 'https://example.com/story',
  author: 'ann',
  published_at: '2024-01-01T00:00:00Z',
  popularity: 1,
  comments: 1200,
  summary: null,
  thumbnail_url: null,
  discussion_url: 'https://news.ycombinator.com/item?id=1',
  video_id: null,
}
const VIDEO: FeedItem = {
  ...STORY,
  id: 'yt:a',
  source: 'youtube',
  title: 'A video',
  popularity: 2_500_000,
  comments: null,
  discussion_url: null,
  video_id: 'abc',
}
const OK: SourceReport[] = [
  { id: 'hacker_news', label: 'Hacker News', state: 'ok', message: null },
  { id: 'youtube', label: 'YouTube', state: 'ok', message: null },
]

function page(overrides: Partial<FeedPage> = {}): FeedPage {
  return { tags: ['python'], items: [STORY, VIDEO], sources: OK, next_cursor: null, ...overrides }
}
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const api = vi.fn<(url: URL) => Response | Promise<Response>>()

beforeEach(() => {
  api.mockReset().mockImplementation(() => json(page()))
  vi.stubGlobal('fetch', async (path: string) => api(new URL(path, 'http://localhost')))
})

const lastParams = () => api.mock.lastCall?.[0].searchParams

async function searchFor(topic: string, Mode: typeof StrictMode | typeof Fragment = Fragment) {
  const user = userEvent.setup()
  render(
    <Mode>
      <App />
    </Mode>,
    { wrapper: QueryProvider },
  )
  await user.type(screen.getByLabelText(/Topics or tags/), topic)
  await user.click(screen.getByRole('button', { name: 'Search' }))
  return user
}

describe('searching a topic', () => {
  it('shows posts from every source, requested once', async () => {
    await searchFor('python')
    expect(await screen.findByRole('button', { name: 'A story' })).toBeVisible()
    expect(screen.getByRole('button', { name: 'A video' })).toBeVisible()
    expect(screen.getByText('example.com · 1 point · 1.2K comments')).toBeVisible()
    expect(screen.getByText('2.5M views')).toBeVisible()
    expect(api).toHaveBeenCalledTimes(1)
  })

  it('asks for recent posts, and shows creators, originals and tags', async () => {
    api.mockImplementation(() => json(page({ tags: ['AI', 'robotics'] })))
    await searchFor('AI, robotics')
    expect(await screen.findByText('#robotics')).toBeVisible()
    expect(lastParams()?.get('q')).toBe('AI, robotics')
    expect(lastParams()?.get('period')).toBe('month')
    expect(screen.getAllByText('ann')).toHaveLength(2)
    expect(screen.getByRole('link', { name: 'View original: A story' })).toHaveAttribute(
      'href',
      STORY.url,
    )
  })

  it('searches a suggested topic', async () => {
    render(<App />, { wrapper: QueryProvider })
    await userEvent.click(screen.getByRole('button', { name: 'Startups' }))
    await screen.findByText('A story')
    expect(lastParams()?.get('q')).toBe('Startups')
  })

  it('shows a loading state', async () => {
    api.mockImplementation(() => new Promise(() => {}))
    await searchFor('python')
    expect(await screen.findByText('Loading posts about python')).toBeInTheDocument()
  })

  it('explains an empty result', async () => {
    api.mockImplementation(() => json(page({ items: [] })))
    await searchFor('zzzz')
    expect(await screen.findByText('No posts found about “zzzz”')).toBeVisible()
  })

  it('requests again when filters change', async () => {
    const user = await searchFor('python')
    await screen.findByText('A story')
    await user.click(screen.getByRole('button', { name: 'YouTube' }))
    await user.selectOptions(screen.getByLabelText('Published'), 'Past week')
    await user.selectOptions(screen.getByLabelText('Sort by'), 'Newest')
    await waitFor(() => expect(lastParams()?.get('sort')).toBe('recent'))
    expect(lastParams()?.get('source')).toBe('youtube')
    expect(lastParams()?.get('period')).toBe('week')
  })
})

describe('failures', () => {
  it('shows the backend error and recovers on retry', async () => {
    api.mockImplementationOnce(() => json({ error: { message: 'YouTube is busy.' } }, 503))
    const user = await searchFor('python')
    expect(await screen.findByRole('alert')).toHaveTextContent('YouTube is busy.')
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('A story')).toBeVisible()
  })

  it('keeps working when one source fails', async () => {
    const failed: SourceReport = { ...OK[1]!, state: 'failed', message: 'YouTube is unavailable.' }
    api.mockImplementation(() => json(page({ items: [STORY], sources: [OK[0]!, failed] })))
    await searchFor('python')
    expect(await screen.findByText('YouTube is unavailable.')).toBeVisible()
    expect(screen.getByText('A story')).toBeVisible()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeVisible()
  })

  it('offers no retry when a source is not set up', async () => {
    const missing: SourceReport = { ...OK[1]!, state: 'not_configured', message: 'Not set up.' }
    api.mockImplementation(() => json(page({ items: [STORY], sources: [OK[0]!, missing] })))
    await searchFor('python')
    expect(await screen.findByText('Not set up.')).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeInTheDocument()
  })
})

describe('paging', () => {
  it('appends the next page without repeating posts', async () => {
    const extra = { ...STORY, id: 'hn:2', title: 'Another story' }
    api.mockImplementation((url) =>
      json(
        url.searchParams.get('cursor') === 'NEXT'
          ? page({ items: [STORY, extra] })
          : page({ next_cursor: 'NEXT' }),
      ),
    )
    const user = await searchFor('python')
    await user.click(await screen.findByRole('button', { name: 'Load more' }))
    expect(await screen.findByText('Another story')).toBeVisible()
    expect(screen.getAllByText('A story')).toHaveLength(1)
    expect(screen.queryByRole('button', { name: 'Load more' })).not.toBeInTheDocument()
  })
})

// StrictMode runs effects twice, which once made the dialog close as soon as it opened.
describe('details', () => {
  it('opens a story with its links and closes again', async () => {
    const user = await searchFor('python', StrictMode)
    await user.click(await screen.findByRole('button', { name: 'A story' }))
    const dialog = within(screen.getByRole('dialog'))
    await new Promise((resolve) => setTimeout(resolve)) // let a stray close event arrive
    expect(screen.getByRole('dialog')).toBeVisible()
    expect(dialog.getByRole('link', { name: 'Read the article' })).toHaveAttribute('href', STORY.url)
    expect(dialog.getByRole('link', { name: 'Read the discussion' })).toBeVisible()
    await user.click(dialog.getByRole('button', { name: 'Close' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it('embeds a video', async () => {
    const user = await searchFor('python', StrictMode)
    await user.click(await screen.findByRole('button', { name: 'A video' }))
    expect(screen.getByTitle('A video')).toHaveAttribute(
      'src',
      'https://www.youtube-nocookie.com/embed/abc',
    )
  })
})

it('formats relative time', () => {
  const now = Date.parse('2024-01-03T00:00:00Z')
  expect(timeAgo('2024-01-01T00:00:00Z', now)).toBe('2 days ago')
  expect(timeAgo('2024-01-02T23:59:50Z', now)).toBe('just now')
})
