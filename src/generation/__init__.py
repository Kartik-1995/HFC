"""
Generation engine: Header, Core Summary, Tension framing, Sharp prompt.
Style: concise, no hype, slightly provocative, conversational; ends with discussion question or CTA.
See /logic/style_modeling_logic.md and /logic/slack_post_examples.md.
"""

from dataclasses import dataclass
from typing import List, Optional

# Forbidden hype phrases (reject or replace in generation)
FORBIDDEN_PHRASES = [
    "groundbreaking",
    "revolutionary",
    "unprecedented",
    "game-changing",
    "everyone should read",
    "paradigm shift",
]

# Conversational hooks (pick one when we want a softer opener)
HOOKS = [
    "Something interesting worth a look. ",
    "Worth a look. ",
    "",
]

# Tension framings that match example tone
TENSION_FRAMINGS = [
    "Raises the question of how generalizable the findings are and how they relate to prior work.",
    "The claim runs against some prior assumptions in the field.",
    "Interesting development—opens a clear line in the sand for how this gets used in practice.",
    "Critical for real-world use, albeit hard to measure; the field is still figuring out how to evaluate this.",
]

# Sharp prompts (discussion question or CTA)
SHARP_PROMPTS = [
    "Where do you stand on the main claim—and what would need to change your mind?",
    "How would you extend or critique this result in your domain?",
    "If this touches your work, respond with thoughts in thread—your perspective matters.",
]


@dataclass
class GeneratedPost:
    header: str
    core_summary: str
    tension_framing: str
    sharp_prompt: str
    category_tag: str  # domain for Slack

    def to_slack_blocks(self) -> list:
        """Structured format for Slack: header, summary, tension, question, link."""
        return [
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*{self.header}*"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": self.core_summary}},
            {"type": "section", "text": {"type": "mrkdwn", "text": f"_Tension:_ {self.tension_framing}"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": f"→ {self.sharp_prompt}"}},
        ]

    def to_markdown(self) -> str:
        lines = [
            f"## {self.header}",
            "",
            self.core_summary,
            "",
            f"**Tension:** {self.tension_framing}",
            "",
            f"**Discussion:** {self.sharp_prompt}",
        ]
        return "\n".join(lines)


def _sanitize_hype(text: str) -> str:
    for phrase in FORBIDDEN_PHRASES:
        if phrase in text.lower():
            text = text.replace(phrase, "[removed]")
    return text


def generate(
    title: str,
    summary: str,
    url: str,
    domain: str,
    style_examples: Optional[List[str]] = None,
) -> GeneratedPost:
    """
    Produce Header, Core Summary (3-4 sentences), Tension framing, Sharp prompt.
    Style aligned with slack_post_examples: conversational hooks, varied tension/prompt.
    """
    # Header: clean title + category (truncate long titles)
    header = _sanitize_hype(title[:120])
    if not header.endswith("."):
        header = header.strip()
    category_tag = f"[{domain}]"

    # Core summary: optional conversational hook + first 2-3 sentences of abstract
    sentences = [s.strip() for s in summary.replace("\n", " ").split(".") if s.strip()][:4]
    core_summary = ". ".join(sentences)
    if not core_summary.endswith("."):
        core_summary += "."
    core_summary = _sanitize_hype(core_summary)
    # Add hook ~1/3 of the time (deterministic from title hash) for variety
    use_hook = (hash(title) % 3) == 0
    if use_hook and core_summary:
        hook = HOOKS[hash(title) % 2]  # "Something interesting worth a look." or "Worth a look."
        core_summary = hook + core_summary

    # Tension: pick by content hints
    summary_lower = summary.lower()
    if "however" in summary_lower or "although" in summary_lower:
        tension_framing = TENSION_FRAMINGS[1]  # runs against prior assumptions
    elif "evaluate" in summary_lower or "measure" in summary_lower or "benchmark" in summary_lower:
        tension_framing = TENSION_FRAMINGS[3]  # hard to measure
    elif "policy" in summary_lower or "ethical" in summary_lower or "use" in summary_lower:
        tension_framing = TENSION_FRAMINGS[2]  # line in the sand
    else:
        tension_framing = TENSION_FRAMINGS[0]
    tension_framing = _sanitize_hype(tension_framing)

    # Sharp prompt: pick by content
    if "?" in summary:
        sharp_prompt = SHARP_PROMPTS[1]  # extend or critique
    elif "domain" in summary_lower or "field" in summary_lower:
        sharp_prompt = SHARP_PROMPTS[2]  # respond in thread
    else:
        sharp_prompt = SHARP_PROMPTS[0]
    sharp_prompt = _sanitize_hype(sharp_prompt)

    return GeneratedPost(
        header=header,
        core_summary=core_summary,
        tension_framing=tension_framing,
        sharp_prompt=sharp_prompt,
        category_tag=category_tag,
    )
