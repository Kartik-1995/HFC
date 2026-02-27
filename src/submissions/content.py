"""
Convert a Submission into a ContentItem for scoring and pipeline merge.
"""

from ..ingestion.content import ContentItem
from .store import Submission


def submission_to_content_item(s: Submission) -> ContentItem:
    """Build a ContentItem from a user submission so it can be scored and selected."""
    return ContentItem(
        id=s.id,
        title=s.title or s.url,
        summary=s.summary or s.why_interesting[:2000],
        url=s.url,
        source_id="user_submitted",
        domain=s.domain or "General",
        publication_type="user_submitted",
        topic_keywords=["user_submitted", s.domain or "General"],
        published_at=None,
        raw={"why_interesting": s.why_interesting, "submitted_at": s.submitted_at},
    )
