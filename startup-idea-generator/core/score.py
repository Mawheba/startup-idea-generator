"""Startup Readiness Index (0-100): a transparent RULE-BASED indicator.

It is NOT a trained prediction. Phase II can replace compute_score() with an XGBoost model
trained on real data (see the guide); the inputs below are already the planned feature set.
"""

BANDS = [(80, "High potential"), (60, "Moderate to high potential"), (40, "Moderate"), (0, "High risk")]


def _band(score: int) -> str:
    return next(label for cut, label in BANDS if score >= cut)


def compute_score(binfo, comp, trend, profile) -> dict:
    notes = []
    # 1) Budget fit
    if binfo["tier"] == "zero":
        fit = {"full": 0.75, "partial": 0.45, "limited": 0.25}[binfo["zero_viability"]]
    elif binfo["ratio"] is None:
        fit = 0.9
    else:
        fit = min(1.0, max(0.3, binfo["ratio"] / 1.3))
    # 2) Competition (lower density is better)
    if comp["max_similarity"] is None:
        crowd, diff = 0.5, 0.5
        notes.append("No matching competitors in the dataset, so competition and differentiation were scored neutral.")
    else:
        crowd = max(0.0, 1 - comp["density"] / 5)
        if comp["differentiation"] is None:
            diff = 0.5
            notes.append("Differentiation needs semantic (SBERT) matching or richer competitor data, so it was scored neutral.")
        else:
            diff = max(0.0, min(1.0, comp["differentiation"]))
    # 3) Demand
    if trend.get("available"):
        demand = trend["demand_index"]
    else:
        demand = 0.4
        notes.append("Live trend data was unavailable, so demand was scored cautiously (0.4).")
    parts = [("Budget fit", fit, 0.30), ("Low competition density", crowd, 0.20),
             ("Market demand", demand, 0.30), ("Differentiation", diff, 0.20)]
    score = int(round(100 * sum(v * w for _, v, w in parts)))
    return {"score": score, "band": _band(score), "provisional": bool(notes), "method": "Rule-based readiness index (not a trained prediction)",
            "breakdown": [{"factor": n, "value": round(v, 2), "weight": w} for n, v, w in parts], "notes": notes}
