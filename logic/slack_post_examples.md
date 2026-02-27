# Slack Post Examples (Reference)

Canonical examples of approved Slack posts. Used to extract style, tone, and structure for the generator. Links in these posts define "interesting article" patterns for scoring/labeling.

---

## Example 1: Anthropic and DoW (policy / ethics)

For those who have been following this in the news, a striking rebuff of access demanded by the Dept of War with Anthropic's Claude model / tools has recently made headlines. CEO Dario Amodei posted their decision here:
Statement from Dario Amodei on our discussions with the Department of War

Interesting development. The DoW states that they will only contract with AI companies who accept "any lawful use". Anthropic has rejected this on the grounds of two exceptions:
- Mass domestic surveillance (citing risk to democratic values)
- Fully autonomous weapons (citing safety of "America's warfighters and civilians")

This is one of the clearest 'lines in the sand' I've personally seen so far in collaborations involving government use cases. I suspect this won't be the end of it.

One of the biggest stated interests by our Collective members is the ethical development and safety of AI - as field representatives your perspective is more important than ever!

**Link:** (official statement / announcement)

---

## Example 2: DeepMind Morality Study (Nature)

Something interesting @here. DeepMind brought together AI researchers, cognitive scientists, and philosophers to give the field a roadmap for how to evaluate moral competence in LLMs.

Because these systems are increasingly used in sensitive contexts, this is critical, albeit hard to measure. You can read the report here in Nature:
https://www.nature.com/articles/s41586-025-10021-1

Last fall, Scale x HFC helped their authors create a first morality benchmark I mentioned yesterday. It's amazing to see how this work compounds! This benchmark used to measure procedural morality reasoning is called MoReBench, and you can read about it here:
https://scale.com/blog/morebench

**Links:** nature.com (peer-reviewed), scale.com/blog (benchmark / company research)

---

## Example 3: Gemini 3.1 Pro Release

@here another Google announcement today worth sharing (this is not intended as advertisement, lol) -- 3.1 Pro just launched!

3.1 is an upgrade to Gemini 3 Deep Think to solve modern challenges across science, research and engineering. It blows the roof off of Scale's MCP-Atlas, scoring 69.2% compared to Sonnet 4.6's 61.3%. With near SoTA for SWE-Bench Pro and other strong agentic benches, this one's going to be a beast for real world agents!

Callout of rival state of the art (SoTA) models that win in other deep thinking use cases:
- GPT-5.2 Thinking: ranked as the overall benchmark for raw logic and math
- Claude Opus 4.6: outperforms Gemini in most coding, including Humanity's Last Exam (HLE) coding
- DeepSeek-R1: matches proprietary "o1-level" reasoning performance at a fraction of the cost.
- Kimi K2 Thinking: narrowly beats 3.1 in HLE (44.9% to 44.4% core benchmark) in high-level academic reasoning

Still, you can see this release has shot up in leaderboard across most other recognized frontier benchmarks.

Gemini 3 Pro is on Playground for free and you can access it here: https://playground.outlier.ai/

**Link:** product/playground; content type: model release + benchmark comparison

---

## Example 4: Scale AI paper review – DeepSeek Engram

Top AI paper review happening now @here by Scale machine learning team! For those who remember, DeepSeek had its moment in the sun this time last year when it released the first chain of thought model. Now, it's reprising with another industry shaking outcome:

The "Engram" paper, titled "Conditional Memory via Scalable Lookup: A New Axis of Sparsity for Large Language Models", introduces a plug-in module designed to give LLMs instant lookup memory. The Key Innovation: instead of using neural networks to re-memorize facts (like names or phrases) in every forward pass, Engram acts as an internal, differentiable hash table lookup for common n-gram patterns.

**Link:** (live event / paper review); structure: hook + nostalgia + title + "Key Innovation" callout

---

## Example 5: Isomorphic Labs Drug Design Engine (IsoDDE)

@here very cool next step from AlphaFold released today. Isomorphic Labs (part of Deepmind) have released a system that evolves from breakthrough protein folding predict to actual end-to-end in silico drug design (in silico = by means of computer modeling or simulation).

Release: The Isomorphic Labs Drug Design Engine unlocks a new frontier beyond AlphaFold

I'm no drug discovery researcher, but these listed cases are compelling, and it's getting quite a bit of traction online. Callouts:
- Generalizing well on hard protein-ligand cases: this engine more than doubles AlphaFold 3's accuracy on a tough generalization benchmark
- Binding affinity at scale: they claim the binding affinity prediction beats prior deep learning baselines on public benchmarks and surpasses physics-based FEP style methods in their setups.
- Complex biologics: improved antibody-antigen interface prediction, including strong performance on the CDR-H3 loop.
- Pocket discovery from sequence: "blind" pocket identification (or no known ligand), running in seconds, with performance they compare to experimental fragment-soaking.

A note on relevance. I want to point out the trend emerging at the beginning of 2026, which is more trust and spend on multiple predictive capabilities into a single workflow that teams can run. Scale is doing a LOT here, and HFC has authored or contributed more than ever to this production.

If you'd like to get more top of research signal from us, lmk! If you're drug discovery, chemistry, molecular biology, or anyone else who would like to participate in research dialogue around this, respond with thoughts in thread.

**Links:** official release; content type: new system from known lab (DeepMind/AlphaFold lineage), with clear "Callouts" bullets

---

## Extracted Patterns (for generator and scoring)

### Writing style and tone
- **Conversational first-person**: "I've", "I'm", "I suspect", "I want to point out"
- **Attention hooks**: "Something interesting @here", "@here very cool next step", "another ... worth sharing"
- **Light humor allowed**: "(this is not intended as advertisement, lol)"
- **Vivid but not hype**: "striking rebuff", "blows the roof off", "industry shaking", "beast for real world agents" — punchy comparisons allowed when grounded in specifics
- **Bullets for callouts**: "Callouts:", "Key Innovation:", or dash bullets for comparisons / features
- **Links**: Inline "read here", "you can access it here", or after a short label
- **CTA**: Invite perspective, "respond with thoughts in thread", "your perspective is more important than ever"

### Structure
- Optional **@here** at start for visibility
- **Hook** (1 sentence) then **body** (2–4 sentences or bullets)
- **Callouts** when content has comparisons, benchmarks, or feature lists
- **Relevance note** optional (e.g. trend, tie to HFC/Scale)
- **Close** with link(s) and/or invitation to respond

### "Interesting" article patterns (from links)
- **Domains/sources**: nature.com, scale.com/blog, official announcements (company blogs, releases)
- **Content types**: peer-reviewed study, benchmark/tool (MoReBench, MCP-Atlas, SWE-Bench), model release, new system from known lab (AlphaFold → IsoDDE), policy/ethics (DoW/Anthropic)
- **Topics**: AI safety/ethics, government/policy, moral reasoning, drug discovery, benchmarks/SoTA, paper reviews, frontier models
- **Signals**: "roadmap", "first-of-kind", "Key Innovation", benchmark numbers, comparison to prior work (e.g. "more than doubles AlphaFold 3's accuracy")

These patterns are used in `style_modeling_logic.md` and in the generator; link/source patterns feed into scoring and "why interesting" labeling (see `interesting_article_patterns.md`).
