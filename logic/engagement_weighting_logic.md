# Engagement Weighting Logic

## Purpose

The engagement learning loop uses **reactions and thread metrics** to adjust future scoring and source/domain selection. This document explains how we weight engagement signals and update the model.

## Signal Definitions

We track per post:

- **Reactions**: Count and type (e.g. 🧠, 🔄, ❌, etc.)
- **Thread depth**: Max depth of reply chain
- **Comment count**: Total replies
- **Unique commenters**: Distinct users who replied

## Weighted Engagement Model (v1)

Each post receives an **engagement score** from these contributions:

| Signal | Weight | Condition | Rationale |
|--------|--------|-----------|-----------|
| 🧠 (brain) | +3 | Per reaction | Strong "worth reading" signal |
| 🔄 (recycle/sync) | +2 | Per reaction | Suggests shareability / relevance |
| >3 comments | +2 | One-time | Indicates discussion started |
| Thread depth > 3 | +3 | One-time | Sustained back-and-forth |
| ❌ (downvote / reject) | -2 | Per reaction | Negative signal; reduce similar content |

Other reactions (e.g. 👍, 👀) may be counted with weight **0** in v1 (logged but not used) or small positive weight in a future iteration.

## How We Use Engagement

### 1. Source weighting

- For each **source** (e.g. arXiv cs.AI, specific journal RSS), we maintain a running **engagement average** per post.
- When selecting content, we **boost** (e.g. multiply score by 1.0–1.2) for sources that consistently get high engagement, and **penalize** (e.g. 0.8–1.0) for sources that underperform.
- Updates: exponential moving average (e.g. α = 0.2) so recent performance matters more.

### 2. Domain weighting

- Same idea per **domain** (e.g. ML, biology, economics).
- Domains that consistently get high engagement get a small boost; low-engagement domains get a small penalty.
- Prevents over-posting to a single domain that doesn’t resonate.

### 3. Trigger weighting

- **Discussion-trigger strength** in the scoring model can be adjusted based on whether high discussion-trigger scores correlate with actual thread depth and comment count.
- If they do, we keep or slightly increase the weight; if not, we document in `decision_log.md` and consider reducing.

## Assumptions

- **Reactions are honest**: We assume 🧠 and 🔄 reflect genuine value, and ❌ reflects genuine dislike or mismatch.
- **Threads > likes**: We prioritize thread depth and comment count over raw reaction count to favor discussion over passive consumption.
- **Lag**: Engagement is observed after posting; we use a delay (e.g. 48–72 hours) before updating source/domain stats so we don’t overweight very new posts.

## Update Cadence

- Engagement metrics are aggregated **per post** after a **minimum window** (e.g. 48 hours).
- Source and domain averages are updated in a **batch job** (e.g. daily or after each run) and stored in the same store as scoring (e.g. config or DB).
- All formula changes (weights, thresholds) are logged in `/logic/decision_log.md`.

## Future Extensions (not v1)

- Per-topic or per-keyword engagement.
- Personalized engagement (e.g. by member segment).
- A/B tests on post format or timing.
