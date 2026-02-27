"""
Engagement learning loop: weighted model, source/domain/trigger weighting updates.
See /logic/engagement_weighting_logic.md.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional
from datetime import datetime, timedelta

# Weights: +3 brain, +2 recycle, +2 >3 comments, +3 thread depth >3, -2 x
ALPHA = 0.2  # EMA smoothing
MIN_WINDOW_HOURS = 48  # Don't count engagement until 48h after post


@dataclass
class SourceEngagement:
    source_id: str
    post_count: int = 0
    total_engagement_score: float = 0.0
    updated_at: Optional[datetime] = None

    @property
    def average_score(self) -> float:
        if self.post_count == 0:
            return 1.0
        return self.total_engagement_score / self.post_count

    def weight_factor(self) -> float:
        """Multiplier for scoring: 0.8-1.2 based on performance."""
        avg = self.average_score
        if avg <= 0:
            return 0.8
        if avg >= 10:
            return 1.2
        return 0.8 + (avg / 10.0) * 0.4


@dataclass
class DomainEngagement:
    domain: str
    post_count: int = 0
    total_engagement_score: float = 0.0
    updated_at: Optional[datetime] = None

    @property
    def average_score(self) -> float:
        if self.post_count == 0:
            return 1.0
        return self.total_engagement_score / self.post_count

    def weight_factor(self) -> float:
        return 0.8 + (self.average_score / 10.0) * 0.4 if self.post_count else 1.0


class EngagementStore:
    """Stores per-source and per-domain engagement; provides weight factors."""

    def __init__(self) -> None:
        self._sources: Dict[str, SourceEngagement] = {}
        self._domains: Dict[str, DomainEngagement] = {}

    def record_post_engagement(
        self,
        source_id: str,
        domain: str,
        engagement_score: float,
        posted_at: Optional[datetime] = None,
    ) -> None:
        now = datetime.utcnow()
        if posted_at and (now - posted_at).total_seconds() < MIN_WINDOW_HOURS * 3600:
            return  # Skip if too soon
        if source_id not in self._sources:
            self._sources[source_id] = SourceEngagement(source_id=source_id)
        s = self._sources[source_id]
        s.post_count += 1
        s.total_engagement_score = (1 - ALPHA) * s.total_engagement_score + ALPHA * engagement_score
        s.updated_at = now

        if domain not in self._domains:
            self._domains[domain] = DomainEngagement(domain=domain)
        d = self._domains[domain]
        d.post_count += 1
        d.total_engagement_score = (1 - ALPHA) * d.total_engagement_score + ALPHA * engagement_score
        d.updated_at = now

    def get_source_weight(self, source_id: str) -> float:
        se = self._sources.get(source_id)
        if not se:
            return 1.0
        return se.weight_factor()

    def get_domain_weight(self, domain: str) -> float:
        de = self._domains.get(domain)
        if not de:
            return 1.0
        return de.weight_factor()
