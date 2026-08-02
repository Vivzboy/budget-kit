---
name: budget
description: >
  Monthly budget review: compare real spend from bank statements against the
  budget, per category, and write it up. Use whenever the owner sends a bank
  statement, payslip or budget file, or asks how they are tracking, where the
  money went, or whether they can afford something.
triggers:
  - budget
  - bank statement
  - payslip
  - spending
  - how are we tracking
  - where is my money going
  - can I afford
---

# Monthly budget review

## The loop

```bash
python3 scripts/build_budget.py                     # budget.csv or .xlsx -> JSON, once per budget change
python3 scripts/parse_statement.py budget/docs/statement.pdf budget/statements/txns.json
python3 scripts/categorise.py budget/statements/txns.json budget/statements/txns_cat.json
python3 scripts/budget_compare.py budget/statements/txns_cat.json --json /tmp/cmp.json
python3 scripts/make_dashboard.py /tmp/cmp.json dashboard/review.html
```

Then write `budget/analyses/YYYY-MM.md` and update `profile.md` with anything
learned.

## Where the expecteds model lives

`scripts/build_budget.py` is the model. It reads the owner's budget from either
`budget/budget.xlsx` or `budget/budget.csv` and writes two files everything else
consumes:

- `budget_lineitems.json` — every line, with category, person, amount,
  discretionary flag and source
- `budget_baseline.json` — the derived totals, including
  `bank_expected_by_category`, which is the one the comparison actually uses

Re-run it whenever the budget changes. Nothing downstream reads the spreadsheet
directly, so a stale JSON silently compares against last month's plan.

**Excel gotcha:** if a cell in the Budget sheet contains a formula rather than a
number, and the workbook has never been opened and saved in Excel, the reader
gets `None` because there is no cached value. Either type plain numbers in the
Budget sheet, or open and save the file once in Excel before building. Formulas
on the Summary sheet are fine; nothing reads them.

---

## The three mistakes that ruin this analysis

Every one of these produces a confident, wrong answer. Check all three before
you believe any comparison.

### 1. Comparing bank actuals against the full budget

A bank statement only shows money that moved through the account. Tax, pension,
medical aid and group life are usually deducted from the payslip and never
appear. If the budget includes them and the actuals cannot, the month looks like
a huge underspend that does not exist.

This is what the `source` column in `budget.csv` is for. `build_budget.py`
computes `bank_expected_by_category`, and `budget_compare.py` uses it
automatically. If someone hand-rolls the comparison, this is the trap they fall
into.

### 2. Comparing a multi-month statement against a monthly budget

Three-month statements are the norm when someone finally gets around to this.
Comparing a quarter of spending against a monthly budget produces numbers that
look catastrophic. `budget_compare.py` counts distinct calendar months and
divides, but always sanity-check the month count it reports.

### 3. Comparing one person's statement against a household budget

If partners bank separately, one person's statement is missing the other's
entire spend. Comparing it to the combined budget makes them look thousands
under every month.

Use `--person` to filter the budget to the matching side. Establish early whose
accounts the statements actually cover, and record it in `profile.md`.

---

## Things that are not spending

Exclude these or the totals are wrong:

- **Transfers between the owner's own accounts.** Money moving from current to
  savings is not consumption. The exception worth keeping is transfers *into*
  long-term savings, which you may want to count as saving rather than drop.
- **Credit card repayments.** The spending already counted on the card
  statement. Counting the repayment too double-counts every purchase.
- **Salary and other income.** Obvious, but it is a positive number in the same
  column and it will wreck a naive sum.

The exclusion list lives in `config.json` under `statement_parsing.exclude_from_spend`.

---

## Categorisation is a judgement call

Do not try to fully automate it. The merchant map handles what you have seen
before; the rest needs a human who knows that the hardware-store charge was a
leaking geyser rather than a hobby. Script the extraction, apply the map, review
the remainder, grow the map. The manual pile shrinks every month and never
reaches zero.

Watch for the same merchant meaning different things. A supermarket is usually
groceries and occasionally a gift. A general retailer could be anything. When it
matters to the conclusion, ask.

---

## Writing the analysis

`budget/analyses/YYYY-MM.md`. Aim for something the owner will actually read,
which means leading with what changed rather than reciting every category.

Structure that works:

1. **The headline.** One sentence: over or under, by how much, driven by what.
2. **What moved.** Only categories with a variance worth mentioning. Rank by
   size of variance, not alphabetically.
3. **Drift.** Anything up for three consecutive months. This is where the real
   money leaks, and it is invisible in any single month.
4. **Against their principles.** Score against what they wrote in `profile.md`,
   not against generic advice. If they said they hate owing money, the credit
   card balance leads. If they set a savings target, report the actual rate
   against it every single time.
5. **Questions.** Unexplained debits, transfers you could not place, anything
   where guessing would change the conclusion.
6. **One or two concrete suggestions.** Not ten. Ten gets ignored.

### Ratios worth reporting every month

- **Savings and investment rate** as a percentage of gross. This is the number
  that determines whether they retire comfortably, and most people have never
  calculated it.
- **Housing cost as a percentage of gross.** Lenders generally get uncomfortable
  past about 30%.
- **Discretionary as a percentage of total.** Their actual flexibility if income
  stopped.
- **Months of expenses held in accessible cash.** The emergency fund, stated in
  months rather than rands, because months is what matters.

---

## Tone

The owner is paying for accuracy, not reassurance. Lead with the bad news. Do
not soften a bad month into a neutral one. Equally, do not moralise: report that
eating out ran 40% over, note what it costs annually, and let them decide. It is
their money and they are allowed to enjoy it.

If the month was genuinely good, say that plainly too. Reviews that always find
a problem stop being believed.

---

## Self-improving

This kit is meant to get better with use:

- Grow `data/merchant_map.json` every month.
- Record parsing quirks for the owner's specific bank in
  `skills/statement-parsing/SKILL.md`.
- Write anything learned about their circumstances into `profile.md`.
- If you find yourself doing the same manual step twice, script it.
