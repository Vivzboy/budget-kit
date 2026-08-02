# budget-kit

**A personal finance brain you run yourself.** Hand it three months of bank
statements and a budget, and it tells you where the money actually went versus
where you said it would go, in plain language, with the awkward bits included.

It is built for South Africa (rands, SARS tax tables, prime-linked home loans)
but nothing except the tax skill is country-specific.

> This is the **workspace**, not the agent. The brain, the browser, the file
> tools and the scheduling come from
> [loopling](https://github.com/Vivzboy/loopling), the reusable agent runtime.
> Clone loopling and this repo, then point your loopling here. It also works
> fine with Claude Code opened directly in this folder.

---

## What it actually does

- **Actual versus expected.** Parses your statements, categorises every
  transaction, and compares real spend against your budget per category. This is
  the core loop and the reason the repo exists.
- **Catches the things you would not.** Subscriptions you forgot, categories
  that drift up quietly every month, duplicate cover, the gap between what you
  think you spend on eating out and what you spend on eating out.
- **Models your home loan.** What a lump-sum payment actually saves, and the
  answer to the question most people get wrong: keep the installment and finish
  early, or lower the installment.
- **Scores you against your own principles**, not generic advice. You write down
  what you care about once, and every review is judged against that.
- **Draws it.** Generates a standalone HTML dashboard you can open in a browser.
- **Lets you keep the budget wherever you think.** A real Excel workbook with live
  summary formulas, or a CSV that diffs cleanly in git. Both feed the same model.

## What it deliberately does not do

- Connect to your bank. You hand it files. Nothing of yours leaves your machine
  except what your agent runtime sends to its model.
- Give you regulated financial advice. It is a very good analyst and it is not
  an adviser. Tax figures change every February.
- Judge you. It reports what the numbers say. What you do about it is yours.

---

## Quick start

```bash
git clone https://github.com/Vivzboy/loopling.git    ~/agent-apps/loopling
git clone https://github.com/Vivzboy/budget-kit.git  ~/agent-apps/budget-kit
cd ~/agent-apps/budget-kit
cp config.example.json config.json
cp profile.template.md profile.md
cp budget/budget.template.csv budget/budget.csv
```

Then fill in `profile.md` and `budget/budget.csv`, drop statements into
`budget/docs/`, and tell your agent:

```
You're operating in the budget-kit workspace. Read AGENT.md and run this month's review.
```

Full walkthrough, including what to put in each file: **[SETUP.md](SETUP.md)**.

## What is in here

```
AGENT.md                     ← how an agent operates in this workspace (it reads this first)
SETUP.md                     ← first-run guide, written for a human
config.example.json          ← currency, savings target, category list, household members
profile.template.md          ← your financial profile and principles (the agent's memory)
budget/
  budget.template.csv        ← one row per budget line, the input you actually maintain
  budget.xlsx                ← optional Excel version, generated, if you prefer a spreadsheet
  docs/                      ← drop statements and payslips here (gitignored)
  statements/                ← parsed transactions land here (gitignored)
  analyses/                  ← monthly write-ups (gitignored)
scripts/
  build_budget.py            ← your budget (.csv or .xlsx) → the JSON the tools consume
  make_budget_xlsx.py        ← generate the Excel workbook, with live summary formulas
  parse_statement.py         ← statement PDF → signed transactions
  categorise.py              ← transactions → categories, using a merchant map you grow
  budget_compare.py          ← the actual-versus-expected engine
  homeloan_calc.py           ← bond and lump-sum modelling
  make_dashboard.py          ← standalone HTML dashboard
data/
  merchant_map.example.json  ← seed merchant → category mappings
skills/
  budget/SKILL.md            ← the monthly review process and how to think about it
  statement-parsing/SKILL.md ← hard-won parsing gotchas, read before writing a parser
  sa-tax/SKILL.md            ← SA tax reference, re-verify every February
```

## Privacy

`.gitignore` already excludes every file that would contain your data:
statements, payslips, your filled-in budget, your profile, parsed transactions,
analyses and dashboards. The committed files are templates and examples only.

If you fork this and push it somewhere, check `git status` before your first
commit anyway. It takes ten seconds and it is the one mistake that cannot be
undone.

## Licence

MIT. Do what you like with it.
