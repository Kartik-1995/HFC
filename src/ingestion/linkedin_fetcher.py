"""
LinkedIn API fetcher for organization posts.
Uses official LinkedIn API; requires LINKEDIN_ACCESS_TOKEN (and org URN on source).
See: https://learn.microsoft.com/en-us/linkedin/marketing/integrations/community-management/organizations/organization-post-api
"""

import os
import urllib.parse
import urllib.request
import json
from typing import Optional
from datetime import datetime

from .content import ContentItem
from .registry import Source


def _parse_ts(ts: Optional[int]) -> Optional[datetime]:
    if ts is None:
        return None
    try:
        return datetime.utcfromtimestamp(ts / 1000.0)
    except Exception:
        return None


class LinkedInFetcher:
    """Fetch organization posts from LinkedIn REST API."""

    BASE = "https://api.linkedin.com/rest"

    def __init__(self, access_token: Optional[str] = None, max_results: int = 20) -> None:
        self.access_token = access_token or os.environ.get("LINKEDIN_ACCESS_TOKEN")
        self.max_results = max_results

    def fetch(self, source: Source) -> list:
        urn = getattr(source, "linkedin_org_urn", None)
        if not self.access_token or not urn:
            return []
        return self._fetch_posts(urn, source)

    def _fetch_posts(self, author_urn: str, source: Source) -> list:
        try:
            url = f"{self.BASE}/posts?author={urllib.parse.quote(author_urn)}&q=author&count={self.max_results}"
            req = urllib.request.Request(
                url,
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "LinkedIn-Version": "202401",
                    "X-Restli-Protocol-Version": "2.0.0",
                },
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode())
        except Exception:
            return []
        items = []
        for elem in data.get("elements", [])[: self.max_results]:
            post_id = elem.get("id")
            if not post_id:
                continue
            commentary = (elem.get("commentary") or "").strip()
            created_ts = elem.get("createdAt") or elem.get("publishedAt")
            published_at = _parse_ts(created_ts)
            url_str = f"https://www.linkedin.com/feed/update/urn:li:activity:{post_id}" if isinstance(post_id, (int, str)) else ""
            content_id = f"linkedin_{str(post_id).replace(':', '_')}"
            title = commentary[:100] + "..." if len(commentary) > 100 else commentary or "LinkedIn post"
            items.append(
                ContentItem(
                    id=content_id,
                    title=title,
                    summary=commentary[:2000],
                    url=url_str,
                    source_id=source.id,
                    domain=source.domain,
                    publication_type=source.publication_type or "social",
                    topic_keywords=list(source.topic_keywords or []),
                    published_at=published_at,
                    raw={"id": post_id},
                )
            )
        return items
