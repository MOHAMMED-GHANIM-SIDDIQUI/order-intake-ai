"""Decides what in a reading can be trusted.

A reader (rules or an AI model) only suggests values. Here each one has to point at
the words it came from. A value with no words behind it is not used, a value that
could not be read stays empty, and a person sees the reason for every doubt.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

THICKNESSES_MM = (4, 5, 6, 8, 10, 12, 15, 19)
MIN_SIDE_MM, MAX_SIDE_MM = 100, 6000
OTHER_UNITS = ((r"\d\s*cm\b", 10), (r"\d\s*(?:inches|inch|in)\b", 25.4), (r"\d\s*m\b", 1000))
NUMBER = re.compile(r"\d+(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
FIELDS = ("glass", "thickness_mm", "width_mm", "height_mm", "quantity")
NAMES = {"glass": "glass type", "thickness_mm": "thickness", "width_mm": "width", "height_mm": "height", "quantity": "quantity", "area_sqm": "area"}


@dataclass
class Problem:
    field: str  # which field it is about, or "line"
    text: str


@dataclass
class Line:
    glass: str | None = None
    thickness_mm: float | None = None
    width_mm: float | None = None
    height_mm: float | None = None
    quantity: int | None = None
    area_sqm: float | None = None  # only if the customer wrote one
    source: str = ""  # the exact words this line came from
    spans: dict[str, tuple[int, int]] = field(default_factory=dict)  # field -> where it is in the document
    problems: list[Problem] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        return not self.problems


@dataclass
class Draft:
    reference: str | None
    lines: list[Line]
    problems: list[Problem]
    spans: dict[str, tuple[int, int]] = field(default_factory=dict)

    @property
    def ready(self) -> bool:
        return not self.problems and all(line.ready for line in self.lines)

    @property
    def total_area_sqm(self) -> float | None:
        """The total, or None while any line is in doubt. A partial total would look final."""
        if not self.lines or not all(line.ready for line in self.lines):
            return None
        return round(sum(l.width_mm * l.height_mm * l.quantity for l in self.lines) / 1e6, 2)

    def to_dict(self) -> dict:
        return {**asdict(self), "ready": self.ready, "total_area_sqm": self.total_area_sqm,
                "lines": [{**asdict(l), "ready": l.ready} for l in self.lines]}


def check_order(text: str, reading: dict) -> Draft:
    known = {f for f in Line.__dataclass_fields__ if f not in ("spans", "problems")}
    lines = [check_line(Line(**{k: v for k, v in row.items() if k in known}), text) for row in reading.get("lines", [])]
    draft = Draft(reading.get("reference"), lines, [])

    if not lines:
        draft.problems.append(Problem("line", "No order lines were found."))
    if draft.reference:
        at = text.find(draft.reference)
        if at < 0:
            draft.problems.append(Problem("reference", f"The reference {draft.reference} is not in the document."))
            draft.reference = None
        else:
            draft.spans["reference"] = (at, at + len(draft.reference))
    else:
        draft.problems.append(Problem("reference", "There is no order reference."))

    seen = {}
    for line in lines:
        key = tuple(getattr(line, f) for f in FIELDS[:4])
        if None not in key and key in seen:
            line.problems.append(Problem("line", "Same glass and size as an earlier line. Check it is not listed twice."))
        seen[key] = line
    return draft


def check_line(line: Line, text: str) -> Line:
    say = lambda where, words: line.problems.append(Problem(where, words))

    # 1. The words must be in the document. This is what catches an invented line.
    where = find_words(text, line.source)
    if where is None:
        say("line", "These words are not in the document.")
        return line
    start, words = where[0], text[where[0] : where[1]]

    # 2. Every value must be written in those words.
    if not line.glass:
        say("glass", "The glass type could not be read.")
    else:
        at = find_words(words, line.glass)
        if at is None:
            say("glass", f"'{line.glass}' is not written here.")
        else:
            line.spans["glass"] = (start + at[0], start + at[1])
    used: list[tuple[int, int]] = []
    for name in ("thickness_mm", "width_mm", "height_mm", "quantity", "area_sqm"):
        value = getattr(line, name)
        if value is None:
            if name != "area_sqm":
                say(name, f"The {NAMES[name]} could not be read.")
            continue
        at = find_number(words, value, is_size=name in ("width_mm", "height_mm"), skip=used, near=NEAR.get(name))
        if at is None:
            say(name, f"The {NAMES[name]} {value:g} is not written here.")
        else:
            used.append(at)
            line.spans[name] = (start + at[0], start + at[1])

    # 3. The values must be possible.
    if line.thickness_mm is not None and line.thickness_mm not in THICKNESSES_MM:
        say("thickness_mm", f"{line.thickness_mm:g} mm is not a standard thickness.")
    for name in ("width_mm", "height_mm"):
        side = getattr(line, name)
        if side is not None and not MIN_SIDE_MM <= side <= MAX_SIDE_MM:
            say(name, f"{side:g} mm is outside {MIN_SIDE_MM} to {MAX_SIDE_MM} mm. Check the unit.")
    if line.quantity is not None and line.quantity < 1:
        say("quantity", "The quantity must be at least 1.")

    # 4. The values must agree with each other.
    if line.area_sqm is not None and None not in (line.width_mm, line.height_mm, line.quantity):
        area = line.width_mm * line.height_mm * line.quantity / 1e6
        if abs(area - line.area_sqm) > max(0.02, 0.01 * area):
            say("area_sqm", f"The order says {line.area_sqm:g} sqm but the sizes give {area:.2f} sqm.")
    return line


NEAR = {
    "thickness_mm": r"{n}\s*mm\s+(?!x)",
    "quantity": r"(?:qty|quantity|nos|pcs)\s*[:.\-]?\s*{n}\b|{n}\s*(?:nos|pcs|pieces|panes)\b",
    "area_sqm": r"{n}\s*(?:sqm|sq)",
}


def find_words(text: str, words: str) -> tuple[int, int] | None:
    """Finds a phrase whatever its spacing or capitals, and returns where it is."""
    parts = [re.escape(w) for w in words.split()]
    if not parts:
        return None
    m = re.search(r"\s+".join(parts), text, re.I)
    return m.span() if m else None


def find_number(words: str, value: float, is_size=False, skip=(), near: str | None = None) -> tuple[int, int] | None:
    """Finds a number written on its own, never one hidden inside a longer number."""
    units = [1.0]
    if is_size:  # a size may be written in another unit, but only if that unit is there
        units += [size for pattern, size in OTHER_UNITS if re.search(pattern, words, re.I)]
    hits = [
        m.span()
        for m in NUMBER.finditer(words)
        if m.span() not in skip and any(abs(value - float(m[0].replace(",", "")) * u) < 0.6 for u in units)
    ]
    if near and len(hits) > 1:  # two equal numbers: prefer the one next to the right word
        for a, b in hits:
            for m in re.finditer(near.replace("{n}", re.escape(words[a:b])), words, re.I):
                if m.start() <= a and b <= m.end():
                    return a, b
    return hits[0] if hits else None
