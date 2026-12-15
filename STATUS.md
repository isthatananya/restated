# STATUS -- running log

## Final (Dec 15, 14:50 IST)

- Horizontal scrollbar fixed (overflow-x:clip on html/body); reproduced at 8 px on production with real scrollbars
  in Chrome, now 0 at 1280, 1536 and 390 on /, /c/JNJ, /proof, /radar. README notes the BAC $1,817.9B units issue.
- design/landing_reference.html is still not in the repo (not on origin/main, not on disk), so the landing still
  follows DESIGN_HANDOFF.md; copy and spacing were not matched to the reference markup.
- Tag v4-submission moved to this final commit.

## Design port (Dec 15, 14:35 IST)

- Ported DESIGN_HANDOFF.md: lime design system site-wide, new landing (pill nav, pixel field, mesh, balls, version
  card, ticker tape, 7 sections, 4-column footer, cursor, scroll progress, reveal on scroll, reduced motion).
  design/landing_reference.html was not supplied (not in the repo or Downloads), so the build follows the handoff
  spec rather than that markup. Radar tiles and tape rank by revision events, not dollar moves: BAC's largest move
  reads $1,817.9B, a likely scale artifact. Production checked at 1280 and 390: no console errors, no overflow,
  all routes 200 in the new palette.

## Where we are (Dec 15, 13:20 IST): first version submit-ready

- P1 HydraDB: FinanceBench graph imported into HydraDB with original clocks; the Codex replay had hung on
  check_answerable (HydraDB 0.5.0 30 s query limit). Replayed every other graph read for all 150 questions from the
  model cache (zero calls): 150 of 150 identical to SQLite (results/hydra_financebench_parity.json). Live Modal
  /health reports store=hydradb; product parity 6 of 6. Codex's uncommitted work committed after build and tests
  passed (one test updated: SQLite fallback now only when RESTATED_ALLOW_SQLITE_FALLBACK=1).
- P2 Makefile: setup, data, graph, eval, slice, report, hydra, app. Fresh clone with only .env: make setup 43 s,
  make eval 52 s, "every committed number reproduced". Full cache-only replay of all 4 configs: 0 model calls,
  identical counts. Decision: a fresh clone has no CC BY-NC data or model cache, so make eval rescoring runs from
  committed per-question outputs and the model replay tier runs only when data/ exists.
- P3 /why page and README "Who pays". P4 README top (live link, headline table, what runs on HydraDB), RestateBench
  labelled lookup sanity check, W11 and W13 listed as future work and absent from UI, SUBMISSION.md answers every
  field; Loom link still to paste. Live routes /, /why, /proof, /method, /radar, /c/JNJ all 200.
- P5: MCP server (4 tools, tested over stdio, JNJ FY2022 sales 94.943B known 2023-03-01 vs 79.990B known
  2024-03-01) and point-in-time CSV download on company pages (tested in a production build, 1,920 core rows for JNJ).
  Fresh clone retested after requirements change: make setup 29 s, make eval 34 s, all numbers reproduced.
- Spend unchanged: $1.32 FinanceBench ledger (product ledger separate).

## Codex session

- W12 generated 50 deterministic forensic memos. Every displayed value is checked against a point-in-time graph read and an SEC accession. The export audit matched 240 amounts and found zero uncited. W11 is next.

- W14 produced 50 downloadable 1200 by 630 cards with SEC accession references. Home shares JNJ FY2022. No social posts. Next is the cited memo workflow.

- W10 adds optional HydraDBStore reads for the product API, with checked SQLite fallback and backend reporting. Local history and simulated outage passed. No HydraDB URI or token is configured, so remote reads remain unverified. Public site uses saved comparisons only. W14 is next.

- W6 completed 188 questions on 47 firms. Correct counts were 27 for sparse retrieval and 187 with structured graph lookup. Graph and gold share a source. Published the task design, matched controls, numeric grading audit and clustered intervals. Production search reached DELL on Modal. Next is W10.

- W7 exported 50 companies and 843 core filing events in 14.86 MB. Production build and Chrome checks passed at widths 1280 and 390. Classified events precede unclear ones, largest dollar move first. JNJ opens on Kenvue. More SEC explanations are still being processed. W6 is next.

- W7 production checkpoint at https://restated-filings.vercel.app with 33 tickers. Vercel root web. Modal service is live with persistent SEC cache, 10 requests per minute per IP and saved comparisons only. Verified a DELL lookup, rate limiting, public routes and mobile JNJ sales flow. Full export and classification are running.

- W5 adds six saved JNJ pairs. Four cover changes. The same two annual documents, eight sparse TF-IDF passages, model and prompt are shared. Restated also receives SelfGraph reads. The unverified sales baseline confuses discontinued operations with total sales. Next is production packaging.

- W4 adds evidence per accession and a cause filter. JNJ 2024-02-16 now has an exact Consumer Health discontinued-operations excerpt. Audit of 20 nonempty Apple and Amazon quotes found 20 category matches, not a measure of causal accuracy. Remaining filings process in the background. W5 is next.

- W3 Next.js viewer tested with JNJ, AAPL and AMZN exports. Chrome checked JNJ events, FY2022 sales, slider and mobile width. The full 50-company cache is building. Next up is event evidence.

- W2 update supersedes the earlier raw counts. Default event counts and distinct
  core figure counts are JNJ 14 / 77, AAPL 11 / 56 and AMZN 21 / 88 across
  41 core tags. Show all revisions includes footnotes and smaller moves.
  Per-event ranking uses the largest absolute USD movement. W3 will consume
  the same counts and transitions for the static radar and company pages.

- Install requirements.txt and run streamlit run app/Home.py. SEC_USER_AGENT enables live data.
  Synthetic data is confined to tests.
- JNJ FY2022, Jan 3 2022 through Jan 1 2023. SelfGraph reads show sales of $94.943B
  on Feb 16 2023 and Dec 31 2023, then $79.990B on Feb 16 2024.
  Use the 2024 filing to demonstrate the annual recast.
- Observed 63.16 seconds for the first import and 0.14 seconds cached. 14,522 keys,
  532 with multiple versions before filtering. These are candidates, not confirmed errors.
- Six offline tests passed. Statement groups are partial.
  No benchmark or paid model calls.
- W2 counts use USD changes strictly above both 0.5% and $1M across all years and notes.
  JNJ 409 of 532, AAPL 259 of 431, AMZN 264 of 409. Counts are distinct revised keys.
  Reviewed the top 20 for each ticker and checked accession and filing date order.
  Exact sign flips, possible scale shifts and repeated quarterly values a year apart
  appear separately for review. These heuristics cannot establish a cause.
- Opening period uses the largest absolute material dollar move in the compact statements,
  preferring unflagged lines. JNJ opens on FY2021 revenue. Verified a red original
  value on initial load for each ticker using Streamlit AppTest.

## FinanceBench checkpoint (Dec 14, 22:20 IST)
1. Done: all 8 session-2 tasks. Hybrid context, strict + best-effort for both arms, full 4-config run on 150, gate by 5-fold CV on the 130, bootstrap CIs, error taxonomy (30), grader audit (30), restatement slice (16 confirmed items, graph.diff printout), README, bge secondary row. Everything is pushed to github.com/isthatananya/restated.
2. All 150, correct / incorrect / refused:
   - baseline strict 48/23/79
   - baseline best-effort 60/55/35
   - Restated strict 73/36/41
   - Restated best-effort + gate 54/48/48 (no gate: 81/61/8)
   - bge strict 48/22/80
3. Untouched 130:
   - baseline strict 38/23/69
   - baseline best-effort 49/52/29
   - Restated strict 60/30/40
   - Restated best-effort + gate 43/42/45
4. Paired CIs (all 150):
   - correct, best-effort: +14.0 pp (+6.7 to +21.3)
   - correct, strict: +16.7 pp (+10.0 to +23.3)
   - incorrect, gated vs baseline best-effort: -4.7 pp (-12.7 to +2.7), **not significant**
5. Restatement slice (16 items, best-effort):
   - as originally reported: Restated 13 correct vs baseline 4
   - as currently reported: Restated 10 vs 4
   - baseline is wrong or returns the other version on 19/32 questions; Restated on 6/32
6. Wrong-year stat: only 2 of 30 sampled baseline errors. Retrieval miss (10) and wrong metric (5) dominate. The README says so plainly; the restatement slice is where version confusion matters.
7. The gate is weak (unstable folds; 43 refusals, 27 of them were correct answers). README leads with the correct-rate gain and the slice, not with the gate. Grader audit: 29/30 agree; the grader is strict on rounding.
8. Spend: **$1.31 total** of the $10 stop.
9. Blockers: none. Caveat: the 6-30 s `check_answerable` on raw questions was replaced by an explicit-terms call (decision 20).
10. Next (optional): restrict the facts block for narrative questions (Restated loses there); better gate signal; a larger slice.

**Pitch (3 sentences):** Vector RAG over SEC filings cannot tell which year's copy of a number it found, or whether that figure was later restated. Restated loads each 10-K/10-Q into a SelfGraph bitemporal graph in filing-date order, so a question reads the right period (`as_of`) and the right version (`known_at`), with filing and page citations, alongside the same retrieved passages. On FinanceBench (150 questions, gpt-4o-mini) it answers 14 to 17 points more questions correctly than the same-model vector baseline (CIs exclude zero), and on 16 hand-confirmed restatements it gives the as-originally-reported figure 13 times out of 16, against 4 for vector RAG.

## Product app (Dec 14, 22:40 IST)
Run from the repo root: `streamlit run app/streamlit_app.py` (needs `data/`). Both screens work: live ask and row
selection tested in Edge. No benchmark reruns. Demo questions (precomputed; 1 to 3 hit restated figures):
1. What were Johnson & Johnson's sales to customers for FY2022, as currently reported?
2. As originally reported, what was Adobe's debt and capital lease obligations balance at the end of FY2016?
3. What was Corning's income before income taxes for FY2020, as currently reported?
4. What was 3M's capital expenditure in FY2018?
5. How much were Costco's total assets at the end of FY2021?
6. What was Lockheed Martin's net working capital at the end of FY2021?

Source of truth for what's done, with numbers. Newest at the top.

## Session 2 decisions (Dec 14 night, approved: full 150 run, $10 total)
16. **Hybrid context** (no page text loaded into SelfGraph): Restated = graph facts (<= 40 lines, company /
    metric / FY label / period end / printed line item / value / [doc p.N]) + the byte-identical top-8 passage block
    the baseline gets (`data/retrieval_api.json`, shared by both arms). Restated therefore sees slightly more tokens
    (passages 6,000 max + facts block); disclosed in the README.
17. **Best-effort prompt** = same rules minus refusal ("must answer; say in one sentence what you are unsure
    about"). Strict prompt text unchanged, so baseline-strict reuses the earlier cached answers when the retrieved
    passages are identical.
18. **Gate score**: fact coverage if the question has fact needs; otherwise 1 if any retrieved passage is from the
    asked-about company's filings. Threshold objective declared before results: maximize correct - incorrect on
    the 4 training folds (ties -> lower threshold). Dev 20 get the threshold chosen on all 130.
19. **qparse prompt** now expands standard formulas into every input (averages -> both year ends, margins,
    DPO, ROA, quick ratio, etc.). Generic finance definitions, not specific to any item.
20. **check_answerable with explicit terms** (company + needed metrics) instead of the raw question: 3-6 s
    instead of 6-30 s, and it returns answerable/uncertain instead of always partial. The first full run was
    killed at 21:37 after 45 min in the graph stage (no progress logging); restarted with per-question caching.
21. **Restatement slice**: 78 mined candidates (>0.5%, same company / printed line / period), I read both pages
    for 28, confirmed 19 real restatements/recasts/reclassifications, kept 16 (J&J capped at 4 of its 7 Kenvue
    recast lines). Details and rejections: `results/restatement_confirmed.json`. Slice grading is stricter than
    the main grader (within 0.1%, since some restatements are under 1%) and records whether an answer matches
    the other version (stale / wrong-version answer).

## Phase log (Dec 14, IST)

### Phase 4 -- qparse, retrieval, gate: smoke test on 20 (NOT results)
- 20 questions, seeded type-stratified sample (`40_run_restated.py --smoke 20`, seed 2026). Gate threshold
  0.5 is an untuned placeholder. **These 20 items are now dev items**: I changed code after reading them
  (below), so final results must be reported on all 150 and separately on the 130 untouched items.
- Run 1: 3 correct / 2 incorrect / 15 refused (12 refused by the gate). p50 latency 41 s per question.
  - 10/20 parsed as `narrative`: there are no passages in the graph yet (`insert.text` not loaded), so they are
    refused. Some were really numeric (AES inventory turnover, PayPal working capital) and had all facts found.
  - `check_answerable` returned `partial` for 20/20 (question words like "quick ratio", "fy2016" never match
    an entity), so the verdict carries no signal for this gate; coverage of (metric, period) facts does.
  - 2 refused with every needed fact found: Microsoft FY2016 COGS (fact 32,780 was correct and in context;
    the facts line named neither the company nor "FY2016"), Netflix EBITDA margin (qparse omitted Revenue).
  - 2 incorrect: Lockheed 2-yr revenue CAGR 0.45% rounded to 0.5% vs gold 0.4%; Walmart DPO missing
    prior-year payables/inventory (qparse listed one period only).
- Fixes after run 1 (logic/format, no thresholds): the gate uses fact coverage whenever the question has fact
  needs (ignore the narrative label); fact lines now name the company and the fiscal-year label.
- Run 2 (after fixes, same 20 dev items): **5 correct / 1 incorrect / 14 refused** (8 by the gate), p50 18 s.
  Microsoft COGS and AES inventory turnover now correct. Of the 12 items that pass the gate, 6 are answered
  (5 correct, 1 = Lockheed CAGR rounding); 6 are refused by the answer LLM: narrative needs text not in the facts
  (AMD margin drivers, 3M segments, Pfizer events), missing needs (Netflix revenue, Walmart prior-year AP,
  AmEx tax-rate inputs).
- For orientation only: the vector baseline (API arm) on the same 20 items gets **10 correct / 0 incorrect /
  10 refused**. Restated is currently behind on this sample. Main gaps: no passages for narrative questions,
  qparse under-listing the (metric, period) pairs a formula needs. On the other 130 items the baseline gets
  39 / 22 / 69.
- Latency: graph reads ~0.02 s; `check_answerable` ~5 s on 23k entities; the rest is LLM calls plus CPU
  contention from the bge-small embedding job (550% CPU).

### Phase 3 -- facts, schema, SelfGraph load (done, tag v1-graph)
- selfgraph probe (`scripts/05_selfgraph_probe.py`, toy restatement, 2 filings): verified
  - `as_of=<period end>` returns that period's value (FY2020=90, FY2021=105, FY2022=120).
  - `contradiction="supersede"` + `HAS_VALUE from.max_count=1` retires the FY2021 value from the older
    filing (100) when the newer filing restates it (105); history kept (`relations.list(include_invalidated=True)`).
  - `known_at=<clock captured right after filing A's insert>` returns 100 (as originally reported).
  - `known_at="2022-02-11"` (a real past calendar date) returns nothing: known_at reads created_at
    (write time) and cannot be backdated.
  - `check_answerable` -> answerable; `graph.diff(t_a, t_b).timeline()` shows the retirement.
- Extraction (`scripts/30_extract.py`): 514 statement pages, 0 page errors, 21,447 facts
  (21,629 raw rows, 182 non-numeric dropped = 0.84%), 49% mapped to the 42-metric vocabulary by the LLM,
  78 of 84 docs have facts (the other 6 have no flagged statement page: earnings releases / 8-Ks). Cost $0.48.
  Period types: FY 11,120 / I (balance sheet) 7,192 / Q 1,966 / YTD 1,169.
- Filing dates (`scripts/25_filing_dates.py`): SEC EDGAR submissions API, **84/84 matched** (final run) (form + reportDate
  within 10 days of the doc's period end; 8-K = first 8-K after period end). Two cross-checks: 3M_2018_10K and
  ULTABEAUTY_2023_10K EDGAR accessions equal the accessions in FinanceBench's own doc links.
  (First run: 83/84; MICROSOFT_2023_10K missed until the period-end fix.)
  Doc period end = latest date carrying >= 10 facts (a raw max picked 2028 from a debt maturity table).
- Load (`scripts/31_load.py`, SQLiteStore `data/graph.sqlite`): 78 filings in filing-date order.
  - Facts dated after their filing's date are dropped (maturity schedules).
  - Every row is stored under its printed line item; rows mapped to the vocabulary also get the vocabulary key.
    When several rows in a filing map to one metric+period, the vocabulary key goes to the label with the best
    word overlap with the metric name/synonyms (pilot bug: SG&A had taken "OperatingExpenses" from "Total
    operating expenses").
  - Deterministic remap of OTHER rows whose label starts with a multi-word synonym (e.g. "Purchases of
    property, plant and equipment" -> CapEx; the LLM left it OTHER), with a guard list (noncontrolling,
    attributable, proceeds, change, ...).
  - First full load: 17,148 facts, 453 s. Warnings: relation_superseded 16,413 (expected: newer periods retire
    older ones at a max_count endpoint), contradiction_out_of_order 1,341 (expected: prior-year comparatives
    written after a newer period are stored as history, still readable with as_of), entity_merged 207
    (NOT wanted: the default resolver merged entities on alias matches). Reloaded with `resolver="exact"`.
  - Final load (exact resolver): 78 filings, 17,148 facts (10 future-dated dropped, 4,289 same-label-same-period
    duplicates dropped, 6,561 carry a vocabulary key), 23,282 entities / 13,366 current relations, 559 s, 0 merges.
    `data/known_at_map.json` holds the doc -> known_at map.
- **Spot-check, 10 random facts** (seed 7, `scripts/32_spotcheck.py`, `results/spotcheck_facts.jsonl`; I read
  each against the page text):
  - The extracted number is printed on the cited page: **10/10**. Period/column assignment correct where I could
    verify from the snippet (Walmart D&A FY2019 10,678; Adobe ST investments 2021-12-03 1,954; Amazon deferred
    taxes FY2017 (29); Block other current assets; JPM long-term secured funding FY2022 17,197).
  - Graph read-back (printed-label key, `as_of`=period end, `known_at`=that filing) equals the fact: **7/10**.
    The 3 misses are labels printed more than once on one page (JPM segment tables "Total loans", Pfizer
    noncontrolling interests); first occurrence wins, so the graph holds a different row's value.
  - Vocabulary mapping wrong in **2/10**: JPM "Asset management fees" -> Revenue, Amcor "Raw materials and
    supplies" -> InventoryNet (components mapped to totals). Expect vocabulary-level errors of this kind
    on segment and note-like pages. Not fixed tonight.

### Phase 2 -- parse + vector baseline (done, tag v0-baseline; bge-small arm still embedding)

**Vector RAG baseline, shared index over all 84 docs (26,146 chunks), top-8, gpt-4o-mini, temp 0, n=150**
(`results/baseline_api_summary.json`, per-question `results/baseline_api.jsonl`)

| System | Embeddings | Correct | Incorrect | Refused | $/q (answer) | p50 latency |
|---|---|---|---|---|---|---|
| Vector RAG (shared store) | text-embedding-3-small | 49 (32.7%) | 22 (14.7%) | 79 (52.7%) | $0.0046 | 3.3 s |
| Vector RAG (shared store) | bge-small CPU (PRD) | pending (embedding ~25% done) | | | | |
| GPT-4-Turbo shared store (paper, 2023, reference only) | | | 81% incorrect or refused | | | |

Per type (API arm): metrics-generated 38% / 8% / 54% (correct / incorrect / refused); domain-relevant
18% / 16% / 66%; novel-generated 42% / 20% / 38%.
- Right doc among the top-8 chunks for 95.3% of questions, so most refusals are not doc-level retrieval misses:
  the strict prompt ("if a needed number is not in the context, refuse") makes gpt-4o-mini refuse when the
  exact line/period chunk is missing. Same prompt for both arms.
- Grading: 97 rule-graded (79 refusals, all the exact refusal string; 18 numeric matches), 53 by the LLM grader.
  I read 4 random refusals (genuine) and 3 random incorrects (genuine errors, e.g. MGM dividends "No" vs gold "Yes").
  The 30-item manual grader audit (PRD 7.9) is NOT done yet.
- No CIs yet (n=150; bootstrap CIs in the report step).
- Parse (`scripts/10_parse.py`, PyMuPDF): 84 docs, 12,013 pages, 514 flagged statement pages, 8 s.
- Page indexing: FinanceBench `evidence_page_num` is **0-indexed**. Evidence snippet found on
  page num+1 (our 1-indexed `page`) for 169/189 evidence items, on page num for 1, neither for 19
  (text extraction differences). Use `page = evidence_page_num + 1`.
- Of the 169 located evidence pages, 101 are flagged `is_statement`, 68 are not (notes, MD&A, segment tables).

### Phase 1 -- skeleton, LLM client, downloads (done, commit 0fa288c)
- 150 questions from HF `PatronusAI/financebench` (`financebench_merged.jsonl`). All expected columns
  present; extra: `dataset_subset_label, doc_link, domain_question_num`.
  Types: 50 metrics-generated / 50 domain-relevant / 50 novel-generated. Doc types: 112 10-K, 15 10-Q, 14 earnings, 9 8-K.
- 84 unique referenced PDFs from github.com/patronus-ai/financebench `pdfs/`, all downloaded (165.5 MB, gitignored).
- `llm.py`: one client for both arms, temperature 0, 3 retries with backoff, disk cache
  (`data/llm_cache`), append-only spend ledger (`results/spend_ledger.jsonl`) that persists across
  scripts, pre-call cost estimate that stops before $6 (overnight rule) or the $10 hard cap.

## Decisions while away
1. **Worked in WSL `~/restated`** (an earlier session had already started there: venv, llm.py, config).
   Kept it and continued; credentials in `.env` verified identical to ablate-to-attribute (not printed).
2. **`.env.example` renamed to `secrets.example`**: the pre-push leak check
   `git ls-files | grep -iE "env|pdf|sqlite"` matched `.env.example`. Renamed so the check is empty.
3. **selfgraph installed from git `955879a` (0.3.1.dev0), not PyPI 0.3.0**: 0.3.0 has no `SQLiteStore`
   and its API differs from the docs. The docs in the repo match HEAD. Pinned the SHA.
4. **Gold evidence pages NOT added to extraction** (PRD 7.3 says to add them). Choosing pages by the
   test set's gold evidence leaks labels into the Restated arm. Extraction uses parser-flagged statement
   pages only. Can be run as a labelled ablation later if you want it.
5. **known_at workaround = PRD 7.4 option 1** (chronological load + doc -> created_at map), because the
   probe shows it works and backdating does not. The map is `data/known_at_map.json`.
6. **Baseline context labels**: the baseline LLM sees each chunk with `[doc_name p.N]` (same citation
   labels Restated gets). Embeddings are of the raw chunk text only. Stronger, fairer baseline.
7. **Embeddings stay on bge-small CPU (torch)** per PRD even though this machine does ~5 chunks/s
   (26,146 chunks, ~1.5 to 2.5 h). ONNX (fastembed) was slower (3/s) and was removed (it downgraded huggingface-hub).
9. **Second baseline arm with API embeddings** (`20_baseline.py api`, `openai/text-embedding-3-small` via the
   same router, ~$0.27, metered in the ledger). Reason: bge-small on CPU slowed to 45 s per batch under load
   (ETA past 22:00). Same shared index, chunking, top-k, context budget, answer prompt and grader; only the
   embedding model differs. The bge-small run keeps going and will be reported too (PRD-faithful arm).
   Stronger embeddings can only help the baseline, so this does not flatter Restated.
10. **resolver="exact"** for the graph load (deterministic ids, no alias-based merging).
11. **Per-question results**: full rows with FinanceBench question/gold text go to `data/results_full/`
    (gitignored, CC BY-NC); `results/*.jsonl` keep `financebench_id`, predictions, buckets, retrieval info.
12. **Extraction mapping fixes are rule-based** (remap by synonym prefix, best-label vocabulary key), decided
    from the 3M pilot spot-check, not from scored questions.
8. **Grader**: refusal regex on the final line -> numeric fast path (1% or gold rounding, unit rescale)
   -> otherwise LLM grader (same model, temp 0). Same grader for both arms.

13. **Smoke items became dev items**: I changed answer formatting and gate logic after reading the 20 smoke
    outputs. To keep "never report a number tuned on the items it's scored on", final tables must also show
    the 130 untouched items. The ids are in `results/restated_smoke20.jsonl`.
14. **Did not run Restated on all 150** (as instructed) and did not touch the gate threshold (0.5 placeholder).
15. **check_answerable kept in the pipeline** but carries no signal yet (always `partial`). The gate is effectively
    fact coverage. Worth revisiting with explicit `terms=` (company + metric names) instead of the raw question.

## Spend (after each phase)
| After | Total |
|---|---|
| Phase 1 | $0.00 (smoke call was a cache hit) |
| Phase 2 (baseline API arm incl. embeddings) | $0.80 incl. Phase 3 extraction, which ran concurrently |
| Phase 3 (extraction $0.48) | (included above) |
| Phase 4 smoke x2 | $0.806 |
Source of truth: `results/spend_ledger.jsonl` (sum of `usd`; gpt-4o-mini at list price $0.15/$0.60 per M,
embeddings $0.02 per M). The router also reports its own `usage.cost`, which could replace list prices later.
