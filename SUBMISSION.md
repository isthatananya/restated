# Restated

[Live product](https://restated-filings.vercel.app) · [Source](https://github.com/isthatananya/restated) · [Evidence](https://restated-filings.vercel.app/proof)

## Pitch

An annual report can quietly change last year’s figures, leaving two plausible answers to the same question. Restated uses HydraDB SelfGraph to reconstruct what a company reported on a chosen date and link each revision to its filing. On FinanceBench, adding dated facts to the same retrieved passages increased strict accuracy by 16.7 percentage points.

## Six headline results

| Measure | Result |
|---|---|
| Public FinanceBench questions | 150 |
| Strict correct, Restated vs vector RAG | 73 vs 48 |
| Paired accuracy gain | 16.7 points, 95% CI 10.0 to 23.3 |
| Strict answers returned | 109 vs 71 |
| Originally reported, confirmed slice | 13/16 vs 4/16 |
| Currently reported, confirmed slice | 10/16 vs 4/16 |

Strict precision among answered questions was 67% vs 68%. The abstention gate did not significantly reduce errors. The confirmed slice is small and uses best-effort answering.

## 90-second walkthrough

**0–15 seconds.** Start on the landing page. “What were Johnson & Johnson’s 2022 sales? The company reported $94.943 billion. A year later the same period showed $79.990 billion.”

**15–30 seconds.** Open [JNJ](https://restated-filings.vercel.app/c/JNJ). Start with the expanded February 16, 2024 event. “This filing recast prior periods after the Kenvue separation. The filing explains that historical Consumer Health results moved into discontinued operations. A revision alone does not imply an error.”

**30–50 seconds.** Follow [FY2022 sales](https://restated-filings.vercel.app/c/JNJ?demo=sales). Hover over the red revenue cell. Move to the February 2024 filing. “The fiscal period stays fixed. Only the date we know the answer changes. Both values lead back to their filings.”

**50–65 seconds.** Select sales in Ask. “Here are two saved answers over the same documents. Retrieval picked up the discontinued business. Graph context lets the model cite both versions of consolidated sales.”

**65–80 seconds.** Open Proof. “On 150 public questions the graph-assisted system got 25 more correct. It also made more mistakes because it answered more often. The precision of answered questions was similar.”

**80–90 seconds.** Return to Radar. “Pick a company, open a revision event and check the filing yourself. That’s Restated.”
