# Followed people and podcasts

The pipeline can ingest from **people your users follow** (their blog RSS) and **podcasts** (show RSS feeds). Add entries in:

- **`followed_people.json`** — one object per person with:
  - `name` (required)
  - `blog_feed_url` (required) — RSS/Atom URL for their blog
  - `domain` (optional, default `"AI News"`)
  - `topic_keywords` (optional, default `["AI", "ML"]`)

- **`followed_podcasts.json`** — one object per podcast with:
  - `name` (required)
  - `feed_url` (required) — podcast RSS feed URL
  - `domain` (optional)
  - `topic_keywords` (optional)

If a file is missing or invalid, it is skipped. Entries without a valid `name` and feed URL are ignored. The same RSS fetcher used for blogs is used for these sources; no scraping of HTML pages — use the feed URL (many sites use `/feed`, `/rss.xml`, or `/atom.xml`).
