"""Budget feasibility. NEVER rejects a budget - Rs 0 gets its own meaningful path."""
from .validation import format_inr

TIER_LABELS = {"zero": "₹0 budget — bootstrapped path", "below_minimum": "Below the typical minimum — start lean",
               "tight": "Feasible but tight", "comfortable": "Comfortable"}


def assess_budget(budget: int, profile: dict) -> dict:
    cap = profile["capital"]
    mn = cap["min_inr"]
    ratio = None if mn == 0 else round(budget / mn, 2)
    if budget == 0:
        tier = "zero"
        msg = profile["zero_budget_summary"]
    elif ratio is not None and ratio < 1:
        tier = "below_minimum"
        msg = (f"Your budget of {format_inr(budget)} is below the rough planning minimum of {format_inr(mn)} "
               "for a conventional start. That does not rule the idea out — it means starting smaller "
               "(pre-orders, shared space, one product) and growing from first revenue.")
    elif ratio is not None and ratio <= 1.3:
        tier = "tight"
        msg = (f"Your budget of {format_inr(budget)} roughly matches the planning minimum of {format_inr(mn)}. "
               "It is workable but leaves little room for mistakes, so keep a contingency and avoid long commitments.")
    else:
        tier = "comfortable"
        msg = (f"Your budget of {format_inr(budget)} comfortably covers the rough planning minimum"
               f"{'' if mn == 0 else ' of ' + format_inr(mn)}. Spend in stages and test before committing to big costs.")
    allocation = []
    if budget > 0:
        for head, pct in profile["allocation"].items():
            allocation.append({"head": head, "percent": pct, "amount": int(round(budget * pct / 100))})
    return {"tier": tier, "label": TIER_LABELS[tier], "message": msg, "ratio": ratio,
            "min_capital": mn, "typical_max": cap["typical_max_inr"], "capital_status": cap["status"],
            "capital_basis": cap["basis"], "allocation": allocation,
            "zero_viability": profile["zero_budget_viability"]}
