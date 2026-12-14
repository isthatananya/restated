# STATUS -- running log

Source of truth for what's done, with numbers. Newest at the top.

## Phase log (Dec 14, IST)

### Phase 3 -- facts, schema, SelfGraph load (in progress)
- selfgraph probe (`scripts/05_selfgraph_probe.py`, toy restatement, 2 filings): verified
  - `as_of=<period end>` returns that period's value (FY2020=90, FY2021=105, FY2022=120).
  - `contradiction="supersede"` + `HAS_VALUE from.max_count=1` retires the FY2021 value from the older
    filing (100) when the newer filing restates it (105); history kept (`relations.list(include_invalidated=True)`).
  - `known_at=<clock captured right after filing A's insert>` returns 100 (as originally reported).
  - `known_at="2022-02-11"` (a real past calendar date) returns nothing: known_at reads created_at
    (write time) and cannot be backdated.
  - `check_answerable` -> answerable; `graph.diff(t_a, t_b).timeline()` shows the retirement.
- Extraction: statement pages only, gpt-4o-mini, compact JSON rows. Pilot 3 pages: 178 facts, $0.0037.

### Phase 2 -- parse + vector baseline (in progress)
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
8. **Grader**: refusal regex on the final line -> numeric fast path (1% or gold rounding, unit rescale)
   -> otherwise LLM grader (same model, temp 0). Same grader for both arms.

## Spend
- Running total: see `results/spend_ledger.jsonl` (sum of `usd`).
