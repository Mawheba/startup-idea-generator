"""One function that runs the whole analysis. app.py and the tests both call this."""
from .budget import assess_budget
from .categories import classify, load_profiles
from .competitors import find_competitors
from .knowledge import select_items
from .llm import build_context, generate_commentary
from .roadmap import build_sections, to_markdown
from .score import compute_score
from .trends import get_trend, trend_keywords, unavailable
from .validation import clean_idea, format_inr, parse_budget


def run_analysis(idea_raw, budget_raw, state="", city="", use_ai=True, fetch_trends=True) -> dict:
    idea = clean_idea(idea_raw)
    budget = parse_budget(budget_raw)          # Rs 0 is valid
    profiles = load_profiles()
    category = classify(idea, profiles)
    profile = profiles[category]
    binfo = assess_budget(budget, profile)
    comp = find_competitors(idea, category, extra_terms=profile["trend_keywords"])
    kws = trend_keywords(idea, profile)
    trend = get_trend(kws) if fetch_trends else unavailable("trend lookup switched off", kws[0])
    score = compute_score(binfo, comp, trend, profile)
    kb = select_items(profile, binfo["tier"])
    ai, ai_status = (None, "AI commentary is turned off.")
    if use_ai:
        ai, ai_status = generate_commentary(build_context(idea, format_inr(budget), profile["label"], binfo["label"], trend, comp))
    ctx = {"idea": idea, "budget": budget, "state": state.strip(), "city": city.strip(), "category": category,
           "profile": profile, "budget_info": binfo, "competitors": comp, "trend": trend, "score": score,
           "kb": kb, "ai": ai, "ai_status": ai_status}
    sections = build_sections(ctx)
    return {"ctx": ctx, "sections": sections, "markdown": to_markdown(ctx, sections)}
