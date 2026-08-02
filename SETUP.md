# Setup

**The fast way is to skip this file.** Open the folder with your agent, say "read
AGENT.md, I'm setting up for the first time, here's everything I've got", and
hand it your statements, whatever budget you already keep, and a description of
what you are trying to do with your money. It builds the files with you and asks
about anything it cannot work out.

This document is for doing it by hand, or for understanding what the agent built
after the fact. About twenty minutes, most of it spent filling in your budget
honestly. Do it once and every month after is a five minute job.

## 0. What you need

- Python 3.9 or newer
- Three months of bank statements as **text PDFs**, downloaded from your banking
  app rather than scanned or photographed
- A recent payslip, if you are employed
- An agent to drive it: [loopling](https://github.com/Vivzboy/loopling), or
  Claude Code opened in this folder, or any agent that can read files and run
  scripts

Three months is the sweet spot. One month is noise, since everyone has an
unusual month. Three shows the pattern.

## 1. Clone and create your working copies

```bash
git clone https://github.com/Vivzboy/budget-kit.git ~/agent-apps/budget-kit
cd ~/agent-apps/budget-kit

cp config.example.json          config.json
cp profile.template.md          profile.md
cp budget/budget.template.csv   budget/budget.csv
cp data/merchant_map.example.json data/merchant_map.json
```

All four copies are gitignored. The originals stay as templates.

## 2. Install the one dependency

```bash
python3 -m venv .venv
./.venv/bin/pip install pdfplumber
```

Everything else is standard library. Use `./.venv/bin/python` in place of
`python3` when running the scripts, or activate the venv.

## 3. Edit config.json

The parts worth thinking about:

- **`household.members`** — the names you will use in the budget's `person`
  column. Living alone? Use `["Me"]`.
- **`targets`** — what good looks like to you. Every review is scored against
  these, so pick numbers you actually believe in rather than aspirational ones
  you will start ignoring.
- **`categories.list`** — keep it short. Fifteen categories you understand beats
  forty you do not maintain.
- **`home_loan`** — set `enabled: true` and fill in if you have a bond.

## 4. Fill in your budget

This is the real work and it is worth doing carefully. One row per line item.

**Two ways to keep it, pick one.** They produce the same model, so this is
purely about where you would rather type.

*CSV* (`budget/budget.csv`), which you already copied. Opens in Excel, Numbers or
Sheets, and diffs cleanly in git so you can see exactly what changed month to
month.

*Excel* (`budget/budget.xlsx`), if you would rather have a real workbook:

```bash
pip install openpyxl
python3 scripts/make_budget_xlsx.py
```

That builds a two-sheet workbook. **Budget** is the same columns as the CSV, with
dropdowns on the two that matter so you cannot typo them. **Summary** has live
formulas: totals per category, the bank versus payslip split, discretionary
share, and each category as a percentage of income once you enter your gross in
`Summary!B4`. Edit, save, and `build_budget.py` reads the .xlsx directly. If both
files exist the .xlsx wins.

The columns, either way:

| Column | What it means |
|---|---|
| `category` | Must match a category in `config.json` |
| `person` | Who it belongs to. Matters when partners bank separately |
| `description` | Whatever you call it |
| `amount` | Monthly. Annual costs divided by twelve |
| `discretionary` | `yes` if you could stop it this month without consequences |
| `source` | **`bank` or `payslip`.** Read the next paragraph |
| `notes` | Anything you want to remember |

**The `source` column is the one that matters.** Tax, pension, medical aid and
group life usually come off your payslip and never appear on a bank statement.
Mark those `payslip`. Everything that actually moves through your account is
`bank`. Get this wrong and every month will look like you underspent by
thousands, because you are comparing bank activity against a budget that
includes money you never saw.

Three habits that make this budget honest:

- **List subscriptions individually.** A single "subscriptions R900" line hides
  the fact that four of them are unused. They only surface when named.
- **Spread the lumpy costs.** Car service, tyres, school fees, insurance excess.
  Divide the annual figure by twelve and budget for it monthly, or those months
  always look like disasters.
- **Put your actual numbers in, not your intended ones.** If you spend R4,000 on
  eating out, write R4,000. A budget you are already failing is not a budget, it
  is a wish.

Then build it:

```bash
./.venv/bin/python scripts/build_budget.py
```

It prints your totals and the bank-versus-payslip split. If the bank-expected
total is wildly different from what actually leaves your account each month, a
`source` value is wrong.

## 5. Fill in profile.md

The financial facts, and then the principles section, which is the part that
makes the analysis yours rather than generic. Ten minutes of honest writing here
changes the quality of every review afterwards.

If you would rather not write it cold, tell the agent to interview you. Point it
at `profile.template.md` and ask it to ask you the questions.

## 6. Drop in your statements

```bash
cp ~/Downloads/statement*.pdf budget/docs/
```

Log each one in `budget/docs/DOCS_LOG.md`. Sounds like bureaucracy, is not: in
four months you will not remember which PDF covered which period.

## 7. Run the first review

Either hand it to your agent:

```
You're operating in the budget-kit workspace. Read AGENT.md and run my first review.
```

Or do it yourself:

```bash
V=./.venv/bin/python
$V scripts/parse_statement.py budget/docs/statement.pdf budget/statements/txns.json
$V scripts/categorise.py budget/statements/txns.json budget/statements/txns_cat.json
$V scripts/budget_compare.py budget/statements/txns_cat.json --json /tmp/cmp.json
$V scripts/make_dashboard.py /tmp/cmp.json dashboard/review.html
open dashboard/review.html
```

### The first run will be messy, and that is normal

`categorise.py` will hand back a pile of uncategorised transactions, because the
merchant map has never seen your specific shops. Add the recurring ones to
`data/merchant_map.json` and run it again. Two or three months of this and the
pile is nearly empty.

If `parse_statement.py` returns nothing, your bank's layout differs from the
patterns it knows. Read `skills/statement-parsing/SKILL.md`, which explains what
to change and why the parser works the way it does.

## 8. Check it before you believe it

The one check worth doing every time: **opening balance plus the sum of all
signed amounts should equal the closing balance on the statement.** If it does
not, the parse is wrong and everything downstream is fiction.

## Monthly, from here

1. Drop the new statement into `budget/docs/` and log it
2. Ask the agent for the review
3. Answer whatever it asks about transactions it could not place
4. Update `budget.csv` when something genuinely changes, and re-run
   `build_budget.py`

## A note on privacy

Nothing here connects to your bank and nothing is uploaded anywhere. The files
stay on your machine. The one exception worth being conscious of: whatever your
agent runtime sends to its model provider in order to reason about your data. If
that matters to you, check your runtime's settings before you start.
