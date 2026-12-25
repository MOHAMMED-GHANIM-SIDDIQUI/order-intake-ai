"""python3 -m order_intake examples/tidy.txt [--claude]"""

import sys
from pathlib import Path

from . import claude_reader, read_order, rules_reader

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    raise SystemExit(__doc__)
draft = read_order(Path(args[0]).read_text(), claude_reader() if "--claude" in sys.argv else rules_reader)
show = lambda v: f"{v:g}" if v is not None else "?"
print(f"Order {draft.reference or '?'}: {'ready to approve' if draft.ready else 'needs a person'}\n")
for p in draft.problems:
    print(f"CHECK {p.text}")
for l in draft.lines:
    print(f"{'ok   ' if l.ready else 'CHECK'} {show(l.thickness_mm)} mm {l.glass or '?'}, {show(l.width_mm)} x {show(l.height_mm)} mm, qty {show(l.quantity)}")
    for p in l.problems:
        print(f"        {p.text}")
print(f"\nTotal area: {f'{draft.total_area_sqm} sqm' if draft.total_area_sqm else 'hidden until every line is ready'}")
