"""
Ingestion pipeline: pull from all registered sources and deduplicate.
Supports: arXiv, RSS (blogs), LinkedIn API, Twitter API, page scraping (e.g. Scale AI research).
Page URLs: use stdlib scraper by default; set USE_PLAYWRIGHT_FOR_PAGES=1 for JS-rendered listings.
"""

import os
from .registry import SourceRegistry, Source, default_registry
from .content import ContentItem
from .arxiv_fetcher import ArxivFetcher
from .rss_fetcher import RssFetcher
from .linkedin_fetcher import LinkedInFetcher
from .twitter_fetcher import TwitterFetcher
from .page_fetcher import PageFetcher


def ingest_from_registry(registry=None, arxiv_max_per_source=30, linkedin_max=20, twitter_max=15):
    """
    Pull from all enabled sources (arXiv, RSS, LinkedIn, Twitter, page URLs), deduplicate by content id.
    Returns list of ContentItems.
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
    for source in reg.list_enabled():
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
        except Exception:
            items = []
        for item in items:
            if item.id not in seen:
                seen.add(item.id)
                out.append(item)
    return out
