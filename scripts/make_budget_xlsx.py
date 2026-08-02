#!/usr/bin/env python3
"""Generate an Excel budget workbook, for people who would rather work in a spreadsheet.

    python3 scripts/make_budget_xlsx.py                    # from the template
    python3 scripts/make_budget_xlsx.py --from budget/budget.csv

Writes `budget/budget.xlsx` with two sheets:

  Budget    one row per line item, the thing you actually edit
  Summary   live formulas: totals per category, the bank versus payslip split,
            discretionary share, and each category as a percentage of income

The Summary sheet uses real Excel formulas rather than baked-in values, so it
recalculates as you edit. That means you can sit in the workbook, change a
number, and immediately see what it does to the split, which is the thing a
spreadsheet is genuinely better at than a script.

When you are done, `build_budget.py` reads the .xlsx directly. Nothing else in
the pipeline changes.

Needs openpyxl:  pip install openpyxl
"""
import argparse
import csv
import sys
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    sys.exit("openpyxl is not installed.\n  pip install openpyxl")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_IN = ROOT / "budget" / "budget.csv"
TEMPLATE_IN = ROOT / "budget" / "budget.template.csv"
DEFAULT_OUT = ROOT / "budget" / "budget.xlsx"

HEADERS = ["category", "person", "description", "amount", "discretionary", "source", "notes"]

HEADER_FILL = PatternFill("solid", fgColor="1F3A3D")
HEADER_FONT = Font(color="FFFFFF", bold=True)
SECTION_FONT = Font(bold=True, size=12)
MONEY = '#,##0.00'


def read_rows(path):
    with path.open() as f:
        return [r for r in csv.DictReader(f) if (r.get("category") or "").strip()]


def build(rows, out_path, currency="R"):
    wb = Workbook()

    # ── Budget sheet ─────────────────────────────────────────────────────────
    ws = wb.active
    ws.title = "Budget"
    ws.append([h.capitalize() for h in HEADERS])
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(vertical="center")
    ws.freeze_panes = "A2"

    for r in rows:
        try:
            amount = float(str(r.get("amount", 0)).replace(",", "").replace(currency, "") or 0)
        except ValueError:
            amount = 0.0
        ws.append([
            r.get("category", ""), r.get("person", "Me"), r.get("description", ""),
            amount, r.get("discretionary", "no"), r.get("source", "bank"), r.get("notes", ""),
        ])

    last = ws.max_row
    for row in range(2, last + 1):
        ws.cell(row=row, column=4).number_format = MONEY

    # Dropdowns, so nobody types "Bank" and quietly breaks the split.
    ws.add_data_validation(_dv('"bank,payslip"', f"F2:F{last + 200}"))
    ws.add_data_validation(_dv('"yes,no"', f"E2:E{last + 200}"))

    widths = {"A": 18, "B": 12, "C": 34, "D": 13, "E": 14, "F": 10, "G": 40}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    # ── Summary sheet ────────────────────────────────────────────────────────
    s = wb.create_sheet("Summary")
    categories = sorted({r.get("category", "").strip() for r in rows if r.get("category")})

    s["A1"] = "Budget summary"
    s["A1"].font = Font(bold=True, size=14)
    s["A2"] = "Formulas are live. Edit the Budget sheet and these update."
    s["A2"].font = Font(italic=True, size=10)

    s["A4"] = "Monthly income (enter this)"
    s["A4"].font = SECTION_FONT
    s["B4"] = 0
    s["B4"].number_format = MONEY
    s["B4"].fill = PatternFill("solid", fgColor="FFF3CD")
    s["C4"] = "Gross, before deductions"
    s["C4"].font = Font(italic=True, size=10)

    s["A6"] = "By category"
    s["A6"].font = SECTION_FONT
    s.append([])
    s["A7"], s["B7"], s["C7"], s["D7"] = "Category", "Total", "Of which bank", "% of income"
    for cell in s[7]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    row = 8
    for cat in categories:
        s.cell(row=row, column=1, value=cat)
        s.cell(row=row, column=2, value=f"=SUMIF(Budget!$A$2:$A${last},$A{row},Budget!$D$2:$D${last})")
        s.cell(row=row, column=3, value=(
            f'=SUMIFS(Budget!$D$2:$D${last},Budget!$A$2:$A${last},$A{row},'
            f'Budget!$F$2:$F${last},"bank")'
        ))
        s.cell(row=row, column=4, value=f'=IF($B$4=0,"",B{row}/$B$4)')
        s.cell(row=row, column=2).number_format = MONEY
        s.cell(row=row, column=3).number_format = MONEY
        s.cell(row=row, column=4).number_format = "0.0%"
        row += 1

    total_row = row
    s.cell(row=total_row, column=1, value="TOTAL").font = Font(bold=True)
    s.cell(row=total_row, column=2, value=f"=SUM(B8:B{row - 1})").font = Font(bold=True)
    s.cell(row=total_row, column=3, value=f"=SUM(C8:C{row - 1})").font = Font(bold=True)
    s.cell(row=total_row, column=4, value=f'=IF($B$4=0,"",B{total_row}/$B$4)').font = Font(bold=True)
    for col in (2, 3):
        s.cell(row=total_row, column=col).number_format = MONEY
    s.cell(row=total_row, column=4).number_format = "0.0%"

    row = total_row + 2
    s.cell(row=row, column=1, value="Splits that matter").font = SECTION_FONT
    row += 1

    blocks = [
        ("Bank expected", f'=SUMIF(Budget!$F$2:$F${last},"bank",Budget!$D$2:$D${last})',
         "Compare statement actuals against THIS, never the total"),
        ("Payslip deducted", f'=SUMIF(Budget!$F$2:$F${last},"payslip",Budget!$D$2:$D${last})',
         "Never appears on a bank statement"),
        ("Discretionary", f'=SUMIF(Budget!$E$2:$E${last},"yes",Budget!$D$2:$D${last})',
         "What you could stop this month if you had to"),
        ("Surplus / (deficit)", f"=$B$4-B{total_row}",
         "Income less everything budgeted"),
    ]
    for label, formula, note in blocks:
        s.cell(row=row, column=1, value=label).font = Font(bold=True)
        c = s.cell(row=row, column=2, value=formula)
        c.number_format = MONEY
        s.cell(row=row, column=3, value=note).font = Font(italic=True, size=10)
        row += 1

    for col, w in {"A": 26, "B": 16, "C": 52, "D": 13}.items():
        s.column_dimensions[col].width = w

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return len(rows), len(categories)


def _dv(formula, cell_range):
    dv = DataValidation(type="list", formula1=formula, allow_blank=True)
    dv.add(cell_range)
    return dv


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="src", help="CSV to build from (default: budget/budget.csv, else the template)")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--symbol", default="R")
    args = ap.parse_args()

    src = Path(args.src) if args.src else (DEFAULT_IN if DEFAULT_IN.exists() else TEMPLATE_IN)
    out = Path(args.out)
    if out.exists():
        sys.exit(f"{out} already exists. Delete it or pass --out, so a month of edits is not overwritten.")

    n_rows, n_cats = build(read_rows(src), out, args.symbol)
    print(f"Built {out} from {src.name}: {n_rows} lines across {n_cats} categories.")
    print("\nEdit it in Excel, Numbers or Sheets, then run:")
    print("  python3 scripts/build_budget.py")
    print("which reads the .xlsx directly. Enter your gross income in Summary!B4 to")
    print("get the percentage-of-income column working.")


if __name__ == "__main__":
    main()
