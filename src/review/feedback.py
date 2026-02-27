"""
Review feedback: log approve/reject events and use them to improve filtering.
- Logger: structured Python log + optional JSONL file for each approve/reject.
- Store: persistent approval/rejection counts per source and domain; weight factor for scoring.
"""

import json
import logging
import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger("hfc.review")

# Default path for JSONL log and counts (project data dir)
def _default_data_dir() -> Path:
    return Path(__file__).resolve().parent.parent.parent / "data"


def log_review_action(
    action: str,
    content_id: str,
    domain: str,
    url: str = "",
    source_id: Optional[str] = None,
    title: Optional[str] = None,
    scores: Optional[dict] = None,
    rejection_reason: Optional[str] = None,
    jsonl_path: Optional[str] = None,
) -> None:
    """
    Log when a post is approved or rejected. Writes to Python logger and optionally
    appends a JSON line to a file for audit and analysis.
    """
    ts = datetime.utcnow().isoformat() + "Z"
    payload = {
        "action": action,
        "content_id": content_id,
        "domain": domain,
        "url": url,
        "source_id": source_id,
        "title": title,
        "scores": scores,
        "rejection_reason": rejection_reason,
        "at": ts,
    }
    # Remove None values for cleaner JSONL
    payload = {k: v for k, v in payload.items() if v is not None}

    logger.info(
        "review %s content_id=%s domain=%s source_id=%s reason=%s",
        action,
        content_id,
        domain,
        source_id or "",
        rejection_reason or "",
        extra=payload,
    )

    path = jsonl_path or os.environ.get("HFC_REVIEW_FEEDBACK_JSONL", str(_default_data_dir() / "review_feedback.jsonl"))
    if not path:
        return
    try:
        parent = Path(path).parent
        parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception as e:
        logger.warning("Could not write review feedback JSONL: %s", e)


class ReviewFeedbackStore:
    """
    Persistent counts of approvals and rejections per source_id and domain.
    Used to compute a weight factor for scoring: sources/domains with higher
    approval rates get a slight boost; low approval rates get a slight penalty.
    """

    def __init__(self, path: Optional[str] = None) -> None:
        self._path = path or os.environ.get("HFC_REVIEW_FEEDBACK_COUNTS", str(_default_data_dir() / "review_feedback_counts.json"))
        self._sources: Dict[str, Dict[str, int]] = {}  # source_id -> { approvals, rejections }
        self._domains: Dict[str, Dict[str, int]] = {}
        self._load()

    def _load(self) -> None:
        if not self._path or not os.path.isfile(self._path):
            return
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._sources = data.get("sources") or {}
            self._domains = data.get("domains") or {}
        except Exception as e:
            logger.warning("Could not load review feedback counts: %s", e)

    def _save(self) -> None:
        if not self._path:
            return
        try:
            parent = Path(self._path).parent
            parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "w", encoding="utf-8") as f:
                json.dump({"sources": self._sources, "domains": self._domains}, f, indent=2)
        except Exception as e:
            logger.warning("Could not save review feedback counts: %s", e)

    def record_approval(self, source_id: Optional[str] = None, domain: Optional[str] = None) -> None:
        if source_id:
            if source_id not in self._sources:
                self._sources[source_id] = {"approvals": 0, "rejections": 0}
            self._sources[source_id]["approvals"] = self._sources[source_id].get("approvals", 0) + 1
        if domain:
            if domain not in self._domains:
                self._domains[domain] = {"approvals": 0, "rejections": 0}
            self._domains[domain]["approvals"] = self._domains[domain].get("approvals", 0) + 1
        self._save()

    def record_rejection(self, source_id: Optional[str] = None, domain: Optional[str] = None) -> None:
        if source_id:
            if source_id not in self._sources:
                self._sources[source_id] = {"approvals": 0, "rejections": 0}
            self._sources[source_id]["rejections"] = self._sources[source_id].get("rejections", 0) + 1
        if domain:
            if domain not in self._domains:
                self._domains[domain] = {"approvals": 0, "rejections": 0}
            self._domains[domain]["rejections"] = self._domains[domain].get("rejections", 0) + 1
        self._save()

    def _approval_rate(self, approvals: int, rejections: int) -> Optional[float]:
        total = approvals + rejections
        if total == 0:
            return None
        return approvals / total

    def get_source_weight_factor(self, source_id: str) -> float:
        """
        Multiplier for scoring (0.9--1.1) from approval rate. No data => 1.0.
        """
        data = self._sources.get(source_id)
        if not data:
            return 1.0
        rate = self._approval_rate(data.get("approvals", 0), data.get("rejections", 0))
        if rate is None:
            return 1.0
        return 0.9 + 0.2 * rate

    def get_domain_weight_factor(self, domain: str) -> float:
        data = self._domains.get(domain)
        if not data:
            return 1.0
        rate = self._approval_rate(data.get("approvals", 0), data.get("rejections", 0))
        if rate is None:
            return 1.0
        return 0.9 + 0.2 * rate
