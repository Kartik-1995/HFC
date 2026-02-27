"""
Fetch a research/blog listing page using Playwright (JS-rendered pages).
Use when the listing is an SPA and the stdlib PageFetcher returns few or no links.
Enable with: USE_PLAYWRIGHT_FOR_PAGES=1

Requires: pip install playwright && playwright install chromium
"""

import re
import urllib.parse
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
        normalized = f"{p.scheme}://{p.netloc}{p.path.rstrip('/') or '/'}"
        return normalized
    except Exception:
        return None


def _filter_link(base_url: str, path_prefix: str, url: str) -> bool:
    """Same logic as PageFetcher: same origin, path under prefix, skip non-article paths."""
    try:
        p = urllib.parse.urlparse(url)
        base_parsed = urllib.parse.urlparse(base_url)
        if p.netloc != base_parsed.netloc:
            return False
        path = (p.path or "/").rstrip("/") or "/"
        prefix = (path_prefix or "/").rstrip("/") or "/"
        if not path.startswith(prefix) or path == prefix:
            return False
        if re.search(r"/(tag|category|author|page|feed|rss|login|signup)/?", path, re.I):
            return False
        return True
    except Exception:
        return False


class PlaywrightPageFetcher:
    """Fetch a listing page with Playwright and extract article links (for JS-rendered pages)."""

    def __init__(self, timeout: int = 30000, max_links: int = 50, headless: bool = True):
        self.timeout = timeout  # ms
        self.max_links = max_links
        self.headless = headless

    def fetch(self, source: Source) -> List[ContentItem]:
        page_url = getattr(source, "page_url", None)
        if not page_url or not page_url.startswith("http"):
            return []

        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return []

        parsed = urllib.parse.urlparse(page_url)
        path_prefix = (parsed.path or "/").rstrip("/") or "/"

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            try:
                page = browser.new_page()
                page.goto(page_url, wait_until="networkidle", timeout=self.timeout)
                # Optional: short wait for any late-rendered content
                page.wait_for_timeout(2000)

                # Extract all a[href] with same-origin links under path prefix
                base_origin = f"{parsed.scheme}://{parsed.netloc}"
                links_js = page.evaluate(
                    """
                    (args) => {
                        const { pathPrefix } = args;
                        const links = [];
                        document.querySelectorAll('a[href]').forEach(a => {
                            const href = a.getAttribute('href');
                            if (!href || href.startsWith('#') || href.startsWith('mailto:') || href.startsWith('javascript:')) return;
                            const url = new URL(href, window.location.href);
                            if (url.origin !== window.location.origin) return;
                            const path = url.pathname.replace(/\\/$/, '') || '/';
                            const prefix = pathPrefix.replace(/\\/$/, '') || '/';
                            if (!path.startsWith(prefix) || path === prefix) return;
                            if (/\\/(tag|category|author|page|feed|rss|login|signup)\\/?/i.test(path)) return;
                            const text = (a.textContent || '').trim().slice(0, 500);
                            links.push({ href: url.href, text: text || url.href });
                        });
                        return links;
                    }
                    """,
                    {"pathPrefix": path_prefix},
                )
            finally:
                browser.close()

        seen: Set[str] = set()
        items: List[ContentItem] = []
        for obj in links_js:
            href = obj.get("href", "")
            text = (obj.get("text") or "").strip() or href
            url = _normalize_url(page_url, href)
            if not url or url in seen or len(items) >= self.max_links:
                continue
            if not _filter_link(page_url, path_prefix, url):
                continue
            seen.add(url)
            content_id = str(hash(url) % (2**32))
            items.append(
                ContentItem(
                    id=content_id,
                    title=text or "Research",
                    summary="",
                    url=url,
                    source_id=source.id,
                    domain=source.domain,
                    publication_type=source.publication_type,
                    topic_keywords=list(source.topic_keywords),
                    published_at=None,
                    raw={"page_url": page_url, "playwright": True},
                )
            )
        return items
