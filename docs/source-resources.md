# Source resources for initial articles

This document lists the resources used to source initial articles for the content engine. The list is derived from the ingestion registry (`src/ingestion/registry.py`). Regenerate or verify with: run the candidates pipeline or call `default_registry().list_sources_for_doc()`.

**Sourcing log:** Each run of the candidates pipeline (ingest + score) writes `data/sourcing_log.json` with (1) the initial list of scraped articles, (2) accepted articles with `why_accepted` (interesting-score explanation), and (3) rejected articles with `why_rejected` (threshold explanation). Override path with `HFC_SOURCING_LOG_PATH`.

## Active sources (enabled)

| Name | Domain | Type | Location |
|------|--------|------|----------|
| Anthropic News | AI News | RSS | https://www.anthropic.com/news/rss.xml |
| Hugging Face Blog | ML | RSS | https://huggingface.co/blog/feed.xml |
| OpenAI Blog | AI News | RSS | https://openai.com/blog/rss.xml |
| DeepMind Blog | AI News | RSS | https://deepmind.google/blog/rss.xml |
| VentureBeat AI | AI News | RSS | https://venturebeat.com/category/ai/feed/ |
| MIT Technology Review | AI News | RSS | https://www.technologyreview.com/feed/ |
| ArXiv.org blog | ML | RSS | https://blog.arxiv.org/feed/ |
| AI Newsletter (elvis) | AI News | RSS | https://nlp.elvissaravia.com/feed |
| Scale AI Research | AI News | page | https://scale.com/research |
| Lex Fridman Podcast | Technology, AI, science, philosophy | page | https://lexfridman.com/podcast/ |
| Twitter: AI research | AI News | Twitter | AI research -is:retweet lang:en |

Additional sources may be loaded from:

- **data/followed_people.json** — blog RSS feeds (one row per entry)
- **data/followed_podcasts.json** — podcast feeds (one row per entry)

Optional (require env vars):

- **LinkedIn** — set `LINKEDIN_ACCESS_TOKEN` and add a source with `linkedin_org_urn` in the registry
- **Twitter** — set `TWITTER_BEARER_TOKEN` for the Twitter source above to fetch

## Available but disabled

- **arXiv** — categories (cs.AI, cs.LG, cs.CL, q-bio.GN, q-bio.NC, econ.EM, physics.soc-ph) are defined in the registry but currently `enabled=False`. Set `enabled=True` in `default_registry()` to use them.
