"""Competitor discovery. Uses ONLY the rows in data/competitors.csv - nothing is invented.

Default method is TF-IDF cosine similarity (light, works on free hosting).
Set USE_SBERT=1 (and install requirements-sbert.txt) to use Sentence-BERT embeddings instead.
"""
import os
from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
NOT_RECORDED = "Not recorded"
DETAIL_FIELDS = ["positioning", "pricing_note", "strengths", "weaknesses"]


def load_competitors(path=None) -> pd.DataFrame:
    return pd.read_csv(path or DATA_DIR / "competitors.csv", dtype=str).fillna("")


def _tfidf_scores(query, docs):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        m = vec.fit_transform(docs + [query])
        return cosine_similarity(m[-1], m[:-1]).ravel()
    except ValueError:  # e.g. the query contains only stop words
        return [0.0] * len(docs)


@lru_cache(maxsize=1)
def _sbert_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("all-MiniLM-L6-v2")


def _sbert_scores(query, docs):
    emb = _sbert_model().encode(docs + [query], normalize_embeddings=True)
    return emb[:-1] @ emb[-1]


def find_competitors(idea, category, extra_terms=None, top_k=5, df=None):
    df = load_competitors() if df is None else df
    use_sbert = os.getenv("USE_SBERT", "0") == "1"
    method = "SBERT (all-MiniLM-L6-v2)" if use_sbert else "TF-IDF cosine similarity"
    threshold = 0.45 if use_sbert else 0.05   # TF-IDF scores on short text are small
    min_show = 0.25 if use_sbert else 0.02
    pool = df[df["sector"] == category] if category != "general" else df
    pool = pool.reset_index(drop=True)
    result = {"method": method, "dataset_size": int(len(df)), "compared": int(len(pool)),
              "rows": [], "max_similarity": None, "mean_similarity": None,
              "density": 0, "differentiation": None, "threshold": threshold}
    if pool.empty:
        return result
    docs = (pool["name"] + " " + pool["sector"].str.replace("_", " ") + " " + pool["description"]).tolist()
    query = idea + ((" " + " ".join(extra_terms)) if extra_terms and category != "general" else "")
    try:
        scores = _sbert_scores(query, docs) if use_sbert else _tfidf_scores(query, docs)
    except Exception:  # SBERT not installed etc. -> fall back safely
        scores = _tfidf_scores(query, docs)
        result["method"] = "TF-IDF cosine similarity (SBERT unavailable)"
        use_sbert = False
    pool = pool.assign(similarity=[float(s) for s in scores]).sort_values("similarity", ascending=False)
    top = pool[pool["similarity"] >= min_show].head(top_k)
    if top.empty:
        return result
    rows = []
    for _, r in top.iterrows():
        row = {"name": r["name"], "similarity": round(r["similarity"], 3),
               "description": r["description"] or NOT_RECORDED, "website": r["website"] or "",
               "source_url": r["source_url"], "verified_on": r["verified_on"]}
        for f in DETAIL_FIELDS:
            row[f] = r[f] if r[f] else NOT_RECORDED
        rows.append(row)
    sims = [r["similarity"] for r in rows]
    result.update(rows=rows, max_similarity=max(sims), mean_similarity=round(sum(sims) / len(sims), 3),
                  density=int(sum(1 for s in sims if s >= threshold)),
                  # Differentiation is only meaningful with semantic (SBERT) embeddings; TF-IDF overlap is too crude.
                  differentiation=round(1 - max(sims), 3) if use_sbert else None)
    return result
