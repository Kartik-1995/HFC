"""
RSS feed fetcher for journals and newsletters.
"""

import hashlib
import urllib.request
from typing import Optional
from datetime import datetime
from html import unescape

from .content import ContentItem
from .registry import Source


def _parse_rss_date(s):
    if not s:
        return None
    try:
        from dateutil import parser as date_parser
        return date_parser.parse(s)
    except Exception:
        return None


def _text(elem):
    if elem is None:
        return ""
    return unescape((elem.text or "") + "".join(elem.itertext())).replace("\n", " ").strip()


def _dedupe_doubled(s: str) -> str:
    """If s is exactly two copies of the same string (e.g. feed bug), return one copy. Fixes doubled URLs/titles."""
    if not s or len(s) < 2:
        return s
    half = len(s) // 2
    if len(s) % 2 == 0 and s[:half] == s[half:]:
        return s[:half]
    return s


def _url_safe_content_id(raw_id: str, fallback_link: str) -> str:
    """Return a path-safe content id. If raw_id looks like a URL, use a stable hash so path params don't break."""
    canonical = (raw_id or "").strip() or fallback_link or ""
    if canonical.startswith("http://") or canonical.startswith("https://"):
        return hashlib.sha256(canonical.encode()).hexdigest()[:20]
    if canonical and " " not in canonical and "/" not in canonical and "?" not in canonical:
        return canonical
    return hashlib.sha256(canonical.encode()).hexdigest()[:20]


def _image_url_from_item(item, ns=None):
    """Extract first image URL from RSS item or Atom entry (media:thumbnail, media:content, enclosure)."""
    for child in list(item):
        tag = (child.tag or "").split("}")[-1].lower() if hasattr(child, "tag") else ""
        url = child.get("url") or child.get("href")
        if url and (
            tag in ("thumbnail", "content", "image")
            or (tag == "enclosure" and (child.get("type") or "").startswith("image/"))
        ):
            return (url or "").strip() or None
    if ns:
        for link in item.findall("atom:link", ns):
            typ = (link.get("type") or "").lower()
            if typ.startswith("image/") and link.get("href"):
                return link.get("href", "").strip() or None
    return None


def _add_engagement_from_item(raw: dict, item) -> None:
    """
    If the RSS item has any child element that looks like engagement (likes, comments, etc.),
    add it to raw so the scorer can apply a trending/liked bonus.
    Handles both RSS <item> and common extension tags in any namespace.
    """
    for child in list(item):
        tag = (child.tag or "").split("}")[-1].lower() if hasattr(child, "tag") else ""
        text = (child.text or "").strip() if hasattr(child, "text") else ""
        if not text:
            continue
        try:
            n = int(text.replace(",", ""))
        except ValueError:
            continue
        if tag in ("likes", "like", "recommendations", "thumbs"):
            raw["likes"] = n
        elif tag in ("comments", "comment", "commentcount", "reply-count"):
            raw["comments"] = n
        elif tag in ("engagement_score", "score", "popularity"):
            raw["engagement_score"] = n


class RssFetcher:
    """Fetch entries from RSS/Atom feeds."""

    def __init__(self, timeout=30):
        self.timeout = timeout

    def fetch(self, source: Source) -> list:
        url = source.feed_url
        if not url:
            return []
        req = urllib.request.Request(url, headers={"User-Agent": "HFC-Research-Engine/1.0"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = resp.read().decode()
        return self._parse_response(data, source)

    def _parse_response(self, xml_text: str, source: Source) -> list:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(xml_text)
        items = []
        channel = root.find("channel")
        if channel is not None:
            for item in channel.findall("item"):
                link = _dedupe_doubled(_text(item.find("link")))
                guid = _dedupe_doubled(_text(item.find("guid")) or link)
                title = _dedupe_doubled(_text(item.find("title")))
                desc_elem = item.find("description") or item.find("content:encoded") or item.find("summary")
                summary = _text(desc_elem) if desc_elem is not None else ""
                pub = _text(item.find("pubDate"))
                published = _parse_rss_date(pub) if pub else None
                canonical_id = _url_safe_content_id(guid or link, link)
                raw = {"guid": guid, "link": link}
                _add_engagement_from_item(raw, item)
                img_url = _image_url_from_item(item)
                items.append(
                    ContentItem(
                        id=str(canonical_id),
                        title=title or "No title",
                        summary=(summary[:2000] if summary else ""),
                        url=link or "",
                        source_id=source.id,
                        domain=source.domain,
                        publication_type=source.publication_type,
                        topic_keywords=list(source.topic_keywords),
                        published_at=published,
                        raw=raw,
                        image_url=img_url,
                    )
                )
            return items
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("atom:entry", ns):
            link = ""
            for e in entry.findall("atom:link", ns):
                if e.get("rel") in (None, "alternate"):
                    link = _dedupe_doubled(e.get("href", ""))
                    break
            eid = ""
            for e in entry.findall("atom:id", ns):
                eid = _dedupe_doubled((e.text or "").strip())
                break
            title = ""
            for e in entry.findall("atom:title", ns):
                title = _dedupe_doubled(_text(e))
                break
            summary = ""
            for e in list(entry.findall("atom:summary", ns)) + list(entry.findall("atom:content", ns)):
                summary = _text(e)[:2000]
                break
            published = None
            for e in entry.findall("atom:published", ns) or entry.findall("atom:updated", ns):
                published = _parse_rss_date((e.text or "").strip())
                break
            canonical_id = _url_safe_content_id(eid or link, link)
            raw_atom = {"id": eid, "link": link}
            _add_engagement_from_item(raw_atom, entry)
            img_url = _image_url_from_item(entry, ns)
            items.append(
                ContentItem(
                    id=canonical_id,
                    title=title or "No title",
                    summary=summary,
                    url=link,
                    source_id=source.id,
                    domain=source.domain,
                    publication_type=source.publication_type,
                    topic_keywords=list(source.topic_keywords),
                    published_at=published,
                    raw=raw_atom,
                    image_url=img_url,
                )
            )
        return items
