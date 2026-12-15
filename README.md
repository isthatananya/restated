# Restated

**Every number has a past.**

RAG finds the number that looks right. Restated finds the number that was right, on any date.

[Live app](https://restated-filings.vercel.app) · [Proof](https://restated-filings.vercel.app/proof) · [Method](https://restated-filings.vercel.app/method) · Loom (link coming)

![Restated landing page](docs/img/hero.png)

Built on HydraDB and SelfGraph for the HydraDB Prove It hackathon. 50 large caps, 843 core revision events, every
value cited to an SEC accession.

## Results at a glance

| Measure | Vector RAG | Restated |
|---|---|---|
| FinanceBench strict, correct / incorrect / refused (of 150) | 48 / 23 / 79 | **73** / 36 / 41 |
| FinanceBench best-effort, correct / incorrect / refused (of 150) | 60 / 55 / 35 | **81** / 61 / 8 |
| Restatement slice, as originally reported | 4/16 | **13/16** |
| Restatement slice, as currently reported | 4/16 | **10/16** |
| HydraDB replay, FinanceBench graph reads identical to SQLite | | **150/150** |

Strict mode: 16.7 percentage points more correct (paired 95% CI 10.0 to 23.3). Restated answers more often (109 vs 71)
at about the same precision (67% vs 68% of answered questions), so it also makes more errors. The abstain gate did not
significantly reduce errors (see [Limitations](#limitations)). `make eval` regenerates every number from this repo.

![FinanceBench strict: correct, incorrect, refused](docs/img/fig_financebench.png)

![Restatement slice: as originally and as currently reported](docs/img/fig_slice.png)

## Product

**Revision events.** Every later filing that changed a core figure, with the filing's own explanation. J&J's
February 2024 10-K recast FY2022 after the Kenvue separation:

![J&J revision events with the Kenvue quote](docs/img/product_events.png)

**Time machine.** Pick a period, drag the date, and each figure shows the version known then, linked to its filing:

![J&J FY2022 income statement as known on 16 Feb 2023](docs/img/product_timemachine.png)

**Radar.** 50 large caps ranked by revision events, with core and total figure counts:

![Radar of 50 companies](docs/img/product_radar.png)

## How it works

Every reported figure has two dates: the fiscal period it describes (`as_of`) and the day investors could see it
(`known_at`). Restated loads each SEC filing into a SelfGraph bitemporal graph in filing-date order. A figure is an
edge from a company metric to a value with `event_time` set to the period end. When a later filing reports the same
period with a different value, SelfGraph supersedes the old edge instead of deleting it, so history is kept and any
date can be replayed.

```
                         known_at (when investors could see it)
                         2023-02-16 10-K           2024-02-16 10-K
                              │                         │
as_of FY2022 (period end) ────●  $94.943B ──superseded──●  $79.990B
                              │  (kept in history)      │  (current)

read(as_of=FY2022, known_at=2023-03-01)  ->  $94.943B   as originally reported
read(as_of=FY2022, known_at=today)       ->  $79.990B   as currently reported
```

### What runs on HydraDB

- **Live API** (Modal, `api/`): `/ask` and `/health` read through SelfGraph's `HydraDBStore` on a HydraDB 0.5.0 node
  inside the Modal container. Each response reports `store`; production returns `store=hydradb`. Historical reads for
  JNJ, AAPL and AMZN match SQLite 6 of 6 (`scripts/90_verify_hydra.py`, `results/hydra_product_parity.json`).
- **FinanceBench graph:** imported into HydraDB with original ids, `event_time`, write clocks and invalidations
  (`make hydra`, `scripts/91_hydra_financebench.py`). Every graph read for all 150 questions (facts, missing needs,
  answer context, coverage score) is identical to SQLite, 150 of 150, replayed from the model cache with zero model
  calls (`results/hydra_financebench_parity.json`). `check_answerable` exceeds HydraDB 0.5.0's fixed 30 s query
  limit on this graph, so the published FinanceBench numbers were computed on SQLiteStore and that call is not compared.
- **Not on HydraDB:** the static site reads exported version histories; batch builds (export, cards, memos,
  RestateBench) use SelfGraph's SQLiteStore.

## MCP server and point-in-time CSV

```json
{"mcpServers": {"restated": {"command": "python", "args": ["<repo>/api/mcp_server.py"]}}}
```

Tools: `get_figure(ticker, question, known_at)` reads through the same SelfGraph store as the live API (HydraDB, or
SQLite with `RESTATED_STORE=sqlite`); `what_changed(ticker, since)`, `explain_change(ticker, accession)` and
`pit_csv(ticker, known_at)` read the exported version histories. Tested over stdio: JNJ FY2022 sales known on
2023-03-01 is 94,943,000,000 and on 2024-03-01 is 79,990,000,000. Each company page also has **Download CSV as
known on the selected date**: every core figure with its filing, accession and originally reported value.

## Who pays

Equity research (models built on recast numbers), audit and forensic teams (revisions are leads), quant funds
(point-in-time fundamentals without look-ahead) and data vendors and AI builders (cited, versioned figures for
copilots). Wedge: free radar, time machine and share cards; paid alerts when a new filing revises a followed figure;
a point-in-time API and MCP tools. Incumbents (Bloomberg and FactSet point-in-time data, Audit Analytics for
restatements) are strong and expensive and rarely show the figure-level diff with its filing. Full pitch, buyers,
pricing sketch and why a bitemporal graph fits: [restated-filings.vercel.app/why](https://restated-filings.vercel.app/why).

## Run the product

Use Node 22 or 24. No credentials or local FinanceBench files are needed.

```sh
cd web
npm ci
npm run dev
```

Open http://localhost:3000. For production run `npm run build` and `npm start`. On Vercel, import isthatananya/restated, set Root Directory to `web`, choose Next.js and deploy main. The linked production project is `restated-filings`. Set NEXT_PUBLIC_API_URL to the Modal service URL for optional live tickers. The default dataset and six saved JNJ comparisons work offline from that service.

## Rebuild the product data

Install requirements.txt in a Python 3.12 environment and set SEC_USER_AGENT locally. Run `python scripts/80_export_static.py` from the repo root. It refreshes the SEC cache daily and reuses cached explanations. Add `--classify` for metered local processing with OPENAI_BASE_URL and OPENAI_API_KEY. Set PYTHONPATH to src for `python scripts/82_demos.py`. These six examples compare sparse TF-IDF retrieval on two annual filings against the same passages with graph facts. Both arms use the same prompt and GPT-4o-mini. Saved outputs can contain mistakes.

Deploy the optional lookup service with `python -m modal deploy api/modal_app.py` using a Modal secret named restated-sec containing only SEC_USER_AGENT. Companyfacts persists in a Modal volume. A single container limits callers to ten requests per IP per minute. Public comparisons are restricted to saved answers. No paid model key belongs on either host.

## Share cards

Run `python scripts/84_cards.py` after npm ci in web and with Chrome installed. Each 1200 by 630 PNG cites the two accession numbers. The JNJ card uses FY2022 sales. Other cards use the opening statement move.

## Reading the radar

Core means 41 fixed XBRL concepts, with USD movement strictly above both 0.5% and $1 million. Each accession is one event. A figure that changes twice counts once in core figures and appears in both events. Show all revisions includes smaller moves, other units and footnotes. Earlier and later issuers of XOM are processed separately. The timeline reflects filings represented in SEC companyfacts.

A change can come from accounting presentation, a corporate separation, tagging inconsistency or a correction. An event label is evidence about the filing, not a conclusion about every figure. Missing evidence stays pending or unclear. A convenience review of ten Apple and ten Amazon quotes found 20 of 20 supported the category (18 reclassifications, two accounting changes). This is a quote check, not a cause-accuracy estimate. See [review](results/event_evidence_audit.csv).

## The problem

Every 10-K prints the current year and one or two prior years side by side, so "FY2021 revenue" lives in the
FY2021, FY2022 and FY2023 filings. Companies also restate and reclassify, so those copies can disagree. A shared
vector store returns whichever chunk looks closest: it mixes companies and years, and it cannot tell "as originally
reported" from "as later restated".

## Method

```
PDFs -> parse (PyMuPDF, 12,013 pages) -> statement pages (514) -> LLM fact extraction (21,447 facts)
     -> SelfGraph (SQLiteStore), one insert per filing, in SEC filing-date order (EDGAR, 84/84 matched)
question -> qparse (company, every (metric, period) a formula needs, mode)
         -> bitemporal graph reads  and  the same top-8 passages the baseline gets
         -> abstain gate (fact coverage, threshold by 5-fold CV)  -> answer with [doc p.N] citations, or refuse
```

- **One node per (company, line item, period type)**, e.g. `companymetric:3m-capex-fy`. Each reported figure is a
  `Value` entity; `CompanyMetric -HAS_VALUE-> Value` carries `event_time` = fiscal period end, with
  `from.max_count = 1` and `contradiction="supersede"`.
  - `as_of=<period end>` selects that period's figure. A returned relation whose `event_time` is not the asked
    period is treated as a miss, never a substitute (that substitution is the wrong-year error).
  - A later filing that restates a period writes the same `event_time` later, so it **supersedes** the old value;
    the old version stays in history.
  - `known_at` reads what the graph held at a time. It cannot be backdated (it reads `created_at`, the real write
    time; verified in `scripts/05_selfgraph_probe.py`). So filings are loaded strictly in filing-date order and the
    write clock is captured after each filing (`data/known_at_map.json`). "As originally reported" =
    `known_at = map[original filing]`.
- **Hybrid context**: Restated gets the graph facts for the question's (company, metric, period) pairs, each with
  filing and page citation, plus exactly the same top-8 passages as the baseline (same index, same retriever).
- **Abstain gate**: three signals were declared before selection:
  - fact coverage: the fraction of needed (metric, period) facts found in the graph, or for questions that need no
    statement facts, whether a retrieved passage comes from the asked-about company's filings;
  - the `check_answerable` verdict;
  - coverage halved when the answer states uncertainty.

  The signal and its threshold are picked jointly by stratified 5-fold CV on the 130 non-dev questions (objective:
  correct minus incorrect on the training folds). Each held-out question is gated with its own fold's choice.
- **Baseline**: one shared FAISS index over all 84 filings (26,146 chunks of 512 tokens, 64 overlap),
  `text-embedding-3-small`, top-8, 6,000-token context, same answer model and prompts, same grader.
- **Two prompt modes** for both arms: *strict* (refuse if a needed number is missing) and *best-effort* (must answer,
  state uncertainty). The gate applies on top of Restated best-effort.
- Model: `openai/gpt-4o-mini`, temperature 0, both arms, all grading.

## Results

Full tables, per-type breakdowns and paired differences: `results/report.md` (generated by `scripts/70_report.py`).
CIs are 10,000-sample bootstrap 95% intervals over questions. Paired difference in correct answers, Restated minus
vector RAG: +16.7 pp strict (+10.0 to +23.3), +14.0 pp best-effort without the gate (+6.7 to +21.3).

### All 150 questions

| System | Correct | Incorrect | Refused | Correct 95% CI | Incorrect 95% CI |
|---|---|---|---|---|---|
| Vector RAG, strict | 48 (32.0%) | 23 (15.3%) | 79 (52.7%) | 24.7 to 39.3 | 10.0 to 21.3 |
| Vector RAG, best-effort | 60 (40.0%) | 55 (36.7%) | 35 (23.3%) | 32.0 to 48.0 | 29.3 to 44.7 |
| Restated, strict | 73 (48.7%) | 36 (24.0%) | 41 (27.3%) | 40.7 to 56.7 | 17.3 to 31.3 |
| Restated, best-effort with gate (CV) | 54 (36.0%) | 48 (32.0%) | 48 (32.0%) | 28.7 to 44.0 | 24.7 to 39.3 |
| *Restated, best-effort, no gate (reference)* | 81 (54.0%) | 61 (40.7%) | 8 (5.3%) | 46.0 to 62.0 | 32.7 to 48.7 |
| *Vector RAG, strict, bge-small-en-v1.5 (PRD arm, secondary)* | 48 (32.0%) | 22 (14.7%) | 80 (53.3%) | 24.7 to 39.3 | 9.3 to 20.7 |
| *GPT-4-Turbo with shared vector store (FinanceBench paper, 2023)* | | | | 81% incorrect or refused combined; reference only, different model and setup | |

### 130 untouched questions (the 20 dev/smoke items removed)

| System | Correct | Incorrect | Refused |
|---|---|---|---|
| Vector RAG, strict | 38 (29.2%) | 23 (17.7%) | 69 (53.1%) |
| Vector RAG, best-effort | 49 (37.7%) | 52 (40.0%) | 29 (22.3%) |
| Restated, strict | 60 (46.2%) | 30 (23.1%) | 40 (30.8%) |
| Restated, best-effort with gate (CV) | 43 (33.1%) | 42 (32.3%) | 45 (34.6%) |
| *Restated, best-effort, no gate* | 67 (51.5%) | 55 (42.3%) | 8 (6.2%) |

Cost: about $0.0009 per question for Restated (including question parsing) vs $0.0006 to $0.0007 for vector RAG.
p50 latency is 8 to 9 s vs 1 to 5 s, mostly `check_answerable`.

Where the gain comes from: metrics-generated questions (statement numbers) go from 19 correct to 39 correct in
both modes. On domain-relevant and novel-generated (narrative) questions Restated is roughly level with the
baseline in correct answers and **worse** in incorrect ones (see Limitations).

### Restatement slice (the hard case)

Mined from the corpus: same company, same printed line item, same period, printed in two consecutive filings with
values more than 0.5% apart (78 candidates). I read both pages for 28 and kept 16 genuine restatements, recasts
and reclassifications (`results/restatement_confirmed.json`, rejections listed there). Each item is asked twice,
naming the original filing for the "as originally reported" version. Grading is within 0.1%; "other version"
means the answer is the figure from the other filing.

| Arm, mode | As originally reported: correct / incorrect / other version / refused | As currently reported |
|---|---|---|
| Vector RAG, strict | 5 / 0 / 0 / 11 | 3 / 0 / 3 / 10 |
| Vector RAG, best-effort | 4 / 10 / 0 / 2 | 4 / 6 / 3 / 3 |
| Restated, strict | **13** / 1 / 0 / 2 | **10** / 1 / 2 / 3 |
| Restated, best-effort | **13** / 2 / 0 / 1 | **10** / 2 / 2 / 2 |

How the graph keeps both versions, for Adobe's FY2016 "Debt and capital lease obligations" (restated in the FY2017
10-K; `results/restatement_diff_example.txt`):

```
graph.diff(since=<known_at before ADOBE_2017_10K>, until=<known_at after>, entity=companymetric:adobe-debt-and-capital-lease-obligations-i)
relation_added    event_time=2017-12-01 value=1881421 doc=ADOBE_2017_10K p57
relation_added    event_time=2016-12-02 value=1892200 doc=ADOBE_2017_10K p57
relation_retired  event_time=2016-12-02 value=1902068 doc=ADOBE_2016_10K p61
neighbors(as_of=2016-12-02, known_at=after original filing) -> 1902068 (ADOBE_2016_10K)
neighbors(as_of=2016-12-02, current)                       -> 1892200 (ADOBE_2017_10K)
```

(The diff also lists the new relation as retired, an artifact of how `diff` reports a superseding insert within one
window; the reads below it are the authoritative check.)

### Error taxonomy (vector RAG best-effort errors)

A seeded sample of 30 of its 55 incorrect answers, each read by hand (`results/error_taxonomy.json`):

| Retrieval miss | Other (narrative, judgment, misread, grader) | Wrong metric | Wrong company | Wrong year | Calc |
|---|---|---|---|---|---|
| 10 | 8 | 5 | 3 | **2** | 2 |

**Wrong year: 2 of 30.** On ordinary FinanceBench questions, wrong-year confusion is rare. Missing pages and
wrong line items dominate. Wrong year only becomes the main failure when two versions of a number exist, and that
is what the restatement slice tests. An LLM pre-labeller agreed with my labels on 18 of 30.

### Grader audit

I hand-checked 30 graded rows across the four configs (`results/grader_audit.json`) and agreed with 29. The one
disagreement, plus two more seen during the taxonomy review, is the same pattern: the grader marks rounding-level
differences incorrect (Boeing tax rate -14.74% vs gold -14.76%; 0.389 vs 0.40 USD bn). These are left as graded.

## RestateBench (lookup sanity check)

Graph and answer key share the same SEC source.

A structured lookup diagnostic on 188 questions across 47 companies. Both arms receive the same GPT-4o-mini prompt and eight sparse TF-IDF passages over the same two primary filings. Restated additionally receives a graph fact addressed by the exact concept, period and requested version. This tests version selection under favorable conditions. It does not test question parsing or generalize to open-ended financial analysis.

| Outcome | Vector RAG | Restated |
|---|---|---|
| Correct | 27/188 (8.51 to 20.74%) | 187/188 (98.40 to 100%) |
| Incorrect | 106/188 (48.40 to 64.36%) | 1/188 (0 to 1.60%) |
| Refused | 55/188 (20.74 to 37.77%) | 0/188 (0 to 0%) |
| Other version, included in incorrect | 9/94 (4.26 to 17.02%) | 0/94 (0 to 0%) |

Parentheses give 95% company-cluster bootstrap intervals. Paired correct-rate difference 85.11 percentage points (78.72 to 90.96). The one graph-assisted miss was PepsiCo original long-term debt. Zero observed events give a degenerate bootstrap interval, not evidence of zero risk. See [questions, outputs and datasheet](bench/README.md). It is separate from the PDF-based FinanceBench evaluation above.

## Reproduce

```bash
cp secrets.example .env   # OPENAI_API_KEY, OPENAI_BASE_URL (only needed for metered reruns)
make setup                # Python 3.12 venv, SelfGraph pinned to 955879a
make eval                 # every FinanceBench, slice and RestateBench number, then a check that none changed
```

`make eval` from a fresh clone (about 1 minute) recomputes gate CV, bootstrap CIs, the slice summary, RestateBench
scores and `results/report.md` from the committed per-question outputs, and fails if any committed number changes.
With local data (`make data graph`, about $0.50 metered) it first replays the whole FinanceBench pipeline from the
model cache with `RESTATED_CACHE_ONLY=1`, zero model calls. `make hydra` replays the graph reads on HydraDB (Docker).
FinanceBench text and PDFs are CC BY-NC, downloaded by `make data`, never committed.

Step by step, as `make data graph eval` runs it:

```bash
uv venv --python 3.12 && uv pip install -e . "selfgraph[llm] @ git+https://github.com/hydra-db/selfgraph@955879a4f6b8e70c88c21b46302fe44f98877b69"
cp secrets.example .env   # OPENAI_API_KEY, OPENAI_BASE_URL (OpenAI-compatible router)
python scripts/00_download.py          # FinanceBench questions + the 84 referenced PDFs (not redistributed here)
python scripts/10_parse.py
python scripts/30_extract.py && python scripts/25_filing_dates.py && python scripts/31_load.py
python scripts/20_baseline.py api       # builds the shared vector index
python scripts/41_run_configs.py        # 4 configs x 150 questions, graded
python scripts/50_gate_cv.py && python scripts/70_report.py
python scripts/60_restatement_slice.py run && python scripts/60_restatement_slice.py diff
```

- selfgraph is pinned to commit `955879a` (0.3.1.dev0): PyPI 0.3.0 has no `SQLiteStore` and differs from the docs.
- The graph is loaded with `resolver="exact"`: the default resolver merged 207 entities on alias matches.
- Every LLM call is cached on disk and metered in `results/spend_ledger.jsonl`.
- Per-question outputs are in `results/*.jsonl` keyed by `financebench_id` (question and gold text are omitted
  because FinanceBench is CC BY-NC; re-join them from the dataset to re-grade).

## Limitations

- **The gate is weak.** Fold choices were unstable: `check_answerable` verdict at 1.0 in two folds, hedged coverage
  at 0.3 in two, and no gate in one (`results/gate_cv.json`). It refused 43 items, of which only 13 were incorrect
  without the gate and 27 were correct. Gated Restated is incorrect on 32.0% vs
  36.7% for best-effort vector RAG (-4.7 pp, CI -12.7 to +2.7; -7.7 pp on the 130 untouched, CI -16.2 to +0.8), which
  is not significant.
- **Where Restated loses.** On domain-relevant and narrative questions the facts block adds confident wrong
  answers: best-effort domain-relevant incorrect is 29 vs 21. In best-effort mode, 6 questions the baseline got
  right Restated got wrong, against 27 the other way. Restated's ungated incorrect rate (40.7%) is higher than the
  baseline's (36.7%) because it answers more, refusing 5% vs 23%. In the slice, one parse error (Amazon "change in
  accounts payable" read as the AP balance) fails both versions.
- **Dev items.** 20 smoke questions were used to debug the pipeline. Every table is also shown on the 130 untouched
  questions, and the gate threshold is fit only on the 130 (5-fold CV).
- **Extraction quality.** In a 10-fact spot check, the vocabulary mapping was wrong for 2 of 10 (JPM asset-management
  fees mapped to Revenue; Amcor raw materials mapped to InventoryNet). Printed-label keys keep those rows readable,
  but metric-level lookups can miss or mismatch.
- **`check_answerable`** on the raw question always returned "partial" on this 23k-entity graph and took 6 to 30 s.
  It is called with explicit terms (company plus metrics) instead. It is still the main latency cost.
- **Context size.** Restated sees the baseline's passages plus up to 40 fact lines, so it gets slightly more tokens.
- **The paper's 2023 numbers** (GPT-4-Turbo) are a reference only: different model, prompts and grader.
- **known_at** comes from load order, not real filing timestamps: SelfGraph cannot backdate writes. The filing-date
  map stands in for "as of filing date".
- **n = 150** gives wide CIs (about ±8 pp). The slice is 16 items, hand-selected from mined candidates.
- The grader is gpt-4o-mini, with a numeric 1% fast path. It is slightly strict on rounding (see audit).

- **Product ingest speed.** A cold SelfGraph build for one company took about 63 s for JNJ (cached reads 0.14 s),
  above the 30 s target. The live Modal lookup projects SEC companyfacts directly to stay fast.
- **Coverage gaps stay explicit.** XOM moved to a new holding-company CIK with little history; the export joins the
  predecessor (CIK 34088) and keeps the issuers' revisions separate. One Salesforce accession listed in companyfacts
  returned 404 on EDGAR, so its evidence is shown as missing. Many cause labels remain unclear.
- **Units errors in the source data.** Bank of America's largest core move in the export reads $1,817.9B, which looks
  like a units or scale error in the tagged data rather than a real revision. The landing page therefore ranks companies
  by revision-event count, not dollar size, and magnitudes should be checked against the linked filing.
- **Unfinished work is not shown.** The filing-signal early-warning study (26 companies, lift not estimable) and the
  PCAOB auditor join are listed under Future work and are not in the product.

## Future work

- Hosted MCP endpoint (the server runs locally over stdio today) and new-filing revision alerts.
- PCAOB Form AP join (auditor per filing) for neutral audit context.
- Early-warning score from filing signals (late notices, annual amendments, auditor changes, Item 9A language). Too few correction labels to estimate lift, so it is not in the product.

## Credits

- FinanceBench (Islam et al., 2023, Patronus AI), open sample, CC BY-NC 4.0. Data is downloaded by
  `scripts/00_download.py` and is not redistributed in this repository.
- HydraDB and SelfGraph.
