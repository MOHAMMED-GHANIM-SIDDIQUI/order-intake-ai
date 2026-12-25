<a href="https://mohammed-ghanim-siddiqui.github.io/order-intake-ai/"><picture><source media="(prefers-color-scheme: dark)" srcset="images/header-dark.svg"><img src="images/header-light.svg" width="100%" alt="Order intake AI: every value traced to its source"></picture></a>

An AI turns a messy glass order into neat rows. This checks every value against the exact words it came from, and sends anything doubtful to a person with the reason. On the live page you can make the AI lie and watch it get caught.

**[Open the live page](https://mohammed-ghanim-siddiqui.github.io/order-intake-ai/)** &nbsp; [![Tests](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/order-intake-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/order-intake-ai/actions/workflows/tests.yml)

<a href="https://mohammed-ghanim-siddiqui.github.io/order-intake-ai/"><picture><source media="(prefers-color-scheme: dark)" srcset="images/demo-dark.gif"><img src="images/demo.gif" width="100%" alt="The AI invents a line, changes a number and fills a gap, and each one is caught"></picture></a>

## The problem with a good-looking answer

Give a model a scanned order and you get a tidy table back. If it invented the third row, the table looks just as tidy.

Asking the model "are you sure?" does not help. Checking its work against the document does.

## How it works

```mermaid
flowchart LR
    A[Order text] --> B[Reader: rules or Claude]
    B --> C[Suggested values, each with its source words]
    C --> D{Are the words in the document?}
    D -- no --> P[A person checks]
    D -- yes --> E{Is each value in those words?}
    E -- no --> P
    E -- yes --> F{Can it be made, and does it add up?}
    F -- no --> P
    F -- yes --> G[Ready to approve]
```

```text
$ python3 -m order_intake examples/tidy.txt
Order PO-2291: needs a person

ok    12 mm clear toughened, 1200 x 2100 mm, qty 8
CHECK 12 mm clear toughened, 900 x 2100 mm, qty 6
        The order says 13.34 sqm but the sizes give 11.34 sqm.
CHECK 8 mm grey tinted, 1500 x 1000 mm, qty ?
        The quantity could not be read.

Total area: hidden until every line is ready
```

## What it refuses to do

- **Guess.** A value that could not be read stays empty.
- **Show a partial total.** It would look final, so it stays hidden.
- **Let one number do two jobs.** The 12 in "12 mm" cannot also be the quantity.
- **Accept part of a number.** 120 does not pass because 1200 is there.
- **Follow instructions inside a document.** The order is data.

## Use it

You need Python 3.10 or later. The rules reader and the checks have no dependencies.

```python
from order_intake import read_order, claude_reader

draft = read_order(text)                    # rules, offline
draft = read_order(text, claude_reader())   # Claude, for messy text

for line in draft.lines:
    for problem in line.problems:
        print(problem.field, problem.text)
```

For Claude, run `pip install anthropic` and set `ANTHROPIC_API_KEY`.

```bash
python3 -m unittest                  # 18 tests
python3 build_page_data.py --check   # the live page matches the code
```

## Where it came from

In the factory system I built, staff load a PDF or a scan, OCR reads it, and a person approves every order before it moves on. This is a fresh, smaller take on that rule.

## Limits

- The Claude reader is tested with a stand-in, not with live calls. The email on the live page uses a saved example reading.
- It checks that a value was written, not that it was put in the right box. Width and height swapped would pass.
- Sizes in feet are left for a person.

## More from this series

I am the only engineer on a glass and solar manufacturer's AI and automation work. Their code is private, so I rebuilt the ideas that mattered most as small public projects, with AI coding agents and made-up data.

| Project | What it shows | Live |
| --- | --- | --- |
| [Glass cut planner](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/glass-cut-planner) | Cut an order with less waste | [Open](https://mohammed-ghanim-siddiqui.github.io/glass-cut-planner/) |
| [Gate ledger](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/gate-ledger) | Attendance on a broken network | [Open](https://mohammed-ghanim-siddiqui.github.io/gate-ledger/) |
| [WhatsApp sender guard](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/whatsapp-sender-guard) | Never message anyone twice | [Open](https://mohammed-ghanim-siddiqui.github.io/whatsapp-sender-guard/) |
| [Solar gap finder](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/solar-gap-finder) | A missing reading is not zero | [Open](https://mohammed-ghanim-siddiqui.github.io/solar-gap-finder/) |
| [Resume evidence match](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/resume-evidence-match) | Every score shows its proof | [Open](https://mohammed-ghanim-siddiqui.github.io/resume-evidence-match/) |
| [Lead audit desk](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/lead-audit-desk) | 60,000 leads, checked in seconds | [Open](https://mohammed-ghanim-siddiqui.github.io/lead-audit-desk/) |
| [Safe publish](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/safe-publish) | No half-finished releases | [Open](https://mohammed-ghanim-siddiqui.github.io/safe-publish/) |

[Mohammed Ghanim Siddiqui](https://github.com/MOHAMMED-GHANIM-SIDDIQUI), forward deployed AI engineer. [MIT licence](LICENSE).
