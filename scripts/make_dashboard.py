#!/usr/bin/env python3
"""Comparison JSON -> a single self-contained HTML dashboard.

    python3 scripts/budget_compare.py budget/statements/txns_categorised.json --json /tmp/cmp.json
    python3 scripts/make_dashboard.py /tmp/cmp.json dashboard/review.html

No CDN, no build step, no network. One file you can open, or mail to yourself,
or screenshot into a message. Works in light and dark.
"""
import argparse
import json
from pathlib import Path

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Budget review</title>
<style>
  :root {{
    --bg: #fbfbfa; --card: #fff; --ink: #1a1a1a; --muted: #6b6b6b;
    --line: #e6e4e0; --over: #c0392b; --under: #1e8e5a; --bar: #d8d5d0;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg: #17171a; --card: #202024; --ink: #ececec; --muted: #9a9a9a;
      --line: #2e2e34; --over: #ef6a5c; --under: #4cc38a; --bar: #33333a;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 2rem 1rem; background: var(--bg); color: var(--ink);
    font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }}
  .wrap {{ max-width: 880px; margin: 0 auto; }}
  h1 {{ font-size: 1.5rem; margin: 0 0 .25rem; }}
  .sub {{ color: var(--muted); margin-bottom: 1.75rem; font-size: .9rem; }}
  .totals {{ display: flex; flex-wrap: wrap; gap: .75rem; margin-bottom: 1.75rem; }}
  .stat {{
    flex: 1 1 170px; background: var(--card); border: 1px solid var(--line);
    border-radius: 10px; padding: .9rem 1rem;
  }}
  .stat .label {{ color: var(--muted); font-size: .78rem; text-transform: uppercase; letter-spacing: .04em; }}
  .stat .value {{ font-size: 1.4rem; font-weight: 600; margin-top: .2rem; font-variant-numeric: tabular-nums; }}
  .over {{ color: var(--over); }}
  .under {{ color: var(--under); }}
  .scroll {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; background: var(--card);
           border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }}
  th, td {{ padding: .6rem .75rem; text-align: right; border-bottom: 1px solid var(--line);
            white-space: nowrap; font-variant-numeric: tabular-nums; }}
  th:first-child, td:first-child {{ text-align: left; }}
  th {{ font-size: .74rem; text-transform: uppercase; letter-spacing: .04em;
        color: var(--muted); font-weight: 600; }}
  tbody tr:last-child td {{ border-bottom: none; }}
  .track {{ position: relative; height: 7px; background: var(--bar);
            border-radius: 4px; min-width: 110px; }}
  .fill {{ position: absolute; inset: 0 auto 0 0; border-radius: 4px; }}
  .limit {{ position: absolute; top: -3px; bottom: -3px; width: 2px;
            background: var(--muted); opacity: .55; }}
  footer {{ color: var(--muted); font-size: .8rem; margin-top: 1.75rem; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Budget review</h1>
  <div class="sub">{subtitle}</div>

  <div class="totals">
    <div class="stat"><div class="label">Budgeted</div><div class="value">{sym}{total_expected:,.0f}</div></div>
    <div class="stat"><div class="label">Actual</div><div class="value">{sym}{total_actual:,.0f}</div></div>
    <div class="stat"><div class="label">Variance</div><div class="value {variance_class}">{variance_sign}{sym}{variance_abs:,.0f}</div></div>
    <div class="stat"><div class="label">Of plan</div><div class="value">{pct_of_plan:.0f}%</div></div>
  </div>

  <div class="scroll">
  <table>
    <thead>
      <tr><th>Category</th><th>Budget</th><th>Actual</th><th>Variance</th><th style="text-align:left">vs budget</th></tr>
    </thead>
    <tbody>
{rows}
    </tbody>
  </table>
  </div>

  <footer>
    Bar fills to your budget; the marker is the 100% line. Anything past it is overspend.
    Actuals are per month, divided across the {months} month(s) the statement covers.
  </footer>
</div>
</body>
</html>
"""

ROW = """      <tr>
        <td>{category}</td>
        <td>{sym}{expected:,.0f}</td>
        <td>{sym}{actual:,.0f}</td>
        <td class="{cls}">{sign}{sym}{variance_abs:,.0f}</td>
        <td><div class="track"><div class="fill" style="width:{fill:.1f}%;background:{colour}"></div><div class="limit" style="left:{limit:.1f}%"></div></div></td>
      </tr>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comparison_json")
    ap.add_argument("out")
    ap.add_argument("--symbol", default="R")
    args = ap.parse_args()

    data = json.loads(Path(args.comparison_json).read_text())
    rows_data = sorted(data["rows"], key=lambda r: -max(r["expected"], r["actual"]))
    sym = args.symbol

    # Scale every bar against the widest category so they are comparable.
    ceiling = max((max(r["expected"], r["actual"]) for r in rows_data), default=1) or 1

    rows_html = []
    for r in rows_data:
        if r["expected"] == 0 and r["actual"] == 0:
            continue
        over = r["variance"] > 0
        rows_html.append(
            ROW.format(
                category=r["category"],
                expected=r["expected"],
                actual=r["actual"],
                variance_abs=abs(r["variance"]),
                sign="+" if over else "-" if r["variance"] else "",
                cls="over" if over else "under",
                fill=min(100.0, 100 * r["actual"] / ceiling),
                limit=min(100.0, 100 * r["expected"] / ceiling),
                colour="var(--over)" if over else "var(--under)",
                sym=sym,
            )
        )

    total_expected = data["total_expected"]
    total_actual = data["total_actual"]
    variance = total_actual - total_expected
    scope = f"{data['person']} only" if data.get("person") else "whole household"

    html = TEMPLATE.format(
        subtitle=f"{scope} · {data['months']} month(s) of statements · per-month figures",
        sym=sym,
        total_expected=total_expected,
        total_actual=total_actual,
        variance_abs=abs(variance),
        variance_sign="+" if variance > 0 else "-" if variance else "",
        variance_class="over" if variance > 0 else "under",
        pct_of_plan=(total_actual / total_expected * 100) if total_expected else 0,
        months=data["months"],
        rows="\n".join(rows_html),
    )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    print(f"Dashboard -> {out}")
    print(f"Open it:  open {out}")


if __name__ == "__main__":
    main()
