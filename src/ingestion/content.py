"""
Normalized content item produced by ingestion.
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class ContentItem:
    """Single piece of content from a registered source."""

    id: str
    title: str
    summary: str
    url: str
    source_id: str
    domain: str
    publication_type: str
    topic_keywords: list
    published_at: Optional[datetime] = None
    raw: Optional[dict] = None
    image_url: Optional[str] = None

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, ContentItem):
            return False
        return self.id == other.id
