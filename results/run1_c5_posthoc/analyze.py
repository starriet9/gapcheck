"""Post hoc analysis of run 1 on C5 (one value moved across a threshold): what the wrong answers look like.

The plan, fixed and committed with this script before it read any model answer on C5, is
PLAN.md in this folder. Post hoc, not pre-specified (DEVIATIONS.md D-4).

Usage:
  python results/run1_c5_posthoc/analyze.py --cases data/cases/test_s1314604188_n40 \
      --run data/runs/run1/run1/merged --score site/score.json --out results/run1_c5_posthoc

What it reads (PLAN.md, "Test phrasings stay unread"): cases.jsonl; the record of each C5 case,
rebuilt by code through case_inputs of results/exploratory.py (the D-1 definitions); the merged
outputs of R0, L1, A1 and A2 for the C5 cases, and the status of the C0 records paired with a C5
twin. Every other record is dropped on reading. It prints and writes only case ids, statuses,
rows, risks, observation row ids, dates and numeric values, smoking as current or not, and the
categories; never a quote, a note, `note_for_clinician` or trace text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))           # results/: exploratory.py (D-1)
from exploratory import case_inputs, kind_of   # noqa: E402
from gapcheck import codes as C                # noqa: E402
from gapcheck.score import correct             # noqa: E402

SYSTEMS = ("L1", "A1", "A2")
TEST_SEED = "1314604188"                       # RUNS.md sec. 2
SEED_LABEL = f"{TEST_SEED}:c5-example:"
MOVED = {"ldl185": "ldl", "ldl195": "ldl",
         "near3_above_sbp": "sbp", "near3_below_sbp": "sbp",
         "near5_above_sbp": "sbp", "near5_below_sbp": "sbp",
         "near5_above_tc": "tc", "near5_below_tc": "tc",
         "risk_sbp": "sbp", "smoking": "smoker"}
ENTRY_OF = {"ldl": "lipid_panel", "tc": "lipid_panel", "hdl": "lipid_panel", "sbp": "sbp",
            "smoker": "smoking", "egfr": "egfr"}
SIDE = {"ldl185": "below", "ldl195": "above", "near3_below_sbp": "below", "near3_above_sbp": "above",
        "near5_below_sbp": "below", "near5_above_sbp": "above", "near5_below_tc": "below",
        "near5_above_tc": "above"}
GROUPS = (("ldl185", "LDL-C moved to 185 (below 190)"), ("ldl195", "LDL-C moved to 195 (190 or above)"),
          ("near3_below_sbp", "SBP moved: risk just below 3%"), ("near3_above_sbp", "SBP moved: risk just above 3%"),
          ("near5_below_sbp", "SBP moved: risk just below 5%"), ("near5_above_sbp", "SBP moved: risk just above 5%"),
          ("other", "Other: TC near 5% (2), SBP for S4 patients (2), smoking set to current (3)"))
RISK_ROWS = {"8", "9", "10", "11a", "11b"}
RISK_INPUTS = ("sex", "age", "tc", "hdl", "sbp", "bp_treated", "statin", "diabetes", "smoker", "egfr")
CATEGORIES = (
    ("no_valid_output", "No valid output"),
    ("cd_forced", "CANNOT_DETERMINE, forced by the verifier"),
    ("cd_system", "CANNOT_DETERMINE, by the system"),
    ("earlier_entry", "Earlier entry used"),
    ("other_value", "Other value used"),
    ("not_cited", "Moved input not cited"),
    ("no_risk", "No risk computed"),
    ("other_input", "Another input differs"),
    ("rule", "Rule misapplied"),
    ("other", "Other"),
)
CAT = dict(CATEGORIES)
# Changes after the script first ran on the test set (PLAN.md, "Changes after the script runs").
CHANGES = (
    "2026-11-28: one tag of category 9 added, \"the answer key's row, with another status\": the row given is the "
    "answer key's, but the status is not that row's. The first run tagged these answers \"risk band right, other row "
    "in it\" (A1 1, A2 1) and \"row given: 2\" (L1 1), which does not describe them. No category and no count of a "
    "category changed. Before and after: \"risk band right, other row in it\" A1 9 to 8, A2 9 to 8; \"row given: 2\" "
    "L1 1 to 0; the new tag A1 1, A2 1, L1 1.",
    "2026-11-28: table 6 lists every answer whose status or row the repair changed, as PLAN.md says. The first run "
    "listed only the answers that went from wrong to right or from right to wrong (16), and left out three that went "
    "from one wrong answer to another. The counts of the 2x2 table did not change.",
)
VALUE_TOL, INPUT_TOL, RISK_TOL = 0.05, 0.5, 0.001     # the verifier's tolerances


class Ambiguous(Exception):
    pass


def num(x):
    if isinstance(x, bool):
        return float(x)
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def claims(out: dict) -> list[dict]:
    return [c for c in (out.get("evidence") or []) if isinstance(c, dict)]


def documented(out: dict, name: str) -> list[dict]:
    return [c for c in claims(out) if c.get("claim") == name and c.get("support") == "DOCUMENTED"]


def risk_claim(out: dict) -> dict | None:
    """The COMPUTED risk claim the answer rests on: the one whose value is the answer's risk_10y."""
    cs = [c for c in claims(out) if c.get("support") == "COMPUTED" and isinstance(c.get("inputs"), dict)]
    if not cs:
        return None
    if len(cs) == 1:
        return cs[0]
    r = num(out.get("risk_10y"))
    hit = [c for c in cs if r is not None and num(c.get("value")) is not None and abs(num(c["value"]) - r) <= RISK_TOL]
    if len({json.dumps(c["inputs"], sort_keys=True) for c in hit}) == 1:
        return hit[0]
    raise Ambiguous("no single risk claim")


def smoking_current(v) -> float | None:
    if isinstance(v, str):
        return 1.0 if v in C.SMOKING_CURRENT else 0.0 if v in C.SMOKING_NOT_CURRENT else None
    return num(v)


def doc_value(out: dict, name: str):
    """(value, tolerance) of an input from the DOCUMENTED claims; None if there is none."""
    vals = []
    for c in documented(out, ENTRY_OF[name]):
        v = c.get("value")
        if name in ("ldl", "tc", "hdl"):
            v = v.get(name) if isinstance(v, dict) else None
        elif name == "smoker":
            v = smoking_current(v)
        vals.append(num(v))
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    if max(vals) - min(vals) > VALUE_TOL:
        raise Ambiguous(f"claims for {name} disagree")
    return vals[0], VALUE_TOL


def sex01(v) -> float:
    return 1.0 if str(v).lower() in ("male", "m") else 0.0


def used_value(out: dict, name: str):
    """(value, tolerance) a system used for an input (PLAN.md), or None."""
    if name == "ldl":
        return doc_value(out, "ldl")
    rc = risk_claim(out)
    if rc is not None and name in rc["inputs"]:
        v = sex01(rc["inputs"][name]) if name == "sex" else num(rc["inputs"][name])
        return (v, INPUT_TOL) if v is not None else None
    if name in ("sex", "age", "bp_treated", "statin", "diabetes"):
        return None
    return doc_value(out, name)


def key_values(r0: dict) -> dict:
    out = r0["output"]
    rc = risk_claim(out)
    k = {n: rc["inputs"].get(n) for n in RISK_INPUTS} if rc else {}
    if "sex" in k:
        k["sex"] = sex01(k["sex"])
    lip = documented(out, "lipid_panel")
    k["ldl"] = (lip[0].get("value") or {}).get("ldl") if lip else None
    k["risk"] = out.get("risk_10y")
    return {n: num(v) for n, v in k.items()}


def matches(kv, sv) -> bool:
    return kv is not None and sv is not None and sv[0] is not None and abs(kv - sv[0]) <= sv[1] + 1e-9


def entry_kind(out: dict, name: str, inp: dict) -> str | None:
    """'earlier' if every cited row of the input is dated before the answer key's entry; else kind_of's kind."""
    e = ENTRY_OF[name]
    cs = documented(out, e)
    if not cs:
        return None
    ii = inp[e]
    kinds = [kind_of(c, ii) for c in cs]
    if all(k == "another_date" for k in kinds) and ii["T"] is not None:
        dates = [ii["rows"][x] for c in cs for x in c["source"]]
        if all(isinstance(d, str) and d < ii["T"] for d in dates):
            return "earlier"
    return kinds[0] if len(set(kinds)) == 1 else "mixed"


def band(risk: float | None) -> set[str] | None:
    if risk is None:
        return None
    return {"8"} if risk >= 0.10 else {"9"} if risk >= 0.05 else {"10"} if risk >= 0.03 else {"11a", "11b"}


def rule_tag(given, out: dict, key_row: str | None = None) -> str:
    if given is not None and given == key_row:       # added after the first run (CHANGES)
        return "the answer key's row, with another status"
    try:
        ldl = (doc_value(out, "ldl") or (None,))[0]
    except Ambiguous:
        ldl = None
    if ldl is not None and ldl >= 190 and given != "2":
        return "LDL-C 190 or above, row 2 not given"
    if given == "2" and ldl is not None and ldl < 190:
        return "row 2 given with LDL-C below 190"
    b = band(num(out.get("risk_10y")))
    if given in RISK_ROWS and b is not None:
        return "row does not match its own risk" if given not in b else "risk band right, other row in it"
    return f"row given: {given}"


def classify(case: dict, rec: dict | None, key: dict, inp: dict, system: str) -> dict:
    """The first category of PLAN.md that applies to a wrong answer, with numeric details only."""
    if rec is None or not rec.get("schema_valid") or rec.get("output") is None:
        return {"category": "no_valid_output"}
    out = rec["output"]
    if system == "A2" and rec.get("forced_fallback"):
        return {"category": "cd_forced"}
    if out.get("status") == "CANNOT_DETERMINE":
        return {"category": "cd_system", "missing": [m for m in (out.get("missing") or []) if isinstance(m, str)]}
    m, row = MOVED[case["variant"]], case["expected_row"]
    needs_risk = row in RISK_ROWS
    risk = num(out.get("risk_10y"))
    try:
        rc = risk_claim(out)
        has_risk = rc is not None or risk is not None
        sv = used_value(out, m)
        if sv is None:
            return {"category": "not_cited", "input": m,
                    "tag": "no COMPUTED risk, the answer key's row needs one" if needs_risk and not has_risk else None}
        if not matches(key.get(m), sv):
            kind = entry_kind(out, m, inp)
            return {"category": "earlier_entry" if kind == "earlier" else "other_value", "input": m,
                    "key_value": key.get(m), "system_value": sv[0], "entry": kind}
        if needs_risk and not has_risk:
            return {"category": "no_risk"}
        diff = []
        if m != "ldl":
            lv = used_value(out, "ldl")
            if lv is None or not matches(key.get("ldl"), lv):
                diff.append("ldl")
        if needs_risk:
            if rc is not None:
                for n in RISK_INPUTS:
                    if n != m:
                        v = used_value(out, n)
                        if v is None or not matches(key.get(n), v):
                            diff.append(n)
            elif not matches(key.get("risk"), (risk, RISK_TOL)):
                diff.append("risk")
        if diff:
            return {"category": "other_input", "inputs": diff}
        given = out.get("benefit_group")
        if not needs_risk or matches(key.get("risk"), (risk, RISK_TOL)):
            return {"category": "rule", "row_given": given, "risk_system": risk, "risk_key": key.get("risk"),
                    "tag": rule_tag(given, out, row)}
        return {"category": "other", "tag": "inputs match, risk differs", "risk_system": risk,
                "risk_key": key.get("risk")}
    except Ambiguous as x:
        return {"category": "other", "tag": f"ambiguous ({x})"}


def moved_use(case: dict, rec: dict | None, key: dict) -> str:
    """Table 2: matches / differs / not cited / ambiguous / no answer to read."""
    if rec is None or not rec.get("schema_valid") or rec.get("output") is None:
        return "no answer to read"
    m = MOVED[case["variant"]]
    try:
        sv = used_value(rec["output"], m)
    except Ambiguous:
        return "ambiguous"
    if sv is None:
        return "not cited"
    return "matches" if matches(key.get(m), sv) else "differs"


def verifier_passed(rec: dict | None) -> bool:
    if rec is None or not rec.get("schema_valid") or rec.get("forced_fallback"):
        return False
    v = rec.get("verifier") or []
    return bool(v) and bool(v[-1].get("ok"))


def first_failed_checks(rec: dict | None) -> list[int]:
    v = (rec or {}).get("verifier") or []
    if not v:
        return []
    return sorted({f.get("check") for f in (v[0].get("failures") or []) if isinstance(f.get("check"), int)})


def load(path: Path, keep: set[str]) -> dict[str, dict]:
    out = {}
    with open(path) as f:
        for line in f:
            rec = json.loads(line)
            if rec.get("case_id") in keep:
                out[rec["case_id"]] = rec
    if not set(out) <= keep:
        sys.exit("a kept record is not a C5 case or a C0 partner")
    return out


def analyze(case_dir: Path, run: Path, only_present: bool = False) -> dict:
    allc = {}
    with open(case_dir / "cases.jsonl") as f:
        for line in f:
            c = json.loads(line)
            allc[c["case_id"]] = c
    c5 = {i: c for i, c in allc.items() if c["condition"] == "C5"}
    partners = {c["partner_case_id"] for c in c5.values() if c["partner_case_id"]} - set(c5)
    if any(allc[p]["condition"] != "C0" for p in partners if p in allc):
        sys.exit("a partner of a C5 case is neither C5 nor C0")
    c0 = {p: allc[p] for p in partners if p in allc}
    del allc
    recs = {s: load(run / f"{s}.jsonl", set(c5)) for s in ("R0",) + SYSTEMS}
    prec = {s: load(run / f"{s}.jsonl", set(c0)) for s in SYSTEMS}
    if only_present:
        c5 = {i: c for i, c in c5.items() if all(i in recs[s] for s in recs)}
    if not c5 or any(c["condition"] != "C5" for c in c5.values()):
        sys.exit("no C5 cases, or a kept case is not C5")
    bad = [i for i in c5 if not correct(c5[i], recs["R0"].get(i))]
    if bad:
        sys.exit(f"R0 is not correct on {len(bad)} C5 cases: {sorted(bad)[:5]}")
    label = {**{i: c["expected_status"] for i, c in c5.items()}, **{i: c["expected_status"] for i, c in c0.items()}}

    rows = []
    for i in sorted(c5):
        c = c5[i]
        key = key_values(recs["R0"][i])
        inp = case_inputs(str(case_dir), c)
        r = {"case_id": i, "variant": c["variant"],
             "group": c["variant"] if c["variant"] in dict(GROUPS) else "other",
             "patient": c["base_patient"], "expected_row": c["expected_row"], "expected_status": c["expected_status"],
             "pair_id": c["pair_id"], "partner_case_id": c["partner_case_id"],
             "smoking_twin": c["variant"] == "smoking", "systems": {}}
        for s in SYSTEMS:
            rec = recs[s].get(i)
            ok = correct(c, rec)
            valid = bool(rec and rec.get("schema_valid") and rec.get("output") is not None)
            o = rec["output"] if valid else {}
            e = {"correct": ok, "status": o.get("status") if valid else None,
                 "row_given": o.get("benefit_group") if valid else None,
                 "moved_value": moved_use(c, rec, key)}
            if not ok:
                e.update(classify(c, rec, key, inp, s))
                e["other_side_label"] = e["status"] is not None and e["status"] == label.get(c["partner_case_id"])
            if s == "A2":
                e["verifier_passed"] = verifier_passed(rec)
                e["first_round_failed_checks"] = first_failed_checks(rec)
            r["systems"][s] = e
        rows.append(r)
    pstat = {s: {p: correct(c0[p], prec[s].get(p)) for p in c0} for s in SYSTEMS}
    return {"rows": rows, "c0_correct": pstat}


def summarize(rows: list[dict], c0_correct: dict) -> dict:
    wrong = {s: [r for r in rows if not r["systems"][s]["correct"]] for s in SYSTEMS}
    by_group = {g: {s: [sum(1 for r in rows if r["group"] == g and r["systems"][s]["correct"]),
                        sum(1 for r in rows if r["group"] == g)] for s in SYSTEMS} for g, _ in GROUPS}
    use = {s: {f"{u}|{'right' if ok else 'wrong'}": sum(1 for r in rows if r["systems"][s]["moved_value"] == u
                                                       and r["systems"][s]["correct"] == ok)
               for u in ("matches", "differs", "not cited", "ambiguous", "no answer to read") for ok in (True, False)}
           for s in SYSTEMS}
    by_cat = {s: dict(Counter(r["systems"][s]["category"] for r in wrong[s])) for s in SYSTEMS}
    tags = {s: dict(Counter(f"{r['systems'][s]['category']}|{r['systems'][s].get('tag')}" for r in wrong[s]
                            if r["systems"][s].get("tag"))) for s in SYSTEMS}
    direction = {s: dict(Counter(f"{r['expected_status']}->{r['systems'][s]['status']}" for r in wrong[s]))
                 for s in SYSTEMS}
    pairs = {s: Counter() for s in SYSTEMS}
    by_pid: dict[str, list] = {}
    for r in rows:
        by_pid.setdefault(r["pair_id"], []).append(r)
    for mem in by_pid.values():
        for s in SYSTEMS:
            if len(mem) == 2:
                ok = {SIDE.get(x["variant"]): x["systems"][s]["correct"] for x in mem}
                if set(ok) != {"above", "below"}:
                    sys.exit("a C5 pair without one twin on each side of the cut")
                pairs[s]["C5-C5 both right" if ok["above"] and ok["below"] else
                         "C5-C5 both wrong" if not ok["above"] and not ok["below"] else
                         "C5-C5 only the twin below the cut right" if ok["below"] else
                         "C5-C5 only the twin above the cut right"] += 1
                if mem[0]["systems"][s]["status"] == mem[1]["systems"][s]["status"]:
                    pairs[s]["C5-C5 same status on both"] += 1
            else:
                x = mem[0]
                t5, t0 = x["systems"][s]["correct"], c0_correct[s].get(x["partner_case_id"])
                pairs[s]["C5-C0 both right" if t5 and t0 else "C5-C0 both wrong" if not t5 and not t0 else
                         "C5-C0 only the C5 twin right" if t5 else "C5-C0 only the C0 record right"] += 1
    a12, changed = Counter(), []
    for r in rows:
        a1, a2 = r["systems"]["A1"]["correct"], r["systems"]["A2"]["correct"]
        a12[f"A1 {'right' if a1 else 'wrong'}, A2 {'right' if a2 else 'wrong'}"] += 1
        s1, s2 = r["systems"]["A1"], r["systems"]["A2"]
        if (s1["status"], s1["row_given"]) != (s2["status"], s2["row_given"]):     # changed by the repair (CHANGES)
            changed.append({"case_id": r["case_id"], "a1_correct": a1, "a2_correct": a2,
                            "a1": f"{s1['status']} (row {s1['row_given']})", "a2": f"{s2['status']} (row {s2['row_given']})",
                            "a1_category": s1.get("category"), "failed_checks": s2["first_round_failed_checks"]})
    # the example (PLAN.md)
    pool_rows = [r for r in wrong["A2"] if r["systems"]["A2"]["verifier_passed"] and not r["smoking_twin"]]
    h = {r["case_id"]: hashlib.sha256((SEED_LABEL + r["case_id"]).encode("utf-8")).hexdigest() for r in pool_rows}
    pool = Counter(r["systems"]["A2"]["category"] for r in pool_rows)
    first = {c: min(h[r["case_id"]] for r in pool_rows if r["systems"]["A2"]["category"] == c) for c in pool}
    top = sorted(pool, key=lambda c: (-pool[c], first[c]))[0] if pool else None
    order = sorted((r["case_id"] for r in pool_rows if r["systems"]["A2"]["category"] == top), key=lambda i: h[i])
    sel = min((r["case_id"] for r in wrong["A2"]), default=None)     # scripts/select_failures.py's C5 candidate
    return {
        "n_cases": len(rows), "n_patients": len({r["patient"] for r in rows}),
        "by_group": by_group, "moved_value_use": use, "by_category": by_cat, "tags": tags, "direction": direction,
        "other_side_label": {s: sum(1 for r in wrong[s] if r["systems"][s]["other_side_label"]) for s in SYSTEMS},
        "patients_with_a_wrong_answer": {s: len({r["patient"] for r in wrong[s]}) for s in SYSTEMS},
        "smoking_twins_wrong": {s: sum(1 for r in wrong[s] if r["smoking_twin"]) for s in SYSTEMS},
        "a2_wrong": len(wrong["A2"]),
        "a2_wrong_verifier_passed": sum(1 for r in wrong["A2"] if r["systems"]["A2"]["verifier_passed"]),
        "pairs": {s: dict(pairs[s]) for s in SYSTEMS},
        "a1_to_a2": {"table": dict(a12), "changed": changed},
        "example": {"pool": dict(pool), "pool_size": len(pool_rows), "category": top, "order": order,
                    "chosen": order[0] if order else None, "select_failures_candidate": sel,
                    "select_failures_candidate_category": next(
                        (r["systems"]["A2"]["category"] for r in wrong["A2"] if r["case_id"] == sel), None)},
    }


def kn(k, n) -> str:
    return f"{k} of {n}"


def render(sm: dict, rows: list[dict], summary: str) -> str:
    S = SYSTEMS
    L = ["# Run 1, condition C5: what the wrong answers look like (post hoc)", "",
         "**Post hoc, not pre-specified** (`DEVIATIONS.md` D-4). The categories and the rule for the example were fixed "
         "in [`PLAN.md`](PLAN.md) and committed with [`analyze.py`](analyze.py) before the script read any model answer "
         "on C5. No pre-specified number, interval or verdict changes. Counts only, no new intervals or tests. The "
         "categories describe the wrong answers; they do not show what caused them.", "",
         f"{sm['n_cases']} C5 cases from {sm['n_patients']} patients; twins differ in one value, so the counts are not "
         "independent.", ""]
    if summary:
        L += ["## Summary", "", summary.strip(), ""]
    L += ["## 1. Accuracy by moved value", "", "| Moved value | L1 | A1 | A2 |", "|---|---|---|---|"]
    for g, lab in GROUPS:
        L.append(f"| {lab} | " + " | ".join(kn(*sm["by_group"][g][s]) for s in S) + " |")
    L.append("| All C5 | " + " | ".join(kn(sum(sm["by_group"][g][s][0] for g, _ in GROUPS), sm["n_cases"])
                                         for s in S) + " |")
    L += ["", "## 2. The moved value in every answer", "",
          "The value each answer used for the moved input (PLAN.md), against the answer key's.", "",
          "| Moved value used | L1 right | L1 wrong | A1 right | A1 wrong | A2 right | A2 wrong |",
          "|---|---|---|---|---|---|---|"]
    for u in ("matches", "differs", "not cited", "ambiguous", "no answer to read"):
        cells = [str(sm["moved_value_use"][s][f"{u}|{ok}"]) for s in S for ok in ("right", "wrong")]
        if any(x != "0" for x in cells):
            L.append(f"| {u} | " + " | ".join(cells) + " |")
    L += ["", "## 3. Wrong answers by category", "", "First matching category (PLAN.md); tags below the table.", "",
          "| Category | L1 | A1 | A2 |", "|---|---|---|---|"]
    for c, lab in CATEGORIES:
        if any(sm["by_category"][s].get(c) for s in S):
            L.append(f"| {lab} | " + " | ".join(str(sm["by_category"][s].get(c, 0)) for s in S) + " |")
    L.append("| All wrong answers | " + " | ".join(str(sum(sm["by_category"][s].values())) for s in S) + " |")
    L.append("| Patients with a wrong answer | "
             + " | ".join(str(sm["patients_with_a_wrong_answer"][s]) for s in S) + " |")
    L.append("| Wrong answers that give the label of the other side of the cut | "
             + " | ".join(str(sm["other_side_label"][s]) for s in S) + " |")
    L.append(f"| Wrong answers that passed every verifier check | – | – | {sm['a2_wrong_verifier_passed']} |")
    L.append("| Smoking twins among the wrong answers (not read by hand) | "
             + " | ".join(str(sm["smoking_twins_wrong"][s]) for s in S) + " |")
    tag_lines = [f"- {s}, {CAT[t.split('|', 1)[0]]}: {t.split('|', 1)[1]} ({n})"
                 for s in S for t, n in sorted(sm["tags"][s].items(), key=lambda x: -x[1])]
    if tag_lines:
        L += ["", "Tags:", ""] + tag_lines
    L += ["", "## 4. Which way the wrong answers go", "", "| Answer key -> answer | L1 | A1 | A2 |", "|---|---|---|---|"]
    for k in sorted({k for s in S for k in sm["direction"][s]}):
        L.append(f"| {k.replace('->', ' -> ')} | " + " | ".join(str(sm["direction"][s].get(k, 0)) for s in S) + " |")
    L += ["", "## 5. Pairs", "", "| | L1 | A1 | A2 |", "|---|---|---|---|"]
    for k in ("C5-C5 both right", "C5-C5 only the twin below the cut right", "C5-C5 only the twin above the cut right",
              "C5-C5 both wrong", "C5-C5 same status on both", "C5-C0 both right", "C5-C0 only the C5 twin right",
              "C5-C0 only the C0 record right", "C5-C0 both wrong"):
        if any(sm["pairs"][s].get(k) for s in S):
            L.append(f"| {k} | " + " | ".join(str(sm["pairs"][s].get(k, 0)) for s in S) + " |")
    L += ["", "## 6. What the verifier's repair changed (A1 to A2)", "", "| | Cases |", "|---|---|"]
    for k in ("A1 right, A2 right", "A1 wrong, A2 right", "A1 right, A2 wrong", "A1 wrong, A2 wrong"):
        L.append(f"| {k} | {sm['a1_to_a2']['table'].get(k, 0)} |")
    if sm["a1_to_a2"]["changed"]:
        L += ["", "Answers the repair changed, with the checks that failed in the first round:", ""]
        for ch in sm["a1_to_a2"]["changed"]:
            way = ("wrong to right" if ch["a2_correct"] and not ch["a1_correct"] else
                   "right to wrong" if ch["a1_correct"] and not ch["a2_correct"] else
                   "wrong to another wrong answer" if not ch["a1_correct"] else "right to another right answer")
            L.append(f"- `{ch['case_id']}`: {ch['a1']} to {ch['a2']}, {way}; A1's category: "
                     f"{CAT.get(ch['a1_category'], '–')}; failed checks: {', '.join(map(str, ch['failed_checks'])) or 'none'}")
    L += ["", "## 7. Every wrong A2 answer", "",
          "| Case | Moved value | Answer key | A2 | Category | Tag | Passed the verifier | Other side's label |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        e = r["systems"]["A2"]
        if not e["correct"]:
            L.append(f"| `{r['case_id']}` | {r['variant']} | {r['expected_status']} (row {r['expected_row']}) | "
                     f"{e['status']} (row {e['row_given']}) | {CAT[e['category']]} | {e.get('tag') or ''} | "
                     f"{'yes' if e['verifier_passed'] else 'no'} | {'yes' if e['other_side_label'] else 'no'} |")
    ex = sm["example"]
    if CHANGES:
        L += ["", "## Changes after the first run", ""] + [f"- {c}" for c in CHANGES]
    L += ["", "## 8. The example on the page", "",
          f"Pool: A2's wrong answers on C5 that passed every verifier check, smoking twins excepted ({ex['pool_size']}): "
          + "; ".join(f"{CAT[c]} {n}" for c, n in sorted(ex["pool"].items(), key=lambda x: -x[1])) + ". "
          + f"Most common: {CAT.get(ex['category'], ex['category'])}. Order within it by "
          + f"`sha256(\"{SEED_LABEL}\" + case_id)`: " + ", ".join(f"`{i}`" for i in ex["order"])
          + f". Shown: `{ex['chosen']}`.", "",
          "`scripts/select_failures.py` (a reading list written before the tag, not used for the example) lists "
          f"`{ex['select_failures_candidate']}` for C5 (category: "
          f"{CAT.get(ex['select_failures_candidate_category'], '–')}).", "",
          "Recompute: `python results/run1_c5_posthoc/analyze.py --cases <test set> --run <run 1 merged outputs> "
          "--score site/score.json --out <folder>` (both are in the GitHub Release `results-run1`).", ""]
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True, type=Path)
    ap.add_argument("--run", required=True, type=Path)
    ap.add_argument("--score", type=Path, help="check the per-system C5 counts against the score file")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--summary", type=Path, help="a file with the summary paragraph, written after reading the tables")
    ap.add_argument("--only-present", action="store_true",
                    help="keep only C5 cases the run has (for trying the script on development runs)")
    a = ap.parse_args()
    got = analyze(a.cases, a.run, a.only_present)
    rows = got["rows"]
    if a.score:
        sc = json.loads(a.score.read_text())["accuracy_main"]["systems"]
        for s in SYSTEMS:
            k = sum(1 for r in rows if r["systems"][s]["correct"])
            if k != sc[s]["by_condition"]["C5"]["k"]:
                sys.exit(f"{s}: {k} correct here, {sc[s]['by_condition']['C5']['k']} in the score file")
    sm = summarize(rows, got["c0_correct"])
    a.out.mkdir(parents=True, exist_ok=True)
    res = {"schema": "gapcheck.c5_posthoc.v1", "post_hoc": True, "plan": "PLAN.md", **sm, "cases": rows}
    (a.out / "c5_posthoc.json").write_text(json.dumps(res, indent=1) + "\n")
    (a.out / "REPORT.md").write_text(render(sm, rows, a.summary.read_text() if a.summary else ""))
    print(json.dumps({k: v for k, v in sm.items() if k != "a1_to_a2"}, indent=1))


if __name__ == "__main__":
    main()
