# Medical Terminology Platform (NLP + BERT + Flask)

A Portuguese medical dictionary built from several web sources, enriched with BERT embeddings and served through a Flask web app where terms can be browsed, searched and edited.

Developed for the *Natural Language Processing in Biomedical Engineering* course (MSc in Biomedical Engineering, University of Minho, 2024/2025).

| Terms list | Search |
|---|---|
| ![Terms list](docs/terms.png) | ![Search](docs/search.png) |
| **Term page** | **Categories** |
| ![Term page](docs/term.png) | ![Categories](docs/categories.png) |


## Highlights

- **Data collection.** Scrapers for three Portuguese health sources (JPN, Hospital da Luz, CHLO), merged with an earlier dataset into one dictionary of **3,365 terms**.
- **Semantic similarity.** Each term is embedded with `neuralmind/bert-base-portuguese-cased`, and its 5 most similar terms are found by cosine similarity.
- **Automatic categorisation.** Terms are assigned to **17 categories** by comparing their embeddings with the average embedding of each category.
- **Web app.** Browse by letter or category, search by keyword (whole word, inside descriptions, filtered by category), and add, edit or delete terms. Catalan translations and synonyms redirect to the main Portuguese term.

## Tech stack

Python · Flask · Jinja2 · Bootstrap · JavaScript (DataTables) · Hugging Face Transformers · PyTorch · scikit-learn · BeautifulSoup · Requests

## Project structure

```
scraping/     scrapers for each source
processing/   notebooks for merging, similarity and categorisation (kept for reference)
webapp/       Flask app and the final dictionary (webapp/data/dicionario.json)
docs/         report and presentation (in Portuguese)
```

## Run locally

The web app only needs Flask.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install flask
python webapp/app.py
```

Then open http://localhost:5000. To rerun the scrapers or notebooks, install everything with `pip install -r requirements.txt`.

## Data sources

Definitions were collected for academic purposes from [JPN](https://www.jpn.up.pt/2020/04/07/covid-19-as-palavras-que-entraram-no-nosso-vocabulario/), [Hospital da Luz](https://www.hospitaldaluz.pt/pt/saude-e-bem-estar/glossario-para-covid-19) and [CHLO](https://www.chlo.min-saude.pt/index.php/component/seoglossary/1-glossario). All rights to the original content belong to those sources. The dictionary is not a validated clinical reference.
