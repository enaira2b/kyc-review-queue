"""Run the review on the synthetic data and write kyc_review_queue.xlsx and escalation_summary.md."""
import csv
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from screen import AS_OF, review

HERE = Path(__file__).parent
DATA = HERE / "data"


def read(name):
    with open(DATA / name) as f:
        return list(csv.DictReader(f))


def run_reviews(apps, txns, watchlist):
    deposits = defaultdict(list)
    for t in txns:
        if t["type"] == "cash_deposit":
            deposits[int(t["app_id"])].append((date.fromisoformat(str(t["date"])), int(t["amount"])))
    out = []
    for app in apps:
        app_id = int(app["app_id"])
        flags, reasons, decision = review(app, deposits[app_id], watchlist)
        out.append({"app_id": app_id, "name": app["name"], "state": app["state"],
                    "flags": flags, "reasons": reasons, "decision": decision})
    return out


def sheet(wb, title, header, rows, widths):
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3C88")
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def build(results, apps, txns, watchlist):
    wb = Workbook()
    wb.remove(wb.active)
    n = len(results)

    summary = wb.create_sheet("Summary")
    summary["A1"] = "KYC review queue (synthetic data)"
    summary["A1"].font = Font(bold=True, size=14)
    summary["A2"] = f"Review date {AS_OF.isoformat()}. All names, accounts and the watchlist are made up."
    summary.append([])
    summary.append(["Decision", "Count", "Share"])
    for c in summary[4]:
        c.font = Font(bold=True)
    decisions = ["Escalate: sanctions review", "Escalate: fraud / BSA team", "Hold: request documents", "Clear"]
    for i, d in enumerate(decisions, start=5):
        summary.append([d, f'=COUNTIF(\'Review Queue\'!H:H,A{i})', f"=B{i}/{n}"])
        summary[f"C{i}"].number_format = "0%"
    summary.append(["Total", "=SUM(B5:B8)"])
    summary["A9"].font = summary["B9"].font = Font(bold=True)
    summary.column_dimensions["A"].width = 30

    queue_rows = [[r["app_id"], r["name"], r["state"],
                   "Yes" if "watchlist" in r["flags"] else "", "Yes" if "documents" in r["flags"] else "",
                   "Yes" if "structuring" in r["flags"] else "", " | ".join(r["reasons"]), r["decision"]]
                  for r in results]
    ws = sheet(wb, "Review Queue",
               ["App ID", "Applicant", "State", "Watchlist", "Documents", "Structuring", "Why", "Decision"],
               queue_rows, [9, 26, 7, 11, 12, 12, 80, 28])
    last = ws.max_row
    for formula, color in [('LEFT($H2,8)="Escalate"', "F8D7DA"), ('LEFT($H2,4)="Hold"', "FFF3CD")]:
        ws.conditional_formatting.add(f"A2:H{last}", FormulaRule(formula=[formula], fill=PatternFill("solid", fgColor=color)))

    sheet(wb, "Applications", list(apps[0].keys()), [list(a.values()) for a in apps], [9, 26, 12, 7, 26, 12, 9, 12])
    sheet(wb, "Transactions", ["app_id", "date", "type", "amount"],
          [[int(t["app_id"]), t["date"], t["type"], int(t["amount"])] for t in txns], [9, 12, 14, 10])
    sheet(wb, "Watchlist", ["name"], [[w] for w in watchlist], [30])
    wb.save(HERE / "kyc_review_queue.xlsx")


def summary_md(results):
    counts = Counter(r["decision"] for r in results)
    lines = ["# Escalation summary", "",
             f"Review date {AS_OF.isoformat()}. {len(results)} new-account applications screened. Synthetic data.", "",
             "| Decision | Count |", "|---|---|"]
    for d in ["Escalate: sanctions review", "Escalate: fraud / BSA team", "Hold: request documents", "Clear"]:
        lines.append(f"| {d} | {counts[d]} |")
    for d in ["Escalate: sanctions review", "Escalate: fraud / BSA team", "Hold: request documents"]:
        lines += ["", f"## {d}", ""]
        for r in results:
            if r["decision"] == d:
                lines.append(f"- **{r['app_id']} {r['name']}**: {' | '.join(r['reasons'])}")
    (HERE / "escalation_summary.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    apps, txns = read("applications.csv"), read("transactions.csv")
    watchlist = [w["name"] for w in read("watchlist.csv")]
    results = run_reviews(apps, txns, watchlist)
    build(results, apps, txns, watchlist)
    summary_md(results)
    print(Counter(r["decision"] for r in results))
