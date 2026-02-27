# Scoring Rationale

## Overview

Each content item is scored on four dimensions from **0 to 5**. We store raw scores and a **weighted total**. Content below the total threshold is rejected (see `content_selection_logic.md`).

## Dimensions

### 1. Rigor (0–5)

**Definition**: Methodological soundness, reproducibility, clarity of claims, and quality of evidence.

| Score | Meaning |
|-------|--------|
| 0 | No assessable rigor (e.g. opinion piece, press release) |
| 1–2 | Weak methods, unreproducible, or overstated claims |
| 3 | Adequate for the venue; standard methods |
| 4 | Strong methods, clear limitations, reproducible |
| 5 | Exemplary rigor; would pass strict peer review |

**Why it matters**: Intellectual credibility. Low-rigor posts damage trust and attract shallow engagement.

**Weight**: **0.30** (high). We prefer not to surface flashy but weak work.

---

### 2. Cross-Domain Potential (0–5)

**Definition**: Likelihood that the work sparks interest or debate outside its immediate field.

| Score | Meaning |
|-------|--------|
| 0 | Purely field-internal; no obvious bridge |
| 1–2 | Niche; limited crossover appeal |
| 3 | Some transfer (e.g. method or concept applicable elsewhere) |
| 4 | Clear implications for 2+ domains |
| 5 | Explicitly interdisciplinary or paradigm-touching |

**Why it matters**: Aligns with "cross-disciplinary discussion" objective. Single-domain streaks reduce variety.

**Weight**: **0.25**. Cross-domain potential is a differentiator for this engine.

**Constraint**: If this score is 0, the item is ineligible (see content selection logic).

---

### 3. Discussion Trigger Strength (0–5)

**Definition**: How likely the content is to generate substantive replies (questions, disagreements, extensions), not just likes.

| Score | Meaning |
|-------|--------|
| 0 | Unlikely to generate discussion |
| 1–2 | Possible but mild (e.g. incremental result) |
| 3 | Contrarian, surprising, or clearly debatable |
| 4 | Strong tension with prior work or common belief |
| 5 | Naturally divisive or foundational; obvious debate hooks |

**Why it matters**: Directly tied to "engagement" and "discussion" goals. We want threads, not only reactions.

**Weight**: **0.25**. Balanced with cross-domain; both drive discussion.

---

### 4. Novelty (0–5)

**Definition**: Newness of the claim, method, or finding relative to the field.

| Score | Meaning |
|-------|--------|
| 0 | Purely incremental or review |
| 1–2 | Minor advance |
| 3 | Solid new result or method |
| 4 | Significant step; reframes part of the field |
| 5 | Breakthrough or field-shifting |

**Why it matters**: Drives "intellectual density" and gives people a reason to care *now*.

**Weight**: **0.20**. Important but secondary to rigor and discussion potential; we avoid hype-for-novelty.

---

## Weighted Total

```
weighted_total = 0.30*rigor + 0.25*cross_domain + 0.25*discussion_trigger + 0.20*novelty
```

Maximum = **5.0**. Minimum for eligibility = **12.0 / 5.0** effectively scales to a threshold of **2.4** average; we express threshold as **12.0** in config by scaling (e.g. threshold = 12.0 on a 0–25 scale, or equivalent 2.4/5 average). Implementation uses a 0–25 normalized scale so threshold 12.0 is "above average."

**Implementation note**: In code we use a 0–25 scale (sum of weighted components scaled to 25) so that:
- threshold 12.0 = clear cutoff
- 15.0+ = strong candidate
- 14.0 = optional "quality throttle" for skipping a slot

---

### Engagement / trending bonus (optional)

When a source provides engagement metrics (e.g. likes, comments, or an explicit engagement_score in the content's `raw` payload), we add a **bonus** to the weighted total so articles that are trending or liked a lot rank higher. The bonus is capped at **+2.0** on the 0–25 scale so that the four quality dimensions still dominate; we use community signal to break ties and slightly favor popular items. See `decision_log.md` for the 2025-02-27 entry.

---

## Threshold Values (reference)

| Parameter | Value | Rationale |
|-----------|--------|-----------|
| Minimum weighted total | 12.0 | Reject lukewarm; require above-average signal |
| Optional skip-if-below (quality throttle) | 14.0 | If best candidate < 14, allow skipping the slot |
| Cross-domain minimum | 1 | No purely field-internal posts |
| Rigor minimum (soft) | 2 | Avoid clearly weak rigor; can be enforced in scorer |

---

## Tradeoffs Considered

- **Rigor vs. novelty**: High rigor + moderate novelty preferred over high novelty + low rigor.
- **Discussion vs. volume**: We weight discussion trigger and cross-domain to favor "talk-worthy" over "click-worthy."
- **Stability**: Thresholds are set so that we do not need to rescore historical content when we tweak weights; we document all changes in `decision_log.md`.

---

## Future Updates

Any change to weights or thresholds must be logged in `/logic/decision_log.md` with:
- Old and new values
- Reason (data, Oscar feedback, engagement metrics)
- Date
