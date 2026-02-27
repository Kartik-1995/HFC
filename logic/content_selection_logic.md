# Content Selection Logic

## Purpose

This document explains **why** we select or reject content for the HFC research intelligence engine. Every threshold and gate is intentional; when in doubt, we reject.

## Core Principle: Signal Over Volume

- **Default**: Reject borderline content. Do not post to fill a slot.
- **Goal**: Preserve intellectual credibility. Each post should be worth reading.
- **Tradeoff**: Fewer posts with higher average quality beats more posts with noise.

## Selection Gates (in order)

### 1. Ingestion filter

- Content must come from a **registered source** (see source registry).
- Source must have a **domain tag** and **tier**.
- Duplicates (by canonical ID or URL) are dropped before scoring.

### 2. Score threshold

- **Minimum weighted total** (see `scoring_rationale.md`): **12.0**.
- No single dimension may be **0** if we want cross-disciplinary discussion (cross-domain potential must be ≥ 1).
- Rationale: 12.0 corresponds roughly to "above average" on all four dimensions; avoids lukewarm papers that don’t spark discussion.

### 3. Domain rotation

- **No more than 2 consecutive posts** from the same domain (see `domain_rotation_logic.md`).
- If the top-scoring item would violate this, we take the next eligible item or **skip the slot** rather than break rotation.

### 3b. Candidate list diversity (review UI)

- The **review-queue candidate list** (top N shown to Oscar) is not pure top-by-score.
- **Preprints** (e.g. arXiv) get a scoring bonus (rigor/novelty), so they would otherwise dominate the list.
- We **cap preprints** in the list (default: at most 8 of 20) and fill the rest from **blogs, social, podcasts** (by score).
- Rationale: Surface a mix of sources so the list is not only papers; blogs and company research remain visible.

### 4. Quality throttle

- **Max 3 research posts/week**, **1 opportunity post/week**.
- If the best candidate after rotation still scores below **14.0**, we may **skip** that slot (configurable).
- Rationale: One weak post can dilute the channel; missing one post is acceptable.

## Assumptions About Audience

- Readers have limited attention; each post competes with other channels.
- Engagement (reactions, threads) is a proxy for "worth discussing," not for clickbait.
- Cross-domain and discussion-trigger strength matter more than raw novelty for this community.
- We optimize for **intellectual density** and **discussion**, not for maximum clicks.

## Rejection handling

- Rejected items are **logged** (reason: below threshold, rotation, duplicate, manual reject).
- Rejection reasons feed into **decision_log.md** when we change thresholds.
- No automatic retry of rejected content in the same run.

## Future iteration

- When we change any threshold or gate, we log it in `/logic/decision_log.md` with:
  - Old value, new value
  - Reason (data, feedback, assumption change)
  - Date
