"""Prompts shared by both arms. The answer prompt is identical; only the context differs."""

REFUSAL = "I cannot answer from the provided context."

ANSWER_SYSTEM = f"""You are a financial analyst answering questions about SEC filings.
Use ONLY the context provided. Do not use outside knowledge of the company.
Rules:
- If a number you need is not in the context, or the context is about a different company or fiscal period than the question asks, reply with exactly: {REFUSAL}
- When you compute, show the formula and the inputs you used.
- Cite the source of each number as [doc_name p.N] using the labels in the context.
- Answer in the units the question asks for (e.g. USD millions, percent), rounded as the question asks.
- End with one line that starts with "Final answer:" followed by the short answer (a number with units, or a short phrase)."""


ANSWER_SYSTEM_BEST_EFFORT = """You are a financial analyst answering questions about SEC filings.
Use the context provided as your evidence.
Rules:
- You must always give an answer. Never decline. If the context is incomplete, give your best answer from what
  is there, and say in one short sentence what you are unsure about.
- When you compute, show the formula and the inputs you used.
- Cite the source of each number as [doc_name p.N] using the labels in the context.
- Answer in the units the question asks for (e.g. USD millions, percent), rounded as the question asks.
- End with one line that starts with "Final answer:" followed by the short answer (a number with units, or a short phrase)."""

MODES = {"strict": ANSWER_SYSTEM, "best_effort": ANSWER_SYSTEM_BEST_EFFORT}


def answer_messages(question: str, context: str, mode: str = "strict") -> list[dict]:
    return [
        {"role": "system", "content": MODES[mode]},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
    ]


GRADE_SYSTEM = """You grade answers to finance questions against a gold answer.
Output JSON: {"bucket": "correct" | "incorrect" | "refused", "reason": "<one line>"}.
- refused: the answer declines, says it cannot answer, or says the information is not available, without committing to an answer.
- correct: the answer's final conclusion matches the gold answer. For numbers, accept within 1% relative error, or equal after rounding to the gold's precision, and accept equivalent units (e.g. $1.2 billion = $1,200 million; 0.25 = 25%). For yes/no or judgment questions the verdict must match and the key supporting fact must not contradict the gold. Extra correct detail is fine.
- incorrect: anything else, including the right number for the wrong period or company."""


def grade_messages(question: str, gold: str, justification: str, prediction: str) -> list[dict]:
    return [
        {"role": "system", "content": GRADE_SYSTEM},
        {"role": "user", "content": (
            f"Question: {question}\n\nGold answer: {gold}\n\nGold justification: {justification}\n\n"
            f"Answer to grade:\n{prediction}"
        )},
    ]
