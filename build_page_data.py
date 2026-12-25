"""Runs the real checks on the examples and saves the results for the live page.

    python3 build_page_data.py          write site/data.json
    python3 build_page_data.py --check  fail if the saved file is out of date (used in CI)
"""

import copy
import json
import sys
from pathlib import Path

from order_intake import check_order, rules_reader

ROOT = Path(__file__).parent
TITLES = {"tidy": "Purchase order", "email": "Email", "scan": "Scanned work order"}
READINGS = json.loads((ROOT / "examples/readings.json").read_text())


def invent_a_line(reading):
    first = copy.deepcopy(reading["lines"][0])
    first.update(source="10 mm clear toughened 1000 x 2000 mm, qty 5", glass="clear toughened", thickness_mm=10, width_mm=1000, height_mm=2000, quantity=5, area_sqm=None)
    reading["lines"].insert(1, first)


def change_a_number(reading):
    reading["lines"][0]["quantity"] = reading["lines"][0]["quantity"] * 10


def fill_a_gap(reading):
    for line in reading["lines"]:
        if line.get("quantity") is None:
            line["quantity"] = 1
            line["width_mm"] = line["width_mm"] or 1500
            line["height_mm"] = line["height_mm"] or 900
            return
    line = reading["lines"][-1]
    line["width_mm"] = 850  # "85 mm looks wrong, so it must be 850"


MODES = {"honest": lambda r: None, "invents": invent_a_line, "changes": change_a_number, "guesses": fill_a_gap}


def build() -> str:
    out = []
    for name, title in TITLES.items():
        text = (ROOT / f"examples/{name}.txt").read_text()
        base = READINGS.get(name) or rules_reader(text)
        cases = {}
        for mode, change in MODES.items():
            reading = copy.deepcopy(base)
            change(reading)
            cases[mode] = check_order(text, reading).to_dict()
        out.append({"id": name, "title": title, "text": text, "reader": "saved AI reading" if name in READINGS else "rules reader", "cases": cases})
    return json.dumps(out, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    target = ROOT / "site/data.json"
    if "--check" in sys.argv:
        if target.read_text() != build():
            raise SystemExit("site/data.json is out of date. Run python3 build_page_data.py")
        print("site/data.json is up to date")
    else:
        target.write_text(build())
        print("Wrote", target.relative_to(ROOT))
