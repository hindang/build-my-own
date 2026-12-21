from search import SearchEngine

engine = SearchEngine()
corpus = {
    "python": "Python is a programming language. Python is popular for data science and web development.",
    "snake": "The python is a large snake found in Africa and Asia. Pythons hunt small animals.",
    "java": "Java is a programming language used for Android apps and servers.",
    "search": "A search engine builds an inverted index mapping each word to the documents that contain it.",
    "ranking": "BM25 ranks documents by term frequency and inverse document frequency. Rare words matter more than common words.",
    "git": "Git is a version control system that stores snapshots of files.",
}
for doc_id, text in corpus.items():
    engine.add(doc_id, text)
print(f"indexed {len(engine.docs)} documents, {len(engine.index)} distinct words")


def ask(query, mode="or"):
    results = engine.search(query, mode=mode)
    print(f'\nquery: "{query}" ({mode})')
    for rank, (doc, score, snip) in enumerate(results, 1):
        print(f"  {rank}. {doc:8} score={score:<6} {snip}")
    return [doc for doc, _, _ in results]


assert ask("inverted index")[0] == "search"                  # rare words win
assert ask("rare words")[0] == "ranking"
assert ask("python")[0] == "python"                          # python appears twice there
assert ask("python snake")[0] == "snake"                     # matches both words
assert ask("programming language") == ["java", "python"]     # shorter doc scores higher
assert ask("python programming", mode="and") == ["python"]   # AND needs every word
assert ask("the of and") == []                               # only stop words
assert ask("banana") == []                                   # unknown word
print("\nPASS")
