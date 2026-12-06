"""The review rules. Each check returns a plain-English reason, or None if the application passes."""
from datetime import date, timedelta
from difflib import SequenceMatcher

AS_OF = date(2026, 12, 1)       # review date for the synthetic data
NAME_MATCH = 0.88               # similarity at or above this goes to a watchlist review
REPORT_LINE = 10_000            # cash transactions at or above this are reported automatically
NEAR_LINE = 9_000               # "just under" the line starts here
WINDOW_DAYS = 7
MIN_DEPOSITS = 3


def _norm(name):
    return " ".join(sorted(name.lower().replace("-", " ").replace(",", " ").split()))


def name_similarity(a, b):
    """0 to 1. Word order, hyphens and capitals don't matter; small spelling changes lower it a little."""
    return SequenceMatcher(None, _norm(a), _norm(b)).ratio()


def watchlist_check(name, watchlist):
    best = max(watchlist, key=lambda w: name_similarity(name, w))
    score = name_similarity(name, best)
    if score >= NAME_MATCH:
        return f"Name is a {score:.0%} match to watchlist entry '{best}'"
    return None


def document_check(app):
    problems = []
    if app["id_name"] != app["name"]:
        problems.append("name on ID differs from application")
    if app["id_dob"] != app["dob"]:
        problems.append("date of birth on ID differs from application")
    if app["id_state"] != app["state"]:
        problems.append("state on ID differs from application")
    if date.fromisoformat(app["id_expires"]) < AS_OF:
        problems.append("ID is expired")
    return "; ".join(problems).capitalize() if problems else None


def structuring_check(deposits):
    """deposits: list of (date, amount) cash deposits for one customer."""
    near = sorted(d for d, amt in deposits if NEAR_LINE <= amt < REPORT_LINE)
    for i, start in enumerate(near):
        in_window = [d for d in near[i:] if d - start <= timedelta(days=WINDOW_DAYS - 1)]
        if len(in_window) >= MIN_DEPOSITS:
            return (f"{len(in_window)} cash deposits between ${NEAR_LINE:,} and ${REPORT_LINE - 1:,} "
                    f"within {WINDOW_DAYS} days, starting {start.isoformat()}")
    return None


def review(app, deposits, watchlist):
    """Returns (flags, reasons, decision)."""
    found = {
        "watchlist": watchlist_check(app["name"], watchlist),
        "documents": document_check(app),
        "structuring": structuring_check(deposits),
    }
    flags = [k for k, v in found.items() if v]
    reasons = [found[k] for k in flags]
    if "watchlist" in flags:
        decision = "Escalate: sanctions review"
    elif "structuring" in flags:
        decision = "Escalate: fraud / BSA team"
    elif "documents" in flags:
        decision = "Hold: request documents"
    else:
        decision = "Clear"
    return flags, reasons, decision
