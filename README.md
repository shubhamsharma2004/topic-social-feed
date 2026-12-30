# Topic Feed

**Live app:** https://topic-social-feed.vercel.app

Enter one or more topics, such as “latest AI updates” or “#robotics, climate tech”, and read recent YouTube videos and Hacker News stories in one feed. Filter by source and period, sort by relevance, date or popularity, and open any item for details.

React 19, TypeScript and Vite on the frontend. FastAPI on Python 3.12 on the backend. Both deploy together as one Vercel project.

## Run locally

You need Git, Node 24 and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv downloads Python 3.12 if it is missing.

**1. Get the code and install**

```bash
git clone https://github.com/shubhamsharma2004/topic-social-feed.git
cd topic-social-feed
npm install
uv venv --python 3.12 .venv
uv pip install -r requirements-dev.txt
cp .env.example .env     # then add YOUTUBE_API_KEY (see below)
```

**2. Start the API** in one terminal, on http://localhost:8000

```bash
npm run dev:api
```

**3. Start the app** in a second terminal, then open http://localhost:5173

```bash
npm run dev
```

Interactive API docs: http://localhost:8000/api/docs

### If something does not start

- **Port 8000 is in use.** Pick another port for the API and point the app at it:
  ```bash
  .venv/bin/uvicorn backend.main:app --reload --port 8001
  API_PROXY=http://127.0.0.1:8001 npm run dev     # in the second terminal
  ```
- **On Windows,** the `npm run` scripts for Python expect macOS or Linux paths. Start the API with `.venv\Scripts\uvicorn backend.main:app --reload --port 8000` instead.
- **After editing `.env`,** restart the API to load the new values.

### Get a YouTube key

1. In [Google Cloud Console](https://console.cloud.google.com/), create a project and enable **YouTube Data API v3**.
2. Under Credentials, create an API key and restrict it to that API.
3. Put it in `.env` as `YOUTUBE_API_KEY`. Never give it a `VITE_` prefix, which would publish it.

Without a key the app still works, shows Hacker News only and says so.

## Test

| Command | What it covers | Network |
|---|---|---|
| `npm test` | Search, filters, paging, details, loading and error states | Mocked |
| `npm run test:api` | Endpoints, merging, paging, validation, failures, key safety | Mocked |
| `npm run test:live` | Hacker News search and paging. YouTube too, when a key is set | **Real APIs** |
| `npm run lint` and `.venv/bin/ruff check .` | Linting | None |

## API

All endpoints are `GET` under `/api/v1`.

**`/feed/search`**

| Param | Rules |
|---|---|
| `q` | Required, 2 to 100 characters. Up to 5 topics separated by commas or `#`; items matching any are returned |
| `source` | `hacker_news` or `youtube`. Omit for both |
| `period` | `week`, `month` (default), `year` or `any` |
| `sort` | `relevance` (default), `recent` or `popular` |
| `limit` | Results per source, 1 to 25, default 12 |
| `cursor` | `next_cursor` from the previous page |

```json
{
  "tags": ["AI"],
  "items": [{ "id": "hn:1", "source": "hacker_news", "title": "...", "url": "...", "author": "...",
              "published_at": "...", "popularity": 120, "comments": 14, "summary": null,
              "thumbnail_url": null, "discussion_url": "...", "video_id": null }],
  "sources": [{ "id": "youtube", "label": "YouTube", "state": "ok", "message": null }],
  "next_cursor": "..."
}
```

- `popularity` is points on Hacker News and views on YouTube.
- `tags` is the topic as searched. Filler such as “latest” and “updates” is removed, because sources match every word.
- `state` is `ok`, `failed` or `not_configured`. If one source fails, the other's results are still returned. The request fails only when every source does.

**`/feed/sources`** lists sources and whether each is configured. **`/health`** returns `{ "status": "ok" }`.

Errors always look like `{ "error": { "code", "message", "details"? } }`:

| Status | Code | Meaning |
|---|---|---|
| 422 | `validation_error`, `invalid_cursor` | An input is not valid |
| 502 | `upstream_unavailable` | The source failed |
| 503 | `upstream_rate_limited` | The source's quota is used up; see `Retry-After` |
| 504 | `upstream_timeout` | The source was too slow |

## Architecture

```
src/
  app/                page composition and providers
  features/
    topic-discovery/  search form and suggested topics
    source-filters/   source and sort controls
    social-feed/      feed list, cards, paging
    content-details/  detail dialog and video player
  shared/             API client, notices, styles
api/index.py          Vercel Function entry point
backend/
  main.py             wires everything together
  core/               settings and error handling
  features/
    unified_feed/     router -> service -> domain (FeedItem, FeedSource, merge rules)
    hacker_news/      FeedSource for the Algolia HN API
    youtube/          FeedSource for the YouTube Data API
  shared/             HTTP wrapper, cache, text cleaning
```

- `FeedService` knows only the `FeedSource` interface. To add a source, implement it, add an entry to `SourceId`, register it in `main.py`, and give it a label in the frontend.
- YouTube and Hacker News have no routers of their own because nothing calls them separately. Use `source=` on the feed endpoint instead.
- Views and points are not comparable, so "popular" ranks items within each source and then alternates between sources.

## Deploy to Vercel

1. Import the GitHub repository in Vercel. Every push to `main` then deploys automatically. To deploy without GitHub, run `npx vercel --prod` here.
2. Leave the build settings alone: [vercel.json](vercel.json) sets them.
3. Add `YOUTUBE_API_KEY` under Settings, Environment Variables, then redeploy.
4. Check that `https://<your-app>/api/v1/feed/sources` shows YouTube as configured, then search a topic.

`framework: "vite"` is pinned because Vercel would otherwise detect FastAPI and send every request to Python. `/api/*` is rewritten to the single function in `api/index.py`. The frontend and API share an origin, so CORS stays off unless `ALLOWED_ORIGINS` is set.

## Limits to know about

- **YouTube allows 100 searches per day by default.** Every new topic, period, sort or page uses one. Results are cached for 15 minutes on Vercel's CDN and up to an hour in a warm instance. When the quota runs out, the feed continues with Hacker News.
- **Caches are temporary.** Function instances share no memory and nothing is stored permanently.
- **The Hacker News author is whoever posted the story,** who may not have written the linked article.
- **"Newest" is ordered within each loaded page.** A later page can contain an item newer than one already shown, because each source pages separately.

## Security

- The YouTube key stays on the backend, is sent as a header rather than in a URL, and is masked in logs.
- Text from both sources is reduced to plain text, and links are limited to `http` and `https`.
