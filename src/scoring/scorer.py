"""
Scorer implementation: heuristics to produce 0-5 scores from content.
In v1 we use simple heuristics; can be replaced by ML or LLM later.
"""

from typing import Optional

# Optional: use source/domain engagement weights from engagement loop (0.8-1.2)
def apply_source_domain_weights(
    weighted_total: float,
    source_weight: Optional[float] = None,
    domain_weight: Optional[float] = None,
) -> float:
    if source_weight is None:
        source_weight = 1.0
    if domain_weight is None:
        domain_weight = 1.0
    return weighted_total * source_weight * domain_weight


# Bonus for trending/liked content when source provides engagement (likes, comments, etc.)
# Max +2.0 on 0-25 scale so community signal doesn't override quality.
ENGAGEMENT_BONUS_MAX = 2.0

# Bonus when content matches "interesting article" patterns from approved Slack post links (see logic/interesting_article_patterns.md).
# Capped so heuristics still dominate.
INTERESTING_ARTICLE_BONUS_MAX = 0.8


def _engagement_bonus(raw: Optional[dict]) -> float:
    """
    Return 0--ENGAGEMENT_BONUS_MAX based on raw.get('likes'), ('comments'), or ('engagement_score').
    Used when a source (e.g. Hugging Face blog) or scraper provides engagement metrics.
    """
    if not raw or not isinstance(raw, dict):
        return 0.0
    score = 0.0
    # Prefer explicit engagement_score (0-100 or similar), else derive from likes + comments
    if "engagement_score" in raw:
        try:
            x = float(raw["engagement_score"])
            score = min(1.0, max(0.0, x / 100.0))
        except (TypeError, ValueError):
            pass
    else:
        likes = _safe_int(raw.get("likes"), 0)
        comments = _safe_int(raw.get("comments"), 0)
        # Rough mapping: 50+ likes or 10+ comments => max bonus
        combined = likes + 2 * comments
        if combined <= 0:
            return 0.0
        score = min(1.0, (combined / 60.0))
    return score * ENGAGEMENT_BONUS_MAX


def _safe_int(v, default: int = 0) -> int:
    if v is None:
        return default
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _interesting_article_bonus(url: Optional[str], summary: Optional[str]) -> float:
    """
    Small bonus when URL or summary matches patterns from approved Slack post links
    (nature.com, scale.com/blog, benchmarks, ethics/policy). See logic/interesting_article_patterns.md.
    """
    if not url and not summary:
        return 0.0
    score = 0.0
    url_lower = (url or "").lower()
    summary_lower = (summary or "").lower()
    # Domain signals from example links
    if "nature.com" in url_lower:
        score += 0.4
    if "scale.com" in url_lower:
        score += 0.3
    # Topic/phrasing signals
    if any(w in summary_lower for w in ("benchmark", "sota", "state of the art", "outperforms", "leaderboard")):
        score += 0.2
    if any(w in summary_lower for w in ("ethical", "safety", "policy", "moral", "roadmap", "sensitive context")):
        score += 0.2
    if any(w in summary_lower for w in ("key innovation", "introduces", "first-of-kind", "unlocks")):
        score += 0.15
    return min(INTERESTING_ARTICLE_BONUS_MAX, score)


def _heuristic_rigor(summary: str, publication_type: str) -> float:
    """Very simple heuristic: length + structure hints. 0-5."""
    if not summary or len(summary) < 100:
        return 2.0
    score = 3.0
    if "method" in summary.lower() or "results" in summary.lower() or "experiment" in summary.lower():
        score += 0.5
    if "limitation" in summary.lower() or "conclusion" in summary.lower():
        score += 0.5
    if publication_type == "preprint":
        score += 0.2  # reduced from 0.5 — let blogs/company posts compete more fairly
    return min(5.0, score)


def _heuristic_cross_domain(domain: str, topic_keywords: list, summary: str) -> float:
    """Cross-domain potential: multiple categories or interdisciplinary words. 0-5."""
    inter_words = {"cross", "interdisciplinary", "transfer", "generaliz", "multi-domain", "broad", "applic"}
    summary_lower = (summary or "").lower()
    score = 2.0
    for w in inter_words:
        if w in summary_lower:
            score += 0.5
    if topic_keywords and len(topic_keywords) >= 2:
        score += 0.5
    return min(5.0, score)


def _heuristic_discussion_trigger(title: str, summary: str) -> float:
    """Discussion trigger: questions, contrasts, surprising claims. 0-5."""
    text = ((title or "") + " " + (summary or "")).lower()
    score = 2.5
    if "?" in (title or ""):
        score += 0.5
    if "however" in text or "although" in text or "contrary" in text or "surprising" in text:
        score += 0.5
    if "claim" in text or "argue" in text or "suggest" in text:
        score += 0.3
    return min(5.0, score)


def _heuristic_novelty(summary: str, publication_type: str) -> float:
    """Novelty: new, first, propose, introduce. 0-5."""
    if not summary:
        return 2.0
    s = summary.lower()
    score = 2.5
    for w in ("novel", "first ", "first to", "propose", "introduce", "new method", "new approach"):
        if w in s:
            score += 0.3
    if publication_type == "preprint":
        score += 0.1  # reduced from 0.3 — level the playing field vs blogs
    return min(5.0, score)


def score_item(
    title: str,
    summary: str,
    domain: str,
    publication_type: str,
    topic_keywords: Optional[list] = None,
    source_weight: Optional[float] = None,
    domain_weight: Optional[float] = None,
    raw: Optional[dict] = None,
    url: Optional[str] = None,
):
    """
    Return (Scores, passes_threshold).
    When raw contains likes/comments/engagement_score, a small bonus is added.
    When url/summary match "interesting article" patterns (nature, scale, benchmarks, ethics), a small bonus is added.
    """
    from . import (
        score_content,
        compute_weighted_total,
        passes_threshold,
        Scores,
        MIN_WEIGHTED_TOTAL,
        MIN_CROSS_DOMAIN,
    )
    topic_keywords = topic_keywords or []
    rigor = _heuristic_rigor(summary, publication_type)
    cross_domain = _heuristic_cross_domain(domain, topic_keywords, summary)
    discussion_trigger = _heuristic_discussion_trigger(title, summary)
    novelty = _heuristic_novelty(summary, publication_type)
    scores = score_content(rigor, cross_domain, discussion_trigger, novelty)
    total = scores.weighted_total
    if source_weight is not None or domain_weight is not None:
        total = apply_source_domain_weights(total, source_weight, domain_weight)
    total += _engagement_bonus(raw)
    total += _interesting_article_bonus(url, summary)
    passes = passes_threshold(total, cross_domain, MIN_WEIGHTED_TOTAL, MIN_CROSS_DOMAIN)
    if total != scores.weighted_total:
        scores = Scores(
            rigor=scores.rigor,
            cross_domain=scores.cross_domain,
            discussion_trigger=scores.discussion_trigger,
            novelty=scores.novelty,
            weighted_total=total,
        )
    return scores, passes
