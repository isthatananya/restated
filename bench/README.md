# RestateBench (lookup sanity check)

Graph and answer key share the same SEC source.

RestateBench measures whether a system can select an explicitly identified version of a reported USD amount. It is a constructed retrieval diagnostic, distinct from FinanceBench.

## Sampling

Start with the 50-company radar. Exclude JNJ, which was used to develop the product, and XOM because it spans registrants. For each remaining company, choose the largest qualifying absolute move among the 41 core tags with exactly two observed versions. Require both numbers to be nonzero, the difference to exceed $1 million and 1% of the larger absolute value, and the filing dates to differ. Exclude potential sign, scale and adjacent-year quarterly conflicts using the pre-existing review rules. Match one nonzero unchanged USD control first reported in the same filing, with the same end date and repeated in the later filing. The control is the first eligible metric under stable key ordering. LIN has no eligible pair.

Each figure gets one original and one current question. Current refers to the latest available version in the snapshot. The control's alternative equals its gold. These are mechanically derived SEC labels. XBRL tags can be wrong or cover a different scope after a corporate change. A change does not establish a mistake.

## Conditions

Each company has a two-document corpus of primary SEC filings. Both systems receive the same question, instruction, GPT-4o-mini model at temperature zero, and eight cosine-ranked TF-IDF passages of up to 512 tokens with a 64-token overlap. The graph condition also receives a single SelfGraph read for the requested concept and period at the filing clock. The benchmark provides the graph key and date routing directly, without testing natural-language parsing. The target and the graph are derived from the same XBRL feed. This makes it a favorable test of structured lookup. The comparison cannot establish general financial QA accuracy.

No item-based tuning. No active test item was used to choose a threshold or prompt. The separate JNJ examples are excluded. Documents, prompts and model calls are cached locally. Do not rerun the original FinanceBench suite.

## Scoring

Absolute dollars within 0.5% count as correct. A missing or nonnumeric answer is refused. A different number is incorrect, including the other version if within that version's tolerance. The other-version denominator contains changed questions only. The selected numbers have disjoint tolerance intervals. Confidence intervals use 10,000 paired company-cluster bootstrap draws, keeping each company's four questions together, with seed 20261215.

A manual arithmetic check of all 40 outputs on the first 20 questions in ticker order (AAPL, ABBV, ABT, ADBE, AMD) agreed with the numeric grader on 40 of 40. This check covers scoring, not the validity of the SEC tags. The machine-readable files align by row. Source URLs in the question file identify both filings.

## Reproduce

Build the 50 ticker caches with scripts/80_export_static.py and configure the local router and SEC contact as described in the root README. With PYTHONPATH set to src run `python scripts/83_restatebench.py`. Re-score the shipped question and prediction files with `--published`. Re-score completed local pairs without model calls using `--score`. Inspect the log for missing documents or incomplete companies before publishing. The published predictions contain just the numeric outputs and grades.
