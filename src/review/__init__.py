"""
Review system: draft queue, Oscar approve / edit / reject.
Rejections logged. Approve/reject feedback improves filtering (source/domain weights).
"""

from .feedback import log_review_action, ReviewFeedbackStore

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, List, Any


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EDITED = "edited"


@dataclass
class ReviewItem:
    content_id: str
    domain: str
    url: str
    draft_header: str
    draft_summary: str
    draft_tension: str
    draft_prompt: str
    category_tag: str
    status: ReviewStatus = ReviewStatus.PENDING
    created_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    edited_text: Optional[str] = None  # If EDITED, final text to post

    @classmethod
    def from_generated(cls, content_id: str, domain: str, url: str, post) -> "ReviewItem":
        return cls(
            content_id=content_id,
            domain=domain,
            url=url,
            draft_header=post.header,
            draft_summary=post.core_summary,
            draft_tension=post.tension_framing,
            draft_prompt=post.sharp_prompt,
            category_tag=post.category_tag,
            status=ReviewStatus.PENDING,
            created_at=datetime.utcnow(),
        )

    def to_dict(self) -> dict:
        return {
            "content_id": self.content_id,
            "domain": self.domain,
            "url": self.url,
            "draft_header": self.draft_header,
            "draft_summary": self.draft_summary,
            "draft_tension": self.draft_tension,
            "draft_prompt": self.draft_prompt,
            "category_tag": self.category_tag,
            "status": self.status.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "rejection_reason": self.rejection_reason,
            "edited_text": self.edited_text,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ReviewItem":
        created = d.get("created_at")
        reviewed = d.get("reviewed_at")
        return cls(
            content_id=d["content_id"],
            domain=d["domain"],
            url=d["url"],
            draft_header=d["draft_header"],
            draft_summary=d["draft_summary"],
            draft_tension=d["draft_tension"],
            draft_prompt=d["draft_prompt"],
            category_tag=d["category_tag"],
            status=ReviewStatus(d.get("status", "pending")),
            created_at=datetime.fromisoformat(created.replace("Z", "+00:00")) if created else None,
            reviewed_at=datetime.fromisoformat(reviewed.replace("Z", "+00:00")) if reviewed else None,
            rejection_reason=d.get("rejection_reason"),
            edited_text=d.get("edited_text"),
        )

    def to_display(self) -> str:
        return (
            f"#{self.content_id} [{self.category_tag}]\n"
            f"Header: {self.draft_header}\n"
            f"Summary: {self.draft_summary}\n"
            f"Tension: {self.draft_tension}\n"
            f"Prompt: {self.draft_prompt}\n"
            f"URL: {self.url}"
        )


class ReviewQueue:
    """In-memory review queue; can be backed by DB later."""

    def __init__(self) -> None:
        self._items: List[ReviewItem] = []
        self._rejection_log: List[dict] = []

    def enqueue(self, item: ReviewItem) -> None:
        self._items.append(item)

    def pending(self) -> List[ReviewItem]:
        return [i for i in self._items if i.status == ReviewStatus.PENDING]

    def approve(self, content_id: str) -> Optional[ReviewItem]:
        for i in self._items:
            if i.content_id == content_id and i.status == ReviewStatus.PENDING:
                i.status = ReviewStatus.APPROVED
                i.reviewed_at = datetime.utcnow()
                return i
        return None

    def reject(self, content_id: str, reason: str = "") -> Optional[ReviewItem]:
        for i in self._items:
            if i.content_id == content_id and i.status == ReviewStatus.PENDING:
                i.status = ReviewStatus.REJECTED
                i.reviewed_at = datetime.utcnow()
                i.rejection_reason = reason
                self._rejection_log.append({
                    "content_id": content_id,
                    "reason": reason,
                    "at": i.reviewed_at.isoformat(),
                })
                return i
        return None

    def edit(self, content_id: str, edited_text: str) -> Optional[ReviewItem]:
        for i in self._items:
            if i.content_id == content_id and i.status == ReviewStatus.PENDING:
                i.status = ReviewStatus.EDITED
                i.reviewed_at = datetime.utcnow()
                i.edited_text = edited_text
                return i
        return None

    def get_rejection_log(self) -> List[dict]:
        return list(self._rejection_log)

    def get(self, content_id: str) -> Optional[ReviewItem]:
        for i in self._items:
            if i.content_id == content_id:
                return i
        return None

    def load(self, data: dict) -> None:
        """Load from dict: { items: [...], rejection_log: [...] }."""
        self._items = [ReviewItem.from_dict(i) for i in data.get("items", [])]
        self._rejection_log = list(data.get("rejection_log", []))

    def save(self) -> dict:
        """Return dict for JSON persistence."""
        return {
            "items": [i.to_dict() for i in self._items],
            "rejection_log": self._rejection_log,
        }
