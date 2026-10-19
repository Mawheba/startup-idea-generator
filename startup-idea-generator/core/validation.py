"""Input validation. A budget of Rs 0 is VALID and must never be rejected."""
import re


class InputError(ValueError):
    """Raised with a friendly message that can be shown directly to the user."""


_UNITS = {"": 1, "k": 1_000, "thousand": 1_000, "l": 100_000, "lac": 100_000,
          "lacs": 100_000, "lakh": 100_000, "lakhs": 100_000, "cr": 10_000_000, "crore": 10_000_000,
          "crores": 10_000_000}


def parse_budget(raw) -> int:
    """Accepts 0, 500000, '5,00,000', 'Rs 5 lakh', '5L', '1.5 crore'. Returns whole rupees."""
    if raw is None:
        raise InputError("Please enter your budget. If you have no money to invest, enter 0.")
    if isinstance(raw, (int, float)):
        value = float(raw)
    else:
        s = str(raw).strip().lower()
        for junk in ("₹", "rs.", "rs", "inr", "/-", ","):
            s = s.replace(junk, "")
        s = s.strip()
        if s == "":
            raise InputError("Please enter your budget. If you have no money to invest, enter 0.")
        m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*([a-z]*)", s)
        if not m or m.group(2) not in _UNITS:
            raise InputError("I couldn't read that budget. Try 500000, 5,00,000, 5 lakh or 0.")
        value = float(m.group(1)) * _UNITS[m.group(2)]
    if value < 0:
        raise InputError("Budget cannot be negative. Enter 0 if you have no money to invest.")
    if value > 10_000_000_000:
        raise InputError("That budget looks too large. Please check the number of zeros.")
    return int(round(value))


def clean_idea(raw) -> str:
    text = re.sub(r"\s+", " ", str(raw or "")).strip()
    text = re.sub(r"[^\w\s&',.\-/+()]", "", text, flags=re.UNICODE)
    if len(text) < 3 or not re.search(r"[A-Za-z]", text):
        raise InputError("Please describe your startup idea in a few words, e.g. 'Coffee shop'.")
    if len(text) > 500:
        raise InputError("Please keep the idea under 500 characters.")
    return text


def format_inr(n) -> str:
    """500000 -> '₹5,00,000' (Indian digit grouping)."""
    n = int(n)
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = head + "," + tail
    return ("-" if n < 0 else "") + "₹" + s
