"""Market trend / demand signal from Google Trends (unofficial pytrends). Always degrades gracefully."""
from urllib.parse import quote

import numpy as np

_CACHE: dict = {}


def trend_keywords(idea: str, profile: dict) -> list:
    short = " ".join(idea.split()[:3])
    seen, out = set(), []
    for k in [short] + list(profile.get("trend_keywords", [])):
        if k.lower() not in seen:
            seen.add(k.lower())
            out.append(k)
    return out


def google_trends_link(term: str) -> str:
    return f"https://trends.google.com/trends/explore?geo=IN&q={quote(term)}"


def unavailable(reason: str, term: str = "") -> dict:
    return {"available": False, "reason": reason, "keyword": term, "demand_index": None,
            "confidence": "low", "check_link": google_trends_link(term) if term else ""}


def _summarise(values):
    s = [float(v) for v in values]
    n = len(s)
    if n < 26 or max(s) < 5:
        return None
    half = 52 if n >= 104 else n // 2
    recent, earlier = float(np.mean(s[-half:])), float(np.mean(s[-2 * half:-half]))
    ratio = recent / earlier if earlier > 0 else None
    momentum = 0.5 if ratio is None else float(np.clip(0.5 + (ratio - 1) * 0.5, 0, 1))
    level = float(np.clip(recent / 100, 0, 1))
    return {"recent_avg": round(recent, 1), "earlier_avg": round(earlier, 1),
            "change_pct": None if ratio is None else round((ratio - 1) * 100, 1),
            "demand_index": round(0.5 * level + 0.5 * momentum, 2)}


def get_trend(keywords: list) -> dict:
    first = keywords[0] if keywords else ""
    try:
        from pytrends.request import TrendReq
    except Exception:
        return unavailable("pytrends is not installed", first)
    for kw in keywords:
        if kw in _CACHE:
            return _CACHE[kw]
        try:
            pt = TrendReq(hl="en-IN", tz=330, timeout=(5, 15))
            pt.build_payload([kw], timeframe="today 5-y", geo="IN")
            df = pt.interest_over_time()
            if df is None or df.empty:
                continue
            stats = _summarise(df[kw].tolist())
            if not stats:
                continue
            monthly = df[kw].resample("MS").mean().round(1)
            out = {"available": True, "keyword": kw, "confidence": "medium", **stats,
                   "series": [{"date": d.strftime("%Y-%m"), "interest": float(v)} for d, v in monthly.items()],
                   "check_link": google_trends_link(kw)}
            _CACHE[kw] = out
            return out
        except Exception as exc:  # rate limit, network, parsing...
            last = str(exc)[:120]
            continue
    return unavailable("Google Trends returned no usable data or rate-limited the request", first)
