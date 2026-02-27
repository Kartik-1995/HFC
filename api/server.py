"""
FastAPI server: review queue API for the Oscar UI.
Persists queue to JSON file; CORS enabled for frontend.
"""

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Project root
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.review import ReviewQueue, ReviewItem, ReviewStatus, log_review_action, ReviewFeedbackStore
from src.submissions import SubmissionStore
from run_pipeline import post_approved_draft

app = FastAPI(title="HFC Research Intelligence — Review API")

_cors_origins = os.environ.get("CORS_ORIGINS", "").strip()
if _cors_origins:
    _origins = [o.strip() for o in _cors_origins.split(",") if o.strip()]
else:
    _origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

QUEUE_PATH = os.environ.get("HFC_QUEUE_PATH", str(ROOT / "data" / "review_queue.json"))
CANDIDATES_PATH = os.environ.get("HFC_CANDIDATES_PATH", str(ROOT / "data" / "candidates.json"))
SUBMISSIONS_PATH = os.environ.get("HFC_SUBMISSIONS_PATH", str(ROOT / "data" / "submissions.json"))


def _submission_store() -> SubmissionStore:
    return SubmissionStore(path=SUBMISSIONS_PATH)


def _dedupe_doubled(s: str) -> str:
    """If s is exactly two copies of the same string (feed bug), return one copy."""
    if not s or len(s) < 2:
        return s
    half = len(s) // 2
    if len(s) % 2 == 0 and s[:half] == s[half:]:
        return s[:half]
    return s


def _load_candidates() -> list:
    """Load all candidates from file (with dedupe). No date filter."""
    if os.path.isfile(CANDIDATES_PATH):
        with open(CANDIDATES_PATH, "r") as f:
            raw = json.load(f)
        for c in raw:
            if c.get("url"):
                c["url"] = _dedupe_doubled(c["url"])
            if c.get("title"):
                c["title"] = _dedupe_doubled(c["title"])
            if c.get("content_id"):
                c["content_id"] = _dedupe_doubled(c["content_id"])
        return raw
    return []


def _parse_published_utc(c: dict):
    pub_str = c.get("published_at")
    if not pub_str:
        return None
    try:
        pub = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
        if pub.tzinfo is not None:
            return pub.astimezone(timezone.utc)
        return pub.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None


def _filter_candidates_by_date(
    candidates: list,
    published_filter: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> list:
    """Filter candidates by published_filter: today, yesterday, this_week, custom."""
    now = datetime.now(tz=timezone.utc)
    result = []
    for c in candidates:
        pub_utc = _parse_published_utc(c)
        if pub_utc is None:
            continue
        pub_date = pub_utc.date()

        if published_filter == "today":
            today = now.date()
            if pub_date == today:
                result.append(c)
        elif published_filter == "yesterday":
            yesterday = (now - timedelta(days=1)).date()
            if pub_date == yesterday:
                result.append(c)
        elif published_filter == "this_week":
            cutoff = (now - timedelta(days=7)).date()
            if pub_date >= cutoff:
                result.append(c)
        elif published_filter == "custom" and start_date and end_date:
            try:
                start = datetime.fromisoformat(start_date).date()
                end = datetime.fromisoformat(end_date).date()
                if start <= pub_date <= end:
                    result.append(c)
            except (ValueError, TypeError):
                continue
        else:
            # default: this_week
            cutoff = (now - timedelta(days=7)).date()
            if pub_date >= cutoff:
                result.append(c)
    return result


def _save_candidates(candidates: list) -> None:
    _ensure_data_dir()
    with open(CANDIDATES_PATH, "w") as f:
        json.dump(candidates, f, indent=2)


def _get_candidate(content_id: str):
    """Find candidate by content_id. Fallback: if content_id is a URL (or duplicated URL), match by url."""
    candidates = _load_candidates()
    for c in candidates:
        if c.get("content_id") == content_id:
            return c
    # Path param may be a URL when RSS used guid/link as id; or duplicated URL from client
    if content_id and ("http://" in content_id or "https://" in content_id):
        for c in candidates:
            if c.get("url") == content_id:
                return c
        # Doubled URL: "urlurl" -> try first half
        if len(content_id) % 2 == 0:
            half = content_id[: len(content_id) // 2]
            if half == content_id[len(content_id) // 2 :]:
                for c in candidates:
                    if c.get("url") == half:
                        return c
    return None


def _ensure_data_dir():
    os.makedirs(os.path.dirname(QUEUE_PATH), exist_ok=True)


def _review_feedback_store() -> ReviewFeedbackStore:
    return ReviewFeedbackStore()


def _load_queue() -> ReviewQueue:
    q = ReviewQueue()
    if os.path.isfile(QUEUE_PATH):
        with open(QUEUE_PATH, "r") as f:
            q.load(json.load(f))
    return q


def _save_queue(q: ReviewQueue) -> None:
    _ensure_data_dir()
    with open(QUEUE_PATH, "w") as f:
        json.dump(q.save(), f, indent=2)


class RejectBody(BaseModel):
    reason: str = ""


class EditBody(BaseModel):
    edited_text: str


class ContentIdBody(BaseModel):
    content_id: str


class SubmitArticleBody(BaseModel):
    url: str
    why_interesting: str = ""


@app.get("/api/review/pending")
def get_pending():
    q = _load_queue()
    return [i.to_dict() for i in q.pending()]


@app.get("/api/review/rejection-log")
def get_rejection_log():
    q = _load_queue()
    return q.get_rejection_log()


@app.post("/api/review/approve/{content_id}")
def approve(content_id: str):
    q = _load_queue()
    item = q.approve(content_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found or not pending")
    _save_queue(q)
    # Log and update filtering weights (domain only; review queue has no source_id)
    log_review_action("approved", content_id=content_id, domain=item.domain, url=item.url, title=item.draft_header)
    _review_feedback_store().record_approval(source_id=None, domain=item.domain)
    # Optionally post to Slack
    meta = post_approved_draft(q, content_id)
    return {"status": "approved", "posted_to_slack": meta is not None, "item": item.to_dict()}


@app.post("/api/review/reject/{content_id}")
def reject(content_id: str, body: RejectBody = RejectBody()):
    q = _load_queue()
    item = q.reject(content_id, body.reason)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found or not pending")
    _save_queue(q)
    log_review_action("rejected", content_id=content_id, domain=item.domain, url=item.url, title=item.draft_header, rejection_reason=body.reason or None)
    _review_feedback_store().record_rejection(source_id=None, domain=item.domain)
    return {"status": "rejected", "item": item.to_dict()}


@app.post("/api/review/edit/{content_id}")
def edit(content_id: str, body: EditBody):
    q = _load_queue()
    item = q.edit(content_id, body.edited_text)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found or not pending")
    _save_queue(q)
    return {"status": "edited", "item": item.to_dict()}


@app.post("/api/submit-article")
def submit_article(body: SubmitArticleBody):
    """Submit a link and why it's interesting. Feeds into the recommendation pipeline."""
    store = _submission_store()
    submission = store.add(body.url, body.why_interesting, fetch_metadata=True)
    return {"status": "submitted", "submission": submission.to_dict()}


@app.get("/api/submissions")
def get_submissions(limit: int = 50):
    """List recent user submissions (pending and posted)."""
    store = _submission_store()
    return [s.to_dict() for s in store.list_all(limit=limit)]


@app.post("/api/pipeline/run")
def run_pipeline():
    """Source articles: ingest + score. Returns list of candidates (no generation). Stores list for approve/reject and generate-slack-post. Shows top 10."""
    from run_pipeline import run_pipeline_candidates
    result = run_pipeline_candidates(max_candidates=10)
    candidates = result.get("candidates", [])
    if candidates:
        _save_candidates(candidates)
    return {
        "ingested_count": result.get("ingested_count", 0),
        "scored_count": result.get("scored_count", 0),
        "candidates": candidates,
    }


@app.get("/api/candidates")
def get_candidates(
    published_filter: str = "this_week",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """Return candidate list, filtered by published date. If no articles match the date, fall back to this_week."""
    try:
        raw = _load_candidates()
        key = (published_filter or "").strip().lower() or "this_week"
        filtered = _filter_candidates_by_date(raw, key, start_date, end_date)
        fallback_used = False
        fallback_message = None
        if not filtered and key != "this_week":
            filtered = _filter_candidates_by_date(raw, "this_week", None, None)
            if filtered:
                fallback_used = True
                fallback_message = "No articles for this date. Showing articles from the last 7 days instead."
        return {
            "candidates": filtered,
            "fallback_used": fallback_used,
            "fallback_message": fallback_message,
        }
    except Exception:
        return {"candidates": [], "fallback_used": False, "fallback_message": None}


@app.post("/api/candidates/approve/{content_id}")
def approve_candidate(content_id: str):
    candidates = _load_candidates()
    for c in candidates:
        if c.get("content_id") == content_id:
            c["status"] = "approved"
            _save_candidates(candidates)
            log_review_action("approved", content_id=content_id, domain=c.get("domain", ""), url=c.get("url", ""), source_id=c.get("source_id"), title=c.get("title"), scores=c.get("scores"))
            _review_feedback_store().record_approval(source_id=c.get("source_id"), domain=c.get("domain"))
            if c.get("source_id") == "user_submitted":
                _submission_store().mark_posted(content_id)
            return {"status": "approved", "content_id": content_id}
    raise HTTPException(status_code=404, detail="Candidate not found")


@app.post("/api/candidates/reject/{content_id}")
def reject_candidate(content_id: str, body: RejectBody = RejectBody()):
    candidates = _load_candidates()
    for c in candidates:
        if c.get("content_id") == content_id:
            c["status"] = "rejected"
            c["rejection_reason"] = body.reason
            _save_candidates(candidates)
            log_review_action("rejected", content_id=content_id, domain=c.get("domain", ""), url=c.get("url", ""), source_id=c.get("source_id"), title=c.get("title"), scores=c.get("scores"), rejection_reason=body.reason or None)
            _review_feedback_store().record_rejection(source_id=c.get("source_id"), domain=c.get("domain"))
            if c.get("source_id") == "user_submitted":
                _submission_store().mark_rejected(content_id)
            return {"status": "rejected", "content_id": content_id}
    raise HTTPException(status_code=404, detail="Candidate not found")


@app.post("/api/generate-slack-post/{content_id}")
def generate_slack_post_path(content_id: str):
    """Legacy: content_id in path. Prefer POST body when content_id may contain slashes (e.g. URL)."""
    return _generate_slack_post_impl(content_id)


@app.post("/api/generate-slack-post")
def generate_slack_post_body(body: ContentIdBody):
    """Generate Slack post; content_id in body (avoids path issues when content_id is a URL)."""
    return _generate_slack_post_impl(body.content_id)


def _generate_slack_post_impl(content_id: str):
    """Generate Slack post content for a candidate. Returns draft for copy-paste; optionally add to review queue for Post to Slack."""
    from run_pipeline import run_pipeline
    from src.generation import generate
    cand = _get_candidate(content_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found")
    cid = _dedupe_doubled(cand.get("content_id") or content_id)
    post = generate(
        cand["title"],
        cand["summary"],
        cand["url"],
        cand["domain"],
        style_examples=None,
    )
    # Clean link URL (already deduped when loading)
    link_url = cand.get("url") or ""
    # Short metadata slug for footer when cid is a long URL (readability)
    if cid and (cid.startswith("http://") or cid.startswith("https://")):
        import hashlib
        meta_slug = hashlib.sha256(cid.encode()).hexdigest()[:12]
    else:
        meta_slug = cid
    full_text = (
        f"{post.category_tag} *{post.header}*\n\n"
        f"{post.core_summary}\n\n"
        f"_Tension:_ {post.tension_framing}\n\n"
        f"→ {post.sharp_prompt}\n\n"
        f"<{link_url}|Read more>\n"
        f"_hfc:{meta_slug}_"
    )
    return {
        "content_id": cid,
        "draft": {
            "header": post.header,
            "core_summary": post.core_summary,
            "tension_framing": post.tension_framing,
            "sharp_prompt": post.sharp_prompt,
            "category_tag": post.category_tag,
        },
        "full_text": full_text,
    }


@app.post("/api/post-to-slack/{content_id}")
def post_to_slack_path(content_id: str):
    """Legacy: content_id in path. Prefer POST body when content_id may contain slashes."""
    return _post_to_slack_impl(content_id)


@app.post("/api/post-to-slack")
def post_to_slack_body(body: ContentIdBody):
    """Post to Slack; content_id in body (avoids path issues when content_id is a URL)."""
    return _post_to_slack_impl(body.content_id)


def _post_to_slack_impl(content_id: str):
    """Generate draft, add to review queue, approve, and post to Slack."""
    from run_pipeline import run_pipeline
    from src.generation import generate
    cand = _get_candidate(content_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found")
    cid = cand.get("content_id") or content_id
    post = generate(cand["title"], cand["summary"], cand["url"], cand["domain"], style_examples=None)
    review_item = ReviewItem.from_generated(cid, cand["domain"], cand["url"], post)
    q = _load_queue()
    q.enqueue(review_item)
    q.approve(cid)
    _save_queue(q)
    meta = post_approved_draft(q, cid)
    if cand.get("source_id") == "user_submitted":
        _submission_store().mark_posted(cid)
    return {"status": "posted", "content_id": cid, "posted_to_slack": meta is not None}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
