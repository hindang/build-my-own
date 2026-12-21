# search-engine: a full-text search engine in Python

A small search engine built from scratch, with no dependencies. It builds an inverted index and ranks results with BM25, the formula used by Elasticsearch. I wrote it to understand how search works.

## How it works

- **Tokenizer:** lowercases text, splits it into words, and removes stop words.
- **Inverted index:** maps each word to the documents that contain it, with counts.
- **BM25 ranking:** rewards frequent words, rare words, and short documents.
- **Modes:** `or` (any word) and `and` (every word).
- **Snippets:** the text around the first match, with matched words in bold.
- It can index a folder of `.txt`, `.md` and `.py` files.

## Run

```bash
python3 demo.py
python3 search.py FOLDER "your query"
```

## Next

Stemming, phrase queries, saving the index to disk, a crawler for web pages, and typo tolerance.
