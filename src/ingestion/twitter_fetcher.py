"""
Twitter (X) API v2 fetcher for recent tweets by search query.
Uses official API; requires TWITTER_BEARER_TOKEN and twitter_query on source.
See: https://developer.x.com/en/docs/twitter-api/tweets/search/api-reference/get-tweets-search-recent
"""

import os
import urllib.parse
import urllib.request
import json
from typing import Optional
from datetime import datetime

from .content import ContentItem
from .registry import Source


def _parse_twitter_date(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        from dateutil import parser as date_parser
        return date_parser.parse(s)
    except Exception:
        return None


class TwitterFetcher:
    """Fetch recent tweets from Twitter API v2 search."""

    BASE = "https://api.twitter.com/2/tweets/search/recent"

    def __init__(self, bearer_token: Optional[str] = None, max_results: int = 15) -> None:
        self.bearer_token = bearer_token or os.environ.get("TWITTER_BEARER_TOKEN")
        self.max_results = min(max_results, 100)

    def fetch(self, source: Source) -> list:
        query = getattr(source, "twitter_query", None)
        if not self.bearer_token or not query:
            return []
        return self._search_recent(query, source)

    def _search_recent(self, query: str, source: Source) -> list:
        try:
            params = {
                "query": query,
                "max_results": self.max_results,
                "tweet.fields": "created_at,public_metrics",
                "expansions": "author_id",
                "user.fields": "username,name",
            }
            url = f"{self.BASE}?{urllib.parse.urlencode(params)}"
            req = urllib.request.Request(
                url,
                headers={"Authorization": f"Bearer {self.bearer_token}"},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode())
        except Exception:
            return []
        items = []
        users = {u["id"]: u for u in data.get("includes", {}).get("users", [])}
        for tweet in data.get("data", [])[: self.max_results]:
            tid = tweet.get("id")
            text = (tweet.get("text") or "").strip()
            if not tid or not text:
                continue
            created_at = _parse_twitter_date(tweet.get("created_at"))
            author = users.get(tweet.get("author_id", ""), {})
            username = author.get("username", "unknown")
            url_str = f"https://twitter.com/{username}/status/{tid}"
            title = text[:100] + "..." if len(text) > 100 else text
            items.append(
                ContentItem(
                    id=f"twitter_{tid}",
                    title=title,
                    summary=text[:2000],
                    url=url_str,
                    source_id=source.id,
                    domain=source.domain,
                    publication_type=source.publication_type or "social",
                    topic_keywords=list(source.topic_keywords or []),
                    published_at=created_at,
                    raw={"id": tid, "username": username, "public_metrics": tweet.get("public_metrics")},
                )
            )
        return items
