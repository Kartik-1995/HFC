"""Ingestion layer: arXiv, RSS, LinkedIn, Twitter, page scraping, source registry."""

from .registry import SourceRegistry, Source, default_registry
from .content import ContentItem
from .arxiv_fetcher import ArxivFetcher
from .rss_fetcher import RssFetcher
from .linkedin_fetcher import LinkedInFetcher
from .twitter_fetcher import TwitterFetcher
from .page_fetcher import PageFetcher
from .pipeline import ingest_from_registry

__all__ = [
    "SourceRegistry",
    "Source",
    "ContentItem",
    "ArxivFetcher",
    "RssFetcher",
    "LinkedInFetcher",
    "TwitterFetcher",
    "PageFetcher",
    "ingest_from_registry",
    "default_registry",
]
