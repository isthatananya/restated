# Restated: submission answers

**Project name:** Restated

**One-liner:** See what a company originally reported, what changed later and which SEC filing explains it.

**Live app:** https://restated-filings.vercel.app

**Public repo:** https://github.com/isthatananya/restated (`make setup && make eval` regenerates every number and
fails if any committed number changes)

**Loom:** _paste link after recording (script below)_

**Pitch (3 sentences):** A later filing can quietly change last year's figures, so models, backtests and chatbots
read the wrong copy without warning. Restated, built on HydraDB and SelfGraph, stores every reported figure with two
clocks (the period it describes and the day investors could see it), so it shows what was known on any date and
links each revision to its filing. On FinanceBench it answers 16.7 points more questions correctly than vector RAG
with the same model and passages, and on hand-confirmed restatements it gets the as-originally-reported figure
13 of 16 times against 4.

**Industry / use case:** Equity research, audit and forensic accounting, quant funds needing point-in-time
fundamentals, financial data vendors and AI builders.

**How it uses HydraDB and SelfGraph:**
- Each figure is a SelfGraph edge with `event_time` = fiscal period end; a later filing supersedes it and the old
  version stays in history. `as_of` picks the period, `known_at` what was known on a date, `diff` the change.
- The live API (Modal) reads through `HydraDBStore` on a HydraDB 0.5.0 node; `/health` reports `store=hydradb`, and
  JNJ, AAPL and AMZN reads match SQLite 6 of 6.
- The FinanceBench graph was imported into HydraDB with original clocks; all 150 questions' graph reads are
  identical to SQLite (zero model calls). `check_answerable` exceeds HydraDB's 30 s query limit, so the published
  FinanceBench numbers were computed on SQLiteStore. The static site reads exported version histories.

**Headline numbers:**
- FinanceBench, 150 questions, strict: 73 vs 48 correct, +16.7 pp (95% CI +10.0 to +23.3), same model
  (gpt-4o-mini), same retrieved passages.
- Restatement slice: 13/16 vs 4/16 as originally reported; 10/16 vs 4/16 as currently reported.
- 50 companies live, 843 core revision events, every value cited to an SEC accession.
- RestateBench (lookup sanity check; graph and answer key share the same SEC source): 187/188 vs 27/188.
- Honest limits: the abstain gate did not significantly reduce errors; strict precision of answered questions is
  67% vs 68% (the gain comes from answering more).

**Developer surface:** MCP server (`api/mcp_server.py`: get_figure, what_changed, explain_change, pit_csv) and a
"Download CSV as known on date" button on every company page. Public read-only API on Modal (`/ask`, `/health`).

**Go-to-market:** Free radar, time machine and share cards as the wedge; paid alerts when a new filing revises a
followed figure; point-in-time API and MCP tools; data licenses. Competes with Bloomberg and FactSet point-in-time
data and Audit Analytics on openness, figure-level diffs and price. Details: https://restated-filings.vercel.app/why

**Team:** Ananya Bhattacharya (isthatananya)

## 60-second Loom script

**0-10 s. Landing.** "Johnson & Johnson reported $94.9 billion of 2022 sales. A year later the same year read $80.0 billion. Which number is right depends on the date."

**10-20 s. [JNJ](https://restated-filings.vercel.app/c/JNJ).** "Every later filing that changed a core figure, grouped by filing, largest move first."

**20-35 s. Kenvue event (February 16, 2024).** "J&J recast prior years after separating Kenvue; Consumer Health moved to discontinued operations. Here is the filing's own sentence. A revision is not necessarily an error."

**35-50 s. [Time machine](https://restated-filings.vercel.app/c/JNJ?demo=sales).** "The period stays fixed; move the date we know it and the value changes, read from a HydraDB and SelfGraph bitemporal graph. Both versions link to SEC."

**50-60 s. [Proof](https://restated-filings.vercel.app/proof).** "On 150 FinanceBench questions, 73 correct against 48 for vector RAG, and make eval reruns every number."
