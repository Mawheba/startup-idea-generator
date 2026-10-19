"""Maps a free-text idea to a business category using keyword scoring."""
import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_profiles() -> dict:
    with open(DATA_DIR / "category_profiles.json", encoding="utf-8") as f:
        return json.load(f)


def classify(idea: str, profiles: dict | None = None) -> str:
    profiles = profiles or load_profiles()
    text = " " + re.sub(r"[^a-z0-9à-ÿ+ ]", " ", idea.lower()) + " "
    best_key, best_score = "general", 0
    for key, prof in profiles.items():
        if key == "general":
            continue
        score = 0
        for kw in prof["keywords"]:
            kw = kw.lower()
            if f" {kw} " in text or (len(kw) >= 4 and kw in text):
                score += 1
        if score > best_score:
            best_key, best_score = key, score
    return best_key
