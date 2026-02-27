"""
Submission store: persist user-submitted links and "why interesting" to JSON.
"""

import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .metadata import fetch_url_metadata, domain_from_url


@dataclass
class Submission:
    """A user-submitted article link with optional metadata."""

    id: str
    url: str
    why_interesting: str
    submitted_at: str  # ISO datetime
    title: Optional[str] = None
    summary: Optional[str] = None
    domain: Optional[str] = None
    status: str = "pending"  # pending | posted | rejected

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "url": self.url,
            "why_interesting": self.why_interesting,
            "submitted_at": self.submitted_at,
            "title": self.title,
            "summary": self.summary,
            "domain": self.domain,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Submission":
        return cls(
            id=d["id"],
            url=d["url"],
            why_interesting=d["why_interesting"],
            submitted_at=d["submitted_at"],
            title=d.get("title"),
            summary=d.get("summary"),
            domain=d.get("domain"),
            status=d.get("status", "pending"),
        )


def _normalize_url(url: str) -> str:
    try:
        p = __import__("urllib.parse", fromlist=["urlparse"]).urlparse(url.strip())
        return f"{p.scheme}://{p.netloc}{(p.path or '/').rstrip('/') or '/'}"
    except Exception:
        return url.strip()


def _content_id_for_url(url: str) -> str:
    """Stable id for deduplication: same URL -> same id."""
    normalized = _normalize_url(url)
    h = hash(normalized) % (2**32)
    return f"user_submitted_{h:x}"


class SubmissionStore:
    """Load/save submissions to a JSON file."""

    def __init__(self, path: Optional[str] = None) -> None:
        if path is None:
            path = os.environ.get("HFC_SUBMISSIONS_PATH")
        if not path:
            default = Path(__file__).resolve().parent.parent.parent / "data" / "submissions.json"
            path = str(default)
        self.path = path
        self._submissions: Dict[str, Submission] = {}
        self._load()

    def _load(self) -> None:
        if os.path.isfile(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for item in data.get("submissions", []):
                    s = Submission.from_dict(item)
                    self._submissions[s.id] = s
            except Exception:
                self._submissions = {}
        else:
            self._submissions = {}

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        data = {
            "submissions": [s.to_dict() for s in self._submissions.values()],
            "updated_at": datetime.utcnow().isoformat() + "Z",
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def add(self, url: str, why_interesting: str, fetch_metadata: bool = True) -> Submission:
        """
        Add a new submission. Optionally fetch title/description from URL.
        If URL was already submitted (pending), we update why_interesting and metadata.
        """
        url = _normalize_url(url)
        why_interesting = (why_interesting or "").strip() or "No reason given."
        content_id = _content_id_for_url(url)
        now = datetime.utcnow().isoformat() + "Z"
        title, summary = None, None
        domain = domain_from_url(url)
        if fetch_metadata:
            title, summary = fetch_url_metadata(url)
        if not title:
            title = url
        if not summary:
            summary = why_interesting[:1500]
        existing = self._submissions.get(content_id)
        if existing and existing.status == "pending":
            existing.why_interesting = why_interesting
            existing.title = title or existing.title
            existing.summary = summary or existing.summary
            existing.domain = domain or existing.domain
            existing.submitted_at = now
            self._save()
            return existing
        submission = Submission(
            id=content_id,
            url=url,
            why_interesting=why_interesting,
            submitted_at=now,
            title=title,
            summary=summary,
            domain=domain,
            status="pending",
        )
        self._submissions[content_id] = submission
        self._save()
        return submission

    def list_pending(self) -> List[Submission]:
        return [s for s in self._submissions.values() if s.status == "pending"]

    def list_all(self, limit: int = 100) -> List[Submission]:
        all_s = sorted(self._submissions.values(), key=lambda s: s.submitted_at, reverse=True)
        return all_s[:limit]

    def get(self, submission_id: str) -> Optional[Submission]:
        return self._submissions.get(submission_id)

    def mark_posted(self, submission_id: str) -> bool:
        s = self._submissions.get(submission_id)
        if not s:
            return False
        s.status = "posted"
        self._save()
        return True

    def mark_rejected(self, submission_id: str) -> bool:
        s = self._submissions.get(submission_id)
        if not s:
            return False
        s.status = "rejected"
        self._save()
        return True
