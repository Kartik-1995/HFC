"""
Ingestion pipeline: pull from all registered sources and deduplicate.
Supports: arXiv, RSS (blogs), LinkedIn API, Twitter API, page scraping (e.g. Scale AI research).
Page URLs: use stdlib scraper by default; set USE_PLAYWRIGHT_FOR_PAGES=1 for JS-rendered listings.
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path

from .registry import SourceRegistry, Source, default_registry
from .content import ContentItem
from .arxiv_fetcher import ArxivFetcher
from .rss_fetcher import RssFetcher
from .linkedin_fetcher import LinkedInFetcher
from .twitter_fetcher import TwitterFetcher
from .page_fetcher import PageFetcher

logger = logging.getLogger(__name__)

INGESTION_REPORT_PATH = os.environ.get(
    "HFC_INGESTION_REPORT_PATH",
    str(Path(__file__).resolve().parents[2] / "data" / "ingestion_report.json"),
)


def _write_ingestion_report(per_source: dict) -> None:
    """Write per-source ingestion counts to data/ingestion_report.json."""
    report = {
        "run_at": datetime.utcnow().isoformat() + "Z",
        "sources": per_source,
        "total_items": sum(v.get("added", 0) for v in per_source.values()),
        "zero_item_sources": [sid for sid, v in per_source.items() if v.get("added", 0) == 0],
    }
    try:
        Path(INGESTION_REPORT_PATH).parent.mkdir(parents=True, exist_ok=True)
        with open(INGESTION_REPORT_PATH, "w") as f:
            json.dump(report, f, indent=2)
    except Exception as exc:
        logger.warning("Could not write ingestion report: %s", exc)


def ingest_from_registry(registry=None, arxiv_max_per_source=30, linkedin_max=20, twitter_max=15):
    """
    Pull from all enabled sources (arXiv, RSS, LinkedIn, Twitter, page URLs), deduplicate by content id.
    Returns list of ContentItems. Writes data/ingestion_report.json with per-source counts.
    """
    reg = registry or default_registry()
    arxiv = ArxivFetcher(max_results=arxiv_max_per_source)
    rss = RssFetcher()
    linkedin = LinkedInFetcher(max_results=linkedin_max)
    twitter = TwitterFetcher(max_results=twitter_max)
    use_playwright = os.environ.get("USE_PLAYWRIGHT_FOR_PAGES", "").strip().lower() in ("1", "true", "yes")
    if use_playwright:
        try:
            from .page_fetcher_playwright import PlaywrightPageFetcher
            page = PlaywrightPageFetcher(max_links=50)
        except ImportError:
            page = PageFetcher(max_links=50)
    else:
        page = PageFetcher(max_links=50)

    seen = set()
    out = []
    per_source = {}

    for source in reg.list_enabled():
        fetched = 0
        added = 0
        error = None
        try:
            if source.arxiv_category:
                items = arxiv.fetch(source)
            elif source.feed_url:
                items = rss.fetch(source)
            elif getattr(source, "page_url", None):
                items = page.fetch(source)
            elif getattr(source, "linkedin_org_urn", None):
                items = linkedin.fetch(source)
            elif getattr(source, "twitter_query", None):
                items = twitter.fetch(source)
            else:
                items = []
            fetched = len(items)
        except Exception as exc:
            items = []
            error = str(exc)
            logger.warning(
                "Ingestion failed for source '%s' (%s): %s",
                source.id,
                getattr(source, "feed_url", None) or getattr(source, "page_url", None) or "",
                exc,
                exc_info=True,
            )

        for item in items:
            if item.id not in seen:
                seen.add(item.id)
                out.append(item)
                added += 1

        per_source[source.id] = {
            "name": source.name,
            "type": (
                "arXiv" if source.arxiv_category else
                "RSS" if source.feed_url else
                "page" if getattr(source, "page_url", None) else
                "LinkedIn" if getattr(source, "linkedin_org_urn", None) else
                "Twitter" if getattr(source, "twitter_query", None) else "other"
            ),
            "fetched": fetched,
            "added": added,
            "error": error,
        }

        if fetched == 0 and not error:
            logger.info("Source '%s' returned 0 items (feed may be empty or paused).", source.id)
        elif added < fetched:
            logger.debug(
                "Source '%s': fetched %d, added %d after dedupe.",
                source.id, fetched, added,
            )
        else:
            logger.debug("Source '%s': fetched and added %d items.", source.id, added)

    _write_ingestion_report(per_source)

    zero_sources = [sid for sid, v in per_source.items() if v["added"] == 0]
    if zero_sources:
        logger.warning(
            "%d source(s) contributed 0 articles: %s — check data/ingestion_report.json",
            len(zero_sources),
            ", ".join(zero_sources),
        )

    return out
