# Startup Idea Generator with Competitor and Trend Analysis

An AI-assisted web app for aspiring entrepreneurs in India. Enter a **startup idea** and a **budget (₹0 is valid)** and get a 14-section, step-by-step roadmap: idea analysis, trends, competitors, business model, budget strategy, registration, licences, how to apply, location guidance, schemes, marketing, execution plan, risks and next actions.

## Design principles
- **₹0 always works.** It never rejects or empties the result; it shows a bootstrapped path and labels each action 🟢 free / 🟡 small fee / 🔴 needs money / 🟠 needs approval.
- **No invented facts.** Registrations, licences, schemes, fees and links come only from `data/knowledge_base.json`. Items not checked against official sources are flagged "confirm". The AI (optional) writes commentary only and its URLs are stripped.
- **Competitors come only from `data/competitors.csv`.** Blank fields show "Not recorded".
- **Honest score.** The Readiness Index is rule-based, not a trained prediction (swap in XGBoost in Phase II).

## Quick start (Codespaces or local)
```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv/Scripts/Activate.ps1
pip install -r requirements.txt
python -m unittest discover -s tests -v
streamlit run app.py
```

## Layout
```
app.py                     Streamlit interface
core/validation.py         budget + idea parsing (₹0 allowed)
core/categories.py         idea -> category
core/competitors.py        TF-IDF (default) or SBERT similarity over data/competitors.csv
core/trends.py             Google Trends via pytrends, with safe fallback
core/budget.py             budget tiers, allocation
core/score.py              rule-based Readiness Index
core/knowledge.py          loads the verified knowledge base
core/roadmap.py            builds the 14 sections + Markdown export
core/llm.py                optional AI commentary (any OpenAI-compatible API)
core/storage.py            SQLite history
data/                      category_profiles.json, knowledge_base.json, competitors.csv
tests/test_core.py         unit tests (run in GitHub Actions too)
```

## Keep the legal data honest
Open each `portal_url` in `knowledge_base.json`, compare, edit, set `"status": "checked"`, update `basis` and `meta.last_reviewed`, then run the tests. Never add a fee, link or deadline you have not verified on an official government site.

## Optional settings
Copy `.env.example` to `.env` (local) or use Streamlit **Secrets** (cloud). `LLM_API_KEY` empty = template mode. `USE_SBERT=1` needs `requirements-sbert.txt`.

## Disclaimer
Guidance only — not legal, tax or financial advice. Confirm every requirement on the official portal or with the authority.
