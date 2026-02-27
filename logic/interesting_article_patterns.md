# Interesting-Article Patterns

Used to improve **finding** and **labeling** of interesting content. Derived from links and topics in approved Slack post examples (see `slack_post_examples.md`).

## Purpose

- **Scoring**: Slight boost or signal when content matches "interesting" patterns (so it ranks higher or is labeled clearly).
- **why_interesting**: Human-readable label can reference these patterns (e.g. "benchmark / SoTA comparison", "ethics/policy").
- **Selection**: No new gates; existing threshold and rotation still apply. These patterns help explain *why* something is interesting and nudge borderline items that match.

## Source / domain signals (from example links)

| Pattern | Example | Use in scoring/labeling |
|--------|---------|--------------------------|
| Nature / peer-reviewed | nature.com | Rigor + novelty signal; label "peer-reviewed study" |
| Scale blog / company research | scale.com/blog | Cross-domain + discussion; label "benchmark / company research" |
| Official announcements | Company blogs, release posts | Novelty + discussion trigger; label "announcement / release" |
| Benchmarks / SoTA | MCP-Atlas, SWE-Bench, HLE | Discussion trigger + novelty; label "benchmark / SoTA comparison" |

## Topic and phrasing signals

- **AI ethics / safety / policy**: "ethical", "safety", "government", "policy", "surveillance", "autonomous weapons", "moral", "roadmap"
- **Benchmarks and comparisons**: "benchmark", "SoTA", "state of the art", "outperforms", "beats", "compared to", "leaderboard", "accuracy"
- **Key innovation framing**: "Key Innovation", "introduces", "first-of-kind", "new axis", "plug-in", "unlocks"
- **Cross-domain / compounding**: "roadmap", "compounds", "evolves from X to Y", "beyond X", "generaliz"
- **Sensitive / high-stakes use**: "sensitive contexts", "critical", "hard to measure", "production", "workflow"

## Implementation

- **Scorer** (`src/scoring/scorer.py`): Optional small bonus when URL domain or summary matches these patterns (capped so heuristics still dominate).
- **why_interesting** (`run_pipeline.py` `_why_interesting`): When patterns match, append short tags like "benchmark/SoTA" or "ethics/policy" to the reason string.
- **Generator**: Uses style from these same examples (conversational, callouts, hooks); see `style_modeling_logic.md` and `slack_post_examples.md`.

## Updates

When new approved Slack posts add new link types or topics, add them here and to the scorer/label logic; log in `decision_log.md` if thresholds or weights change.
