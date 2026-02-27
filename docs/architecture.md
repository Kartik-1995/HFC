# Architecture: HFC Research Intelligence Engine

## High-Level Flow

```
[External Sources] → Ingestion → Scoring → Rotation Filter → Generation → Review Queue
                                                                              ↓
Slack ← Posting ← Oscar Approval
  ↓
Engagement metrics → Learning Loop → Source/Domain/Trigger weighting (feedback into Scoring/Ingestion)
```

## Components

### Ingestion (`/src/ingestion`)

- **Fetchers**: arXiv API client, RSS client, conference feed parser, newsletter ingestion (e.g. email or RSS).
- **Source registry**: Structured list of sources with domain, tier, type, keywords; used for tagging and deduplication.
- **Output**: Normalized content items (title, abstract/summary, link, source_id, domain, tags) passed to scoring.

### Scoring (`/src/scoring`)

- **Input**: Normalized content item + optional engagement-derived source/domain weights.
- **Dimensions**: Rigor, Cross-domain potential, Discussion trigger strength, Novelty (each 0–5).
- **Weights**: 0.30, 0.25, 0.25, 0.20 (see `/logic/scoring_rationale.md`).
- **Output**: Raw scores, weighted total; reject if below threshold or cross-domain = 0.

### Domain Rotation (`/src/rotation`)

- **State**: Last N posts (domain, posted_at, content_id); weekly post count per domain.
- **Rule**: Max 2 consecutive same domain; optional soft penalty for domains already well represented this week.
- **Input**: Ranked candidates from scoring. **Output**: First candidate that passes rotation, or skip slot.

### Generation (`/src/generation`)

- **Input**: Raw content, domain tag, style examples.
- **Output**: Header, Core Summary, Tension framing, Sharp prompt (discussion question).
- **Style rules**: Concise, no hype, slightly provocative, end with question (see `/logic/style_modeling_logic.md`).

### Review (`/src/review`)

- **Queue**: Drafts with content_id, generated text, status (pending / approved / rejected / edited).
- **Actions**: Oscar approve → move to Slack posting; edit → store revised text then post; reject → log reason, no post.
- **Rejection log**: Stored for analysis and possible `decision_log.md` updates.

### Slack (`/src/slack`)

- **Post**: Category tag, formatted blocks, reaction guidance, metadata ID (for tracking).
- **Tracking**: Reactions (type + count), thread depth, comment count, unique commenters; persisted for engagement loop.

### Engagement (`/src/engagement`)

- **Input**: Per-post metrics from Slack (reactions, depth, comments, unique commenters).
- **Scoring**: Weighted engagement score (+3 🧠, +2 🔄, +2 >3 comments, +3 depth >3, -2 ❌).
- **Updates**: Exponential moving average per source and per domain; optional adjustment to discussion-trigger weighting.
- **Output**: Updated source/domain (and optionally trigger) weights fed back into ingestion/scoring.

## Data and State

- **Content items**: Normalized records with scores, domain, source_id, timestamps.
- **Rotation state**: Last 2+ posts (domain, time); weekly counts per domain.
- **Review queue**: Pending/approved/rejected drafts with content_id and optional rejection reason.
- **Engagement store**: Per-post metrics; per-source and per-domain aggregates.

Implementation can use a mix of: in-memory + JSON/SQLite for v1; DB and job queue for scale.

## Execution Model

- **Scheduled runs**: e.g. daily or 3×/week to respect max 3 research + 1 opportunity per week.
- **Pipeline**: Ingest → Score → Apply rotation → Select candidate(s) → Generate draft(s) → Enqueue for review.
- **Oscar**: Reviews queue; approves/edits/rejects. Approved items trigger Slack post.
- **Engagement job**: Runs after a delay (e.g. 48h) to aggregate metrics and update weights.

## Security and Config

- **Secrets**: Slack token, API keys (arXiv, etc.) in environment or secret store; never in `/logic` or docs.
- **Config**: Thresholds (12.0, 14.0), weights, max posts per week, rotation cap in config file or env; documented in `/logic`.

## Logic and Audit

- All thresholds, weights, and rules live in `/logic` as markdown.
- Any change to scoring, rotation, engagement, or content selection is logged in `/logic/decision_log.md` with date, old/new value, and reason.
