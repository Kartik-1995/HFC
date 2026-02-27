"""
Fetch title and meta description from a URL using stdlib only.
Used when users submit a link so we have something to score.
"""

import re
import urllib.parse
import urllib.request
from typing import Optional, Tuple


def fetch_url_metadata(url: str, timeout: int = 10) -> Tuple[Optional[str], Optional[str]]:
    """
    Fetch a URL and extract <title> and <meta name="description" content="...">.
    Returns (title, description). Either may be None on failure or if missing.
    """
    if not url or not url.strip().startswith(("http://", "https://")):
        return None, None
    try:
        req = urllib.request.Request(
            url.strip(),
            headers={"User-Agent": "HFC-Research-Engine/1.0 (compatible; metadata fetch)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            html = resp.read().decode(errors="replace")
    except Exception:
        return None, None
    # Only parse first 100k to avoid huge pages
    html = html[:100_000]
    title = _extract_title(html)
    description = _extract_meta_description(html)
    return title, description


def _extract_title(html: str) -> Optional[str]:
    m = re.search(r"<title[^>]*>\s*([^<]+?)\s*</title>", html, re.I | re.DOTALL)
    if not m:
        return None
    text = re.sub(r"\s+", " ", m.group(1)).strip()
    return text[:500] if text else None


def _extract_meta_description(html: str) -> Optional[str]:
    # <meta name="description" content="..."> or <meta property="og:description" content="...">
    for pattern in [
        r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']+)["\']',
        r'<meta\s+content=["\']([^"\']+)["\']\s+name=["\']description["\']',
        r'<meta\s+property=["\']og:description["\']\s+content=["\']([^"\']+)["\']',
    ]:
        m = re.search(pattern, html, re.I)
        if m:
            text = re.sub(r"\s+", " ", m.group(1)).strip()
            return text[:2000] if text else None
    return None


def _extract_og_image(html: str) -> Optional[str]:
    # <meta property="og:image" content="..."> or <meta name="og:image" content="...">
    for pattern in [
        r'<meta\s+property=["\']og:image["\']\s+content=["\']([^"\']+)["\']',
        r'<meta\s+content=["\']([^"\']+)["\']\s+property=["\']og:image["\']',
        r'<meta\s+name=["\']og:image["\']\s+content=["\']([^"\']+)["\']',
    ]:
        m = re.search(pattern, html, re.I)
        if m:
            url = re.sub(r"\s+", " ", m.group(1)).strip()
            if url and url.startswith(("http://", "https://")):
                return url[:2000]
    return None


def fetch_og_image(url: str, timeout: int = 8) -> Optional[str]:
    """
    Fetch a URL and return the og:image meta URL if present.
    Used to show article images when the source (RSS/page/arXiv) did not provide one.
    """
    if not url or not url.strip().startswith(("http://", "https://")):
        return None
    try:
        req = urllib.request.Request(
            url.strip(),
            headers={"User-Agent": "HFC-Research-Engine/1.0 (compatible; metadata fetch)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            html = resp.read().decode(errors="replace")
    except Exception:
        return None
    html = html[:100_000]
    return _extract_og_image(html)


def domain_from_url(url: str) -> str:
    """Derive a short domain label from URL hostname for tagging (e.g. 'arxiv.org' -> 'arxiv')."""
    try:
        p = urllib.parse.urlparse(url)
        host = (p.netloc or "").lower().strip()
        if not host:
            return "General"
        # Remove www.
        if host.startswith("www."):
            host = host[4:]
        # Take first part for well-known hosts
        if "arxiv.org" in host:
            return "ML"
        if "nature.com" in host or "science.org" in host:
            return "Biology"
        if "openai.com" in host or "anthropic.com" in host or "deepmind.com" in host:
            return "AI News"
        # Generic: use first segment of hostname
        parts = host.split(".")
        if len(parts) >= 2:
            return parts[-2].capitalize()
        return host.capitalize() if host else "General"
    except Exception:
        return "General"
