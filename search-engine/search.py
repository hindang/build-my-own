import math
import os
import re
import sys
from collections import Counter, defaultdict

STOP = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it",
        "of", "on", "or", "that", "the", "to", "was", "with", "each", "into"}
K1, B = 1.5, 0.75                       # BM25 settings


def tokenize(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


class SearchEngine:
    def __init__(self):
        self.docs = {}                      # doc id -> original text
        self.length = {}                    # doc id -> number of words
        self.index = defaultdict(dict)      # word -> {doc id: times it appears}

    def add(self, doc_id, text):
        tokens = tokenize(text)
        self.docs[doc_id] = text
        self.length[doc_id] = len(tokens)
        for word, count in Counter(tokens).items():
            self.index[word][doc_id] = count

    def search(self, query, k=5, mode="or"):
        terms = list(dict.fromkeys(tokenize(query)))      # unique, keep order
        if not terms or not self.docs:
            return []
        n = len(self.docs)
        avg = sum(self.length.values()) / n
        scores = defaultdict(float)
        for word in terms:
            postings = self.index.get(word, {})
            idf = math.log(1 + (n - len(postings) + 0.5) / (len(postings) + 0.5))
            for doc, tf in postings.items():
                norm = tf * (K1 + 1) / (tf + K1 * (1 - B + B * self.length[doc] / avg))
                scores[doc] += idf * norm
        if mode == "and":                                  # keep docs that have every word
            scores = {d: s for d, s in scores.items() if all(d in self.index.get(w, {}) for w in terms)}
        ranked = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:k]
        return [(doc, round(score, 3), self.snippet(doc, terms)) for doc, score in ranked]

    def snippet(self, doc, terms, before=30, after=70):
        text = " ".join(self.docs[doc].split())
        pattern = "|".join(re.escape(t) for t in terms)
        m = re.search(rf"\b({pattern})\b", text, re.I)
        start = max(0, (m.start() if m else 0) - before)
        piece = text[start:start + before + after]
        piece = re.sub(rf"\b({pattern})\b", r"**\1**", piece, flags=re.I)
        return ("..." if start else "") + piece + ("..." if start + before + after < len(text) else "")


def index_folder(folder):
    engine = SearchEngine()
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        for name in files:
            if name.endswith((".txt", ".md", ".py")):
                path = os.path.join(root, name)
                with open(path, encoding="utf-8", errors="ignore") as f:
                    engine.add(path, f.read())
    return engine


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit('usage: python3 search.py FOLDER "your query"')
    engine = index_folder(sys.argv[1])
    print(f"indexed {len(engine.docs)} files, {len(engine.index)} distinct words")
    for rank, (doc, score, snip) in enumerate(engine.search(" ".join(sys.argv[2:])), 1):
        print(f"{rank}. {doc}  (score {score})\n   {snip}")
