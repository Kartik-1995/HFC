"""
Scrape a research/blog listing page for article links.
Uses stdlib only (urllib + html.parser). Best for server-rendered pages;
JS-heavy SPAs may expose few links in initial HTML.
"""

import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import List, Optional, Set, Tuple

from .content import ContentItem
from .registry import Source


def _normalize_url(base: str, href: str) -> Optional[str]:
    if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("javascript:"):
        return None
    try:
        parsed = urllib.parse.urljoin(base, href)
        p = urllib.parse.urlparse(parsed)
        if p.scheme not in ("http", "https"):
            return None
        # Remove fragment and trailing slash for dedup
        normalized = f"{p.scheme}://{p.netloc}{p.path.rstrip('/') or '/'}"
        return normalized
    except Exception:
        return None


def _base_path(url: str) -> str:
    try:
        p = urllib.parse.urlparse(url)
        path = (p.path or "/").rstrip("/") or "/"
        return f"{p.scheme}://{p.netloc}{path}"
    except Exception:
        return ""


class _LinkExtractor(HTMLParser):
    """Extract <a href="..."> links and their text."""

    def __init__(self, base_url: str, path_prefix: str) -> None:
        super().__init__()
        self.base_url = base_url
        self.path_prefix = path_prefix  # e.g. "/research" — only keep links under this path
        self.links: List[Tuple[str, str]] = []  # (url, link_text)

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag != "a":
            return
        href = None
        for k, v in attrs:
            if k == "href":
                href = v
                break
        if not href:
            return
        url = _normalize_url(self.base_url, href)
        if not url:
            return
        self._current_href = None
        self._current_text = None
        # Same origin and path under prefix (e.g. scale.com/research/...)
        try:
            p = urllib.parse.urlparse(url)
            base_parsed = urllib.parse.urlparse(self.base_url)
            if p.netloc != base_parsed.netloc:
                return
            path = p.path.rstrip("/") or "/"
            if not path.startswith(self.path_prefix) or path == self.path_prefix:
                return
            # Skip common non-article paths
            if re.search(r"/(tag|category|author|page|feed|rss|login|signup)/?", path, re.I):
                return
            self._current_href = url
            self._current_text = []
        except Exception:
            pass

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and getattr(self, "_current_href", None):
            text = " ".join(self._current_text).strip() or self._current_href
            self.links.append((self._current_href, text[:500]))
            del self._current_href
            self._current_text = []

    def handle_data(self, data: str) -> None:
        if getattr(self, "_current_text", None) is not None:
            self._current_text.append(data)


class PageFetcher:
    """Fetch a listing page and extract article links as ContentItems."""

    def __init__(self, timeout: int = 30, max_links: int = 50) -> None:
        self.timeout = timeout
        self.max_links = max_links

    def fetch(self, source: Source) -> List[ContentItem]:
        page_url = getattr(source, "page_url", None)
        if not page_url or not page_url.startswith("http"):
            return []
        try:
            req = urllib.request.Request(
                page_url,
                headers={"User-Agent": "HFC-Research-Engine/1.0 (compatible; research aggregation)"},
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                html = resp.read().decode(errors="replace")
        except Exception:
            return []
        parsed = urllib.parse.urlparse(page_url)
        path_prefix = (parsed.path or "/").rstrip("/") or "/"
        if not path_prefix.endswith("/"):
            path_prefix += "/"
        extractor = _LinkExtractor(page_url, path_prefix.rstrip("/"))
        try:
            extractor.feed(html)
        except Exception:
            return []
        seen: Set[str] = set()
        items: List[ContentItem] = []
        for url, title in extractor.links:
            if url in seen or len(items) >= self.max_links:
                continue
            seen.add(url)
            content_id = str(hash(url) % (2**32))
            items.append(
                ContentItem(
                    id=content_id,
                    title=title or "Research",
                    summary="",
                    url=url,
                    source_id=source.id,
                    domain=source.domain,
                    publication_type=source.publication_type,
                    topic_keywords=list(source.topic_keywords),
                    published_at=None,
                    raw={"page_url": page_url},
                )
            )
        return items
