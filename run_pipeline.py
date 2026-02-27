"""
Main pipeline: ingest → score → rotation → generate → review queue.
Oscar approves → Slack post. Engagement loop runs separately (e.g. daily).
"""

import sys
import os
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional

# Add project root for imports
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)

from src.ingestion import ingest_from_registry, ContentItem, default_registry
from src.scoring import passes_threshold, rejection_reason, MIN_WEIGHTED_TOTAL, MIN_CROSS_DOMAIN, QUALITY_THROTTLE_TOTAL
from src.scoring.scorer import score_item
from src.submissions import SubmissionStore, submission_to_content_item
from src.submissions.metadata import fetch_og_image
from src.rotation import RotationState, MAX_CONSECUTIVE_SAME_DOMAIN
from src.generation import generate
from src.review import ReviewQueue, ReviewItem, ReviewStatus, ReviewFeedbackStore
from src.slack import SlackClient, format_post, PostMetadata
from src.engagement import EngagementStore
from config.settings import Config


def _published_within_days(item, days: int = 7) -> bool:
    """True if item has published_at within the last `days` days (UTC)."""
    pub = getattr(item, "published_at", None)
    if pub is None:
        return False
    if pub.tzinfo:
        now = datetime.now(tz=timezone.utc)
        pub_utc = pub.astimezone(timezone.utc)
    else:
        now = datetime.utcnow()
        pub_utc = pub
    cutoff = now - timedelta(days=days)
    return pub_utc >= cutoff


def _why_interesting(scores, url: Optional[str] = None, summary: Optional[str] = None) -> str:
    """Short human-readable reason why this item made the list. Uses clear definitions for each dimension.
    When url/summary match 'interesting article' patterns, appends tags (e.g. benchmark/SoTA, ethics/policy)."""
    parts = []
    if scores.rigor >= 3.5:
        parts.append(f"strong rigor — clear methods, evidence & limitations ({scores.rigor:.1f}/5)")
    if scores.cross_domain >= 3:
        parts.append(f"cross-domain potential — sparks interest outside its field ({scores.cross_domain:.1f}/5)")
    if scores.discussion_trigger >= 3:
        parts.append(f"discussion trigger — likely to generate substantive replies ({scores.discussion_trigger:.1f}/5)")
    if scores.novelty >= 3:
        parts.append(f"novelty — new approach or first-of-kind ({scores.novelty:.1f}/5)")
    if not parts:
        parts.append(f"weighted score {scores.weighted_total:.1f}")
    base = "; ".join(parts)
    # Append pattern tags from interesting_article_patterns (nature, scale, benchmarks, ethics)
    tags = []
    url_lower = (url or "").lower()
    summary_lower = (summary or "").lower()
    if "nature.com" in url_lower:
        tags.append("peer-reviewed")
    if "scale.com" in url_lower:
        tags.append("company research/benchmark")
    if any(w in summary_lower for w in ("benchmark", "sota", "state of the art", "outperforms", "leaderboard")):
        tags.append("benchmark/SoTA")
    if any(w in summary_lower for w in ("ethical", "safety", "policy", "moral", "roadmap", "sensitive context")):
        tags.append("ethics/policy")
    if tags:
        base += " [" + ", ".join(tags) + "]"
    return base


def _write_sourcing_log(
    items: List[ContentItem],
    scored: List[tuple],
    log_path: Optional[str] = None,
) -> None:
    """
    Write a sourcing log: initial scraped articles, then accepted/rejected by interesting score with reasons.
    scored: list of (item, scores, weighted_total, passes).
    """
    if log_path is None:
        project_root = os.path.dirname(os.path.abspath(__file__))
        log_path = os.environ.get("HFC_SOURCING_LOG_PATH", os.path.join(project_root, "data", "sourcing_log.json"))
    reg = default_registry()
    source_list = reg.list_sources_for_doc()
    ingested = []
    for item in items:
        src = reg.get(item.source_id)
        source_name = src.name if src else (item.source_id if item.source_id != "user_submitted" else "User submitted")
        ingested.append({
            "id": item.id,
            "title": item.title,
            "url": item.url,
            "source_id": item.source_id,
            "source_name": source_name,
        })
    accepted = []
    rejected = []
    for item, scores, total, passes in scored:
        base = {
            "id": item.id,
            "title": item.title,
            "url": item.url,
            "source_id": item.source_id,
            "weighted_total": round(total, 1),
            "scores": scores.to_dict(),
        }
        if passes:
            accepted.append({
                **base,
                "why_accepted": _why_interesting(scores, url=item.url, summary=item.summary),
            })
        else:
            rejected.append({
                **base,
                "why_rejected": rejection_reason(total, scores.cross_domain, MIN_WEIGHTED_TOTAL, MIN_CROSS_DOMAIN),
            })
    payload = {
        "run_at": datetime.utcnow().isoformat() + "Z",
        "sources": source_list,
        "ingested": ingested,
        "accepted": accepted,
        "rejected": rejected,
        "summary": {
            "ingested_count": len(ingested),
            "accepted_count": len(accepted),
            "rejected_count": len(rejected),
        },
    }
    log_dir = os.path.dirname(os.path.abspath(log_path))
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def _pick_with_source_cap(scored_list: list, n: int, max_per_source: int = 2) -> list:
    """Pick top n items by score, capping any single source_id at max_per_source."""
    counts: dict = {}
    result = []
    for entry in scored_list:
        sid = entry[0].source_id
        if counts.get(sid, 0) >= max_per_source:
            continue
        result.append(entry)
        counts[sid] = counts.get(sid, 0) + 1
        if len(result) >= n:
            break
    return result


def run_pipeline_candidates(
    config=None,
    engagement_store=None,
    max_candidates=10,
    max_preprint_in_list=4,
    max_per_source=2,
):
    """
    Ingest + score. Return top N articles by score with source diversity:
    - At most max_preprint_in_list from arXiv/preprints (was 5, now 4 to give more room for blogs).
    - Remaining slots filled from blogs/social/podcasts, capped to max_per_source per source_id.
    - Within "others": at least 1 blog, 1 social, 1 podcast when available; rest by score.
    Items below threshold are still included, with above_threshold=False.
    """
    config = config or Config.from_env()
    engagement_store = engagement_store or EngagementStore()
    review_feedback = ReviewFeedbackStore()

    items = ingest_from_registry(
        arxiv_max_per_source=config.arxiv_max_per_source,
        linkedin_max=getattr(config, "linkedin_max_per_source", 20),
        twitter_max=getattr(config, "twitter_max_per_source", 15),
    )
    # Surface per-source ingestion stats to the log
    try:
        from src.ingestion.pipeline import INGESTION_REPORT_PATH
        if os.path.isfile(INGESTION_REPORT_PATH):
            with open(INGESTION_REPORT_PATH) as _f:
                _report = json.load(_f)
            zero = _report.get("zero_item_sources", [])
            logger.info(
                "Ingestion complete: %d total items from %d sources. Zero-item sources: %s",
                _report.get("total_items", 0),
                len(_report.get("sources", {})),
                zero or "none",
            )
    except Exception:
        pass

    # Merge user-submitted articles (pending) into the pool
    try:
        submission_store = SubmissionStore()
        seen_urls = {item.url for item in items}
        for s in submission_store.list_pending():
            if s.url not in seen_urls:
                items.append(submission_to_content_item(s))
                seen_urls.add(s.url)
    except Exception:
        pass

    # Only keep articles published within the last 30 days (pool for date filter: today / yesterday / this week / custom)
    PUBLISHED_WITHIN_DAYS = 30
    items = [i for i in items if _published_within_days(i, PUBLISHED_WITHIN_DAYS)]

    if not items:
        return {"ingested_count": 0, "scored_count": 0, "candidates": []}

    # Score everything; keep all scored items (don't filter by threshold)
    scored = []
    for item in items:
        source_w = engagement_store.get_source_weight(item.source_id) * review_feedback.get_source_weight_factor(item.source_id)
        domain_w = engagement_store.get_domain_weight(item.domain) * review_feedback.get_domain_weight_factor(item.domain)
        scores, passes = score_item(
            item.title, item.summary, item.domain, item.publication_type, item.topic_keywords,
            source_weight=source_w, domain_weight=domain_w, raw=item.raw, url=item.url,
        )
        scored.append((item, scores, scores.weighted_total, passes))

    scored.sort(key=lambda x: x[2], reverse=True)
    _write_sourcing_log(items, scored)

    # --- Diversity selection ---
    # 1. Preprints (arXiv): capped at max_preprint_in_list, with per-source cap
    preprints = [t for t in scored if t[0].publication_type == "preprint"]
    n_pre = min(max_preprint_in_list, len(preprints))
    selected_pre = _pick_with_source_cap(preprints, n_pre, max_per_source=max_per_source)

    # 2. Others: blogs, social, podcasts — stratified so at least one from each type when available
    others = [t for t in scored if t[0].publication_type != "preprint"]
    blogs = [t for t in others if t[0].publication_type == "blog"]
    social = [t for t in others if t[0].publication_type == "social"]
    podcasts = [t for t in others if t[0].publication_type == "podcast"]
    rest = [t for t in others if t[0].publication_type not in ("blog", "social", "podcast")]

    n_other = max_candidates - len(selected_pre)

    # Reserve 1 slot per type (blog, social, podcast) if available, then fill remainder by score
    guaranteed: list = []
    seen_in_guaranteed: set = set()
    for type_list in (blogs, social, podcasts):
        best = next((t for t in type_list if t[0].id not in seen_in_guaranteed), None)
        if best:
            guaranteed.append(best)
            seen_in_guaranteed.add(best[0].id)

    # Fill remaining "other" slots from all others (excluding already guaranteed), with per-source cap
    remaining_pool = [t for t in others if t[0].id not in seen_in_guaranteed]
    n_fill = max(0, n_other - len(guaranteed))
    fill = _pick_with_source_cap(remaining_pool, n_fill, max_per_source=max_per_source)

    selected_other = (guaranteed + fill)[:n_other]

    mixed = selected_pre + selected_other
    mixed.sort(key=lambda x: x[2], reverse=True)
    selected = mixed[:max_candidates]

    logger.info(
        "Candidate selection: %d preprints, %d blogs/social/podcasts (from %d others pool). "
        "Guaranteed types: %s.",
        len(selected_pre),
        len(selected_other),
        len(others),
        ", ".join(t[0].publication_type for t in guaranteed) or "none",
    )

    candidates = []
    reg = default_registry()
    for item, scores, total, above_threshold in selected:
        user_why = (item.raw or {}).get("why_interesting") if getattr(item, "raw", None) else None
        src = reg.get(item.source_id)
        source_name = src.name if src else (item.source_id if item.source_id != "user_submitted" else "User submitted")
        image_url = getattr(item, "image_url", None)
        if not image_url and item.url:
            image_url = fetch_og_image(item.url)
        candidates.append({
            "content_id": item.id,
            "title": item.title,
            "summary": item.summary,
            "url": item.url,
            "domain": item.domain,
            "source_id": item.source_id,
            "source_name": source_name,
            "publication_type": item.publication_type,
            "published_at": item.published_at.isoformat() if getattr(item, "published_at", None) else None,
            "image_url": image_url,
            "scores": scores.to_dict(),
            "why_interesting": _why_interesting(scores, url=item.url, summary=item.summary),
            "user_why_interesting": user_why,
            "status": "pending",
            "above_threshold": above_threshold,
        })
    return {
        "ingested_count": len(items),
        "scored_count": len(scored),
        "candidates": candidates,
    }


def run_pipeline(
    config: Optional[Config] = None,
    rotation_state: Optional[RotationState] = None,
    review_queue: Optional[ReviewQueue] = None,
    engagement_store: Optional[EngagementStore] = None,
    max_candidates: int = 1,
) -> dict:
    """
    Run full pipeline for one slot (one research post).
    Returns dict with: ingested_count, scored_count, selected, review_enqueued, skipped_reason.
    """
    config = config or Config.from_env()
    rotation_state = rotation_state or RotationState(max_consecutive=config.max_consecutive_same_domain)
    review_queue = review_queue or ReviewQueue()
    engagement_store = engagement_store or EngagementStore()
    review_feedback = ReviewFeedbackStore()

    # 1. Ingest
    items: List[ContentItem] = ingest_from_registry(arxiv_max_per_source=config.arxiv_max_per_source)
    if not items:
        return {"ingested_count": 0, "scored_count": 0, "selected": None, "review_enqueued": False, "skipped_reason": "no_content"}

    # 2. Score and filter
    scored: List[tuple] = []  # (item, scores, weighted_total)
    for item in items:
        source_w = engagement_store.get_source_weight(item.source_id) * review_feedback.get_source_weight_factor(item.source_id)
        domain_w = engagement_store.get_domain_weight(item.domain) * review_feedback.get_domain_weight_factor(item.domain)
        scores, passes = score_item(
            item.title,
            item.summary,
            item.domain,
            item.publication_type,
            item.topic_keywords,
            source_weight=source_w,
            domain_weight=domain_w,
            raw=item.raw,
            url=item.url,
        )
        if not passes:
            continue
        scored.append((item, scores, scores.weighted_total))

    if not scored:
        return {"ingested_count": len(items), "scored_count": 0, "selected": None, "review_enqueued": False, "skipped_reason": "below_threshold"}

    # Sort by weighted total desc
    scored.sort(key=lambda x: x[2], reverse=True)

    # 3. Rotation: build candidate list (content_id, domain, score)
    candidates = [(item.id, item.domain, total) for item, _, total in scored]

    selected = rotation_state.select_candidate(
        candidates,
        domain_key=1,
        score_key=2,
        quality_throttle=config.quality_throttle_total,
    )
    if not selected:
        return {"ingested_count": len(items), "scored_count": len(scored), "selected": None, "review_enqueued": False, "skipped_reason": "rotation_or_quality_throttle"}

    content_id, domain, total = selected
    # Get full item
    selected_item = next((item for item, _, _ in scored if item.id == content_id), None)
    if not selected_item:
        return {"ingested_count": len(items), "scored_count": len(scored), "selected": None, "review_enqueued": False, "skipped_reason": "selected_not_found"}

    # 4. Generate
    post = generate(
        selected_item.title,
        selected_item.summary,
        selected_item.url,
        selected_item.domain,
        style_examples=None,
    )

    # 5. Enqueue for review
    review_item = ReviewItem.from_generated(selected_item.id, selected_item.domain, selected_item.url, post)
    review_queue.enqueue(review_item)

    return {
        "ingested_count": len(items),
        "scored_count": len(scored),
        "selected": {"content_id": content_id, "domain": domain, "weighted_total": total},
        "review_enqueued": True,
        "review_item": review_item,
        "skipped_reason": None,
    }


def post_approved_draft(review_queue: ReviewQueue, content_id: str, config: Optional[Config] = None) -> Optional[PostMetadata]:
    """After Oscar approves, post to Slack. Call review_queue.approve(content_id) first."""
    config = config or Config.from_env()
    item = review_queue.get(content_id)
    if not item or item.status not in (ReviewStatus.APPROVED, ReviewStatus.EDITED):
        return None
    # Short slug for footer when content_id is a long URL (readability)
    cid = item.content_id
    if cid and (cid.startswith("http://") or cid.startswith("https://")):
        import hashlib
        meta_slug = hashlib.sha256(cid.encode()).hexdigest()[:12]
    else:
        meta_slug = cid
    text = item.edited_text if item.edited_text else (
        f"{item.category_tag} *{item.draft_header}*\n\n"
        f"{item.draft_summary}\n\n"
        f"_Tension:_ {item.draft_tension}\n\n"
        f"→ {item.draft_prompt}\n\n"
        f"<{item.url}|Read more>\n"
        f"_hfc:{meta_slug}:ts_"
    )
    client = SlackClient(token=config.slack_token, channel=config.slack_channel)
    meta = client.post(text, f"hfc:{item.content_id}:ts")
    return meta


if __name__ == "__main__":
    result = run_pipeline()
    print("Pipeline result:", result.get("skipped_reason") or "review_enqueued", result)
