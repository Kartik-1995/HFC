# hfc-research-intelligence-engine

Automated research discovery, scoring, summarization, and Slack-posting engine optimized for **engagement volume**, **intellectual density**, and **cross-disciplinary discussion**. Oscar remains in the approval loop (v1).

## Structure

```
/src
  ingestion   — arXiv, RSS (blogs), LinkedIn API, Twitter API; source registry
  scoring     — Rigor, cross-domain, discussion trigger, novelty; thresholds
  generation  — Header, summary, tension framing, sharp prompt (Oscar style)
  engagement  — Learning loop from reactions/threads
  rotation    — Domain rotation; max 2 consecutive same domain
  slack       — Posting, formatting, reaction/thread tracking
  review      — Review queue; Oscar approve / edit / reject
/logic        — All reasoning (scoring, rotation, engagement, style); decision_log.md
/docs         — PRD, architecture
/config       — Settings (thresholds from env)
```

## Logic and auditability

- **Signal over volume**: Default to rejecting borderline content; preserve intellectual credibility.
- Every threshold and weight is documented in `/logic`:
  - `content_selection_logic.md` — selection gates
  - `scoring_rationale.md` — dimensions and weights
  - `engagement_weighting_logic.md` — reaction weights and learning
  - `domain_rotation_logic.md` — consecutive-post rules
  - `style_modeling_logic.md` — generation constraints
- Changes to rules are logged in `/logic/decision_log.md`.

## Run

```bash
pip install -r requirements.txt
# Optional: export SLACK_BOT_TOKEN, SLACK_CHANNEL_ID for real posting
python run_pipeline.py
```

Pipeline: **Ingest → Score → Rotation filter → Generate draft → Review queue**. Oscar approves → post to Slack. Engagement loop runs separately (e.g. daily) to update source/domain weights.

## Review UI (Oscar)

The project includes a **React + Ant Design v5** review UI that follows the rules in `/rules` (Ant Design only, Illustration Style theme).

### Run the whole system (API + frontend)

**From the project root (`HFC-content-engine`):**

**First-time setup (do this once):**

```bash
# 1. Create a virtualenv and install Python API deps (avoids "No module named uvicorn")
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
deactivate

# 2. Install Node deps (root + frontend)
npm run install:all
```

**Every time you run the app:**

```bash
npm run dev
```

Then open **http://localhost:5173**. Stop with `Ctrl+C`.

The API is started via `scripts/run-api.sh`, which uses the `.venv` in this project so that `uvicorn` is found. If you still see **"No module named uvicorn"**, make sure you created `.venv` and ran `pip install -r requirements.txt` **after** activating it (`source .venv/bin/activate`).

- **API only:** `npm run dev:api` (port 8000)  
- **Frontend only:** `npm run dev:web` (port 5173; needs API for /api)

**Alternative — shell script (one terminal):**

```bash
chmod +x scripts/run-all.sh
./scripts/run-all.sh
```

**Alternative — two terminals:**

```bash
# Terminal 1
npm run dev:api

# Terminal 2
npm run dev:web
```

You can:
- **Review queue**: list pending drafts, Approve / Edit / Reject, run pipeline to enqueue a new candidate.
- **Rejection log**: view rejected items and reasons.
- Theme: soft indigo, rounded cards, pastel background (`frontend/src/theme/illustrationTheme.ts`).

## Config (env)

**Sources:** The app can pull from:
- **arXiv** (preprints) — always on; categories in registry.
- **Blogs & news** — RSS feeds (Anthropic, OpenAI, DeepMind, Hugging Face, VentureBeat, MIT Tech Review, etc.).
- **Followed people & podcasts** — optional; add blog RSS and podcast feed URLs in `data/followed_people.json` and `data/followed_podcasts.json` (see `data/README-followed-sources.md`). Same RSS fetcher; no code changes.
- **Scale AI Research** — optional; scrapes https://scale.com/research for article links (source `scale_research`). If the page is JS-rendered, few or no links may appear until Scale adds server-rendered HTML or an RSS feed.
- **LinkedIn** — optional; set `LINKEDIN_ACCESS_TOKEN` and add a source with `linkedin_org_urn` in `src/ingestion/registry.py`. See [docs/linkedin-setup.md](docs/linkedin-setup.md) for token, URN, and API vs scraping.
- **Twitter/X** — optional; set `TWITTER_BEARER_TOKEN` to enable the default "AI research" search; add more sources with `twitter_query` in registry.

| Variable | Default | Description |
|----------|---------|-------------|
| `HFC_MIN_WEIGHTED_TOTAL` | 12.0 | Min score to qualify |
| `HFC_QUALITY_THROTTLE` | 14.0 | Skip slot if best below this |
| `HFC_MAX_CONSECUTIVE_DOMAIN` | 2 | Max consecutive same-domain posts |
| `HFC_MAX_RESEARCH_POSTS_WEEK` | 3 | Max research posts per week |
| `HFC_ARXIV_MAX_PER_SOURCE` | 30 | Max arXiv results per category |
| `HFC_LINKEDIN_MAX_PER_SOURCE` | 20 | Max LinkedIn posts per org (requires `LINKEDIN_ACCESS_TOKEN`) |
| `HFC_TWITTER_MAX_PER_SOURCE` | 15 | Max tweets per search (requires `TWITTER_BEARER_TOKEN`) |
| `LINKEDIN_ACCESS_TOKEN` | — | LinkedIn API OAuth token (optional; add sources with `linkedin_org_urn` in registry) |
| `TWITTER_BEARER_TOKEN` | — | X (Twitter) API v2 Bearer token (optional; enables Twitter search source) |
| `SLACK_BOT_TOKEN` | — | Slack bot token |
| `SLACK_CHANNEL_ID` | — | Channel to post to |

## Posting cadence

- Max **3 research posts/week**, **1 opportunity post/week**.
- System throttles if quality below threshold.

## Future (not v1)

Personalized feeds, debate threads, weekly digest, member spotlight.
