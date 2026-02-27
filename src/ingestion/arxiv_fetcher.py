"""
arXiv API fetcher.
"""

import urllib.parse
import urllib.request
from typing import Optional
from datetime import datetime

from .content import ContentItem
from .registry import Source


def _parse_arxiv_date(s):
    if not s:
        return None
    try:
        from dateutil import parser as date_parser
        return date_parser.parse(s)
    except Exception:
        return None


class ArxivFetcher:
    """Fetch papers from arXiv API."""

    BASE = "http://export.arxiv.org/api/query"

    def __init__(self, category=None, max_results=50):
        self.category = category
        self.max_results = max_results

    def fetch(self, source: Source) -> list:
        cat = source.arxiv_category or self.category
        if not cat:
            return []
        params = {
            "search_query": "cat:" + cat,
            "start": 0,
            "max_results": self.max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
        url = self.BASE + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "HFC-Research-Engine/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read().decode()
        return self._parse_response(data, source)

    def _parse_response(self, xml_text: str, source: Source) -> list:
        import xml.etree.ElementTree as ET
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(xml_text)
        items = []
        for entry in root.findall("atom:entry", ns):
            arxiv_id = None
            for e in entry.findall("atom:id", ns):
                text = (e.text or "").strip()
                if "/abs/" in text:
                    arxiv_id = text.split("/abs/")[-1].strip()
                break
            if not arxiv_id:
                continue
            title = ""
            for e in entry.findall("atom:title", ns):
                title = (e.text or "").replace("\n", " ").strip()
                break
            summary = ""
            for e in entry.findall("atom:summary", ns):
                summary = (e.text or "").replace("\n", " ").strip()
                break
            published = None
            for e in entry.findall("atom:published", ns):
                published = _parse_arxiv_date((e.text or "").strip())
                break
            url = "https://arxiv.org/abs/" + arxiv_id
            items.append(
                ContentItem(
                    id=arxiv_id,
                    title=title,
                    summary=summary,
                    url=url,
                    source_id=source.id,
                    domain=source.domain,
                    publication_type=source.publication_type,
                    topic_keywords=list(source.topic_keywords) + [source.arxiv_category or ""],
                    published_at=published,
                    raw={"arxiv_id": arxiv_id},
                )
            )
        return items
