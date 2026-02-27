# Style Modeling Logic

## Purpose

Define how we generate **summaries and prompts** for research content so they are:
- **Concise**
- **Free of hype**
- **Slightly provocative**
- **Ending with a discussion question**
- **Conversational** where appropriate (first-person, hooks like "Something interesting", optional @here)

Oscar remains in the approval loop (v1); style is modeled from Oscar examples and constraints below. Canonical examples live in `logic/slack_post_examples.md`.

## Output Structure (per post)

1. **Header**  
   Short, clear title or hook (not clickbait). May include category/domain tag `[Domain]`. In examples, headers are often topic or company name rather than full paper title.

2. **Core Summary (3–4 sentences)**  
   - What was done  
   - Main result or claim  
   - Key limitation or caveat (if any)  
   No superlatives ("groundbreaking," "revolutionary") unless quoting the paper and then only with caveat. Preferred: "claims," "suggests," "shows."

3. **Tension framing**  
   One or two sentences that highlight:
   - Tension with prior work, or  
   - Tension with common belief, or  
   - Open question the work raises  

   This is the "slightly provocative" element: we state the tension clearly without attacking the authors. Examples also use "Interesting development." or "This is one of the clearest … I've personally seen."

4. **Sharp prompt**  
   A single **discussion question** that:
   - Is specific to the paper  
   - Invites disagreement or extension  
   - Can be answered in a few sentences (not vague "thoughts?")  

   The post **always ends** with this question or CTA. Examples: "Where do you stand on the main claim?", "Respond with thoughts in thread.", "Your perspective is more important than ever!"

## Style Constraints (rules)

- **Concise**: No long paragraphs. Bullets or short blocks preferred.
- **No hype**: Avoid "breakthrough," "revolutionary," "unprecedented" unless critically framed. Prefer "claims," "suggests," "shows."
- **Slightly provocative**: Tension framing should make the reader want to respond (agree, disagree, add nuance).
- **End with question or CTA**: Every post ends with a clear, answerable discussion question or invitation to respond.
- **Conversational tone (from examples)**: First-person allowed ("I suspect," "I'm no … researcher, but"); hooks like "Something interesting," "Worth a look," "very cool next step"; optional @here for visibility; punchy comparisons allowed when grounded in specifics ("blows the roof off …", "industry shaking").
- **Callouts**: When content has comparisons, benchmarks, or feature lists, use bullets ("Callouts:", "Key Innovation:", or dash list).

## Pattern Extraction from Oscar Examples

- We maintain a **small set of Oscar-approved examples** in `logic/slack_post_examples.md` (anonymized or with permission).
- Pattern extraction (v1) is **manual**: we document recurring patterns in this file and in `slack_post_examples.md`, and encode them as:
  - Templates (e.g. "X claims Y; however [tension]. [Question]?")
  - Forbidden phrases (e.g. "game-changing," "everyone should read")
  - Preferred phrasing (e.g. "The authors argue…" vs "This paper proves…"; "Interesting development."; "You can read the report here.")
- Future: optional LLM-based style transfer with few-shot examples; all prompts and constraints still enforced in code.

## Inputs to the Generator

- **Raw content**: Title, abstract/summary, source, link.
- **Domain tag**: For category and tone (e.g. more caution in medical/clinical).
- **Oscar style examples**: Reference set in `slack_post_examples.md` (text only; no PII).

## Assumptions

- Oscar’s taste is the **source of truth** for v1; we do not auto-approve generated text.
- One style fits the whole channel in v1; no per-user or per-topic style.
- Tension framing and sharp prompt are the main levers for discussion; we optimize for clarity and specificity.

## Updates

Changes to structure, constraints, or pattern rules are documented in this file and summarized in `/logic/decision_log.md` when they affect behavior.
