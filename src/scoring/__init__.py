"""
Scoring engine: four dimensions (rigor, cross-domain, discussion trigger, novelty),
weighted total, threshold rejection. See /logic/scoring_rationale.md.
"""

from dataclasses import dataclass
from typing import Optional

# Weights from logic: rigor 0.30, cross_domain 0.25, discussion_trigger 0.25, novelty 0.20
# Scale to 0-25 so threshold 12.0 is clear (2.4/5 average).
WEIGHTS = {
    "rigor": 0.30,
    "cross_domain": 0.25,
    "discussion_trigger": 0.25,
    "novelty": 0.20,
}
SCALE = 5.0  # each dimension 0-5 -> weighted sum 0-5; we use 0-25 in config (threshold 12)
MIN_WEIGHTED_TOTAL = 12.0
MIN_CROSS_DOMAIN = 1
QUALITY_THROTTLE_TOTAL = 14.0


@dataclass
class Scores:
    rigor: float
    cross_domain: float
    discussion_trigger: float
    novelty: float
    weighted_total: float

    def to_dict(self):
        return {
            "rigor": self.rigor,
            "cross_domain": self.cross_domain,
            "discussion_trigger": self.discussion_trigger,
            "novelty": self.novelty,
            "weighted_total": self.weighted_total,
        }


def compute_weighted_total(rigor: float, cross_domain: float, discussion_trigger: float, novelty: float) -> float:
    """Weighted sum on 0-5 scale, then scale to 0-25 for threshold 12."""
    raw = (
        WEIGHTS["rigor"] * rigor
        + WEIGHTS["cross_domain"] * cross_domain
        + WEIGHTS["discussion_trigger"] * discussion_trigger
        + WEIGHTS["novelty"] * novelty
    )
    return raw * (25.0 / 5.0)  # 0-5 -> 0-25


def passes_threshold(
    weighted_total: float,
    cross_domain: float,
    min_total: float = MIN_WEIGHTED_TOTAL,
    min_cross_domain: float = MIN_CROSS_DOMAIN,
) -> bool:
    """Content is eligible only if above min total and cross_domain >= min_cross_domain."""
    if cross_domain < min_cross_domain:
        return False
    return weighted_total >= min_total


def rejection_reason(
    weighted_total: float,
    cross_domain: float,
    min_total: float = MIN_WEIGHTED_TOTAL,
    min_cross_domain: float = MIN_CROSS_DOMAIN,
) -> str:
    """Human-readable reason why an item failed the interesting-score threshold."""
    if cross_domain < min_cross_domain:
        return (
            f"cross_domain score {cross_domain:.1f} below minimum {min_cross_domain} — "
            "content does not meet cross-domain potential bar."
        )
    if weighted_total < min_total:
        return (
            f"weighted total {weighted_total:.1f} below minimum {min_total} — "
            "overall interesting score (rigor, cross-domain, discussion trigger, novelty) too low."
        )
    return ""


def score_content(
    rigor: float,
    cross_domain: float,
    discussion_trigger: float,
    novelty: float,
) -> Scores:
    total = compute_weighted_total(rigor, cross_domain, discussion_trigger, novelty)
    return Scores(
        rigor=rigor,
        cross_domain=cross_domain,
        discussion_trigger=discussion_trigger,
        novelty=novelty,
        weighted_total=total,
    )
