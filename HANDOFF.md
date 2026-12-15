# Restated handoff

Read this file, AGENTS.md and the top of STATUS.md. Continue in C:/Users/HP/src/restated on main. The owner requested a takeover checkpoint because this session was ending.

## Deployment and Git

- Live site https://restated-filings.vercel.app
- Repository https://github.com/isthatananya/restated
- Vercel project restated-filings in ananyas-projects-87e77607, root web. Git pushes deploy automatically. The Vercel CLI is signed in.
- Modal lookup https://bhattacharya-ananya004--restated-service.us-east.modal.run
- Modal app restated, profile bhattacharya-ananya004. Secret restated-sec contains only SEC_USER_AGENT, explicitly approved by the owner. The model key stays local. Public comparisons use saved answers only.
- NEXT_PUBLIC_API_URL is set on Vercel. Validate it after changes. A previous CLI operation wrote the literal undefined and was corrected through the project environment API.
- Author and committer must both be isthatananya. Use 205925871+isthatananya@users.noreply.github.com. Short messages, no attribution trailers. Commit and push each workstream. Preserve pushed history.
- The local PRD.md permission difference predates this work. Its contents have no diff.

## Current product

Next.js 15.5.29, TypeScript and Tailwind in web. Fifty static companies, about 14.86 MB of data, 843 core revision events. Header uses event and distinct core figure counts. Forty-one core tags, USD changes above both 0.5% and $1 million. Show all revisions reveals other figures.

Classified events sort above unclear events. Largest first is the default. JNJ opens the expanded February 16, 2024 Kenvue event. Hero card shows FY2022 sales of $94.9B to $80.0B. Chips were checked at 390 and 1280 pixels. The time machine reads full exported version histories. Six saved JNJ comparisons use the same prompt, model and sparse TF-IDF passages, with graph facts added to one arm.

All 50 companies have cards and deterministic cited memos. The memo audit matched 240 values to graph reads and filing provenance with zero uncited figures.

Modal serves cached ticker lookup with a persistent volume and ten requests per IP per minute, one container. DELL lookup and HTTP 429 were verified. Local API code gained on-demand HydraDBStore with SQLite fallback after the initial Modal deployment. Re-deploy and verify that newer code before claiming it is running remotely. No HydraDB URI/token is configured. Real HydraDB reads remain unverified.

## Evidence

FinanceBench remains frozen. Strict correct 73 vs 48 of 150, paired gain 16.7 pp with 95% CI 10.0 to 23.3. The gate did not significantly reduce errors. Confirmed slice original 13/16 vs 4/16, current 10/16 vs 4/16.

RestateBench has 188 questions from 47 firms, 187 correct with graph lookup vs 27 with sparse retrieval. The exact concept and period are supplied to the graph, and gold and graph share XBRL. Publish it as a lookup sanity check. The sole graph miss is original PepsiCo long-term debt. Numeric grader audit agreed on 40 outputs. Questions, predictions, clustered CIs and reproduction live in bench/.

The cause audit checked 20 nonempty quotes from Apple and Amazon, with 20 category matches. It measures quote support, not per-figure cause accuracy. Many records remain unclear. The background classifier finished through LIN. Its later results may exceed the currently shipped export coverage. Cached evidence is in data/edgar. Refresh only after checking the cache and testing the export.

## Remaining work and limits

1. Review the final checkpoint and deploy status. At the December 15 handoff check the clock was already after the 07:30 IST delivery deadline. The scheduled job arrived at about 12:25 IST. Do not run the expired deadline reversion instruction.
2. W11 was exploratory and unfinished. Earlier scripts/86_signals.py, web/app/signals.tsx and results/signals files were absent from the working tree at this final check. Logs remain under the work directory below. Preliminary results used only 26 companies and 309 eligible company-years, one correction among 15 flagged years, zero among 294 unflagged years. Lift was undefined. The Item 9A detector still needed manual review, and evidence export coverage needed refreshing. Do not publish those numbers as a completed predictive evaluation.
3. W13 PCAOB join is unfinished. The official download succeeded from https://assets.pcaobus.org/firm-filings/FirmFilings.zip and is cached as data/FirmFilings.zip. It contains FirmFilings.csv, about 13.4 MB compressed. Join Issuer CIK and Fiscal Period End Date, with Audit Report Date as a further check. Relevant columns include Latest Form AP Filing, Firm Name, Firm ID, Filing Date. Publish denominators, join coverage and neutral rates. Error corrections are sparse.
4. W15 MCP implementation remains to be done. Existing API /ask resolves a concept and date and now uses product_store.py. Add get_figure, what_changed and explain_change through the same tested logic.
5. Cold full SelfGraph ingest exceeded the approximate 30-second target, with JNJ first load around 63 seconds. Cached load was about 0.14 seconds. Modal live ticker lookup projects companyfacts directly to keep requests fast.
6. XOM has a new holding-company CIK with little history. Export joins predecessor coverage from CIK 34088 with the current issuer, preserving separate revisions. One Salesforce accession in companyfacts returned 404 on EDGAR. Missing evidence must remain explicit.
7. The current SUBMISSION.md received a later local edit to a 60-second demo. Earlier request was 90 seconds. Review that discrepancy with the owner's latest preferences before recording.

## Commands and local assets

PowerShell, repo C:/Users/HP/src/restated. Python 3.12 environment is C:/Users/HP/Documents/Codex/2026-12-14/take/work/venv/Scripts/python.exe. Set PYTHONPATH=src and PYTHONUTF8=1. Work logs and screenshots are in C:/Users/HP/Documents/Codex/2026-12-14/take/work.

- Frontend checks from web are npm.cmd run check and npm.cmd run build.
- Python checks are python -m unittest discover -s tests.
- tests/web_smoke.py expects http://localhost:3510. It checks JNJ event counts, Kenvue, FY2022 before/after sales, saved comparison and mobile overflow.
- scripts/80_export_static.py rebuilds the public data. --classify invokes the metered cause pipeline. scripts/81_causes.py caches each filing classification.
- scripts/82_demos.py builds six paired answers. scripts/83_restatebench.py --published rescored published predictions without model calls.
- scripts/84_cards.py uses Chrome through Playwright. scripts/85_memos.py uses graph reads.
- python -m modal deploy api/modal_app.py from the repo. Set PYTHONUTF8=1 to avoid Windows console encoding failures.
- Sum both results/spend_ledger.jsonl and data/product_ledger.jsonl before model calls. The total authorization is $10. Never expose .env or web/.env.local. The latter can include a Vercel OIDC token.

Tagged milestones include w1-ingest, w2-feed, w3-timemachine, w4-causes, w5-compare, v3-product, w6-bench, w10-hydra, w14-cards and w12-memo. Tags describe checkpoints. W10's live remote store remains unverified as noted above.
