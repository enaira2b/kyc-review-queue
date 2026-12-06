from datetime import date

import generate_data
from build_workbook import run_reviews
from screen import document_check, name_similarity, review, structuring_check, watchlist_check

WATCH = ["Dmitri Volkanov", "Lena Marchetti-Vos"]
CLEAN = {"name": "Maria Garcia", "dob": "1990-05-01", "state": "TX", "id_name": "Maria Garcia",
         "id_dob": "1990-05-01", "id_state": "TX", "id_expires": "2028-01-01"}


def test_name_similarity_ignores_order_case_and_hyphens():
    assert name_similarity("Volkanov, Dmitri", "dmitri volkanov") == 1
    assert name_similarity("Lena Marchetti Vos", "Lena Marchetti-Vos") == 1


def test_watchlist_catches_spelling_variant_but_not_different_person():
    assert watchlist_check("Dmitry Volkanov", WATCH)
    assert watchlist_check("Maria Garcia", WATCH) is None


def test_document_check_lists_each_problem():
    assert document_check(CLEAN) is None
    bad = dict(CLEAN, id_state="NY", id_expires="2025-06-01")
    reason = document_check(bad)
    assert "state on id" in reason.lower() and "expired" in reason.lower()


def test_structuring_needs_three_near_line_deposits_in_a_week():
    d = date(2026, 11, 3)
    three = [(d, 9500), (date(2026, 11, 5), 9800), (date(2026, 11, 7), 9100)]
    assert structuring_check(three)
    assert structuring_check(three[:2]) is None                     # only two
    assert structuring_check([(d, 9500), (date(2026, 11, 5), 9800), (date(2026, 11, 20), 9100)]) is None
    assert structuring_check([(d, 12000), (d, 12000), (d, 12000)]) is None  # over the line is reported anyway


def test_decision_priority():
    assert review(CLEAN, [], WATCH)[2] == "Clear"
    assert review(dict(CLEAN, id_state="NY"), [], WATCH)[2] == "Hold: request documents"
    assert review(dict(CLEAN, name="Dmitry Volkanov", id_name="Dmitry Volkanov"), [], WATCH)[2].startswith(
        "Escalate: sanctions")


def test_finds_every_planted_issue_and_nothing_else():
    apps, txns, planted = generate_data.make()
    results = run_reviews(apps, txns, generate_data.WATCHLIST)
    found = {(r["app_id"], f) for r in results for f in r["flags"]}
    expected = {(p["app_id"], p["flag"]) for p in planted}
    assert found == expected
