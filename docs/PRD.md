# Product Requirements Document: HFC Research Intelligence Engine

## Project Name

**hfc-research-intelligence-engine**

## Objective

Build an automated research discovery, scoring, summarization, and Slack-posting engine optimized for:

1. **Engagement volume** — reactions, threads, comments  
2. **Intellectual density** — rigor and novelty  
3. **Cross-disciplinary discussion** — variety and discussion-trigger strength  

**Oscar** remains in the approval loop (v1): drafts are queued for approve / edit / reject before posting.

---

## Required Project Structure

```
/src
  /ingestion    — Pull from arXiv, RSS, conferences, newsletters; source registry
  /scoring      — Multi-dimension scoring; thresholds
  /generation   — Summaries, tension framing, sharp prompt (Oscar style)
  /engagement   — Learning loop from reactions/threads
  /rotation     — Domain rotation; consecutive-post rules
  /slack        — Posting; formatting; reaction/thread tracking
  /review       — Review queue; Oscar approve/edit/reject
/logic          — All reasoning (scoring, thresholds, rotation, engagement, style)
/docs           — PRD, architecture
```

All algorithmic decisions, threshold values, and weight adjustments are documented in `/logic` and updated in `/logic/decision_log.md` when changed.

---

## System Modules

### 1. Ingestion Layer

- **Sources**: arXiv API, journal RSS feeds, conference feeds, newsletter ingestion.
- **Structured source registry**: Each source has domain, source tier, publication type, topic keywords.
- **Tagging**: Content tagged by domain, source tier, publication type, topic keywords.
- **Deduplication**: By canonical ID or URL before scoring.

### 2. Scoring Engine

- **Dimensions** (each 0–5): Rigor, Cross-domain potential, Discussion trigger strength, Novelty.
- **Output**: Raw scores + weighted total.
- **Reject** if below threshold (see `/logic/scoring_rationale.md` and `content_selection_logic.md`).

### 3. Domain Rotation Engine

- **Track**: Recent posts by domain; weekly domain coverage.
- **Rule**: No more than 2 consecutive same-domain posts.
- **Logic**: Documented in `/logic/domain_rotation_logic.md`.

### 4. Generation Engine

- **Inputs**: Raw content, domain tag, Oscar style examples.
- **Output**: Header, Core Summary (3–4 sentences), Tension framing, Sharp prompt (discussion question).
- **Style**: Concise, no hype, slightly provocative, ends with discussion question.
- **Logic**: `/logic/style_modeling_logic.md`.

### 5. Review System

- Before posting: generate draft → store in review queue.
- Oscar can **approve** / **edit** / **reject**.
- Rejections logged.

### 6. Slack Posting Module

- Post includes: category tag, structured formatting, reaction guidance, metadata ID.
- **Track**: Reactions, thread depth, comment count, unique commenters.

### 7. Engagement Learning Loop

- **Weighted model**: +3 🧠, +2 🔄, +2 for >3 comments, +3 for thread depth >3, -2 ❌.
- **Updates**: Source weighting, domain weighting, trigger weighting.
- **Logic**: `/logic/engagement_weighting_logic.md`.

---

## Posting Cadence

- **Max 3 research posts/week**
- **Max 1 opportunity post/week**
- **Throttle** if quality below threshold (optional skip when best candidate < 14.0).

---

## Future Extensions (Not v1)

- Personalized feeds  
- Debate mode threads  
- Weekly top insights digest  
- Member spotlight automation  

---

## Critical Requirements

- **Signal over volume**: Prioritize quality; default to rejecting borderline content.  
- **Preserve intellectual credibility**: No hype; rigor and discussion over clickbait.  
- **Document every threshold assumption** in `/logic` and log changes in `/logic/decision_log.md`.  
- **Transparency, iteration clarity, auditability** for all scoring and selection logic.
