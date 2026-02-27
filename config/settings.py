"""
Config: thresholds and cadence. All values documented in /logic.
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    # Scoring (see logic/scoring_rationale.md)
    min_weighted_total: float = 12.0
    min_cross_domain: int = 1
    quality_throttle_total: float = 14.0  # Skip slot if best candidate below this

    # Rotation (see logic/domain_rotation_logic.md)
    max_consecutive_same_domain: int = 2

    # Cadence (see docs/PRD.md)
    max_research_posts_per_week: int = 3
    max_opportunity_posts_per_week: int = 1

    # Slack (secrets from env)
    slack_token: Optional[str] = None
    slack_channel: Optional[str] = None

    # Ingestion
    arxiv_max_per_source: int = 30
    linkedin_max_per_source: int = 20
    twitter_max_per_source: int = 15

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            min_weighted_total=float(os.environ.get("HFC_MIN_WEIGHTED_TOTAL", "12.0")),
            min_cross_domain=int(os.environ.get("HFC_MIN_CROSS_DOMAIN", "1")),
            quality_throttle_total=float(os.environ.get("HFC_QUALITY_THROTTLE", "14.0")),
            max_consecutive_same_domain=int(os.environ.get("HFC_MAX_CONSECUTIVE_DOMAIN", "2")),
            max_research_posts_per_week=int(os.environ.get("HFC_MAX_RESEARCH_POSTS_WEEK", "3")),
            max_opportunity_posts_per_week=int(os.environ.get("HFC_MAX_OPPORTUNITY_POSTS_WEEK", "1")),
            slack_token=os.environ.get("SLACK_BOT_TOKEN"),
            slack_channel=os.environ.get("SLACK_CHANNEL_ID"),
            arxiv_max_per_source=int(os.environ.get("HFC_ARXIV_MAX_PER_SOURCE", "30")),
            linkedin_max_per_source=int(os.environ.get("HFC_LINKEDIN_MAX_PER_SOURCE", "20")),
            twitter_max_per_source=int(os.environ.get("HFC_TWITTER_MAX_PER_SOURCE", "15")),
        )
