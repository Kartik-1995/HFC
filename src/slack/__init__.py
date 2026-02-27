"""
Slack posting: category tag, structured formatting, reaction guidance, metadata ID.
Track: reactions, thread depth, comment count, unique commenters.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict
from datetime import datetime

# Reaction weights from /logic/engagement_weighting_logic.md
REACTION_WEIGHTS = {"brain": 3, "recycle": 2, "x": -2}
COMMENT_BONUS_THRESHOLD = 3
THREAD_DEPTH_BONUS_THRESHOLD = 3


@dataclass
class PostMetadata:
    content_id: str
    channel_id: str
    ts: str  # message timestamp
    posted_at: datetime

    def metadata_id(self) -> str:
        return f"hfc:{self.content_id}:{self.ts}"


@dataclass
class EngagementMetrics:
    content_id: str
    brain_count: int = 0
    recycle_count: int = 0
    x_count: int = 0
    comment_count: int = 0
    thread_depth: int = 0
    unique_commenters: int = 0

    def engagement_score(self) -> float:
        s = (
            self.brain_count * REACTION_WEIGHTS.get("brain", 3)
            + self.recycle_count * REACTION_WEIGHTS.get("recycle", 2)
            + self.x_count * REACTION_WEIGHTS.get("x", -2)
        )
        if self.comment_count > COMMENT_BONUS_THRESHOLD:
            s += 2
        if self.thread_depth > THREAD_DEPTH_BONUS_THRESHOLD:
            s += 3
        return s


def format_post(
    header: str,
    core_summary: str,
    tension_framing: str,
    sharp_prompt: str,
    url: str,
    category_tag: str,
    metadata_id: str,
) -> str:
    """Single Slack message text with reaction guidance. Use short slug when metadata_id is a URL."""
    if metadata_id and (metadata_id.startswith("http://") or metadata_id.startswith("https://")):
        import hashlib
        slug = hashlib.sha256(metadata_id.encode()).hexdigest()[:12]
    else:
        slug = metadata_id
    return (
        f"{category_tag} *{header}*\n\n"
        f"{core_summary}\n\n"
        f"_Tension:_ {tension_framing}\n\n"
        f"→ {sharp_prompt}\n\n"
        f"<{url}|Read more>\n"
        f"_{slug}_"
    )


def format_reaction_guidance() -> str:
    """Short line suggesting how to react (for channel topic or first run)."""
    return "Reactions: 🧠 = worth reading, 🔄 = shareable, ❌ = not a fit"


class SlackClient:
    """Slack API client placeholder. Replace with real slack_sdk in production."""

    def __init__(self, token: Optional[str] = None, channel: Optional[str] = None) -> None:
        self.token = token or ""
        self.channel = channel or ""

    def post(
        self,
        text: str,
        metadata_id: str,
        blocks: Optional[List[dict]] = None,
    ) -> Optional[PostMetadata]:
        """Post message; return metadata for tracking. In v1 without token, returns mock."""
        if not self.token:
            return PostMetadata(
                content_id=metadata_id.split(":")[1] if ":" in metadata_id else "mock",
                channel_id=self.channel or "mock",
                ts="mock_ts",
                posted_at=datetime.utcnow(),
            )
        # Real implementation would use slack_sdk:
        # client = WebClient(token=self.token)
        # resp = client.chat_postMessage(channel=self.channel, text=text, blocks=blocks)
        # return PostMetadata(content_id=..., channel_id=..., ts=resp["ts"], ...)
        return PostMetadata(
            content_id=metadata_id.split(":")[1] if ":" in metadata_id else "mock",
            channel_id=self.channel or "mock",
            ts="mock_ts",
            posted_at=datetime.utcnow(),
        )

    def get_engagement(self, channel_id: str, ts: str) -> Optional[EngagementMetrics]:
        """Fetch reactions and thread stats. Placeholder."""
        # Real: conversations.reactions.get, conversations.replies, etc.
        return None
