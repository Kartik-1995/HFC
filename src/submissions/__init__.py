"""
User-submitted article links and "why interesting" feedback.
Feeds into the pipeline as candidates and strengthens the recommendation loop.
See logic in docs/PRD.md and engagement_weighting_logic.md.
"""

from .store import Submission, SubmissionStore, fetch_url_metadata
from .content import submission_to_content_item

__all__ = [
    "Submission",
    "SubmissionStore",
    "fetch_url_metadata",
    "submission_to_content_item",
]
