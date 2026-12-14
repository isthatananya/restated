# Restated

**Vector RAG can't tell which year's copy of a number it found. Restated can, and it refuses rather than guess.**

HydraDB "Prove It" hackathon entry. Built on [SelfGraph](https://github.com/hydra-db/selfgraph) (bitemporal graph,
supersede, `as_of` / `known_at`). Industry: equity research / audit on SEC 10-K and 10-Q filings.
Benchmark: FinanceBench open sample (150 questions, Patronus AI).

<!-- HEADLINE -->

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
         -> bitemporal graph reads  +  the same top-8 passages the baseline gets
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
- **Abstain gate**: score = fraction of the needed (metric, period) facts found in the graph; for questions that
  need no statement facts, 1 if any retrieved passage is from the asked-about company's filings. Refuse if the score
  is below a threshold picked by stratified 5-fold CV on the 130 non-dev questions (objective: correct minus
  incorrect on the training folds).
- **Baseline**: one shared FAISS index over all 84 filings (26,146 chunks of 512 tokens, 64 overlap),
  `text-embedding-3-small`, top-8, 6,000-token context, same answer model and prompts, same grader.
- **Two prompt modes** for both arms: *strict* (refuse if a needed number is missing) and *best-effort* (must answer,
  state uncertainty). The gate applies on top of Restated best-effort.
- Model: `openai/gpt-4o-mini`, temperature 0, both arms, all grading.

<!-- RESULTS -->

## Reproduce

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

<!-- LIMITATIONS -->

## Credits

- FinanceBench (Islam et al., 2023, Patronus AI), open sample, CC BY-NC 4.0. Data is downloaded by
  `scripts/00_download.py` and is not redistributed in this repository.
- SelfGraph / HydraDB.
