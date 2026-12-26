// This page only shows results. The checks run in Python: see build_page_data.py.
const data = await (await fetch(new URL("data.json", import.meta.url))).json();

const $ = (id) => document.getElementById(id);
const still = matchMedia("(prefers-reduced-motion:reduce)").matches;
const MODES = { honest: "Correct output", invents: "Adds a false line", changes: "Changes a number", guesses: "Fills a missing value" };
const CAUGHT = {
  invents: ["Flagged: a line that is not in the order", "The quoted source text is not in the document."],
  changes: ["Flagged: a changed number", "The quantity does not appear in the source line."],
  guesses: ["Flagged: a guessed value", "The model filled in a field that the document leaves blank."],
};
const FIELDS = [["thickness_mm", (v) => `${v} mm`, "Thickness"], ["glass", (v) => v, "Glass type"], ["width_mm", (v) => `${Math.round(v)} wide`, "Width"], ["height_mm", (v) => `${Math.round(v)} high`, "Height"], ["quantity", (v) => `${v} pieces`, "Quantity"], ["area_sqm", (v) => `${v} m² stated`, "Area"]];
let doc = data[0];
let mode = "honest";
let timers = [];

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const later = (ms, fn) => timers.push(setTimeout(fn, still ? 0 : ms));

function pickers() {
  $("docs").replaceChildren(...data.map((d) => button(d.title, d === doc, () => { doc = d; show(); })));
  $("modes").replaceChildren(...Object.entries(MODES).map(([id, name]) => button(name, id === mode, () => { mode = id; show(); })));
}
function button(text, on, act) {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = text;
  b.setAttribute("aria-pressed", on);
  b.onclick = act;
  return b;
}

/** Wraps every used piece of text in a mark that knows its line and field. */
function paper(result) {
  const spans = [];
  for (const [f, [a, b]] of Object.entries(result.spans)) spans.push({ a, b, id: `r-${f}` });
  result.lines.forEach((l, i) => Object.entries(l.spans).forEach(([f, [a, b]]) => spans.push({ a, b, id: `${i}-${f}` })));
  spans.sort((x, y) => x.a - y.a);
  let html = "";
  let at = 0;
  for (const s of spans) {
    if (s.a < at) continue;
    html += `${esc(doc.text.slice(at, s.a))}<mark data-id="${s.id}">${esc(doc.text.slice(s.a, s.b))}</mark>`;
    at = s.b;
  }
  $("paper").innerHTML = html + esc(doc.text.slice(at).trimEnd());
  $("paper").className = `paper ${doc.id}`;
}

function show() {
  timers.forEach(clearTimeout);
  timers = [];
  $("wires").replaceChildren();
  pickers();
  const result = doc.cases[mode];
  paper(result);
  const step = 330;
  $("paper").style.setProperty("--h", `${$("paper").offsetHeight}px`);
  $("paper").style.setProperty("--t", `${result.lines.length * step + 500}ms`);
  void $("paper").offsetWidth;
  $("paper").classList.add("reading");
  $("lines").replaceChildren();
  $("total").textContent = "";
  $("verdict").innerHTML = `<span class="big">Reading</span>`;

  result.lines.forEach((l, i) => later(250 + i * step, () => $("lines").append(row(l, i))));
  later(400 + result.lines.length * step, () => {
    const ready = result.lines.filter((l) => l.ready).length;
    const all = result.lines.length;
    const [title, text] = CAUGHT[mode] ?? [`${ready} of ${all} lines are ready`, `${all - ready} ${all - ready === 1 ? "needs" : "need"} review. The reason is shown on each line.`];
    $("verdict").innerHTML = `<span class="big">${title}</span>${text}`;
    $("total").innerHTML = result.total_area_sqm ? `Total: <strong>${result.total_area_sqm} m²</strong>` : `Order <strong>${esc(result.reference ?? "without a reference")}</strong>. The total is shown once every line is ready.`;
    if (!still) tour(result);
  });
}

function row(l, i) {
  const div = document.createElement("div");
  div.className = `ln${l.ready ? "" : " bad"}`;
  const about = (f) => l.problems.some((p) => p.field === f);
  const invented = l.problems.some((p) => p.text.startsWith("These words"));
  const chips = document.createElement("div");
  chips.className = "chips";
  for (const [f, format, name] of FIELDS) {
    if (l[f] === null && f === "area_sqm") continue;
    const b = document.createElement("button");
    b.type = "button";
    b.dataset.id = `${i}-${f}`;
    b.textContent = l[f] === null ? `${name}?` : format(typeof l[f] === "number" ? +l[f].toFixed(2) : l[f]);
    b.className = l[f] === null ? "q" : about(f) || invented ? "x" : "";
    b.setAttribute("aria-label", `${name}: ${b.textContent}. Show where it came from`);
    b.onmouseenter = b.onfocus = b.onclick = () => wire(b);
    b.onmouseleave = b.onblur = () => wire(null);
    chips.append(b);
  }
  div.append(chips);
  if (l.problems.length) div.insertAdjacentHTML("beforeend", `<ul>${l.problems.map((p) => `<li>${esc(p.text)}</li>`).join("")}</ul>`);
  div.insertAdjacentHTML("beforeend", `<small>${invented ? "Quoted source" : "Source"}: "${esc(l.source.replace(/\s+/g, " "))}"</small>`);
  return div;
}

/** Draws a line from a value to the words it was read from. */
function wire(chip) {
  document.querySelectorAll(".lit").forEach((m) => m.classList.remove("lit"));
  document.querySelectorAll(".chips .on").forEach((m) => m.classList.remove("on"));
  $("wires").replaceChildren();
  if (!chip) return;
  chip.classList.add("on");
  const mark = $("paper").querySelector(`mark[data-id="${chip.dataset.id}"]`);
  if (!mark) return;
  mark.classList.add("lit");
  if (innerWidth < 900) return;
  const box = $("desk").getBoundingClientRect();
  const a = mark.getBoundingClientRect();
  const b = chip.getBoundingClientRect();
  const [x1, y1, x2, y2] = [a.right - box.left + 2, a.top + a.height / 2 - box.top, b.left - box.left - 2, b.top + b.height / 2 - box.top];
  const mid = (x1 + x2) / 2;
  $("wires").innerHTML = `<path d="M${x1} ${y1}C${mid} ${y1} ${mid} ${y2} ${x2} ${y2}"/><circle cx="${x1}" cy="${y1}" r="6"/><circle cx="${x2}" cy="${y2}" r="6"/>`;
}

/** Shows a few links by itself, until the visitor takes over. */
function tour(result) {
  const chips = [...document.querySelectorAll(".chips button")].filter((c) => $("paper").querySelector(`mark[data-id="${c.dataset.id}"]`));
  const stops = chips.filter((_, i) => i % Math.max(1, Math.floor(chips.length / 5)) === 0).slice(0, 5);
  stops.forEach((c, i) => later(500 + i * 900, () => wire(c)));
  later(500 + stops.length * 900, () => wire(null));
}
for (const e of ["pointermove", "focusin"]) $("lines").addEventListener(e, () => { timers.forEach(clearTimeout); }, { passive: true });
addEventListener("resize", () => wire(null));
show();
