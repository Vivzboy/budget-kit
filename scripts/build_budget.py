#!/usr/bin/env python3
"""Your budget -> budget_lineitems.json + budget_baseline.json

This is the expecteds model. Everything downstream reads the JSON it writes.

    python3 scripts/build_budget.py

Works from either `budget/budget.xlsx` or `budget/budget.csv`, whichever exists
(the .xlsx wins if you have both). Keep your budget in whichever you prefer:
a spreadsheet is genuinely the better tool for editing a budget, and a CSV is
the better tool for diffing one in git. Run `make_budget_xlsx.py` to generate
the workbook.

The split that matters is `source`: payslip lines never appear on a bank
statement, so comparing bank actuals against a budget that includes them makes
you look thousands under. See skills/budget/SKILL.md.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_IN = ROOT / "budget" / "budget.csv"
XLSX_IN = ROOT / "budget" / "budget.xlsx"
ITEMS_OUT = ROOT / "budget" / "budget_lineitems.json"
BASE_OUT = ROOT / "budget" / "budget_baseline.json"

TRUE = {"yes", "y", "true", "1", "x"}
COLUMNS = ["category", "person", "description", "amount", "discretionary", "source", "notes"]


def parse_amount(raw):
    """Accept 1234.56, 1 234.56, R1,234.56 — people paste from anywhere.
    Excel hands back real numbers, so short-circuit those."""
    if isinstance(raw, (int, float)):
        return float(raw)
    s = str(raw).strip().replace(",", "").replace(" ", "")
    for symbol in ("R", "$", "£", "€"):
        s = s.replace(symbol, "")
    return float(s) if s else 0.0


def rows_from_csv(path):
    with path.open() as f:
        yield from enumerate(csv.DictReader(f), start=2)


def rows_from_xlsx(path):
    """Read the Budget sheet. Only openpyxl-dependent when you actually use Excel."""
    try:
        from openpyxl import load_workbook
    except ImportError:
        sys.exit(
            f"{path.name} needs openpyxl to read.\n"
            "  pip install openpyxl\n"
            "or keep your budget in budget.csv instead."
        )
    wb = load_workbook(path, data_only=True)
    ws = wb["Budget"] if "Budget" in wb.sheetnames else wb.active
    header = [str(c.value).strip().lower() if c.value else "" for c in ws[1]]
    for n, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        record = {header[i]: row[i] for i in range(min(len(header), len(row)))}
        if any(record.get(k) is not None for k in COLUMNS):
            yield n, record


def source_file():
    if XLSX_IN.exists():
        return XLSX_IN, rows_from_xlsx
    if CSV_IN.exists():
        return CSV_IN, rows_from_csv
    sys.exit(
        "No budget found. Pick one:\n"
        "  cp budget/budget.template.csv budget/budget.csv    (edit as a CSV)\n"
        "  python3 scripts/make_budget_xlsx.py                (edit in Excel)"
    )


def text(value):
    return "" if value is None else str(value).strip()


def load():
    path, reader = source_file()
    items, problems = [], []

    for n, row in reader(path):
        if not text(row.get("category")):
            continue
        try:
            amount = parse_amount(row.get("amount", 0))
        except (ValueError, TypeError):
            problems.append(f"  row {n}: cannot read amount {row.get('amount')!r}")
            continue
        source = text(row.get("source")).lower() or "bank"
        if source not in ("bank", "payslip"):
            problems.append(f"  row {n}: source must be bank or payslip, got {source!r}")
            continue
        items.append(
            {
                "category": text(row.get("category")),
                "person": text(row.get("person")) or "Me",
                "description": text(row.get("description")),
                "amount": amount,
                "discretionary": text(row.get("discretionary")).lower() in TRUE,
                "source": source,
                "notes": text(row.get("notes")),
            }
        )

    if problems:
        sys.exit(f"Fix these rows in {path.name} first:\n" + "\n".join(problems))
    if not items:
        sys.exit(f"{path.name} has no usable budget lines. Every row needs at least a category.")
    return path, items


def summarise(items):
    by_category = defaultdict(float)
    by_source = defaultdict(float)
    by_person = defaultdict(float)
    bank_by_category = defaultdict(float)
    discretionary = 0.0

    for it in items:
        by_category[it["category"]] += it["amount"]
        by_source[it["source"]] += it["amount"]
        by_person[it["person"]] += it["amount"]
        if it["source"] == "bank":
            bank_by_category[it["category"]] += it["amount"]
        if it["discretionary"]:
            discretionary += it["amount"]

    total = sum(by_category.values())
    return {
        "period": "monthly",
        "line_count": len(items),
        "total": round(total, 2),
        "by_category": {k: round(v, 2) for k, v in sorted(by_category.items())},
        "by_person": {k: round(v, 2) for k, v in sorted(by_person.items())},
        "by_source": {k: round(v, 2) for k, v in sorted(by_source.items())},
        "bank_expected_by_category": {
            k: round(v, 2) for k, v in sorted(bank_by_category.items())
        },
        "bank_expected_total": round(by_source.get("bank", 0.0), 2),
        "payslip_deducted_total": round(by_source.get("payslip", 0.0), 2),
        "discretionary_total": round(discretionary, 2),
        "discretionary_pct_of_total": round(100 * discretionary / total, 1) if total else 0.0,
        "note": (
            "Compare bank statement actuals against bank_expected_by_category, "
            "never against by_category. Payslip lines never touch the account."
        ),
    }


def main():
    path, items = load()
    baseline = summarise(items)
    baseline["source_file"] = path.name
    ITEMS_OUT.write_text(json.dumps({"line_items": items}, indent=2) + "\n")
    BASE_OUT.write_text(json.dumps(baseline, indent=2) + "\n")

    print(f"{len(items)} budget lines from {path.name} -> {ITEMS_OUT.relative_to(ROOT)}")
    print(f"Monthly total       {baseline['total']:>12,.2f}")
    print(f"  of which bank     {baseline['bank_expected_total']:>12,.2f}   <- compare actuals to this")
    print(f"  of which payslip  {baseline['payslip_deducted_total']:>12,.2f}")
    print(
        f"  discretionary     {baseline['discretionary_total']:>12,.2f}"
        f"   ({baseline['discretionary_pct_of_total']}% of total)"
    )


if __name__ == "__main__":
    main()
