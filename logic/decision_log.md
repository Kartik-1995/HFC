# Decision Log

This file records **changes to scoring rules, thresholds, weights, rotation, engagement, and style** for transparency and auditability.

## Format

Each entry should include:

- **Date**: YYYY-MM-DD
- **Area**: scoring | rotation | engagement | content_selection | style
- **Change**: Short description
- **Old value**: (if applicable)
- **New value**: (if applicable)
- **Reason**: Data, feedback (e.g. Oscar), or assumption change

---

## Entries

### 2025-02-27 — Initial setup

- **Area**: All
- **Change**: Initial thresholds and weights established per PRD and logic docs.
- **Reason**: Bootstrap; no historical data yet. Default to signal-over-volume (reject borderline, max 3 research + 1 opportunity per week).

---

### 2025-02-27 — User-submitted articles (feedback loop)

- **Area**: content_selection, engagement
- **Change**: Users can submit a link and “why it’s interesting.” Pending submissions are merged into the pipeline as candidates (source_id `user_submitted`), scored with the same four dimensions, and can be approved/posted like any candidate. When a user-submitted candidate is approved or posted, the submission is marked `posted` (or `rejected` on reject). This strengthens the feedback loop: community taste feeds into the candidate pool.
- **New value**: Submission store (`data/submissions.json`), API `POST /api/submit-article`, `GET /api/submissions`; pipeline merge in `run_pipeline_candidates`.
- **Reason**: Improve recommendation quality via explicit “interesting + why” signal; future iteration can use “why” text for scoring/weighting (e.g. discussion-trigger or cross-domain hints).

---

### 2025-02-27 — Engagement / trending bonus for liked articles

- **Area**: scoring, content_selection
- **Change**: When a source provides engagement metrics (likes, comments, or engagement_score) in content `raw`, the scorer adds a small bonus to the weighted total so trending/liked articles rank higher. Bonus is capped at +2.0 on the 0–25 scale so quality dimensions still dominate.
- **New value**: `score_item(..., raw=item.raw)`; `_engagement_bonus(raw)` in scorer; RSS fetcher parses extension elements (likes, comments, etc.) into `raw` when present in the feed.
- **Reason**: Users want priority for articles that are trending or liked a lot at the source (e.g. Hugging Face blog). Existing source/domain weights (EngagementStore) already boost sources that perform well after we post; this adds per-item signal when the source exposes it.

---

### 2025-02-27 — Hugging Face blog prominence

- **Area**: content_selection
- **Change**: Hugging Face Blog (https://huggingface.co/blog) kept in default blog list and moved earlier (second after Anthropic) so it is clearly in the initial set; comment added that it is community-driven and highly liked.
- **Reason**: Explicitly include HF blog as a primary source; users like this source.

---

### 2025-02-27 — Slack post style and interesting-article patterns and interesting-article patterns

- **Area**: style, scoring, content_selection
- **Change**: (1) Documented approved Slack post examples in `logic/slack_post_examples.md` and updated `style_modeling_logic.md` with conversational tone, hooks, callouts, and CTA patterns. (2) Generator now uses conversational hooks ("Something interesting worth a look"), varied tension framings and sharp prompts by content hints. (3) "Interesting article" patterns derived from example links (nature.com, scale.com, benchmarks, ethics/policy) added in `logic/interesting_article_patterns.md`; scorer applies a small bonus (capped 0.8 on 0–25 scale) when url/summary match; `why_interesting` appends tags e.g. [peer-reviewed, benchmark/SoTA, ethics/policy].
- **Reason**: Align draft Slack posts with Oscar’s writing style and improve finding/labeling of content similar to previously posted links.

---

### 2025-02-27 — Review feedback logger and filter improvement

- **Area**: engagement, content_selection
- **Change**: (1) **Logger**: Every approve/reject (candidates or review queue) is logged to Python logger `hfc.review` and optionally to a JSONL file (`data/review_feedback.jsonl`) with action, content_id, domain, source_id, title, scores, rejection_reason, timestamp. (2) **Counts**: Approval and rejection counts per source_id and domain are persisted in `data/review_feedback_counts.json`. (3) **Filtering**: Scoring uses a review-feedback weight factor (0.9–1.1) from approval rate; multiplied with existing engagement (Slack) weights so sources/domains that get approved more often rank slightly higher; those rejected more often rank slightly lower.
- **New value**: `src/review/feedback.py` (`log_review_action`, `ReviewFeedbackStore`); API approve/reject endpoints call logger and store; `run_pipeline*.py` applies `review_feedback.get_source_weight_factor` and `get_domain_weight_factor` when scoring.
- **Reason**: Use Oscar’s approve/reject decisions to improve the filtering system over time; full audit trail for analysis.

---

*Add new entries below this line when updating any logic.*
