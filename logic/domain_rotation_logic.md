# Domain Rotation Logic

## Purpose

Ensure **variety** in posted content by domain and avoid long runs of the same field. This supports cross-disciplinary discussion and prevents channel fatigue.

## Rules (v1)

### 1. Consecutive same-domain cap

- **No more than 2 consecutive posts** from the same domain.
- If the top-scoring candidate would be the 3rd in a row from domain D, we **skip** that candidate and consider the next (different domain) or **skip the slot**.

### 2. Weekly domain coverage (tracking)

- We **track** how many posts per domain in the last 7 days.
- No hard cap in v1; used for:
  - Reporting
  - Optional soft penalty: if a domain already has 2+ posts this week, we can deprioritize it when breaking ties (e.g. prefer domain with 0 posts this week over domain with 2).

### 3. Domain definition

- Domains come from the **source registry** and/or **content tags** (e.g. arXiv categories map to domains: cs.AI → ML/AI, q-bio → Biology).
- Each item has exactly one **primary domain** for rotation; if multiple apply, we use the first or the one with highest cross-domain potential for "other" audiences.

## State We Maintain

- **Last N posts**: For each of the last 2 (or more) posts we store: `domain`, `posted_at`, `content_id`.
- **Weekly counts**: Per domain, count of posts in rolling 7-day window.

## Selection Algorithm

1. Sort candidates by **weighted score** (desc).
2. Apply rotation:
   - For each candidate in order:
     - If candidate’s domain would break "max 2 consecutive" → skip candidate.
     - Optional: If candidate’s domain already has ≥ 2 posts this week and another candidate has 0–1, prefer the other when scores are within 0.5.
3. First candidate that passes rotation is **selected**.
4. If none pass (e.g. all from same domain), **skip the slot**; do not post.

## Assumptions

- **Primary domain** is sufficient for rotation; we do not sub-rotate by subfield in v1.
- **Skip is acceptable**: Missing a post is better than breaking rotation and clustering in one domain.
- **Oscar approval** can override in exceptional cases (manual post); rotation state still updates from actual posts.

## Documentation of Changes

Any change to:
- Consecutive cap (e.g. 2 → 3)
- Weekly logic or tie-breaking

must be recorded in `/logic/decision_log.md` with reason and date.
