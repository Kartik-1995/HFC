"""
Domain rotation: no more than 2 consecutive same-domain posts.
See /logic/domain_rotation_logic.md.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional

MAX_CONSECUTIVE_SAME_DOMAIN = 2
WEEKLY_SOFT_CAP = 2  # optional: deprioritize domain if already 2+ this week


@dataclass
class PostRecord:
    content_id: str
    domain: str
    posted_at: datetime


class RotationState:
    """Tracks recent posts by domain and weekly counts."""

    def __init__(self, max_consecutive: int = MAX_CONSECUTIVE_SAME_DOMAIN) -> None:
        self._recent: List[PostRecord] = []
        self._max_consecutive = max_consecutive

    def add_post(self, content_id: str, domain: str, posted_at: Optional[datetime] = None) -> None:
        posted_at = posted_at or datetime.utcnow()
        self._recent.append(PostRecord(content_id=content_id, domain=domain, posted_at=posted_at))
        # Keep only last N for consecutive check (e.g. 10)
        if len(self._recent) > 10:
            self._recent = self._recent[-10:]

    def last_n_domains(self, n: int = 2) -> List[str]:
        """Last N domains (most recent last)."""
        return [r.domain for r in self._recent[-n:]]

    def would_break_rotation(self, domain: str) -> bool:
        """True if posting this domain would exceed max consecutive same domain."""
        last = self.last_n_domains(self._max_consecutive)
        if len(last) < self._max_consecutive:
            return False
        return all(d == domain for d in last)

    def weekly_count(self, domain: str, since: Optional[datetime] = None) -> int:
        """Count posts in this domain in the last 7 days (or since)."""
        since = since or (datetime.utcnow() - timedelta(days=7))
        return sum(1 for r in self._recent if r.domain == domain and r.posted_at >= since)

    def select_candidate(
        self,
        candidates: List[tuple],  # (content_id, domain, score, ...)
        domain_key: int = 1,
        score_key: int = 2,
        quality_throttle: Optional[float] = None,
    ) -> Optional[tuple]:
        """
        First candidate that passes rotation. Optional: if quality_throttle set,
        skip slot when best passing candidate has score < quality_throttle.
        """
        for c in candidates:
            domain = c[domain_key]
            score = c[score_key] if len(c) > score_key else 0
            if self.would_break_rotation(domain):
                continue
            if quality_throttle is not None and score < quality_throttle:
                continue
            return c
        return None
