# RoAbroad Assistant

RoAbroad Assistant is a local Python chatbot for Romanian users looking for quick answers about working in the UK. It ships with both a desktop UI and a CLI, and now uses semantic retrieval to match natural-language questions against a curated knowledge base.

## Why this project is interesting

- Uses `sentence-transformers` embeddings for semantic search instead of exact keyword-only lookup.
- Falls back gracefully to keyword matching if the embedding model is unavailable.
- Supports Romanian and English phrasing with a multilingual model.
- Keeps the product surface simple: local knowledge base, fast responses, GUI plus terminal mode.

## How it works

1. The app loads entries from `knowledge_base.json`.
2. In `auto` mode it tries to start the multilingual embedding model `paraphrase-multilingual-MiniLM-L12-v2`.
3. Each FAQ entry is embedded from its title, keywords, and answer text.
4. User questions are matched with cosine similarity.
5. If semantic retrieval is not available, the app falls back to keyword matching so the assistant still works offline-first.

The retrieval logic lives in [retrieval.py](./retrieval.py), while the app experience stays in [main.py](./main.py).

## Run locally

Install dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Run the desktop UI:

```bash
python3 main.py
```

Run the CLI:

```bash
python3 main.py --cli
```

Force a specific retrieval mode:

```bash
python3 main.py --retrieval-mode semantic
python3 main.py --retrieval-mode keyword
```

## Test

```bash
python3 -m unittest discover -s tests
```

## Example questions

- `Am nevoie de sponsorship ca sa lucrez legal in UK?`
- `How do I get a National Insurance number?`
- `Ce trebuie sa stiu despre taxe si salariu?`
- `Cum ar trebui sa arate CV-ul meu pentru joburi in UK?`

## Knowledge base format

Add or edit entries in `knowledge_base.json`:

```json
{
  "title": "Titlul subiectului",
  "keywords": ["exemplu", "cuvant cheie"],
  "answer": "Aici scrii raspunsul."
}
```

## Current limitations

- Answers are still grounded in a static JSON knowledge base.
- There is no citation layer yet.
- The first semantic run may need to download the embedding model.
- The app does not yet use a hosted LLM for answer synthesis.

## Good next steps

- Add a reranker or confidence threshold tuning for better answer quality.
- Introduce source citations per FAQ entry.
- Add an LLM response layer grounded on the retrieved entry.
- Replace the static JSON store with a small vector database if the dataset grows.
