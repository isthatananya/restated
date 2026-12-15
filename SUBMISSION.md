# Restated

[Live product](https://restated-filings.vercel.app) · [Source](https://github.com/isthatananya/restated) · [Proof](https://restated-filings.vercel.app/proof)

Built on HydraDB SelfGraph.

## Pitch

A later filing can quietly change last year's figures, leaving two answers to the same question. Restated, built on HydraDB SelfGraph, shows what a company reported on a chosen date and links each revision to its filing. On FinanceBench, adding dated graph facts to the same retrieved passages raised strict accuracy by 16.7 percentage points over vector RAG.

## Headline numbers

- FinanceBench strict: +16.7 pp correct (95% CI +10.0 to +23.3), 150 questions.
- Restatement slice: 13/16 vs 4/16 correct as originally reported (hand-confirmed items, best-effort).
- 50 companies live.

Strict precision among answered questions was 67% vs 68%; the gain comes from answering more. The abstain gate did not significantly reduce errors.

## 60-second demo

**0-10 s. Landing.** "Johnson & Johnson reported $94.9 billion of 2022 sales. A year later the same period read $80.0 billion."

**10-20 s. [JNJ](https://restated-filings.vercel.app/c/JNJ).** "Every later filing that changed a figure is listed here."

**20-35 s. Kenvue event (February 16, 2024).** "J&J recast prior periods after separating Kenvue. Consumer Health moved to discontinued operations. A revision is not necessarily an error."

**35-50 s. [Time machine](https://restated-filings.vercel.app/c/JNJ?demo=sales).** "The fiscal period stays fixed. Move the date we know it and the value changes. Both link to their filings."

**50-60 s. [Proof](https://restated-filings.vercel.app/proof).** "On 150 public questions, 73 correct against 48 for vector RAG, with the limits stated on the page."
