"""
Structured source registry.
Tag content by domain, source tier, publication type, topic keywords.
Supports optional followed-people (blog feeds) and podcasts via data/followed_*.json.
"""

import json
from pathlib import Path
from dataclasses import dataclass
from typing import Optional


def _slug(name: str) -> str:
    return "".join(c if c.isalnum() or c == "_" else "_" for c in name.lower()).strip("_") or "unknown"


@dataclass
class Source:
    """A registered content source."""

    id: str
    name: str
    domain: str  # e.g. "ML", "Biology", "Economics"
    tier: str  # e.g. "tier1", "tier2"
    publication_type: str  # e.g. "journal", "preprint", "newsletter", "conference"
    topic_keywords: list = None
    feed_url: Optional[str] = None
    arxiv_category: Optional[str] = None  # e.g. "cs.AI", "q-bio.GN"
    linkedin_org_urn: Optional[str] = None  # e.g. "urn:li:organization:12345"
    twitter_query: Optional[str] = None  # e.g. "AI research" or "from:anthropicai"
    page_url: Optional[str] = None  # e.g. "https://scale.com/research" — scrape listing page for links
    enabled: bool = True

    def __post_init__(self):
        if self.topic_keywords is None:
            self.topic_keywords = []


class SourceRegistry:
    """Registry of all allowed sources. Used for tagging and filtering."""

    def __init__(self) -> None:
        self._sources = {}

    def add(self, source: Source) -> None:
        if not source.enabled:
            return
        self._sources[source.id] = source

    def get(self, source_id: str) -> Optional[Source]:
        return self._sources.get(source_id)

    def list_domains(self) -> list:
        return list({s.domain for s in self._sources.values()})

    def list_enabled(self) -> list:
        return [s for s in self._sources.values() if s.enabled]

    def by_domain(self, domain: str) -> list:
        return [s for s in self._sources.values() if s.domain == domain and s.enabled]

    def list_sources_for_doc(self) -> list:
        """Return enabled sources as list of dicts for documentation (id, name, type, location)."""
        out = []
        for s in self.list_enabled():
            if s.feed_url:
                source_type = "RSS"
                location = s.feed_url
            elif s.arxiv_category:
                source_type = "arXiv"
                location = s.arxiv_category
            elif s.page_url:
                source_type = "page"
                location = s.page_url
            elif s.linkedin_org_urn:
                source_type = "LinkedIn"
                location = s.linkedin_org_urn
            elif s.twitter_query:
                source_type = "Twitter"
                location = s.twitter_query
            else:
                source_type = "other"
                location = ""
            out.append({
                "id": s.id,
                "name": s.name,
                "domain": s.domain,
                "publication_type": s.publication_type,
                "source_type": source_type,
                "location": location,
            })
        return out


def load_followed_sources(reg: SourceRegistry, data_dir: Path) -> None:
    """
    Load followed people (blog RSS) and podcasts (feed URLs) from JSON files and add as sources.
    Files (optional): data_dir/followed_people.json, data_dir/followed_podcasts.json.
    """
    for filename, key_url, pub_type, prefix in [
        ("followed_people.json", "blog_feed_url", "blog", "person"),
        ("followed_podcasts.json", "feed_url", "podcast", "podcast"),
    ]:
        path = data_dir / filename
        if not path.is_file():
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(raw, list):
            continue
        for i, entry in enumerate(raw):
            if not isinstance(entry, dict):
                continue
            name = (entry.get("name") or "").strip()
            feed_url = (entry.get(key_url) or entry.get("feed_url") or "").strip()
            if not name or not feed_url:
                continue
            domain = (entry.get("domain") or "AI News").strip()
            slug = _slug(name)
            source_id = f"{prefix}_{slug}_{i}"
            reg.add(
                Source(
                    id=source_id,
                    name=name if pub_type == "podcast" else f"{name} (blog)",
                    domain=domain,
                    tier="tier1",
                    publication_type=pub_type,
                    topic_keywords=entry.get("topic_keywords") or ["AI", "ML"],
                    feed_url=feed_url,
                    enabled=True,
                )
            )


def default_registry() -> SourceRegistry:
    """Build default registry: arXiv, blogs (RSS), and optional LinkedIn/Twitter (set env to enable)."""
    reg = SourceRegistry()
    # arXiv — enabled; preprints with submission date
    for cat, domain in [
        ("cs.AI", "ML"),
        ("cs.LG", "ML"),
        ("cs.CL", "NLP"),
        ("q-bio.GN", "Biology"),
        ("q-bio.NC", "Neuroscience"),
        ("econ.EM", "Economics"),
        ("physics.soc-ph", "Social"),
    ]:
        reg.add(
            Source(
                id="arxiv_" + cat.replace(".", "_"),
                name="arXiv " + cat,
                domain=domain,
                tier="tier1",
                publication_type="preprint",
                topic_keywords=[cat],
                arxiv_category=cat,
                enabled=True,
            )
        )
    # Blogs & news (RSS) — Hugging Face blog is community-driven and highly liked; keep prominent
    blog_sources = [
        ("Anthropic News", "AI News", "https://www.anthropic.com/news/rss.xml"),
        ("Hugging Face Blog", "ML", "https://huggingface.co/blog/feed.xml"),
        ("OpenAI Blog", "AI News", "https://openai.com/blog/rss.xml"),
        ("DeepMind Blog", "AI News", "https://deepmind.google/blog/rss.xml"),
        ("VentureBeat AI", "AI News", "https://venturebeat.com/category/ai/feed/"),
        ("MIT Technology Review", "AI News", "https://www.technologyreview.com/feed/"),
        ("ArXiv.org blog", "ML", "https://blog.arxiv.org/feed/"),
        ("AI Newsletter (elvis)", "AI News", "https://nlp.elvissaravia.com/feed"),
    ]
    for name, domain, feed_url in blog_sources:
        slug = _slug(name)
        reg.add(
            Source(
                id="blog_" + slug,
                name=name,
                domain=domain,
                tier="tier1",
                publication_type="blog",
                topic_keywords=["AI", "ML"],
                feed_url=feed_url,
                enabled=True,
            )
        )
    # Research listing page (scraped for links) — brings more people to Scale AI research
    reg.add(
        Source(
            id="scale_research",
            name="Scale AI Research",
            domain="AI News",
            tier="tier1",
            publication_type="blog",
            topic_keywords=["AI", "ML", "Scale"],
            page_url="https://scale.com/research",
            enabled=True,
        )
    )
    # Podcast listing page (scraped for episode links)
    reg.add(
        Source(
            id="lex_fridman_podcast",
            name="Lex Fridman Podcast",
            domain="Technology, AI, science, philosophy",
            tier="tier1",
            publication_type="podcast",
            topic_keywords=["AI", "technology", "science", "philosophy", "podcast"],
            page_url="https://lexfridman.com/podcast/",
            enabled=True,
        )
    )
    # LinkedIn (optional: set LINKEDIN_ACCESS_TOKEN and add org URN to a source)
    # Example: uncomment and set your org URN to enable
    # reg.add(Source(id="linkedin_anthropic", name="Anthropic (LinkedIn)", domain="AI News", tier="tier1",
    #                publication_type="social", linkedin_org_urn="urn:li:organization:XXXXX", enabled=True))
    # Twitter (optional: set TWITTER_BEARER_TOKEN and add query)
    reg.add(
        Source(
            id="twitter_ai_research",
            name="Twitter: AI research",
            domain="AI News",
            tier="tier2",
            publication_type="social",
            topic_keywords=["AI", "research"],
            twitter_query="AI research -is:retweet lang:en",
            enabled=True,  # no-op unless TWITTER_BEARER_TOKEN is set
        )
    )
    # Followed people (blog feeds) and podcasts from data/*.json
    data_dir = Path(__file__).resolve().parent.parent / "data"
    load_followed_sources(reg, data_dir)
    return reg
