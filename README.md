<a href="https://mohammed-ghanim-siddiqui.github.io/order-intake-ai/"><picture><source media="(prefers-color-scheme: dark)" srcset="images/header-dark.svg"><img src="images/header-light.svg" width="100%" alt="Order Intake AI. Extracts order lines and links each value to its source."></picture></a>

A Python tool that extracts line items from glass orders and checks every value against the original document. Anything that cannot be confirmed is marked for a person to review, with the reason.

It is related to Order Studio, a tool I built for Birkan Engineering. A [recording of Order Studio](https://mohammed-ghanim-siddiqui.github.io/#orders) is on my portfolio.

**[Live demo](https://mohammed-ghanim-siddiqui.github.io/order-intake-ai/)** &nbsp; [![Tests](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/order-intake-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/order-intake-ai/actions/workflows/tests.yml)

<a href="https://mohammed-ghanim-siddiqui.github.io/order-intake-ai/"><picture><source media="(prefers-color-scheme: dark)" srcset="images/demo-dark.gif"><img src="images/demo.gif" width="100%" alt="A model extracts a line that is not in the order, changes a number and fills a missing value, and each one is flagged"></picture></a>

## Background

An AI model can read a scanned or handwritten order and return a clean table. The difficulty is that a wrong row looks the same as a correct one. Asking the model to confirm its own answer is not reliable, so this project compares each extracted value with the source text instead.

## How it works

```mermaid
flowchart LR
    A[Order text] --> B[Reader: rules or Claude]
    B --> C[Extracted values with source text]
    C --> D{Source text in the document?}
    D -- no --> P[Manual review]
    D -- yes --> E{Values in the source text?}
    E -- no --> P
    E -- yes --> F{Realistic and consistent?}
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

## Checks

- **Missing values.** A value that could not be read is left empty.
- **Totals.** The total area is shown only after every line is complete.
- **One number per field.** The 12 in "12 mm" cannot also be used as the quantity.
- **Whole numbers only.** 120 is not accepted because the text contains 1200.
- **Instructions in the document.** Text inside an order is treated as data and is not followed as an instruction.

## Usage

Requires Python 3.10 or later. The rule-based reader and the checks have no other dependencies.

```python
from order_intake import read_order, claude_reader

draft = read_order(text)                    # rules, offline
draft = read_order(text, claude_reader())   # Claude, for messy text

for line in draft.lines:
    for problem in line.problems:
        print(problem.field, problem.text)
```

To use Claude, run `pip install anthropic` and set `ANTHROPIC_API_KEY`.

```bash
python3 -m unittest                  # 18 tests
python3 build_page_data.py --check   # the live page matches the code
```

## Related work

In the order system I built for Birkan, staff upload a PDF or scan, OCR reads it, and each order is approved by a person before it moves ahead. This repository is a smaller, separate version of the checking step.

## Limitations

- The Claude reader is tested with a mock client, not live API calls. The email on the live page uses a saved response.
- The checks confirm that a value appears in the text, not that it was assigned to the right field. Swapped width and height would pass.
- Sizes given in feet are left for manual review.

## Other projects

I am the only engineer on the Birkan Engineering project, for a glass and solar manufacturer. The company's code is private, so I have rebuilt some of the main ideas as small public projects with sample data. They were developed with AI coding agents.

| Project | Description | Demo |
| --- | --- | --- |
| [Glass Cut Planner](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/glass-cut-planner) | Cutting plans for glass orders | [Open](https://mohammed-ghanim-siddiqui.github.io/glass-cut-planner/) |
| [Gate Ledger](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/gate-ledger) | Offline attendance tracking | [Open](https://mohammed-ghanim-siddiqui.github.io/gate-ledger/) |
| [WhatsApp Sender Guard](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/whatsapp-sender-guard) | Prevents duplicate messages | [Open](https://mohammed-ghanim-siddiqui.github.io/whatsapp-sender-guard/) |
| [Solar Gap Finder](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/solar-gap-finder) | Separates plant faults from missing readings | [Open](https://mohammed-ghanim-siddiqui.github.io/solar-gap-finder/) |
| [Resume Evidence Match](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/resume-evidence-match) | Resume matching with evidence | [Open](https://mohammed-ghanim-siddiqui.github.io/resume-evidence-match/) |
| [Lead Audit Desk](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/lead-audit-desk) | Follow-up audit for sales leads | [Open](https://mohammed-ghanim-siddiqui.github.io/lead-audit-desk/) |
| [Safe Publish](https://github.com/MOHAMMED-GHANIM-SIDDIQUI/safe-publish) | Website publishing with rollback | [Open](https://mohammed-ghanim-siddiqui.github.io/safe-publish/) |

[Mohammed Ghanim Siddiqui](https://github.com/MOHAMMED-GHANIM-SIDDIQUI) | [Portfolio](https://mohammed-ghanim-siddiqui.github.io/) | [MIT licence](LICENSE)
