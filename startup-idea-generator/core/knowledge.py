"""Loads the verified-source knowledge base and selects what applies to an idea."""
import json
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MANDATORY_LABEL = {"mandatory": "Mandatory", "conditional": "Mandatory only if conditions apply",
                   "optional": "Optional", "funding": "Funding option (eligibility & approval needed)"}
COST_LABEL = {"free": "🟢 Free", "fee": "🟡 Small government fee", "needs_money": "🔴 Needs your money",
              "needs_approval": "🟠 Needs approval / eligibility"}


@lru_cache(maxsize=1)
def load_kb() -> dict:
    with open(DATA_DIR / "knowledge_base.json", encoding="utf-8") as f:
        raw = json.load(f)
    return {"meta": raw["meta"], "items": {i["id"]: i for i in raw["items"]}}


def status_label(item: dict, reviewed: str) -> str:
    if item.get("status") == "checked":
        return f"✅ Checked against official/government sources on {reviewed}"
    return "⚠️ Not independently verified here — confirm on the official source before acting"


def select_items(profile: dict, tier: str) -> dict:
    kb = load_kb()["items"]
    ids = [i for i in profile["kb"] if i in kb]
    if tier in ("zero", "below_minimum") and "incubators" in ids:
        ids.remove("incubators")
        ids.insert(0, "incubators")
    groups = {"structures": [], "registrations": [], "licences": [], "schemes": []}
    for i in ids:
        it = kb[i]
        key = {"structure": "structures", "registration": "registrations", "tax": "registrations",
               "licence": "licences", "scheme": "schemes", "incubator": "schemes"}[it["kind"]]
        groups[key].append(it)
    return groups


def localise(text: str, state: str, city: str) -> str:
    return (text or "").replace("<your state>", state or "your state").replace("<your city>", city or "your city")
