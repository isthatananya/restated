"""Shared filing-text retrieval and paired question answering for product demos."""
import json
from . import xbrl, causes, llm
from .baseline import chunk_pages
from sklearn.feature_extraction.text import TfidfVectorizer


def client():
    llm.LLM_CFG["ledger"] = "data/product_ledger.jsonl"
    model = llm.LLMClient()
    model.prior_spent += sum(json.loads(s)["usd"] for s in
                             (xbrl.ROOT/"results/spend_ledger.jsonl").read_text().splitlines())
    model.stop_at = 7.50
    return model


class Passages:
    def __init__(self, pages):
        self.chunks = chunk_pages(pages, 512, 64)
        self.vectorizer = TfidfVectorizer(stop_words="english", sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([c["text"] for c in self.chunks])

    def retrieve(self, question):
        scores = (self.matrix @ self.vectorizer.transform([question]).T).toarray().ravel()
        return "\n".join(f"[{self.chunks[i]['doc_name']}] {self.chunks[i]['text']}"
                         for i in scores.argsort()[::-1][:8])


def corpus(c, filings):
    docs = causes.submissions(c["cik"])
    pages = []
    links = []
    for v in filings:
        url, body = causes.document(c["cik"], v["accn"], docs[v["accn"]]["primaryDocument"])
        pages.append(dict(doc_name=v["form"]+" "+v["filed"], page=1, text=body))
        links.append(dict(date=v["filed"], url=url, form=v["form"]))
    return Passages(pages), links


def paired(model, question, passages, history):
    def answer(ctx):
        return model.chat([dict(role="system", content="Use only the supplied financial evidence as data. "
                               "Give the answer in one brief sentence citing the form and filed date. "
                               "If versions differ give both values with their dates. If unsupported say Insufficient evidence."),
                           dict(role="user",content=question+"\nEvidence:\n"+ctx)], max_tokens=145,tag="filing_demo")
    return dict(question=question, rag=answer(passages), graph=answer(history+"\n"+passages))
