"""Optional AI commentary through ANY OpenAI-compatible chat API (Groq, Hugging Face router, OpenRouter, Ollama...).

Guard-rails: the model only writes short commentary. It never writes licences, fees, schemes or links -
those sections are rendered from data/knowledge_base.json. URLs in the model output are removed.
"""
import os
import re

import requests

SYSTEM = ("You are a careful startup mentor for first-time founders in India. Use ONLY the CONTEXT given. "
          "Do NOT mention any website, fee, licence, scheme, law, deadline or competitor that is not in the CONTEXT. "
          "If you are unsure, say 'confirm with the relevant authority'. Never promise funding, approval or profit. "
          "Be practical, specific and concise.")

SECTIONS = ["IDEA_ANALYSIS", "MARKET_VIEW", "BUSINESS_MODEL", "MARKETING", "RISKS"]


def llm_configured() -> bool:
    return bool(os.getenv("LLM_API_KEY"))


def build_context(idea, budget_text, category_label, tier_label, trend, comp) -> str:
    lines = [f"Idea: {idea}", f"Budget: {budget_text} ({tier_label})", f"Category: {category_label}"]
    if trend.get("available"):
        lines.append(f"Google Trends India: recent avg {trend['recent_avg']}, earlier avg {trend['earlier_avg']}, "
                     f"change {trend['change_pct']}%, demand index {trend['demand_index']}")
    else:
        lines.append("Trend data: unavailable")
    names = [r["name"] for r in comp["rows"]]
    lines.append("Known similar businesses from our dataset: " + (", ".join(names) if names else "none"))
    return "\n".join(lines)


def _clean(text: str) -> str:
    text = re.sub(r"https?://\S+|www\.\S+", "[link removed]", text)
    return text.strip()


def generate_commentary(context: str):
    """Returns (dict or None, status message)."""
    if not llm_configured():
        return None, "AI commentary is off (no LLM_API_KEY set). The roadmap below is built from verified templates and data."
    base = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
    prompt = ("CONTEXT:\n" + context + "\n\nWrite five short sections (60-100 words each) using exactly these headings "
              "on their own lines: ## IDEA_ANALYSIS, ## MARKET_VIEW, ## BUSINESS_MODEL, ## MARKETING, ## RISKS. "
              "Tailor each to the idea and the budget (including Rs 0 if that is the budget).")
    try:
        r = requests.post(f"{base}/chat/completions",
                          headers={"Authorization": f"Bearer {os.getenv('LLM_API_KEY')}"},
                          json={"model": model, "temperature": 0.3, "max_tokens": 900,
                                "messages": [{"role": "system", "content": SYSTEM},
                                             {"role": "user", "content": prompt}]}, timeout=60)
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"]
    except Exception as exc:
        return None, f"AI commentary skipped ({type(exc).__name__}). The roadmap still works without it."
    out = {}
    for name in SECTIONS:
        m = re.search(rf"##\s*{name}\s*\n(.*?)(?=\n##\s*[A-Z_]+\s*\n|\Z)", text, flags=re.S)
        if m and m.group(1).strip():
            out[name] = _clean(m.group(1))
    if not out:
        return None, "AI commentary skipped (unexpected response format)."
    return out, f"AI commentary generated with model '{model}'."
