# Review Feedback and Filter Improvement

## Purpose

When Oscar (or any reviewer) **approves** or **rejects** a post, the system (1) **logs** the event for audit and analysis, and (2) **updates source/domain weights** so future scoring favors sources and domains that get approved more often and penalizes those that get rejected.

## What Gets Logged

- **Python logger**: `hfc.review` — every approve/reject at INFO with `action`, `content_id`, `domain`, `source_id`, `rejection_reason`, etc.
- **JSONL file** (optional): `data/review_feedback.jsonl` — one JSON object per line for each approve/reject. Fields: `action`, `content_id`, `domain`, `url`, `source_id`, `title`, `scores`, `rejection_reason`, `at` (ISO timestamp). Override path with `HFC_REVIEW_FEEDBACK_JSONL`.

## How Filtering Improves

1. **Counts**: Each approve is counted per **source_id** and per **domain**; each reject is counted the same way. Counts are stored in `data/review_feedback_counts.json` (override with `HFC_REVIEW_FEEDBACK_COUNTS`).

2. **Weight factor**: For scoring we use an **approval-rate** multiplier:
   - `approval_rate = approvals / (approvals + rejections)` per source and per domain.
   - `weight_factor = 0.9 + 0.2 * approval_rate` → range **0.9–1.1** (no data ⇒ 1.0).

3. **Scoring**: When we score candidates, the final source/domain weight is:
   - `source_weight = engagement_store.get_source_weight(id) * review_feedback.get_source_weight_factor(id)`
   - `domain_weight = engagement_store.get_domain_weight(domain) * review_feedback.get_domain_weight_factor(domain)`
   So sources/domains with high approval rates get a small boost; low approval rates get a small penalty. This is **multiplicative** with existing engagement (Slack reactions/comments) weights.

## Where It Runs

- **Candidates flow** (Review UI): Approve/reject on a candidate records **source_id** and **domain**; both logger and counts are updated.
- **Review queue flow** (legacy): Approve/reject on a queue item has **domain** and **url** only (no source_id); we record by domain only.

## Summary

| Event    | Logged to        | Counts updated     | Effect on filtering                          |
|----------|------------------|--------------------|----------------------------------------------|
| Approve  | logger + JSONL   | approvals +1       | Slight boost for that source/domain over time |
| Reject   | logger + JSONL   | rejections +1      | Slight penalty for that source/domain        |

All formula changes (e.g. 0.9–1.1 range) are logged in `logic/decision_log.md`.
