# Restated -- PRD

HydraDB "Prove It" Hackathon entry. Written so any coding agent (Claude Code, DeepSeek, etc.) can pick it up cold.

---

## 0. Hard facts

| Item | Value |
|---|---|
| Hackathon | HydraDB "Prove It" (luma.com/hlswhrnt), rules on HydraDB Discord |
| Brief | Build on SelfGraph, pick an industry, beat vector RAG on a public benchmark |
| Deadline | **Tue Dec 15, 2026, 9:00 AM IST** (started Dec 13, 9:00 AM IST, 48h). Confirm on Discord #hackathon |
| Submit by | 8:00 AM IST latest. Last hour is buffer only |
| Team | Solo (Ananya) |
| SelfGraph | github.com/hydra-db/selfgraph (`pip install "selfgraph[llm]"`, Python 3.10+) |
| Benchmark | FinanceBench open sample, 150 questions (Patronus AI) |
| Industry | Finance: equity research / audit on SEC 10-K and 10-Q filings |

---

## 1. One-line pitch

**Vector RAG can't tell which year's copy of a number it found. Restated can, and it refuses rather than guess.**

## 2. The insight (read this first)

In SEC filings the same number appears many times. Every 10-K prints the current year AND 1 to 2 prior years side by side. "FY2021 revenue" therefore lives in the FY2021, FY2022 and FY2023 filings. Companies also restate and reclassify, so those copies sometimes disagree.

A shared vector store retrieves whichever chunk *looks* closest. It mixes companies, mixes years, and cannot tell "as originally reported" from "as later restated". That is HydraDB's own tagline: RAG finds the passage that looks right; it can't tell you it stopped being true.

SelfGraph is bitemporal:
- `as_of` = what was true at a time (valid time). We map this to **fiscal period**.
- `known_at` = what the graph held at a time (knowledge time). We map this to **filing date**.
- `contradiction="supersede"` retires an older value when a newer one arrives, keeping history.
- `check_answerable` tells us when the graph does not hold what a question needs, so we refuse.

## 3. What judges reward (from past HydraDB winners)

- Measured numbers over demos. 3rd place at Hack Hydra was a gate that only fires at measured recall >= 0.95. 2nd place in the Nov hack won on a leak-free, date-split eval.
- Use of HydraDB's own differentiators (time, versioning, answerability). Generic "agent memory layer" / tool-router / code-graph entries did not place.
- Real domain data, honest about where it loses.

Every design choice below serves those three.

---

## 4. Scope

### In scope (must ship)
1. Vector RAG baseline on FinanceBench-150 (shared vector store, same LLM as ours).
2. Restated pipeline: PDF -> statement facts -> SelfGraph -> retrieval -> answer or refuse.
3. Abstain gate with a threshold chosen on a held-out split.
4. Eval: correct / incorrect / refused, per question type, with cost and latency.
5. Restatement slice (small, even 15 to 20 items) showing vector RAG returning the stale number.
6. README with results table, method, limitations; 60 to 90s demo video.

### Out of scope
- Full 10,231-question FinanceBench (licensed, not public).
- Fine-tuning anything.
- UI beyond a minimal demo (CLI or single page).

### Stretch (only if ahead of schedule)
- Landing page in the Partial Credit style (partial-credit-blue.vercel.app as reference, own branding): headline number at top, ASCII-style comparison bar, nav ordered as the argument (Results / Method / Hard case / Demo / Self-audit), mono section labels over large sans headings.
- Second baseline: per-document vector store (the paper's stronger vector setup).

---

## 5. Data

### FinanceBench open sample
- Questions: Hugging Face `PatronusAI/financebench` (150 rows). **Verify column names on load**; expected: `financebench_id, company, doc_name, question_type, question_reasoning, question, answer, justification, evidence (list: evidence_text, doc_name, evidence_page_num), doc_period, doc_type, gics_sector`.
- PDFs: github.com/patronus-ai/financebench, `pdfs/` folder. Download **only the docs referenced by the 150 questions** (dedupe on `doc_name`).
- `question_type` buckets (expected): `metrics-generated`, `domain-relevant`, `novel-generated`. Report results per bucket.

### Reference numbers from the paper (context only, NOT our baseline)
- GPT-4-Turbo with a shared vector store: incorrect or refused on 81% of the 150.
- Per-document vector store: ~50% correct.
- These are late-2023 models. We must rerun our own baseline with our model. Never claim we beat the 81% as if it were current.

### Restatement slice (derived, disclose as such)
For each company with 2+ consecutive annual filings in the corpus (download extra adjacent-year 10-Ks from SEC EDGAR if needed, same companies only):
1. Extract (metric, fiscal_period, value) from filing N for period N.
2. Extract the prior-year comparative for period N from filing N+1.
3. If values differ by > 0.5%, it's a restatement or reclassification candidate. Manually confirm 15 to 20.
4. For each, write two questions: "as originally reported" and "as currently reported". Gold answers come from the two filings.

If EDGAR is unreachable from the build machine, use only filings already in the FinanceBench `pdfs/` folder.

---

## 6. Architecture

```
pdfs/ --> [1 parse] --> pages.jsonl (doc, page, text, tables)
                |
                +--> [2a extract facts] --> facts.jsonl --> [3 load] --> SelfGraph (facts and passages)
                |                                                         |
                +--> [2b chunk text] --> insert.text(source_id=doc#page) -+
                                                                          |
question --> [4 parse question: company, metric, period, mode] --> retrieve(as_of / known_at)
                                                                          |
                                     check_answerable + gate --> answer LLM | REFUSE
                                                                          |
                                                            [5 eval] --> results/
```

### Repo layout
```
restated/
  PRD.md               (this file)
  README.md
  STATUS.md            (running log: what's done, numbers, decisions)
  pyproject.toml
  .env.example         (LLM_API_KEY, LLM_BASE_URL, LLM_MODEL)
  configs/default.yaml (model, temperature 0, top_k, chunk size, gate threshold, budget cap)
  data/                (gitignored: pdfs/, questions.jsonl, pages.jsonl, facts.jsonl)
  src/restated/
    llm.py             (OpenAI-compatible client, retries, cost tracker, hard budget cap)
    parse.py           (PDF -> pages, tables)
    extract.py         (statement pages -> facts)
    schema.py          (SelfGraph schema)
    load.py            (facts and passages -> SelfGraph)
    qparse.py          (question -> company, metric, period, mode)
    answer.py          (retrieve, gate, answer)
    baseline.py        (vector RAG)
    grade.py           (3-bucket grader)
    restatements.py    (slice mining)
  scripts/
    00_download.py
    10_parse.py
    20_baseline.py
    30_extract_load.py
    40_run_restated.py
    50_gate_cv.py
    60_restatement_slice.py
    70_report.py
  results/             (committed: per-question jsonl, tables, figures)
```

---

## 7. Component specs

### 7.1 LLM (`llm.py`)
- One OpenAI-compatible client used by BOTH arms. Same model, temperature 0, same max context tokens for retrieved content.
- Model: whatever is cheapest and reliable on the account (e.g. DeepSeek-V3 via API, or gpt-4o-mini). Record it in `configs/default.yaml` and README.
- Retries with exponential backoff on connection errors (3 tries).
- Cost tracker printing running total; **hard cap $10** for the whole project. Abort a script if the cap would be exceeded.
- Cache every call on disk keyed by hash(model, prompt) so reruns are free.

### 7.2 Parse (`parse.py`)
- `pdfplumber` or `pymupdf` for text and tables, page by page. Keep page numbers 1-indexed to match `evidence_page_num` (verify the indexing on 3 known evidence pages).
- Detect financial-statement pages by keywords: "consolidated statements of operations", "income", "balance sheet", "financial position", "cash flows", "comprehensive income". Flag them `is_statement=True`.
- Output `data/pages.jsonl`: `{doc_name, page, text, tables, is_statement}`.

### 7.3 Extract facts (`extract.py`)
- Only `is_statement` pages (keeps LLM cost small). Plus pages cited in `evidence` for the 150 questions if not already flagged.
- LLM prompt returns strict JSON list:
  `{company, metric, metric_raw_label, fiscal_period_end (YYYY-MM-DD), period_type (FY|Q), value (number), unit (USD|USD_thousands|USD_millions|shares|pct), scale_applied_value (number in USD), doc_name, filing_date, page}`
- Normalize metric names to a fixed vocabulary of ~40 (Revenue, CostOfRevenue, GrossProfit, OperatingIncome, NetIncome, EPS_Basic, EPS_Diluted, TotalAssets, TotalLiabilities, TotalEquity, CashAndEquivalents, OperatingCashFlow, CapEx, DividendsPaid, Depreciation, InventoryNet, AccountsReceivable, AccountsPayable, LongTermDebt, ...). Keep `metric_raw_label` for anything unmapped; the schema synonyms (7.4) do the matching.
- Filing date: from the filing cover page, or SEC EDGAR metadata, or fall back to `fiscal_period_end + 60 days` and log that it is approximate.
- Validate: drop rows with non-numeric values; log the drop rate.

### 7.4 Schema (`schema.py`)
Entities: `Company`, `Metric`, `FiscalPeriod`, `Filing`.
Relation carrying the number: model each figure as a relation from a Company-metric node to a value, with:
- `event_time` = fiscal period end (so `as_of` selects the period)
- properties: value, unit, doc_name, page, filing_date
- `max_count: 1` per (company, metric, period) so a later filing's value **supersedes** an earlier one; history is kept.

Use schema synonyms so questions match: e.g. Revenue: ["net sales", "total revenue", "sales", "top line"]; NetIncome: ["net earnings", "profit", "bottom line"]; CapEx: ["capital expenditures", "purchases of property and equipment"].

**Must verify in SelfGraph docs before building** (`docs/schema.md`, `docs/resources.md`, `docs/retrieval.md`):
- Exact way to model a numeric value on a relation (property vs target entity). Pick whatever lets `max_count` and supersede work per (company, metric, period). If supersede can only key on (from, type), make the from-node `company:metric:period` (e.g. `companymetric:3m-revenue-fy2022`) and the relation `HAS_VALUE` to a value entity.
- Whether `known_at` can be set to a past filing date. `known_at` reads `created_at`, which is the real write time. **Workaround:** load filings strictly in filing-date order and keep a map `filing_date -> created_at` captured right after each filing's load. To ask "as known at filing date D", translate D to the matching `created_at`. Document this in README.
- If none of that works in time: store `filing_date` as a property, retrieve all versions, and select by filing_date in our code. Still a legit SelfGraph use (history is kept by supersede); say so honestly.

Store: `SQLiteStore("data/graph.sqlite")` for speed and zero setup. If time allows, rerun on `HydraDBStore` for the "built on HydraDB" box (check README for local node setup: `SELFGRAPH_START_LOCAL=1`).

### 7.5 Load (`load.py`)
- `graph.insert.facts(...)` for statement facts, in filing-date order.
- `graph.insert.text(text, source_id=f"{doc_name}#p{page}")` for every page (non-statement pages too) so retrieval returns citable passages for narrative questions. Passages only come back from `insert.text` with a `source_id`.
- Use `level="balanced"` (free, deterministic) for retrieval; only extraction uses the LLM.

### 7.6 Question parsing (`qparse.py`)
LLM (or regex first, LLM fallback) returns:
`{company, metrics: [..], periods: [..], mode: "current" | "as_originally_reported", needs_calc: bool, kind: "numeric" | "narrative"}`

### 7.7 Answer (`answer.py`)
1. For each (company, metric, period): `graph.retrieve(query, as_of=period_end)` (and `known_at=` mapped filing time when `mode == as_originally_reported`).
2. `graph.check_answerable(question)` -> `verdict` and `missing`.
3. Gate score = combination of: answerable verdict (full / partial / none), fraction of required (metric, period) pairs found as facts, whether each has a source page. Simple and explainable; e.g. `score = found_pairs / required_pairs` if verdict != none else 0.
4. If `score < threshold` -> output `REFUSE` with what was missing.
5. Else send retrieved facts and passages to the LLM with instructions: compute from given numbers only, show the formula, cite `doc#page`, answer in the units the question asks.
6. Narrative questions: use retrieved passages (`result.context`), same gate on whether any passage from the right company and period was returned.

### 7.8 Vector RAG baseline (`baseline.py`)
- Same pages, chunked at ~512 tokens with 64 overlap, ONE shared index across all docs (paper's "shared vector store").
- Embeddings: `BAAI/bge-small-en-v1.5` on CPU (free, fast) via sentence-transformers; FAISS or numpy cosine.
- Top-k = 8, same max retrieved tokens as Restated.
- Same answer LLM and prompt, minus graph facts. The baseline may also refuse; record refusals.
- Optional second baseline if time: per-document index (filter to the right `doc_name`), which is the paper's stronger setup.

### 7.9 Grading (`grade.py`)
Three buckets, matching the paper: `correct`, `incorrect`, `refused`.
- Numeric: extract number from prediction; correct if within 1% relative or matching after rounding to the gold's precision. Handle units (millions vs billions) and percent vs ratio.
- Non-numeric: LLM grader (temperature 0) given question, gold answer, justification, prediction. Output one bucket plus a one-line reason.
- **Manual audit**: hand-check 30 random graded items (both arms), report grader agreement. Required for credibility.

### 7.10 Gate threshold (`50_gate_cv.py`)
- Never tune on the test items. Stratified 5-fold CV by `question_type`: pick threshold on 4 folds, score the held-out fold, aggregate.
- Report the full curve: threshold vs (correct, incorrect, refused). The point to sell is **incorrect rate**, the dangerous bucket.

---

## 8. Metrics and outputs

Main table (both arms, plus paper rows marked "2023, reference only"):

| System | Correct | Incorrect | Refused | $/q | p50 latency |
|---|---|---|---|---|---|

Also:
- Per `question_type` breakdown.
- Error taxonomy for the baseline on 30 failures: wrong company, wrong year, wrong metric, calc error, retrieval miss. **Wrong-year count is the key stat** for the pitch.
- Restatement slice table: for each item, gold original, gold restated, vector answer, Restated answer (both modes), with `doc#page` citations.
- `graph.diff(since, until)` printout for one restatement as the "hard case" demo.
- 95% bootstrap CI on correct and incorrect rates (n=150 is small; say so).

All per-question outputs saved to `results/*.jsonl` so anyone can re-grade.

---

## 9. Timeline (IST, Dec 14 to 15)

Assumes Apart submission done by 5:30 PM Dec 14.

| Time | Task | Done when |
|---|---|---|
| 5:30 to 6:30 PM | Repo skeleton, `llm.py` with cap and cache, download questions and PDFs | 150 questions loaded, PDFs on disk |
| 6:30 to 8:00 PM | Parse PDFs, run vector baseline end to end, grade | First baseline table in STATUS.md |
| 8:00 to 11:00 PM | Extract statement facts, schema, load SelfGraph | `graph.sqlite` built, spot-check 10 facts against PDFs |
| 11:00 PM to 2:00 AM | qparse, retrieve, gate, answer; full run on 150 | Restated raw results |
| 2:00 to 3:30 AM | Gate CV, grading, manual audit of 30 | Final main table with CIs |
| 3:30 to 5:30 AM | Restatement slice (15 to 20 items), diff demo | Slice table |
| 5:30 to 7:30 AM | README, figures, 60 to 90s demo video | Repo public, video uploaded |
| 7:30 to 8:00 AM | Submit (form, Discord post, X post tagging @hydra_db) | Confirmation screenshot saved |
| 8:00 to 9:00 AM | Buffer only | |

## 10. Cut list (in this order, if behind)
1. Landing page (stretch).
2. HydraDBStore rerun (keep SQLiteStore).
3. Per-document vector baseline.
4. Restatement slice shrinks to 8 to 10 items, then to 3 hand-picked showcase items.
5. Narrative questions: report numeric-only results as the headline and narrative separately.

**Never cut:** fair same-model baseline, held-out gate threshold, 3-bucket grading, manual audit, honest limitations.

---

## 11. README outline
1. Headline number (incorrect rate, Restated vs vector RAG, same model) and one comparison bar.
2. The problem in 3 lines (same number in many filings; restatements).
3. Method: bitemporal graph, supersede, `as_of` / `known_at`, abstain gate.
4. Results table, per-type breakdown, wrong-year error stat.
5. Hard case: one restatement, both answers, `graph.diff` output.
6. Reproduce: exact commands, model, cost, runtime.
7. Limitations: n=150, one model, extraction errors, filing-date approximations, restatement slice is derived, paper numbers are 2023 reference only, where Restated loses (narrative/judgment questions).
8. Credits: FinanceBench (Patronus AI, noncommercial licence for the open sample), SelfGraph / HydraDB.

## 12. Submission checklist
- [ ] Registered on luma.com/hlswhrnt
- [ ] Discord #hackathon rules re-read: submission format, whether a derived slice is allowed, exact deadline
- [ ] Public repo with README, results/, reproducible scripts
- [ ] Demo video (60 to 90s): problem, one restatement live, results table
- [ ] Post on X tagging @hydra_db with headline number and repo
- [ ] Screenshot of submission and timestamp saved (organiser replies have been slow in past hacks)

---

## 13. Risks

| Risk | Mitigation |
|---|---|
| PDF tables parse badly | Restrict to statement pages; LLM extraction from page text; spot-check 10 facts |
| SelfGraph API differs from this PRD | Read `docs/` first (schema, resources, retrieval, trust). Adapt modelling, keep the bitemporal idea |
| `known_at` can't take past dates | Chronological load and created_at map, or filing_date property (7.4) |
| Restated loses on narrative questions | Expected. Report per type; the claim is about numeric and temporal correctness and fewer wrong answers |
| LLM cost/time | Disk cache, statement pages only, $10 hard cap, cheap model |
| Grader bias | Same grader for both arms, manual audit of 30, publish all outputs |
| Running out of time | Follow the cut list; submit at 8:00 AM regardless |

---

## 14. Handoff notes for an agent picking this up
- Start by reading `STATUS.md`; it is the source of truth for what's done.
- Update `STATUS.md` after every script finishes: numbers, decisions, anything excluded and why.
- Commit after each phase with tags `v0-baseline`, `v1-graph`, `v2-results`, `v3-submission`.
- Don't change the model mid-run. If you must, rerun BOTH arms.
- Don't report any number tuned on the items it's reported on.
- Ask Ananya before: making the repo public, posting anything, or spending past $10.
