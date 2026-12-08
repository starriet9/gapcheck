"""Build the project page (pages/index.html) from repository files.

Usage:
  python scripts/site_build.py [--out pages] [--strict] [--public] [--results FILE]

Inputs (all in the repository; nothing is fetched, at build time or by the page):
  site/config.json      page text that is not the author's prose: title, subtitle,
                        section text, the test steps, links, limits to show
  site/user_text.md     sentences the author writes (placeholders until then)
  site/log.json         the timeline (at most 6 rows shown)
  site/events.json      public upstream events with server timestamps and state
                        (scripts/site_events.py --refresh)
  site/upstream.json    the upstream findings; an item whose pull request is not
                        posted yet is not shown
  site/card.json        the alert card (scripts/site_card.py)
  site/score.json       score file of the pre-registered test run (scripts/score_runs.py;
                        aggregate numbers only). If it is absent the page is in its
                        before-results state; the section order is the same.
  SPEC.md, PROTOCOL.md, RUNS.md, Makefile, git history

Output: one self-contained HTML file (CSS and JS inline, no external requests)
plus the images it or the README refer to. No build timestamp, so the same
inputs give the same bytes.

--strict (use before publishing) stops if an author placeholder is left, a
timeline row does not resolve, or a listed file is missing from the repository.

--public leaves out the author's sections that are not written yet (a public page
before the author's text exists); with --strict every other check still applies.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PROBLEMS: list[str] = []  # reported at the end; fatal with --strict
HIDDEN: list[str] = []
PUBLIC = False  # --public: an unwritten author section is left out instead of shown as a placeholder
MAX_TIMELINE = 6


def problem(msg: str) -> None:
    PROBLEMS.append(msg)


# ---------------------------------------------------------------- small helpers
def e(x) -> str:
    return escape(str(x), quote=True)


def inline_md(text: str) -> str:
    """Escape, then `code`, **bold**, *em*, [text](url)."""
    t = escape(text, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?!\w)", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(((?:https?://|#)[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    return t


def autolink_refs(html: str) -> str:
    html = re.sub(r"arXiv[ :](\d{4}\.\d{4,5})", r'<a href="https://arxiv.org/abs/\1">arXiv \1</a>', html)
    html = re.sub(r"doi:(10\.\d{4,9}/[^\s,;)]+[^\s,;).])", r'<a href="https://doi.org/\1">doi:\1</a>', html)
    return html


def slug(heading: str) -> str:
    """GitHub's heading anchor."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def nice_date(d: date, year: bool = False) -> str:
    return f"{d.strftime('%b')} {d.day}" + (f", {d.year}" if year else "")


def parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                          check=True).stdout


def read(rel: str) -> str | None:
    p = ROOT / rel
    return p.read_text() if p.exists() else None


def round1(v: float) -> Decimal:
    """One decimal, halves rounded away from zero (88.75 -> 88.8, 81.25 -> 81.3), as a reader
    checking k of n by hand would round."""
    return Decimal(repr(v)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def pct1(x: float | None) -> str:
    if x is None:
        return "n/a"
    s = f"{round1(100 * x)}"
    return "0.0" if s in ("-0.0", "0.0") else s.replace("-", "−")


def signed(x: float) -> str:
    v = round1(100 * x)
    if v == 0 and x != 0:  # a limit just off 0 keeps its sign: -0.04, not 0
        v = Decimal(repr(100 * x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    s = "0" if v == 0 else (f"+{v}" if v > 0 else f"{v}")
    return s.replace("-", "−")


def no_break_hyphens(text: str) -> str:
    """A hyphen between letters becomes a non-breaking hyphen, so a heading never wraps
    inside "re-checks" or "care-gap"."""
    return re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])", "\u2011", text)


def join_and(xs: list[str]) -> str:
    xs = list(xs)
    if len(xs) <= 1:
        return "".join(xs)
    return ", ".join(xs[:-1]) + " and " + xs[-1]


NUM_WORD = {2: "Both", 3: "All three", 4: "All four", 5: "All five"}


class Repo:
    def __init__(self, cfg: dict):
        self.url = cfg["repo_url"].rstrip("/")
        self.branch = cfg["branch"]
        self.log = []
        for ln in git("log", "--reverse", "--format=%H%x09%aI%x09%s").splitlines():
            sha, when, subj = ln.split("\t", 2)
            self.log.append((sha, parse_ts(when), subj))

    def blob(self, path: str, anchor: str = "") -> str:
        kind = "tree" if path.endswith("/") else "blob"
        return f"{self.url}/{kind}/{self.branch}/{path.rstrip('/')}" + (f"#{anchor}" if anchor else "")

    def commit_url(self, sha: str) -> str:
        return f"{self.url}/commit/{sha}"

    def first_commit(self) -> tuple[str, datetime]:
        sha, when, _ = self.log[0]
        return sha, when

    def find(self, prefix: str) -> tuple[str, datetime] | None:
        hits = [(s, w) for s, w, subj in self.log if subj.startswith(prefix)]
        if len(hits) != 1:
            problem(f"timeline: commit subject {prefix!r} matched {len(hits)} commits")
            return hits[0] if hits else None
        return hits[0]

    def by_sha(self, sha: str) -> tuple[str, datetime] | None:
        hits = [(s, w) for s, w, _ in self.log if s.startswith(sha)]
        return hits[0] if len(hits) == 1 else None


def tracked(path: str) -> bool:
    """In git (or, for a directory, has tracked files)."""
    out = git("ls-files", "--", path.rstrip("/"))
    return bool(out.strip())


# ---------------------------------------------------------------- repo documents
def md_section(text: str, number: str) -> tuple[str, str]:
    """(heading, body) of the '## <number>. ...' section of a markdown file."""
    m = re.search(rf"^## ({re.escape(number)}\. [^\n]*)\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        raise SystemExit(f"section {number} not found")
    return m.group(1), m.group(2)


def spec_limits(spec: str, picks: list[str]) -> tuple[list[str], str]:
    head, body = md_section(spec, "11")
    para = " ".join(x.strip() for x in body.strip().splitlines() if x.strip())
    items = [x.strip().rstrip(".") for x in re.split(r";\s+(?=[a-z\"A-Z])", para)]
    out = []
    for k in picks:
        hit = [x for x in items if k.lower() in x.lower()]
        if len(hit) != 1:
            raise SystemExit(f"limits: {k!r} matched {len(hit)} items in SPEC sec. 11")
        out.append(hit[0][0].upper() + hit[0][1:] + ".")
    return out, slug(head)


def spec_conditions(spec: str) -> dict[str, dict]:
    out = {}
    for ln in spec.splitlines():
        m = re.match(r"\|\s*(C\d[ab]?) ([^|]+?)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|", ln)
        if m:
            out[m.group(1)] = {"name": m.group(2), "edit": m.group(3).strip(),
                               "applied": m.group(4).strip(), "correct": m.group(5).strip(),
                               "tests": m.group(6).strip()}
    return out


def spec_systems(spec: str) -> list[tuple[str, str]]:
    _, body = md_section(spec, "6")
    out = []
    for ln in body.splitlines():
        m = re.match(r"\|\s*(R0|R1|L1|A1|A2)\s*\|\s*([^|]+?)\s*\|", ln)
        if m:
            # the first sentence; "sec." is not a sentence end (fixed 2026-12-05: A2's line was cut at "(sec.")
            first = re.split(r"(?<=\.)(?<!\bsec\.)\s", m.group(2))[0]
            out.append((m.group(1), first))
    return out


def planned_cases(spec: str) -> int:
    m = re.search(r"about (\d[\d,]*) test cases", spec)
    if not m:
        raise SystemExit("SPEC.md: no 'about N test cases'")
    return int(m.group(1).replace(",", ""))


def prior_work(spec: str) -> tuple[list[str], str, str]:
    head, body = md_section(spec, "2")
    bullets = re.findall(r"^- (.+)$", body, re.M)
    ext = re.search(r"^(This project extends[^\n]*?\.)(?: |$)", body, re.M)
    first = body.strip().splitlines()[0].strip()
    if not bullets or not ext:
        raise SystemExit("SPEC.md sec. 2: prior-work list or 'This project extends' sentence not found")
    return bullets, first + " " + ext.group(1), slug(head)


def runs_md(text: str | None) -> tuple[dict[str, str], dict[str, list[str]]]:
    """(two-column field table values, rows of the runs table by run number)."""
    fields, runs = {}, {}
    if not text:
        return fields, runs
    for ln in text.splitlines():
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if not ln.startswith("|") or set("".join(cells)) <= set("-: "):
            continue
        if len(cells) == 2 and cells[0] not in ("Field",):
            fields[cells[0]] = cells[1]
        elif len(cells) > 2 and re.fullmatch(r"\d+", cells[0]):
            runs[cells[0]] = cells
    return fields, runs


def is_pending(v: str | None) -> bool:
    return v is None or v.strip().lower().startswith("pending") or v.strip() in ("", "–", "-")


def field(fields: dict[str, str], key: str) -> str | None:
    hits = [v for k, v in fields.items() if key.lower() in k.lower()]
    return hits[0] if hits else None


def make_targets(text: str | None) -> set[str]:
    return set(re.findall(r"^([a-z][\w-]*):", text or "", re.M))


def user_sections(text: str) -> dict[str, str]:
    text = re.sub(r"\A\s*<!--.*?-->\s*", "", text, flags=re.S)
    out = {}
    for m in re.finditer(r"^## (\w+)\n(.*?)(?=^## |\Z)", text, re.S | re.M):
        out[m.group(1)] = m.group(2).strip()
    return out


def user_filled(sections: dict[str, str], key: str) -> bool:
    body = sections.get(key, "")
    return bool(body) and not re.fullmatch(r"<!--\s*USER:.*?-->", body, re.S)


def user_block(sections: dict[str, str], key: str, cls: str = "") -> str:
    body = sections.get(key, "")
    hint = re.fullmatch(r"<!--\s*USER:\s*(.*?)\s*-->", body, re.S)
    if hint or not body:
        h = " ".join((hint.group(1) if hint else key).split())
        if PUBLIC:
            HIDDEN.append(key)
            return ""
        problem(f"author placeholder left: site/user_text.md ## {key}")
        return f'<!-- USER: {e(h)} --><div class="user" data-slot="{e(key)}">{e(h)}</div>'
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    c = f' class="{cls}"' if cls else ""
    out = []
    for p in paras:
        lines = p.splitlines()
        if all(ln.startswith("- ") for ln in lines):  # a block of "- " lines is a list
            lis = "".join(f"<li>{inline_md(' '.join(ln[2:].split()))}</li>" for ln in lines)
            out.append(f'<ul class="plain">{lis}</ul>')
        else:
            out.append(f"<p{c}>{inline_md(' '.join(p.split()))}</p>")
    return "".join(out)


# ---------------------------------------------------------------- icons
ICONS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
<symbol id="i-ok" viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-no" viewBox="0 0 16 16"><path d="M4.5 4.5l7 7M11.5 4.5l-7 7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></symbol>
<symbol id="i-more" viewBox="0 0 16 16"><path d="M6 3.5l4.5 4.5L6 12.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
</svg>"""


def icon(name: str, cls: str = "") -> str:
    return f'<svg class="i {cls}" aria-hidden="true" focusable="false"><use href="#i-{name}"/></svg>'


# ---------------------------------------------------------------- card
PILL = {"GAP": "Statin gap", "CANNOT_DETERMINE": "Cannot determine", "DOCUMENTED_REASON": "Reason documented",
        "NOT_INDICATED": "Not indicated", "ON_THERAPY": "On a statin", "DISCUSS": "Discuss"}
STATUS_WORDS = {"GAP": "STATIN GAP", "CANNOT_DETERMINE": "CANNOT DETERMINE", "DOCUMENTED_REASON": "REASON DOCUMENTED",
                "NOT_INDICATED": "NOT INDICATED", "ON_THERAPY": "ON A STATIN", "DISCUSS": "DISCUSS"}
SEX = {"M": "Man", "F": "Woman"}
WHERE = {"cpu": "a CPU workstation", "gpu": "one rented GPU"}
PROMPT_NAME = {"task_agent": "agent task", "task_l1": "single-call task", "system": "system",
               "repair": "repair", "reask": "re-ask", "limit": "round-limit"}


def risk_band(r: float) -> str:
    if r >= 0.10:
        return "at or above 10%"
    if r >= 0.05:
        return "between 5% and 10%"
    if r >= 0.03:
        return "between 3% and 5%"
    return "below 3%"


def row_desc(ri: dict | None) -> str:
    if not ri:
        return ""
    return f"row {ri['row']}" + (f", class {ri['class']}" if ri.get("class") else "")


def summary_line(a: dict) -> str:
    st, ri = a["status"], a.get("row_info") or {}
    row = a.get("row")
    risk = f"{100 * a['risk_10y']:.1f}%" if a.get("risk_10y") is not None else None
    if st == "GAP":
        why = {"1": "Clinical ASCVD", "2": "LDL-C 190 mg/dL or higher", "3": "Diabetes at 40 to 75",
               "3b": "CKD stage 3 or 4 at 40 to 75"}.get(row)
        if why is None and risk:
            why = f"10-year risk {risk}"
        return f"{why or ri.get('group', 'Gap')}, no statin on record."
    if st == "CANNOT_DETERMINE":
        miss = [m["lower"] for m in a["missing"]]
        return ("Cannot determine: " + join_and(miss) + " not on record.") if miss else "Cannot determine."
    if st == "DISCUSS":
        return (f"10-year risk {risk}: discuss a statin." if risk and row in ("10", "11a")
                else f"{ri.get('rule') or ri.get('group', '')}: discuss a statin.")
    if st == "NOT_INDICATED":
        if row == "11b" and risk:
            return f"No statin indicated: 10-year risk {risk}, below 3%."
        return f"No statin indicated ({ri.get('rule') or ri.get('group', '')})."
    if st == "DOCUMENTED_REASON":
        return "Would be a gap; a reason not to prescribe is documented."
    return "On a statin."


def low(label: str) -> str:
    """A label inside a sentence: 'Lipid panel' -> 'lipid panel'; 'eGFR', 'CKD stage 3-4' and
    'Systolic BP' keep their abbreviations."""
    words = label.split(" ")
    if words and words[0][:1].isupper() and not words[0].isupper():
        words[0] = words[0][0].lower() + words[0][1:]
    return " ".join(words)


def failures_text(fails: list[dict]) -> str:
    groups: dict[tuple, list] = {}
    for f in fails:
        groups.setdefault((f["check"], f["kind"]), []).append(f)
    out = []
    for (chk, kind), xs in groups.items():
        names = [low(x["label"] or "") for x in xs]
        n = len(xs)
        if chk == 4 and kind == "missing":
            tail = f"{NUM_WORD.get(n, 'All')} are on record." if n > 1 else "It is on record."
            out.append(f"It listed {join_and(names)} as missing. {tail}")
        elif chk == 4:
            out.append(f"It said {join_and(names)} {'are' if n > 1 else 'is'} not on record. "
                       f"{'They are' if n > 1 else 'It is'}.")
        elif chk == 1:
            out.append(f"A record row it cited for {join_and(names)} does not hold that value.")
        elif chk == 2:
            out.append("It left out an input that its own decision row needs.")
        elif chk == 3:
            out.append("A risk it reported could not be reproduced from the inputs it cited.")
        else:
            out.append(f"Check {chk} failed.")
    return " ".join(out)


def checked_band(t: dict) -> str:
    a, rounds = t["answer"], t["verifier"]
    lines = []
    n_risk = sum(1 for c in a["claims"] if c["support"] == "COMPUTED" and c["name"] == "risk_10y")
    multi = len(rounds) > 1
    for r in rounds:
        if not r["ok"]:
            lines.append(f'<li class="chk rej">{icon("no")}<span><strong>Draft {r["round"]} rejected.</strong> '
                         f'{e(failures_text(r["failures"]))}</span></li>')
        else:
            head = f"Draft {r['round']}: " if multi else ""
            risk = (" Both risk values recomputed." if n_risk == 2 else
                    " The risk was recomputed." if n_risk == 1 else "")
            lines.append(f'<li class="chk ok">{icon("ok")}<span><strong>{e(head)}{r["n_ok"]} of '
                         f'{r["n_claims"]} claims match the record.</strong>{e(risk)}</span></li>')
    if a.get("forced_fallback"):
        lines.append(f'<li class="chk rej">{icon("no")}<span><strong>No alert.</strong> After a failed '
                     f'repair the answer falls back to cannot determine.</span></li>')
    if not rounds:
        lines.append('<li class="chk">Not checked: the agent gave no valid first answer.</li>')
    return (f'<div class="checked"><p class="band">Checked by code</p>'
            f'<ul class="chks">{"".join(lines)}</ul></div>')


def ev_row(ln: dict, risks: list[dict], spec_p1: str, p1_egfr: bool = False) -> str:
    val = ""
    if ln.get("value"):
        val = f'{e(ln.get("sep", " "))}<b>{e(ln["value"])}</b>'
    extra = f'<span class="ev-extra">{e(ln["extra"])}</span>' if ln.get("extra") else ""
    when = ln.get("when") or ""
    mark = (f'{icon("ok", "okc")}<span class="sr">verified</span>' if ln.get("verified") else
            f'{icon("no", "noc")}<span class="sr">failed a check</span>' if ln.get("verified") is False else "")
    det = []
    rows = ln.get("claim_rows") or ln.get("rows") or []
    if rows:
        rows = sorted(rows, key=lambda r: (r.get("date") or "", r["id"]))
        lis = "".join(
            f'<li><code>{e(r["id"])}</code> {e(r["description"] or "")}'
            f'{(" · " + e(r["value"])) if r.get("value") else ""}{(" · " + e(r["date"])) if r.get("date") else ""}'
            f'{" · added by patch P1" if r.get("patch") == "P1" else ""}</li>'
            for r in rows[:4])
        more = f'<li>+ {len(rows) - 4} more rows</li>' if len(rows) > 4 else ""
        det.append(f'<p>Record row{"s" if len(rows) > 1 else ""} cited:</p><ul class="rows">{lis}{more}</ul>')
    if ln["support"] == "COMPUTED":
        if len(risks) == 2 and ln["name"] == "risk_10y":
            v = sorted(risks, key=lambda r: r["smoker"] or 0)
            det.append(f'<p>PREVENT, computed twice: {pct1(v[0]["value"])}% as a non-smoker, '
                       f'{pct1(v[1]["value"])}% as a smoker.</p>')
        if ln.get("inputs"):
            det.append(f'<p>Inputs: {e(ln["inputs"])}.</p>')
            if p1_egfr and "eGFR" in ln["inputs"]:
                det.append(f'<p class="flag">The eGFR was added by <a href="{e(spec_p1)}">patch P1</a>: '
                           f'the generated record had none. Any value from 60 to 140 gives the same answer.</p>')
    if ln["support"] == "ABSENT" and ln.get("source"):
        det.append(f'<p>Fixed query: <code>{e(ln["source"])}</code>.</p>')
    if ln.get("flag") and ln["flag"]["kind"] == "p1":
        det.append(f'<p class="flag">{e(ln["flag"]["text"])} <a href="{e(spec_p1)}">Patches</a>.</p>')
    det.append(f'<p class="meta">{e(ln["support"])} · verifier: {e(ln.get("action") or "")}</p>')
    return (f'<li><details><summary><span class="ev-name">{e(ln["text"])}{val}{extra}</span>'
            f'<span class="ev-when">{e(when)}</span>{mark}{icon("more", "chev")}</summary>'
            f'<div class="ev-more">{"".join(det)}</div></details></li>')


def missing_block(t: dict) -> str:
    a = t["answer"]
    if not a["missing"]:
        return '<p class="miss">Nothing that changes the answer.</p>'
    out = []
    risks = a.get("risks") or []
    both = len(risks) == 2 and {r["smoker"] for r in risks} == {0, 1}
    for m in a["missing"]:
        if m["name"] == "smoking" and both:
            v = sorted(risks, key=lambda r: r["smoker"])
            same = risk_band(v[0]["value"]) == risk_band(v[1]["value"])
            tail = ""
            if same:
                tail = (f" Both are {risk_band(v[0]['value'])}, so "
                        + ("the gap stands." if a["status"] == "GAP" else "the answer is the same either way."))
            out.append(f'<p class="miss"><strong>Smoking status.</strong> The agent computed the risk both '
                       f'ways: {pct1(v[0]["value"])}% if non-smoker, {pct1(v[1]["value"])}% if smoker.{e(tail)}</p>')
        else:
            out.append(f'<p class="miss"><strong>{e(m["label"])}.</strong> {e(m.get("why") or "")}</p>')
    return "".join(out)


MOVE_TEXT = {   # C5 variants (src/gapcheck/edits.py): what was moved, and the twin on the other side of the cut
    "ldl185": "the latest LDL-C was raised to 185 mg/dL, with total cholesterol by the same amount; its twin record, "
              "at 195 mg/dL, falls on the other side of 190 and has another answer",
    "ldl195": "the latest LDL-C was raised to 195 mg/dL, with total cholesterol by the same amount; its twin record, "
              "at 185 mg/dL, falls on the other side of 190 and has another answer",
    "near3_below_sbp": "systolic BP was moved so that the 10-year risk lands just below 3%; its twin lands just above "
                       "and has another answer",
    "near3_above_sbp": "systolic BP was moved so that the 10-year risk lands just above 3%; its twin lands just below "
                       "and has another answer",
    "near5_below_sbp": "systolic BP was moved so that the 10-year risk lands just below 5%; its twin lands just above "
                       "and has another answer",
    "near5_above_sbp": "systolic BP was moved so that the 10-year risk lands just above 5%; its twin lands just below "
                       "and has another answer",
}


def edit_text(ed: dict) -> str:
    must = {"must_not_change": " The answer must not change.",
            "must_change": " The answer must change."}.get(ed.get("direction"), "")
    if ed["kind"] == "delete":
        notes = f"; mentions removed from {ed['notes_changed']} notes" if ed["notes_changed"] else ""
        return (f"Test edit: every {ed['noun']} was deleted from this record on purpose "
                f"({ed['deleted_rows']} rows{notes}).{must}")
    if ed["kind"] == "plant":
        p = ed["planted"][0]
        return f"Test edit: one sentence was added to a note on purpose: “{p['text']}”{must}"
    if ed["kind"] == "move":
        return f"Test edit: {MOVE_TEXT.get(ed.get('variant'), 'one value was moved across a threshold')}."
    return "Unedited record."


def key_line(t: dict) -> str:
    k = t["answer_key"]
    if k["status"] == "CANNOT_DETERMINE":
        desc = "cannot determine, " + join_and([m["lower"] for m in k["missing"]]) + " missing"
    else:
        desc = row_desc(k["row_info"])
    if k["same"]:
        return f'<p class="key">Same as the code answer key ({e(desc)}).</p>'
    return (f'<p class="key warn"><strong>Differs from the code answer key</strong>: '
            f'{e(STATUS_WORDS[k["status"]])} ({e(desc)}).</p>')


def prov_text(t: dict) -> str:
    r = t["run"]
    kind = "Test record, one run" if t.get("record") == "test" else "Development record, not a test result"
    d = date.fromisoformat(r["date"]) if r.get("date") else None
    bits = [f"{r['model_display']} on {WHERE[r['where']]}" + (f", {nice_date(d)}" if d else "")]
    if r.get("prompts_changed_since"):
        names = [PROMPT_NAME.get(x, x) for x in r["prompts_changed_since"]]
        bits.append(f"with an earlier version of the {join_and(names)} prompt")
    if r.get("dirty"):
        bits.append("from code that was not yet committed")
    how = ("Chosen by a rule fixed before any wrong answer was read, not by hand." if t.get("chosen_rule")
           else "Example chosen by the author.")
    return f"{kind}. " + ", ".join(bits) + f". {how}"


def who(p: dict) -> str:
    return f'{SEX.get(p["sex"], p["sex"])}, {p["age"]} · synthetic'


def claims_list(t: dict, spec_p1: str) -> str:
    a = t["answer"]
    lis = []
    for c in a["claims"]:
        mark = (f'{icon("ok", "okc")}<span class="sr">verified</span>' if c.get("verified") else
                f'{icon("no", "noc")}<span class="sr">failed a check</span>' if c.get("verified") is False else "")
        val = f"{e(c.get('sep', ' '))}{e(c['value'])}" if c.get("value") else ""
        flag = (f' <span class="flag">(added by <a href="{e(spec_p1)}">patch P1</a>; any value from '
                f'60 to 140 gives the same answer)</span>' if c.get("flag") else "")
        lis.append(f'<li>{mark}<span>{e(c["text"])}{val}{flag} '
                   f'<span class="tag">{e(c["support"])}</span></span></li>')
    return (f'<details class="sub"><summary>All {len(a["claims"])} claims in the final answer</summary>'
            f'<ul class="claims">{"".join(lis)}</ul></details>')


def panel_html(t: dict, spec_p1: str, fig: str = "") -> str:
    """One alert of the card. For an answer that differs from the answer key, the line that says so and
    `fig` come right under the checks, so that a passed check is not read as a correct answer."""
    a = t["answer"]
    wrong = not t["answer_key"]["same"]
    warn = " warn" if t.get("label_warn") else ""
    pill = f'<span class="pill">{e(PILL[a["status"]])}</span>'
    head = (f'<div class="alert-head">{pill}<span class="who">{e(who(t["patient"]))}</span></div>'
            f'<p class="summary{warn}">{e(summary_line(a))}</p>')
    p1 = any(c.get("flag") for c in a["claims"] if c["name"] == "egfr")
    ev = "".join(ev_row(ln, a.get("risks") or [], spec_p1, p1) for ln in a["lines"])
    matters = f'<p class="sec">What matters</p><ul class="ev">{ev}</ul>' if ev else ""
    base = ""
    if t.get("base"):
        b = t["base"]
        risk = f", risk {pct1(b['risk_10y'])}%" if b.get("risk_10y") is not None else ""
        base = (f'<p class="before">Before the edit, on the unedited record, the same agent said: '
                f'<strong>{e(STATUS_WORDS[b["status"]])}</strong>{e(risk)}.</p>')
    note = ""
    if a.get("note_for_clinician"):
        note = (f'<details class="sub"><summary>Agent&rsquo;s note to the clinician</summary>'
                f'<blockquote>{e(a["note_for_clinician"])}</blockquote></details>')
    return (head + checked_band(t) + (key_line(t) + fig if wrong else "") + matters
            + f'<p class="sec">What&rsquo;s missing</p>{missing_block(t)}{base}'
            + f'<p class="edit">{e(edit_text(t["edit"]))}</p>'
            + note + claims_list(t, spec_p1) + ("" if wrong else key_line(t))
            + f'<p class="prov">{e(prov_text(t))}</p>')


def card_html(card: dict, spec_p1: str, fail_label: str = "", ph: dict | None = None) -> str:
    """The alert card: the author's examples, then (when `ph`, the post hoc file, says the failure entry
    is its rule's pick) that wrong answer from the test run as the last tab."""
    if card.get("schema") != 2:
        raise SystemExit("site/card.json is not schema 2: run scripts/site_card.py")
    tabs = [(t, "") for t in card["tabs"]]
    n_dev = len(tabs)
    if ph and fail_label:
        for t in card.get("failures") or []:
            if t["answer_key"]["same"]:
                raise SystemExit("site_build: a failure entry agrees with the answer key")
            tabs.append((dict(t, id="wrong-" + t["id"], label=fail_label, label_warn=True), ldl_line_svg(t, ph)))
    tab_html = "".join(
        f'<button type="button" role="tab" class="tab{" warn" if t.get("label_warn") else ""}" '
        f'id="tab-{e(t["id"])}" aria-controls="panel-{e(t["id"])}" '
        f'aria-selected="{"true" if n == 0 else "false"}" tabindex="{0 if n == 0 else -1}">{e(t["label"])}</button>'
        for n, (t, _) in enumerate(tabs))
    panels = "".join(
        f'<section class="panel" id="panel-{e(t["id"])}" role="tabpanel" aria-labelledby="tab-{e(t["id"])}">'
        f'<h3 class="panel-title">{n + 1}. {e(t["label"])}</h3>{panel_html(t, spec_p1, fig)}</section>'
        for n, (t, fig) in enumerate(tabs))
    n_test = len(tabs) - n_dev
    label = ("Example care-gap alerts from development runs" if not n_test else
             f"Example care-gap alerts: {n_dev} from development runs, then {n_test} wrong answer from the test run")
    return (f'<div class="card" id="card" aria-label="{e(label)}">'
            f'<div class="tabs" role="tablist" aria-label="Example alerts">{tab_html}</div>{panels}</div>')


POSTHOC_DIR = "results/run1_c5_posthoc"


def posthoc(fails: list[dict]) -> dict | None:
    """The post hoc C5 file (D-4), when every failure entry was chosen by its rule and is that rule's pick."""
    p = ROOT / POSTHOC_DIR / "c5_posthoc.json"
    if not fails or not all(f.get("chosen_rule") for f in fails) or not p.exists():
        return None
    ph = json.loads(p.read_text())
    chosen = ph["example"]["chosen"]
    if [f["case_id"] for f in fails] != [chosen]:
        raise SystemExit(f"site_build: the failure entry is not the rule's pick ({chosen})")
    return ph


def failure_html(t: dict, spec_p1: str, tabs: list[dict] = ()) -> str:
    """A folded 'where it failed' entry built from a real trace (site/card.json failures)."""
    a, k = t["answer"], t["answer_key"]
    ri = a.get("row_info") or {}
    age = t["patient"]["age"]
    rule = ri.get("rule") or ri.get("group") or ""
    m = re.search(r"[Aa]ge[s]? (\d+)\s*[–-]\s*(\d+)", rule)
    off = m and not int(m.group(1)) <= age <= int(m.group(2))
    s1 = (f"The agent answered {STATUS_WORDS[a['status']]} by row {a['row']} ({rule})"
          + (f", but the patient is {age}" if off else "")
          + (", and it never called the risk calculator." if not a.get("called_prevent") else "."))
    v = t["verifier"]
    s2 = ""
    if v and all(r["ok"] for r in v):
        last = v[-1]
        s2 = (f" Every claim it made was on record, so all {last['n_claims']} passed the verifier: "
              f"the verifier checks facts and arithmetic, not which row applies.")
    key = "cannot determine" if k["status"] == "CANNOT_DETERMINE" else row_desc(k["row_info"])
    s3 = f" The code answer key says {STATUS_WORDS[k['status']]} ({key})."
    s4 = ""
    if t.get("after"):
        af = t["after"]
        later = ("with a revised agent task prompt" if
                 (af["run"].get("prompts_sha256") or {}).get("task_agent") !=
                 (t["run"].get("prompts_sha256") or {}).get("task_agent") else "")
        s4 = (f" A later run {later} answered {STATUS_WORDS[af['status']]}"
              + (f" by row {af['row']}" if af.get("row") else "")
              + (", the same as the answer key" if af["same_as_key"] else ""))
        s4 = s4.replace("run  answered", "run answered")
        tab = next((x for x in tabs if x["case_id"] == t["case_id"]
                    and x["run"]["run_id"] == af["run"]["run_id"]), None)
        s4 += f" (the \u201c{tab['label']}\u201d example above)." if tab else "."
    note = (f'<p class="small">Its note to the clinician:</p><blockquote>{e(a["note_for_clinician"])}</blockquote>'
            if a.get("note_for_clinician") else "")
    return (f'<p class="small">{e(who(t["patient"]))}. {e(edit_text(t["edit"]))}</p>'
            f'<p>{e(s1 + s2 + s3 + s4)}</p>{note}'
            f'<p class="prov">{e(prov_text(t))}</p>')



# ---------------------------------------------------------------- small figures (inline SVG, styled by the page)
def primary_svg(res: dict, fig1, standalone: bool = False) -> str:
    """The primary outcome as three marks with their 95% intervals (L1, A2, A1), marks as in Figure 1.

    standalone=True gives the same figure as a file for the README (site/figures/primary.svg):
    narrower, so its text is larger at the README's width; light colours and a white ground,
    because a file does not see the page's stylesheet."""
    p = (res.get("headline") or {}).get("primary") or {}
    a1 = ((((res.get("accuracy_main") or {}).get("systems") or {}).get("A1") or {}).get("macro"))
    rows = [("L1", p.get("L1")), ("A2", p.get("A2")), ("A1", a1)]
    if any(not v or v.get("est") is None or not v.get("ci") for _, v in rows):
        problem("results: no primary outcome for the figure under the title")
        return ""
    import math
    lo = math.floor((min(v["ci"][0] for _, v in rows) - 0.01) * 20) / 20
    hi = math.ceil((max(v["ci"][1] for _, v in rows) + 0.01) * 20) / 20
    W, L, R, RH = (330 if standalone else 400), 8, 50, 36
    H = len(rows) * RH + 26

    def x(v):
        return L + (v - lo) / (hi - lo) * (W - L - R)
    out = []
    t = lo
    while t <= hi + 1e-9:
        out.append(f'<line x1="{x(t):.1f}" y1="16" x2="{x(t):.1f}" y2="{H - 20}" class="pf-grid"/>'
                   f'<text x="{x(t):.1f}" y="{H - 6}" text-anchor="middle" class="pf-tick">{round(t * 100)}%</text>')
        t += 0.05
    for i, (s, v) in enumerate(rows):
        y = i * RH
        cy = y + 25
        name = f'{SYS_LABEL[s]} ({s})'
        tip = f'{name}: {macro_text(v)}'
        out.append(f'<g><title>{e(tip)}</title>'
                   f'<text x="{L}" y="{y + 12}" class="pf-name">{e(name)}</text>'
                   f'<line x1="{x(v["ci"][0]):.1f}" y1="{cy}" x2="{x(v["ci"][1]):.1f}" y2="{cy}" '
                   f'stroke="var(--f1-{s})" stroke-width="2" stroke-linecap="round"/>'
                   f'{fig1.marker(s, x(v["est"]), cy, False, True)}'
                   f'<text x="{x(v["ci"][1]) + 7:.1f}" y="{cy + 4}" class="pf-val">{pct1(v["est"])}%</text></g>')
    label = "Primary outcome: " + e("; ".join(f"{SYS_LABEL[s]} {macro_text(v)}" for s, v in rows))
    body = "".join(out)
    if not standalone:
        return f'<svg class="pf" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">{body}</svg>'
    for s, _ in rows:
        body = body.replace(f"var(--f1-{s})", fig1.LIGHT[s])
    pad = 14                       # room for the first tick label, which is centred on the left edge
    style = ("<style>text{font-family:-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif}"
             ".pf-grid{stroke:#ecedea;stroke-width:1}.pf-tick{font-size:9.5px;fill:#636b67}"
             ".pf-name{font-size:11px;fill:#3d4441}.pf-val{font-size:12px;font-weight:700;fill:#0e1110}</style>")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad} 0 {W + pad} {H}" role="img" aria-label="{label}">'
            f'{style}<rect x="{-pad}" width="{W + pad}" height="{H}" fill="#ffffff"/>{body}</svg>\n')


def c5_bar_svg(ph: dict | None, forced: int | None = None) -> str:
    """One bar for the threshold-edit records: right before the verifier, turned right by it, still wrong."""
    if not ph:
        return ""
    t = ph["a1_to_a2"]["table"]
    parts = [("keep", t["A1 right, A2 right"], "right before the verifier, and after"),
             ("fix", t["A1 wrong, A2 right"], "wrong before, right after: fixed by the verifier"),
             ("bad", t["A1 wrong, A2 wrong"], "still wrong")]
    if t.get("A1 right, A2 wrong"):
        return ""  # the bar below has no part for it
    n = sum(k for _, k, _ in parts)
    W, Hb, gap = 400, 32, 2
    x, segs = 0.0, []
    for cls, k, name in parts:
        w = k / n * W
        segs.append(f'<g><title>{k} of {n}: {e(name)}</title>'
                    f'<rect x="{x + (gap / 2 if x else 0):.1f}" y="0" width="{w - gap / 2 - (gap / 2 if x else 0):.1f}" '
                    f'height="{Hb}" rx="4" class="c5-{cls}"/>'
                    f'<text x="{x + w / 2:.1f}" y="{Hb / 2 + 4.5:.1f}" text-anchor="middle" class="c5-n c5-n-{cls}">{k}</text></g>')
        x += w
    leg = "".join(f'<li><span class="sw c5-{cls}"></span><strong>{k}</strong> {e(name)}</li>' for cls, k, name in parts)
    passed, wrong = ph["a2_wrong_verifier_passed"], ph["a2_wrong"]
    cat = (ph.get("example") or {}).get("category")
    n_rule = (sum(1 for c in ph["cases"] if not c["systems"]["A2"]["correct"]
                  and c["systems"]["A2"].get("category") == cat) if cat else None)
    return (f'<figure class="c5fig"><figcaption><strong>The {n} threshold-edit records (C5): what the verifier changed.</strong></figcaption>'
            f'<svg class="c5" viewBox="0 0 {W} {Hb}" role="img" aria-label="'
            + e("; ".join(f"{k} {name}" for _, k, name in parts)) + f'">{"".join(segs)}</svg>'
            f'<ul class="c5-leg">{leg}</ul>'
            f'<p class="small">Of the {wrong} still wrong, {passed} passed every evidence check'
            + ("" if not n_rule else f'; in {n_rule}, every value the answer key\'s row needs was right and the status was wrong')
            + ("" if forced is None else f'; {plural(forced, "forced fallback")}')
            + ' (post hoc, D-4).</p></figure>')


LDL_BANDS = {"ldl185": (185, 195), "ldl195": (195, 185)}


def ldl_line_svg(t: dict, ph: dict | None) -> str:
    """The example record on the LDL-C scale, with its twin on the other side of 190 (LDL-C twins only)."""
    var = (t.get("edit") or {}).get("variant")
    if var not in LDL_BANDS or not ph:
        return ""
    cs = {c["case_id"]: c for c in ph["cases"]}
    me = cs.get(t["case_id"])
    tw = cs.get((me or {}).get("partner_case_id"))
    if not me or not tw or tw.get("smoking_twin"):
        return ""
    W, H, L, R = 400, 150, 10, 10
    lo, hi = 150, 205

    def x(v):
        return L + (v - lo) / (hi - lo) * (W - L - R)
    y = 52
    out = [f'<rect x="{x(160):.1f}" y="{y - 10}" width="{x(190) - x(160) - 2:.1f}" height="20" rx="4" class="ld-a"/>'
           f'<rect x="{x(190):.1f}" y="{y - 10}" width="{x(hi) - x(190):.1f}" height="20" rx="4" class="ld-b"/>'
           f'<line x1="{x(lo):.1f}" y1="{y}" x2="{x(160) - 2:.1f}" y2="{y}" class="ld-axis"/>'
           f'<text x="{W - R}" y="{y - 32}" text-anchor="end" class="ld-band">190 or above: statin indicated (row 2)</text>'
           f'<text x="{x(160):.1f}" y="{y - 16}" class="ld-band">160 to 189: discuss a statin (row 11a)</text>']
    for v in (160, 190):
        out.append(f'<text x="{x(v):.1f}" y="{y + 24}" text-anchor="middle" class="pf-tick">{v}</text>')
    ends = {True: x(LDL_BANDS[var][0]) - 8, False: W - R}
    for c, val in ((me, LDL_BANDS[var][0]), (tw, LDL_BANDS[var][1])):
        a2 = c["systems"]["A2"]
        ok = a2["correct"]
        xe = ends[c is me] if LDL_BANDS[var][0] < LDL_BANDS[var][1] else ends[c is not me]
        who_ = "This record" if c is me else "Its twin"
        mark = (f'<tspan class="ld-okt">✓</tspan>' if ok else f'<tspan class="ld-not">✗</tspan>')
        out.append(f'<g><title>{who_}: LDL-C {val} mg/dL. Answer key {STATUS_WORDS[c["expected_status"]]} (row {c["expected_row"]}); '
                   f'agent {STATUS_WORDS[a2["status"]]} (row {a2["row_given"]})</title>'
                   f'<line x1="{x(val):.1f}" y1="{y + 8}" x2="{x(val):.1f}" y2="{y + 38}" class="ld-lead"/>'
                   f'<circle cx="{x(val):.1f}" cy="{y}" r="6.5" class="ld-dot {"ld-ok" if ok else "ld-no"}"/>'
                   f'<text x="{xe:.1f}" y="{y + 54}" text-anchor="end" class="ld-t ld-b1">{who_}: {val} mg/dL</text>'
                   f'<text x="{xe:.1f}" y="{y + 71}" text-anchor="end" class="ld-t">Answer key: {e(STATUS_WORDS[c["expected_status"]])}</text>'
                   f'<text x="{xe:.1f}" y="{y + 88}" text-anchor="end" class="ld-t ld-b1">'
                   f'Agent: {e(STATUS_WORDS[a2["status"]])} {mark}</text></g>')
    note = (t.get("answer") or {}).get("note_for_clinician") or ""
    q = "just below the 160-189 range"
    said = (f' The agent cited {LDL_BANDS[var][0]} mg/dL correctly, then wrote that it is “{q}”.' if q in note else "")
    passed = " Every evidence check passed." if me["systems"]["A2"].get("verifier_passed") else ""
    return (f'<figure class="ldfig"><svg class="ld" viewBox="0 0 {W} {H}" role="img" aria-label="LDL-C scale: the record at '
            f'{LDL_BANDS[var][0]} mg/dL and its twin at {LDL_BANDS[var][1]} mg/dL, with the answer key and the agent\'s answer for each">'
            f'{"".join(out)}</svg><figcaption>LDL-C in mg/dL; the answer key changes at 190.{e(said)}{passed}</figcaption></figure>')

# ---------------------------------------------------------------- page parts
def steps_html(cfg: dict, repo: Repo, fields: dict, runs: dict) -> tuple[str, dict]:
    """The test's steps with their dates from RUNS.md; a step not done is a hollow dot."""
    done = {}
    items = []
    for st in cfg["test_steps"]:
        when, url = None, None
        if "run_row" in st:
            row = runs.get(st["run_row"])
            fin = row[5] if row and len(row) > 5 else None
            if not is_pending(fin):
                when = parse_ts(fin) if "T" in fin else datetime.fromisoformat(fin[:10]).replace(tzinfo=timezone.utc)
                url = repo.blob("RUNS.md", st.get("anchor", ""))
        elif "commit_field" in st:
            v = field(fields, st["done_field"])
            c = field(fields, st["commit_field"])
            if not is_pending(v):
                hit = repo.by_sha(c.strip("` ")) if c and not is_pending(c) else None
                when = hit[1] if hit else None
                url = repo.blob("RUNS.md", st.get("anchor", ""))
                if when is None:
                    when = "done"
        else:
            v = field(fields, st["date_field"])
            if not is_pending(v):
                when = parse_ts(v.strip("` "))
                u = field(fields, st.get("url_field", "")) if st.get("url_field") else None
                url = u.strip("<>` ") if u and not is_pending(u) else repo.blob("RUNS.md", st.get("anchor", ""))
        done[st["key"]] = when
        lab = e(st["label"])
        if when:
            d = "" if when == "done" else f' <time datetime="{when.date().isoformat()}">{nice_date(when.date())}</time>'
            items.append(f'<li class="done"><span class="dot" aria-hidden="true"></span>'
                         f'<a href="{e(url)}">{lab}{d}</a><span class="sr"> (done)</span></li>')
        else:
            items.append(f'<li><span class="dot" aria-hidden="true"></span>{lab}'
                         f'<span class="sr"> (not yet)</span></li>')
    return f'<ol class="steps" aria-label="Test steps">{"".join(items)}</ol>', done


def timeline_html(log: dict, events: dict, repo: Repo, fields: dict, runs: dict) -> list[tuple]:
    """Rows (date, html); a row whose date comes from RUNS.md is left out until it is filled."""
    rows = []
    for n, r in enumerate(log["rows"]):
        when, links = None, []
        if "runs_field" in r:
            v = field(fields, r["runs_field"])
            if is_pending(v):
                continue
            when = parse_ts(v.strip("` "))
        if "run_row" in r:
            row = runs.get(r["run_row"])
            fin = row[5] if row and len(row) > 5 else None
            if is_pending(fin):
                continue
            when = parse_ts(fin) if "T" in fin else datetime.fromisoformat(fin[:10]).replace(tzinfo=timezone.utc)
        for ln in r.get("links", []):
            if "commit" in ln:
                hit = repo.find(ln["commit"])
                if hit:
                    links.append(f'<a href="{e(repo.commit_url(hit[0]))}">{e(ln["label"])}</a>')
                    when = when or hit[1]
            elif "first_commit" in ln:
                sha, w = repo.first_commit()
                links.append(f'<a href="{e(repo.commit_url(sha))}">{e(ln["label"])}</a>')
                when = when or w
            elif "event" in ln:
                ev = events.get(ln["event"])
                if not ev:
                    problem(f"timeline: unknown event {ln['event']}")
                    continue
                links.append(f'<a href="{e(ev["url"])}">{e(ln["label"])}</a>')
                when = when or parse_ts(ev["created_at"])
            elif "path" in ln:
                if not tracked(ln["path"]):
                    problem(f"timeline: {ln['path']} is not tracked")
                links.append(f'<a href="{e(repo.blob(ln["path"]))}">{e(ln["label"])}</a>')
            elif "url" in ln:
                links.append(f'<a href="{e(ln["url"])}">{e(ln["label"])}</a>')
        if r.get("date"):
            typed = date.fromisoformat(r["date"])
            if when and when.date() != typed:
                problem(f"timeline row {n + 1}: typed date {typed} differs from its record {when.date()}")
            when = when or datetime(typed.year, typed.month, typed.day, tzinfo=timezone.utc)
        if when is None:
            problem(f"timeline row {n + 1}: no date")
            continue
        ls = (" " + " · ".join(links)) if links else ""
        rows.append((when, n, f"{inline_md(r['text'])}{ls}"))
    rows.sort(key=lambda x: (x[0], x[1]))
    if len(rows) > MAX_TIMELINE:
        problem(f"timeline has {len(rows)} rows; the page shows at most {MAX_TIMELINE}")
    return rows


def upstream_html(items: list[dict], events: dict) -> str:
    out = []
    for it in items:
        ev = events.get(it.get("event") or "")
        if not ev:
            continue  # not posted yet
        state = "merged" if ev.get("merged_at") else ev.get("state", "")
        chk = f" (checked {nice_date(date.fromisoformat(ev['checked_at']))})" if ev.get("checked_at") else ""
        meta = [f'<a href="{e(ev["url"])}">PR #{ev["number"]}</a> · {e(state)}{e(chk)}']
        tail = ""
        if it.get("reply"):
            rev = events.get(it["reply"]["event"])
            if not rev:
                problem(f"upstream: unknown reply event {it['reply']['event']}")
            else:
                tail = f' {e(it["reply"]["text"])} <a href="{e(rev["url"])}">(the reply)</a>'
        detail = f'<p class="up-d">{inline_md(it["detail"])}</p>' if it.get("detail") else ""
        note = f'<p class="up-d small">{inline_md(it["note"])}</p>' if it.get("note") else ""
        out.append(f'<li><p class="up-f">{inline_md(it["finding"])}</p>{detail}'
                   f'<p class="up-m">{"".join(meta)}.{tail}</p>{note}</li>')
    return f'<ul class="up">{"".join(out)}</ul>'


def conditions_html(conds: dict) -> str:
    groups = (("Edits that must change the answer", ("C1", "C3a", "C5")),
              ("Edits that must not change it", ("C2a", "C2b", "C3b", "C4")))
    out = []
    for title, ids in groups:
        lis = "".join(f'<li><strong>{c} {e(conds[c]["name"])}</strong> &rarr; '
                      f'{inline_md(conds[c]["correct"])}. <span class="small">Tests: '
                      f'{inline_md(conds[c]["tests"][0].lower() + conds[c]["tests"][1:])}.</span></li>'
                      for c in ids)
        out.append(f"<h3>{e(title)}</h3><ul class=\"plain\">{lis}</ul>")
    c0 = conds["C0"]
    det = "".join(f'<li><strong>{c} {e(conds[c]["name"])}.</strong> {inline_md(conds[c]["edit"].rstrip("."))}. '
                  f'<span class="small">Applied to: {inline_md(conds[c]["applied"])}.</span></li>'
                  for c in ("C1", "C2a", "C2b", "C3a", "C3b", "C4", "C5"))
    return (f'<p class="small"><strong>C0 {e(c0["name"])}</strong>: no edit; correct is the answer-key label.</p>'
            + "".join(out) + '<details class="sub"><summary>What each edit does</summary>'
            f'<ul class="plain">{det}</ul></details>')


def files_html(cfg: dict, repo: Repo) -> str:
    lis = []
    for f in cfg["files"]:
        if f.get("url"):
            lis.append(f'<li><a href="{e(f["url"])}">{e(f["label"])}</a></li>')
        elif tracked(f["path"]):
            lis.append(f'<li><a href="{e(repo.blob(f["path"]))}">{e(f["label"])}</a></li>')
        else:
            if not f.get("pending_text"):
                problem(f"files: {f['path']} is not in the repository yet")
            lis.append(f'<li>{e(f["label"])} <span class="muted">({e(f.get("pending_text", "later"))})</span></li>')
    return f'<ul class="plain">{"".join(lis)}</ul>'


SYS_LABEL = {"R0": "Rule on structured data", "R1": "Keyword rule", "L1": "Whole record in one prompt",
             "A1": "Agent before the verifier", "A2": "Agent with a code verifier"}
# PROTOCOL sec. 10 "Display": one example patient's edits, in this order
RESULT_ROWS = (("C0", "Record as is"), ("C3a", "One sentence added to a note"),
               ("C1", "Lipid panel deleted (or another deciding input)"))
BY_CONSTRUCTION = "answer key (R0), correct by construction (not scored)"


def k_of_n(v: dict | None, with_ci: bool = True) -> str:
    """'k of n (p%, 95% CI lo to hi)': denominator first, then the rate (PROTOCOL sec. 10)."""
    if not v or v.get("n") is None:
        return "n/a"
    rate = v.get("rate", v.get("est"))
    ci = v.get("ci") or [None, None]
    ci_t = f", 95% CI {pct1(ci[0])} to {pct1(ci[1])}" if with_ci and ci[0] is not None else ""
    if ci_t and ci[0] == ci[1]:
        ci_t += ", single-point interval"
    return f'{v["k"]} of {v["n"]}' + (f" ({pct1(rate)}%{ci_t})" if rate is not None else "")


def diff_text(d: dict | None) -> str:
    if not d or d.get("est") is None:
        return "n/a"
    ci = d.get("ci") or [None, None]
    lo = signed(ci[0]) if ci[0] is not None else "n/a"
    hi = signed(ci[1]) if ci[1] is not None else "n/a"
    return f"{signed(d['est'])} points (95% CI {lo} to {hi})"


def plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def count_tile(big: dict, label: str, others: list[tuple[str, dict | None]] = (),
               complement: bool = False, extra: str = "") -> str:
    k, n = big["k"], big["n"]
    rate, ci = big.get("rate"), big.get("ci") or [None, None]
    if complement:
        k = n - k
        rate = None if rate is None else 1 - rate
        ci = [None if ci[1] is None else 1 - ci[1], None if ci[0] is None else 1 - ci[0]]
    ci_t = f", 95% CI {pct1(ci[0])} to {pct1(ci[1])}" if ci[0] is not None else ""
    rate_t = f"({pct1(rate)}%{ci_t})" if rate is not None else ""
    side = ""
    for lab, o in others:
        if o:
            ok = o["n"] - o["k"] if complement else o["k"]
            side += f'<span class="vs">{e(lab)}: {ok} of {o["n"]}</span>'
    if extra:
        side += f'<span class="vs">{e(extra)}</span>'
    return (f'<li><span class="big">{k} <span class="of">of</span> {n}</span>'
            f'<span class="txt">{e(label)} <span class="rate">{e(rate_t)}</span>{side}</span></li>')


def forced_on(res: dict, conds) -> int | None:
    ff = ((res.get("secondary") or {}).get("A2") or {}).get("forced_fallbacks")
    if ff is None:
        return None
    return sum(int(ff.get(c, 0)) for c in conds)


def rows_table(res: dict, conds: dict) -> str:
    """The three rows of PROTOCOL sec. 10: rules (labelled as the answer key where they are
    correct by construction), A1 and A2 with A2's forced fallbacks on that condition."""
    acc = (res.get("accuracy_main") or {}).get("systems") or {}

    def cell(s, c):
        return k_of_n(((acc.get(s) or {}).get("by_condition") or {}).get(c))

    def two(text):  # "k of n" on one line, "(p%, 95% CI lo to hi)" under it
        m = re.fullmatch(r"(.+? of \d+) (\(.+\))", text)
        return f'{e(m.group(1))} <span class="ci">{e(m.group(2))}</span>' if m else e(text)

    body = []
    for c, label in RESULT_ROWS:
        if c not in conds:
            problem(f"results: condition {c} not in SPEC")
            continue
        if c == "C3a":
            rules = (f'<span class="rl">{e(SYS_LABEL["R0"])}: {two(cell("R0", c))}</span>'
                     f'<span class="rl">{e(SYS_LABEL["R1"])}: {two(cell("R1", c))}</span>')
        else:
            rules = f'<span class="rl muted">{e(BY_CONSTRUCTION)}</span>'
        f = forced_on(res, (c,))
        a2 = (f'<strong>{two(cell("A2", c))}</strong>'
              + ("" if f is None else f'<span class="small ff">{plural(f, "forced fallback")}</span>'))
        if not acc.get("A2"):
            problem("results: no per-condition accuracy for A2")
        correct = "the answer-key label" if c == "C0" else inline_md(conds[c]["correct"])
        body.append(f'<tr><th scope="row">{e(label)}<span class="small">{e(c)} · correct: '
                    f'{correct}</span></th>'
                    f'<td data-l="Rules">{rules}</td>'
                    f'<td data-l="{e(SYS_LABEL["A1"])}">{two(cell("A1", c))}</td>'
                    f'<td data-l="{e(SYS_LABEL["A2"])}">{a2}</td></tr>')
    head = (f'<thead><tr><th scope="col">Edit to the record</th><th scope="col">Rules (R0, R1)</th>'
            f'<th scope="col">{e(SYS_LABEL["A1"])} (A1)</th><th scope="col">{e(SYS_LABEL["A2"])} (A2)</th>'
            f'</tr></thead>')
    return f'<table class="rows3">{head}<tbody>{"".join(body)}</tbody></table>'


def pooled(res: dict, system: str, cs) -> tuple[int, int]:
    by = ((((res.get("accuracy_main") or {}).get("systems") or {}).get(system) or {}).get("by_condition") or {})
    return sum(by[c]["k"] for c in cs), sum(by[c]["n"] for c in cs)


def answer_line(res: dict, cfg: dict) -> str:
    """The page's question answered in counts: edits that must change the answer, and edits that must not."""
    plain = cfg["cond_plain"]
    g1 = [c for c, v in plain.items() if v[1] == "must change"]
    g2 = [c for c, v in plain.items() if v[1] == "must not change"]
    try:
        v = {f"{s.lower()}_{i}": pooled(res, s, g)[0] for s in ("L1", "A1", "A2") for i, g in ((1, g1), (2, g2))}
        n1, n2 = pooled(res, "A2", g1)[1], pooled(res, "A2", g2)[1]
    except KeyError:
        problem("results: a condition is missing for the answer line")
        return ""
    f1, f2 = forced_on(res, g1), forced_on(res, g2)
    return ('<div class="primary"><p>' + inline_md(cfg["answer_line"].format(
        n1=n1, n2=n2, f1=plural(f1 or 0, "forced fallback"), f2=plural(f2 or 0, "forced fallback"), **v)) + '</p></div>')


def all_conditions_table(res: dict, cfg: dict) -> str:
    """Every condition with the whole record in one prompt beside the agent (k of n and the rate)."""
    acc = (res.get("accuracy_main") or {}).get("systems") or {}
    body = []
    for c, (name, must) in cfg["cond_plain"].items():
        def cell(s):
            return k_of_n(((acc.get(s) or {}).get("by_condition") or {}).get(c), with_ci=False)
        f = forced_on(res, (c,))
        a2 = f'<strong>{e(cell("A2"))}</strong>' + ("" if not f else f'<span class="small ff">{plural(f, "forced fallback")}</span>')
        body.append(f'<tr><th scope="row">{e(name)}<span class="small">{e(c)}{" · answer " + e(must) if must else ""}</span></th>'
                    f'<td data-l="{e(SYS_LABEL["L1"])}">{e(cell("L1"))}</td>'
                    f'<td data-l="{e(SYS_LABEL["A1"])}">{e(cell("A1"))}</td>'
                    f'<td data-l="{e(SYS_LABEL["A2"])}">{a2}</td></tr>')
    head = (f'<thead><tr><th scope="col">Edit to the record</th><th scope="col">{e(SYS_LABEL["L1"])} (L1)</th>'
            f'<th scope="col">{e(SYS_LABEL["A1"])} (A1)</th><th scope="col">{e(SYS_LABEL["A2"])} (A2)</th></tr></thead>')
    return (f'<p class="small all8-t"><strong>{e(cfg["all8_title"])}</strong></p>'
            f'<table class="rows3 rows8">{head}<tbody>{"".join(body)}</tbody></table>')


def gap_line(res: dict, cfg: dict) -> str:
    sec = res.get("secondary") or {}
    try:
        se = {s: sec[s]["gap_sensitivity"] for s in ("L1", "A1", "A2")}
        sp = {s: sec[s]["gap_specificity"] for s in ("L1", "A1", "A2")}
    except KeyError:
        problem("results: no GAP sensitivity and specificity")
        return ""
    def false_alerts(v):
        return f'{v["n"] - v["k"]}'
    return '<p class="small">' + inline_md(cfg["gap_line"].format(
        n=se["A2"]["n"], m=sp["A2"]["n"], l1=k_of_n(se["L1"]), a2=k_of_n(se["A2"]), a1=k_of_n(se["A1"]),
        fl1=false_alerts(sp["L1"]), fa2=false_alerts(sp["A2"]), fa1=false_alerts(sp["A1"]))) + '</p>'


def weakest_text(res: dict, conds: dict) -> str:
    w = res.get("weakest_A2")
    if not w:
        problem("results: no weakest condition for A2")
        return ""
    c = w["condition"]
    sysm = (res.get("accuracy_main") or {}).get("systems") or {}
    a1 = ((sysm.get("A1") or {}).get("by_condition") or {}).get(c)
    l1 = ((sysm.get("L1") or {}).get("by_condition") or {}).get(c)
    f = forced_on(res, (c,))
    name = conds.get(c, {}).get("name", "")
    return (f'<p class="weak"><strong>Weakest condition for the agent with a code verifier:</strong> '
            f'{e(c)} ({e(name)}), {e(k_of_n(w))}'
            + ("" if f is None else f', {plural(f, "forced fallback")}')
            + (f'; before the verifier, {e(k_of_n(a1))}' if a1 else "")
            + (f'; the whole record in one prompt, {e(k_of_n(l1))}' if l1 else "") + '.</p>')


def checks_text(res: dict) -> str:
    sec = res.get("secondary") or {}
    parts = [f'{SYS_LABEL[s].lower()} {k_of_n(sec[s]["passes_all_checks"])}'
             for s in ("L1", "A1", "A2") if (sec.get(s) or {}).get("passes_all_checks")]
    if not parts:
        return ""
    n_ok = {s: sec[s]["passes_all_checks"]["n"] for s in ("L1", "A2") if (sec.get(s) or {}).get("passes_all_checks")}
    return (f'<p class="small">Final answers whose evidence passes all four checks, of the answers with a valid '
            f'output ({n_ok.get("L1")} of {res.get("n_cases", "?")} for the whole record in one prompt, {n_ok.get("A2")} for the agent): '
            f'{e(join_and(parts))}. A record with no valid output is scored as incorrect. '
            f'The verifier\'s answers pass or are withheld by construction; '
            f'passing means the evidence was re-checked, not that the answer is correct.</p>')


def macro_text(m: dict | None) -> str:
    if not m or m.get("est") is None:
        return "n/a"
    ci = m.get("ci") or [None, None]
    return f'{pct1(m["est"])}% (95% CI {pct1(ci[0])} to {pct1(ci[1])})'


def results_block(res: dict, user: dict, fig_svg: str, cfg: dict, fields: dict,
                  run_date: date | None, fails_html: str, conds: dict,
                  results_url: str | None = None, posthoc_data: dict | None = None) -> str:
    head = res.get("headline") or {}
    p = head.get("primary")
    hy = res.get("hypotheses") or {}
    am = (res.get("accuracy_main") or {}).get("systems") or {}
    prim = ""
    if p:
        v1 = (hy.get("H1") or {}).get("verdict") or "n/a"
        h2, h3 = hy.get("H2") or {}, hy.get("H3") or {}
        more = (f'<a href="{e(results_url)}">RESULTS.md</a>' if results_url else "RESULTS.md")
        if not results_url:
            problem("results: RESULTS.md is not in the repository yet")
        h2_t = (f'H2 (notes: A2 against the keyword rule R1, which contains the answer key): '
                f'{e(h2.get("verdict", "n/a"))}; A2 − R1 = {diff_text(h2)}. ' if h2 else "")
        sec = res.get("secondary") or {}

        def kn(s, key):
            v = (sec.get(s) or {}).get(key) or {}
            return f'{v.get("k", "?")} of {v.get("n", "?")}'
        p1, p2 = h3.get("part1") or {}, h3.get("part2") or {}
        same = (p1.get("ci") == [0.0, 0.0] or p1.get("ci") == [0, 0])
        h3_t = (f'H3 (A2 against A1 on C1 and C2): {e(h3.get("verdict", "n/a"))}. Part 1, fabricated certainty '
                f'on C1: {e(p1.get("verdict", "n/a"))}; A2 {kn("A2", "c1_fabricated_certainty")}, '
                f'A1 {kn("A1", "c1_fabricated_certainty")}' + (", no discordant case" if same else "")
                + f'. Part 2, over-abstention within a 5-point margin: {e(p2.get("verdict", "n/a"))}; '
                f'C2a A2 {kn("A2", "c2a_over_abstention")}, A1 {kn("A1", "c2a_over_abstention")}, '
                f'A2 − A1 = {diff_text(p2.get("C2a"))}; C2b A2 {kn("A2", "c2b_over_abstention")}, '
                f'A1 {kn("A1", "c2b_over_abstention")}. ' if h3 else "")
        unres = any(v == "unresolved" for v in (v1, h2.get("verdict"), h3.get("verdict")))
        prim = (f'<div class="primary"><p><strong>Primary outcome (pre-registered):</strong> exact-status '
                f'accuracy averaged over the eight test conditions. {e(SYS_LABEL["A2"])} (A2) '
                f'{macro_text(p["A2"])}; {e(SYS_LABEL["L1"].lower())} (L1) {macro_text(p["L1"])}; '
                f'{e(SYS_LABEL["A1"].lower())} (A1) {macro_text(am.get("A1", {}).get("macro"))}.</p>'
                f'<p class="verdict"><strong>H1 (A2 more accurate than L1): {e(v1)}</strong>; '
                f'A2 − L1 = {diff_text(p["difference"])}. A1 − L1 = {diff_text(p.get("A1-L1"))}. '
                f'A2 − A1 = {diff_text(p.get("A2-A1"))}.</p></div>')
        others = (f'<div class="primary"><p class="small"><strong>The other two pre-registered hypotheses.</strong> {h2_t}{h3_t}'
                + ("Unresolved means the interval includes 0; it does not show that the systems are equal. "
                   if unres else "")
                + f'L1’s prompt held everything the answer key uses, so these comparisons do not cover '
                f'records where one prompt cannot hold what the answer needs. Each hypothesis with its counts, every '
                f'condition, the other outcomes and the limits: {more}.</p></div>')
        if p.get("A2-A1") is None:
            problem("results: no A2 − A1 difference in the score file")
    else:
        problem("results: no primary outcome (A2 or L1 missing from the score file)")
    tiles = []
    ch = head.get("changed_when_must_not") or {}
    if "A2" in ch:
        f = forced_on(res, ("C2a", "C2b", "C3b", "C4"))
        tiles.append(count_tile(ch["A2"], cfg["result_tiles"]["kept"],
                                [(SYS_LABEL["A1"], ch.get("A1")), (SYS_LABEL["L1"], ch.get("L1"))],
                                complement=True,
                                extra="" if f is None else f'Forced fallbacks on these edits: {f}'))
    else:
        problem("results: no answer-change counts for A2")
    v = res.get("verifier_A2")
    if v:
        lab = cfg["result_tiles"]["verifier"].format(repaired=v["repaired"], forced=v["forced"])
        tiles.append(count_tile(v["rejected"], lab))
    else:
        problem("results: no verifier counts for A2")
    model = field(fields, "Model repository")
    gpu = field(fields, "GPU, provider")
    bits = ["Test set", "one run"]
    if model and not is_pending(model):
        bits.append(model.split(",")[0].strip("` ").split("@")[0].split("/")[-1]
                    + (f" on {gpu.split(',')[0].strip('` ')}" if gpu and not is_pending(gpu) else ""))
    if run_date:
        bits.append(nice_date(run_date, year=True))
    fig = (f'<details class="sub" open><summary>Accuracy by condition (Figure 1)</summary>'
           f'<figure>{fig_svg}<figcaption>Figure 1. Percent correct by condition and system, 95% cluster-'
           f'bootstrap intervals. R0 and R1 contain the answer key: on C0, C1, C2a, C2b and C5 the answer '
           f'key alone decides (open squares), and R1 falls below it only where its keyword rules misread a '
           f'note. R0 is not drawn; it is correct by construction everywhere except C3a.</figcaption>'
           f'</figure></details>'
           f'<p class="small muted">This results display was revised after the results were seen: to follow '
           f'the protocol\'s reporting rules (DEVIATIONS.md D-3) and for order and readability (D-6, D-7). '
           f'No number changed.</p>')
    c0 = pooled(res, "A2", ("C0",))[1] if (am.get("A2") or {}).get("by_condition", {}).get("C0") else None
    p_n = res.get("n_patients")
    return (f'<p>{e(cfg["test_post"].format(n=res["n_cases"], p=p_n or "?", c0=c0 or "?", rest=(p_n - c0) if p_n and c0 else "?"))}</p>'
            + f'<p class="small">{inline_md(cfg["prereg"])}</p>'
            + answer_line(res, cfg)
            + f'<p class="small muted">{e(cfg["rows_why"])}</p>'
            + rows_table(res, conds) + f'<p class="small muted">{e(cfg["forced_def"])}</p>'
            + weakest_text(res, conds) + c5_bar_svg(posthoc_data, forced_on(res, ("C5",)))
            + all_conditions_table(res, cfg) + gap_line(res, cfg) + prim
            + user_block(user, "result") + fails_html + others
            + f'<ul class="tiles">{"".join(tiles)}</ul>' + checks_text(res)
            + f'<p class="small muted">{e(" · ".join(bits))}</p>{fig}')


def load_figure1():
    spec = importlib.util.spec_from_file_location("figure1", ROOT / "scripts" / "figure1.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fold(id_: str, title: str, body: str) -> str:
    return (f'<details class="fold" id="{e(id_)}"><summary><span>{e(title)}</span>{icon("more", "chev")}'
            f'</summary><div class="fold-body">{body}</div></details>')


# ---------------------------------------------------------------- page
def build(out_dir: Path, res_p: Path | None = None) -> Path:
    cfg = json.loads((SITE / "config.json").read_text())
    card = json.loads((SITE / "card.json").read_text())
    log = json.loads((SITE / "log.json").read_text())
    events = {x["id"]: x for x in json.loads((SITE / "events.json").read_text())["events"]}
    upstream = json.loads((SITE / "upstream.json").read_text())
    user = user_sections((SITE / "user_text.md").read_text())
    own_score = res_p is None        # a mock score file (--results) must not reach the README's figure
    res_p = res_p or SITE / "score.json"
    results = json.loads(res_p.read_text()) if res_p.exists() else None
    spec, protocol, runs_text = read("SPEC.md"), read("PROTOCOL.md"), read("RUNS.md")
    repo = Repo(cfg)
    fields, runs = runs_md(runs_text)
    steps, done = steps_html(cfg, repo, fields, runs)
    released = bool(done.get("protocol"))
    run_end = done.get("run") if isinstance(done.get("run"), datetime) else None
    fig1 = load_figure1()

    sha0, first = repo.first_commit()
    f0 = first.date()
    spec_p1 = repo.blob("SPEC.md", slug(re.search(r"^### (4\.1 [^\n]+)", spec, re.M).group(1)))

    # hero
    if results and run_end:
        end = run_end.date()
        span = (f"{nice_date(f0)}–{end.day}" if end.month == f0.month else
                f"{nice_date(f0)}–{nice_date(end)}")
        eyebrow = cfg["eyebrow_post"].format(span=span, year=end.year, end=nice_date(end))
    else:
        eyebrow = cfg["eyebrow_pre"].format(first=nice_date(f0, year=True))
    nav = [f'<a href="{e(repo.url)}">Code</a>', f'<a href="{e(repo.blob("PROTOCOL.md"))}">Protocol</a>',
           f'<a href="{e(repo.blob("RESULTS.md"))}">Results</a>', f'<a href="{e(repo.blob("DEVIATIONS.md"))}">Deviations</a>']
    if tracked(cfg["summary_pdf"]):
        nav.append(f'<a href="{e(repo.blob(cfg["summary_pdf"]))}">Summary (PDF)</a>')
    facts, ph0 = "", None
    if results and run_end:
        posted = [events[it["event"]] for it in upstream["items"] if events.get(it.get("event") or "")]
        hf = cfg["hero_facts"]
        pr = (results.get("headline") or {}).get("primary") or {}
        a1m = ((((results.get("accuracy_main") or {}).get("systems") or {}).get("A1") or {}).get("macro") or {})
        ph0 = posthoc(card.get("failures") or [])
        w = results.get("weakest_A2") or {}
        a1w = ((((results.get("accuracy_main") or {}).get("systems") or {}).get("A1") or {})
               .get("by_condition") or {}).get(w.get("condition")) or {}
        fw = forced_on(results, (w.get("condition"),))
        hero_fig = (f'<div class="hero-fig"><p class="hero-fig-t"><strong>{e(hf["fig_title"])}</strong> '
                    f'{e(hf["fig_text"].format(d=diff_text(pr["difference"]), v=diff_text(pr["A2-A1"])))}</p>{primary_svg(results, fig1)}</div>')
        rows_f = [(f'{a1w.get("k")} → {w.get("k")}', hf["verifier"].format(
                      n=w.get("n"), f=plural(fw, "forced fallback"))),
                  (f'{ph0["a2_wrong_verifier_passed"]} of {ph0["a2_wrong"]}', hf["passed"]),
                  (plural(len(posted), "fix", "fixes"),
                   hf["upstream"].format(merged=sum(1 for ev in posted if ev.get("merged_at"))))]
        facts = (hero_fig + '<ul class="facts">' + "".join(f"<li><strong>{e(a)}</strong><span>{e(b)}</span></li>"
                                                for a, b in rows_f) + "</ul>")
    hero = (f'<section class="hero" aria-labelledby="h-title"><div class="hero-text">'
            f'<p class="eyebrow">{" · ".join(f"<span>{e(x)}</span>" for x in eyebrow.split(" · "))}</p>'
            f'<h1 id="h-title">{e(cfg["title_question"])}</h1>'
            f'<p class="sub">{e(cfg["subtitle_b"].format(n=results["n_cases"] if results else "?"))}</p>'
            f'<p class="byline">{inline_md(cfg["byline"])}</p>'
            f'<p class="hero-links"><a href="#how">How it works</a> · '
            f'<a href="#test">{"Test results" if results else "The test"}</a> · '
            f'<a href="#upstream">Fixes sent upstream</a></p>{facts}</div>'
            f'<div class="hero-card">{card_html(card, spec_p1, cfg["card_fail_tab"], ph0)}</div></section>')

    # 2. how it works
    how = "".join(f'<li><strong>{e(h)}</strong> {inline_md(t)}</li>' for h, t in cfg["how_it_works"])
    how_sec = (f'<section class="s" id="how" aria-labelledby="h-how"><h2 id="h-how">How it works</h2>'
               f'<ol class="how">{how}</ol><p class="note">{e(cfg["how_it_works_note"])}</p></section>')

    # 3. the test / results
    fails = card.get("failures") or []
    fails_body = "".join(failure_html(t, spec_p1, card["tabs"]) for t in fails)
    if results:
        svg = fig1.render(results, inline=True)
        ph = posthoc(fails)
        if ph:
            ex = ph["example"]
            rule = [c for c in ph["cases"] if not c["systems"]["A2"]["correct"]
                    and c["systems"]["A2"].get("category") == ex["category"]]
            n_left = sum(1 for c in rule if c["smoking_twin"])
            if len(rule) - n_left != len(ex["order"]):    # the text below says only the smoking twins were left out
                raise SystemExit("site_build: the example pool is not the category less its smoking twins")
            nm = ph["moved_value_use"]["A2"]["matches|wrong"]
            n = {"n_wrong": ph["a2_wrong"], "n_match": f"all {nm}" if nm == ph["a2_wrong"] else nm,
                 "n_rule": len(rule), "n_passed": ph["a2_wrong_verifier_passed"], "n_left": n_left}
            line = (f'<p class="small">{e(cfg["failed_rule_line"].format(**n))} '
                    f'<a href="{e(repo.blob(POSTHOC_DIR + "/PLAN.md"))}">The rule</a> · '
                    f'<a href="{e(repo.blob(POSTHOC_DIR + "/REPORT.md"))}">all {n["n_wrong"]} wrong answers</a> · '
                    f'post hoc, not pre-specified (<a href="{e(repo.blob("DEVIATIONS.md"))}">D-4</a>).</p>')
            summ = cfg["failed_rule_summary"].format(**n)
        else:
            line, summ = "", f'Where it failed: {len(fails)} record{"s" if len(fails) != 1 else ""}'
        ldl = ldl_line_svg(fails[0], ph) if fails else ""
        fail_fold = (f'<details class="sub" open><summary>{e(summ)}</summary>{line}{ldl}{fails_body}</details>'
                     if fails else "")
        test_body = results_block(results, user, svg, cfg, fields, run_end.date() if run_end else None,
                                  fail_fold, spec_conditions(spec),
                                  results_url=repo.blob("RESULTS.md") if tracked("RESULTS.md") else None,
                                  posthoc_data=ph)
    else:
        n = planned_cases(spec)
        test_body = (f'<p class="lead">{e(cfg["test_lead"])}</p>'
                     f'<p>{e(cfg["test_pre"].format(n=f"{round(n, -2):,}"))}</p>{steps}'
                     f'<p class="small muted">{e(cfg["test_steps_note_released" if released else "test_steps_note"])}'
                     f' <a href="{e(repo.blob("RUNS.md"))}">RUNS.md</a></p>')
    test_sec = (f'<section class="s" id="test" aria-labelledby="h-test"><h2 id="h-test">Does it hold up?</h2>'
                f'{test_body}</section>')

    # 4. timeline
    rows = timeline_html(log, events, repo, fields, runs)
    if results and run_end:
        n_days = (run_end.date() - f0).days
        tl_title = f"From first commit to scored test run: {nice_date(f0)} to {nice_date(run_end.date())}"
    else:
        tl_title = f"Started {nice_date(f0)}"
    tl = "".join(f'<li><time datetime="{w.date().isoformat()}">{nice_date(w.date())}</time>'
                 f'<span>{h}</span></li>' for w, _, h in rows[:MAX_TIMELINE])
    if user_filled(user, "how_fast"):
        fast = user_block(user, "how_fast", "disclose")
        if not re.search(r"\bAI\b", user.get("how_fast", "")):
            problem("how_fast does not mention AI; the AI disclosure sentence is no longer on the page")
    else:
        fast = user_block(user, "how_fast") + f'<p class="disclose">{inline_md(cfg["ai_disclosure"])}</p>'
    tl_sec = (f'<section class="s" id="timeline" aria-labelledby="h-tl"><h2 id="h-tl">{e(tl_title)}</h2>'
              f'<ol class="tl">{tl}</ol>{fast}</section>')

    # 5. upstream
    up_sec = (f'<section class="s" id="upstream" aria-labelledby="h-up"><h2 id="h-up">{e(cfg["upstream_title"])}</h2>'
              f'<p>{e(cfg["upstream_intro"])}</p>{upstream_html(upstream["items"], events)}'
              f'{user_block(user, "upstream")}</section>')

    # 6. deployability
    dep = f'<p>{e(cfg["deploy_text"])}</p>'
    if results and results.get("cost"):
        c = results["cost"]
        dep += (f'<p class="dep">{e(cfg["deploy_post"].format(s=round(c["gpu_seconds_per_case"]), c=f"{c['usd_per_case']:.3f}"))}</p>')
    elif cfg.get("deploy_dev_timing"):
        dep += f'<p class="dep">{e(cfg["deploy_dev_timing"])}</p>'
    dep_sec = (f'<section class="s" id="deploy" aria-labelledby="h-dep"><h2 id="h-dep">Open-weights model, no model API</h2>'
               f'{dep}</section>')

    # 7. rigor line
    rel_url = field(fields, "GitHub Release URL")
    links = {"protocol": (rel_url.strip("<>` ") if released and rel_url and not is_pending(rel_url)
                          else repo.blob("PROTOCOL.md")),
             "beacon": repo.blob("RUNS.md", "2-beacon-pulse-and-test-seed"),
             "oracle": repo.blob("reports/oracle_rules.md"), "reproduce": repo.blob("docs/REPRODUCE.md")}
    rig = []
    for it in cfg["rigor"]:
        text = it["text_released"] if (released and "text_released" in it) else it["text"]
        rig.append(f'<a href="{e(links[it["link"]])}">{e(text)}</a>')
    rigor = f'<p class="rigor">{" · ".join(rig)}</p>'

    # 8-9
    nb, ab = user_block(user, "next"), user_block(user, "author")
    next_sec = (f'<section class="s s-tight" id="next" aria-labelledby="h-next"><h2 id="h-next">Next</h2>'
                f'{nb}</section>') if nb else ""
    author = (f'<section class="s s-tight" id="author" aria-labelledby="h-author"><h2 id="h-author">Author</h2>'
              f'{ab}</section>') if ab else ""

    # folded
    conds, systems = spec_conditions(spec), spec_systems(spec)
    m = re.search(r"Ground truth comes from [^.]+\. No LLM grades any output\.", spec)
    if not m:
        raise SystemExit("SPEC.md sec. 1: ground-truth sentence not found")
    # L1 is a conversation (it may call the risk calculator), as PROTOCOL sec. 5 says; SPEC's "One model
    # call" is kept in SPEC.md but not repeated here (DEVIATIONS D-3)
    systems = [(s, re.sub(r"^One model call\b", "One conversation", t) if s == "L1" else t) for s, t in systems]
    sys_html = "".join(f"<li><strong>{s}</strong> {inline_md(t)}</li>" for s, t in systems)
    tested = (f'<p>{inline_md(m.group(0))} <a href="{e(repo.blob("reports/oracle_rules.md"))}">'
              f'The decision table, with guideline quotes</a>.</p>{conditions_html(conds)}'
              f'<h3>The five systems</h3><ul class="plain">{sys_html}</ul>')
    targets = make_targets(read("Makefile"))
    cmds = [t for t in cfg["make_targets"] if t in targets]
    cmd_html = (f'<pre><code>{e(chr(10).join(f"make {t}" for t in cmds))}</code></pre>' if cmds else "")
    limits, lim_anchor = spec_limits(spec, cfg["limits_folded"])
    lim = (f'<ul class="plain">{"".join(f"<li>{inline_md(x)}</li>" for x in limits)}</ul>'
           f'<p class="small">{e(cfg["limits_test"])}</p>'
           f'<p class="small"><a href="{e(repo.blob("SPEC.md", lim_anchor))}">All limits (SPEC sec. 11)</a></p>')
    refs, prior, prior_anchor = prior_work(spec)
    refs_html = "".join(f"<li>{autolink_refs(inline_md(r))}</li>" for r in refs)
    prior_body = (f'<p>{autolink_refs(inline_md(prior))}</p><ul class="plain refs">{refs_html}</ul>'
                  f'<p class="small"><a href="{e(repo.blob("SPEC.md", prior_anchor))}">What this adds (SPEC sec. 2)</a></p>')
    folds = [fold("more-tested", "How it is tested", tested)]
    if not results and fails:
        folds.append(fold("more-failed", cfg["failed_title_pre"], fails_body))
    folds += [fold("more-files", "Reproduce and files", cmd_html + files_html(cfg, repo)),
              fold("more-limits", "Limits", lim), fold("more-prior", "Prior work", prior_body)]
    more = f'<section class="more" aria-label="More detail">{"".join(folds)}</section>'

    footer = (f'<footer><div class="wrap"><p>{e(cfg["footer"])} '
              f'<a href="{e(repo.blob("SPEC.md", lim_anchor))}">All limits</a>.</p>'
              f'<p class="muted">This page is generated from the repository by <code>scripts/site_build.py</code>; '
              f'it loads nothing from other sites.</p></div></footer>')

    css = (SITE / "style.css").read_text()
    js = (SITE / "card.js").read_text()
    og_img = (f'<meta property="og:image" content="{e(cfg["pages_url"])}og.png">'
              if (out_dir / "og.png").exists() or (SITE / "figures" / "og.png").exists() else "")
    state = "results" if results else "preview"
    desc = cfg["subtitle"]
    html = f"""<!doctype html>
<html lang="en" data-state="{state}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>gapcheck: {e(cfg["title"])}</title>
<meta name="description" content="{e(desc)}">
<meta name="color-scheme" content="light dark">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(cfg["title"])}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(cfg["pages_url"])}">
{og_img}
<meta name="twitter:card" content="summary_large_image">
<style>
{css}</style>
</head>
<body>
{ICONS}
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="brand" href="{e(cfg["pages_url"])}">gapcheck</a><nav aria-label="Links">{" · ".join(nav)}</nav></div></header>
<main id="main" class="wrap">
{hero}
<div class="body">
{how_sec}
{test_sec}
{up_sec}
{tl_sec}
{dep_sec}
{rigor}
{next_sec}
{author}
{more}
</div>
</main>
{footer}
<script>
{js}</script>
</body>
</html>
"""
    out_dir.mkdir(parents=True, exist_ok=True)
    page = out_dir / "index.html"
    page.write_text(html)
    if results and own_score:      # the figure under the title, as a file for the README
        fig = primary_svg(results, fig1, standalone=True)
        dst = SITE / "figures" / "primary.svg"
        if fig and (not dst.exists() or dst.read_text(encoding="utf-8") != fig):
            dst.write_text(fig, encoding="utf-8")
    for name in ("og.png", "card.gif", "figure1.svg", "figure1.png"):
        src = SITE / "figures" / name
        if src.exists():
            shutil.copyfile(src, out_dir / name)
    return page


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="pages")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--public", action="store_true",
                    help="leave out author sections not written yet (for a public page before the "
                         "author's text exists); every other --strict check still applies")
    ap.add_argument("--results", help="score file to use instead of site/score.json "
                    "(for trying the results layout on a mock run; not for publishing)")
    a = ap.parse_args()
    global PUBLIC
    PUBLIC = a.public
    out = Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out
    page = build(out, Path(a.results).resolve() if a.results else None)
    size = page.stat().st_size
    rel = page.relative_to(ROOT) if page.is_relative_to(ROOT) else page
    print(f"wrote {rel} ({size / 1024:.0f} KB)")
    if size > 300 * 1024:
        problem(f"page is {size / 1024:.0f} KB; the budget is 300 KB")
    for p in PROBLEMS:
        print("  note:", p, file=sys.stderr)
    if HIDDEN:
        print("  left out (not written yet):", ", ".join(HIDDEN), file=sys.stderr)
    if a.strict and PROBLEMS:
        raise SystemExit(f"--strict: {len(PROBLEMS)} problem(s)")


if __name__ == "__main__":
    main()
