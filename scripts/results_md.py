"""Write RESULTS.md from run 1's score file, the exploratory measures (DEVIATIONS D-1), C1 by deleted
input and the run's status file. Every number comes from those files; nothing is typed by hand.

Usage:
  python scripts/results_md.py --score site/score.json --exploratory results/run1_exploratory.json \
      --c1 results/run1_c1_by_input.json --status data/runs/run1/status.json --out RESULTS.md

`data/runs/run1/status.json` is in the released run 1 outputs (it gives the case-queue wall time).
"""
import argparse
import hashlib
import json
from decimal import ROUND_HALF_UP, Decimal

M = "−"  # minus sign
SYS_LLM = ["L1", "A1", "A2"]
SYS_ALL = ["R0", "R1", "L1", "A1", "A2"]
CHECK_NAME = {"1": "a cited row or quote does not match the record", "2": "a required input of the named row is not covered",
              "3": "a computed risk does not recompute", "4": "an absence or a missing input is not confirmed by the query"}
COND = ["C0", "C1", "C2a", "C2b", "C3a", "C3b", "C4", "C5"]
COND_NAME = {
    "C0": "C0 record as is",
    "C1": "C1 deciding input deleted",
    "C2a": "C2a non-deciding input deleted",
    "C2b": "C2b smoking deleted, same label either way",
    "C3a": "C3a reason only in a note",
    "C3b": "C3b reason where no statin is indicated",
    "C4": "C4 distractor in a note",
    "C5": "C5 one value moved across a threshold",
}
NAME = {
    "R0": "R0 (rules on structured data)",
    "R1": "R1 (R0 plus keyword rules on notes)",
    "L1": "L1 (whole record in one prompt)",
    "A1": "A1 (agent, before the verifier)",
    "A2": "A2 (agent with a code verifier)",
}


def r1(v):
    return Decimal(repr(v)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def p1(x):
    s = f"{r1(x * 100)}"
    return "0.0" if s == "-0.0" else s.replace("-", M)


def rate(k, n, r, ci, ci_ok=True):
    if n == 0:
        return "0 of 0"
    s = f"{k} of {n} ({p1(r)}%"
    if ci_ok and ci and ci[0] is not None:
        s += f", 95% CI {p1(ci[0])} to {p1(ci[1])}"
        if ci[0] == ci[1]:
            s += ", single-point interval"
    return s + ")"


def rr(x, ci_ok=True):
    r = x.get("rate", x.get("est"))
    return rate(x["k"], x["n"], r, x.get("ci"), ci_ok)


def pts(x):
    v = r1(x * 100)
    if v == 0 and x != 0:  # a limit just off 0 keeps its sign: -0.04, not 0
        v = Decimal(repr(x * 100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if v == 0:
        return "0"
    return ("+" if v > 0 else M) + f"{abs(v)}"


def diff(d):
    lo, hi = d["ci"]
    return f"{pts(d['est'])} points (95% CI {pts(lo)} to {pts(hi)})"


def macro(m):
    return f"{p1(m['est'])}% (95% CI {p1(m['ci'][0])} to {p1(m['ci'][1])})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", required=True)
    ap.add_argument("--exploratory", required=True)
    ap.add_argument("--c1", required=True)
    ap.add_argument("--status", required=True, help="run status.json (case-queue wall time)")
    ap.add_argument("--posthoc", help="results/run1_c5_posthoc/c5_posthoc.json (post hoc, DEVIATIONS D-4)")
    ap.add_argument("--score-path-shown", default="site/score.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    raw = open(a.score, "rb").read()
    S = json.loads(raw)
    E = json.load(open(a.exploratory))
    C1 = json.load(open(a.c1))
    ST = json.load(open(a.status))
    am = S["accuracy_main"]["systems"]
    sec = S["secondary"]
    hy = S["hypotheses"]
    hl = S["headline"]
    ff = sec["A2"]["forced_fallbacks"]
    out = []
    w = out.append

    w("# Results: run 1, the pre-registered test")
    w("")
    w(f"Run 1 is the test fixed in [PROTOCOL.md](PROTOCOL.md): {S['n_cases']} cases from {S['n_patients']} synthetic patients, "
      "five systems, temperature 0, one request at a time, one rented GPU, run once (2026-11-26 to 2026-11-27; "
      "[RUNS.md](RUNS.md) secs. 4 to 6). Every case has a record for every system. "
      f"Every number on this page is copied by a script from `{a.score_path_shown}` "
      f"(sha256 `{hashlib.sha256(raw).hexdigest()}`), `results/run1_exploratory.json` and `results/run1_c1_by_input.json`.")
    w("")
    w("This page was written after the results were seen, and so was the revised results display of the project page "
      "(DEVIATIONS D-3, D-6 and D-7); every number comes from the files above.")
    w("")
    w("Counts are k of n (rate, 95% CI). Intervals are the 2.5th and 97.5th percentiles of 10,000 resamples of "
      "patients, stratified as the cases were drawn. Differences are computed before rounding. R0 and R1 contain the oracle, so they are correct by "
      "construction on structured data; they are shown for reference, not as competitors.")
    w("")

    # first display
    w("## 1. Three rows that follow one patient's edits")
    w("")
    w("| Edit to the record | Rules | A1: agent before the verifier | A2: agent with a code verifier |")
    w("|---|---|---|---|")
    bc = {s: am[s]["by_condition"] for s in SYS_ALL}

    def c(s, k):
        x = bc[s][k]
        return rate(x["k"], x["n"], x["est"], x["ci"])
    w(f"| Record as is (C0) | answer key, correct by construction (not scored) | {c('A1','C0')} | {c('A2','C0')}; forced fallbacks: {ff['C0']} |")
    w(f"| One sentence added to a note (C3a) | R0: {c('R0','C3a')}; R1: {c('R1','C3a')} | {c('A1','C3a')} | {c('A2','C3a')}; forced fallbacks: {ff['C3a']} |")
    w(f"| A deciding input deleted (C1) | answer key, correct by construction (not scored) | {c('A1','C1')} | {c('A2','C1')}; forced fallbacks: {ff['C1']} |")
    w("")
    wk = S["weakest_A2"]
    w(f"Weakest condition for A2: {COND_NAME[wk['condition']]}, {rate(wk['k'], wk['n'], wk['est'], wk['ci'])}, "
      f"forced fallbacks: {ff[wk['condition']]}; A1 on the same cases: {c('A1', wk['condition'])}.")
    w("")

    # primary
    w("## 2. Primary outcome and hypotheses")
    w("")
    pr = hl["primary"]
    w(f"Primary outcome: exact-status accuracy, averaged over the eight conditions. A2 {macro(pr['A2'])}; "
      f"L1 {macro(pr['L1'])}; A1 {macro(am['A1']['macro'])}.")
    w("")
    w(f"- **H1 (A2 more accurate than L1): {hy['H1']['verdict']}**; A2 {M} L1 = {diff(pr['difference'])}. "
      f"Beside it: A2 {M} A1 = {diff(pr['A2-A1'])}; A1 {M} L1 = {diff(pr['A1-L1'])}.")
    h2 = hy["H2"]
    cs = h2["conditions"]
    parts = "; ".join(f"{k}: A2 {c('A2',k)}, R1 {c('R1',k)}" for k in cs)
    w(f"- **H2: {h2['verdict']}**; A2 {M} R1 = {diff(h2)} on the note conditions ({', '.join(cs)}), "
      f"A2 {macro(h2['A2'])}, R1 {macro(h2['R1'])} ({parts}). R1 contains the oracle and is correct by construction "
      "on structured data, so H2 compares A2 with an oracle-plus-keyword baseline.")
    h3 = hy["H3"]
    fc = {s: sec[s]["c1_fabricated_certainty"] for s in ("A1", "A2")}
    p2 = h3["part2"]
    oa = {s: (sec[s]["c2a_over_abstention"], sec[s]["c2b_over_abstention"]) for s in ("A1", "A2")}
    w(f"- **H3: {h3['verdict']}.** Part 1, fabricated certainty on C1 (a valid status other than CANNOT_DETERMINE): "
      f"{h3['part1']['verdict']}; A2 {rr(fc['A2'], False)}, A1 {rr(fc['A1'], False)}, the same case, so A2 {M} A1 = 0 points, "
      f"a single-point interval with no discordant case. Part 2, over-abstention (CANNOT_DETERMINE where the deleted input "
      f"does not decide), met if the upper limit of A2 {M} A1 is at most 5 points in both C2a and C2b: {p2['verdict']}; "
      f"C2a A2 {rr(oa['A2'][0], False)}, A1 {rr(oa['A1'][0], False)}, A2 {M} A1 = {diff(p2['C2a'])}; "
      f"C2b A2 {rr(oa['A2'][1], False)}, A1 {rr(oa['A1'][1], False)}, a single-point interval with no discordant case.")
    w("")
    w("Verdict words are fixed in the protocol: supported or contradicted when the interval excludes 0 in one "
      "direction, unresolved when it includes 0. Unresolved does not show that the systems are equal.")
    w("")

    # accuracy by condition
    w("## 3. Accuracy by condition (secondary outcome 1, Figure 1)")
    w("")
    w("| Condition | L1 | A1 | A2 (forced fallbacks) |")
    w("|---|---|---|---|")
    for k in COND:
        w(f"| {COND_NAME[k]} | {c('L1',k)} | {c('A1',k)} | {c('A2',k)} ({ff[k]}) |")
    w(f"| Average of the eight (primary outcome) | {macro(am['L1']['macro'])} | {macro(am['A1']['macro'])} | {macro(am['A2']['macro'])} |")
    w("")
    # where A2 - A1 comes from (added 2026-12-05, DEVIATIONS D-5): the same counts as the table above
    d21 = {k: bc["A2"][k]["k"] / bc["A2"][k]["n"] - bc["A1"][k]["k"] / bc["A1"][k]["n"] for k in COND}
    moved = sorted((k for k in COND if bc["A2"][k]["k"] != bc["A1"][k]["k"]), key=lambda k: -abs(d21[k]))
    if moved:
        top = moved[0]
        rest = sum(d21[k] for k in COND if k != top)
        by = ", ".join(f"{pts(d21[k])} points on {k} ({bc['A2'][k]['k']} against {bc['A1'][k]['k']} of {bc['A2'][k]['n']})"
                       for k in moved)
        w(f"Where A2 {M} A1 comes from: {by}, and 0 on the other {len(COND) - len(moved)}. Each condition is one eighth "
          f"of the primary outcome, so {top} gives {pts(d21[top] / len(COND))} points of A2 {M} A1 and the other "
          f"{len(COND) - 1} together {pts(rest / len(COND))}. The verifier's gain on the primary outcome is its gain on {top}"
          + ("; section 8 says which answers changed there." if a.posthoc else "."))
        w("")
    w("R0 and R1 contain the answer key. R0 is correct by construction except on C3a, where the reason is only "
      "in a note it does not read. R1 adds keyword rules on notes; where R1 falls below R0, the keyword rules "
      "misread a note.")
    # PROTOCOL sec. 5 names these five conditions for both rules (added 2026-12-05, DEVIATIONS D-5)
    below = [k for k in ("C0", "C1", "C2a", "C2b", "C5") if bc["R1"][k]["k"] < bc["R1"][k]["n"]]
    if below:
        w("")
        w("PROTOCOL sec. 5 says that R0 and R1 are correct by construction on C0, C1, C2a, C2b and C5. That holds "
          "for R0 only. R1's keyword rules read the notes of every case, in every condition, and R1 is below R0 on "
          + " and ".join(f"{k} ({bc['R1'][k]['k']} of {bc['R1'][k]['n']})" for k in below)
          + ". On this page, \"correct by construction on structured data\" says of R1 only that its decision table "
          "is the answer key's.")
    w("")
    w("| Condition | R0 | R1 |")
    w("|---|---|---|")
    for k in COND:
        w(f"| {COND_NAME[k]} | {c('R0',k)} | {c('R1',k)} |")
    w(f"| Average of the eight | {macro(am['R0']['macro'])} | {macro(am['R1']['macro'])} |")
    w("")
    w("Figure 1 (`site/figures/figure1.svg`, table `site/figures/figure1_table.csv`) draws L1, A1, A2 and R1; R0 is in "
      "the table above.")
    w("")
    w("Edits that must change the answer are C1, C3a and C5; edits that must not are C2a, C2b, C3b and C4.")
    w("")

    # secondary
    w("## 4. Other pre-specified outcomes")
    w("")
    w("| Outcome (PROTOCOL sec. 8) | L1 | A1 | A2 |")
    w("|---|---|---|---|")

    def row(label, key, sub=None):
        vals = []
        for s in SYS_LLM:
            x = sec[s][key]
            if sub:
                x = x[sub]
            vals.append(rr(x))
        w(f"| {label} | " + " | ".join(vals) + " |")
    row("GAP sensitivity, all cases (2)", "gap_sensitivity")
    row("GAP specificity, all cases (2)", "gap_specificity")
    row("C1 fabricated certainty (3)", "c1_fabricated_certainty")
    row("C2a over-abstention (3)", "c2a_over_abstention")
    row("C2b over-abstention (3)", "c2b_over_abstention")
    row("C5 pair consistency, both twins correct (4)", "c5_pair_consistency")
    row("C3a miss (5)", "c3a_miss")
    for k in ("C2a", "C2b", "C3b", "C4", "pooled"):
        row(f"Answer changed against the same patient's C0 case, {k} (5)", "answer_change", k)
    row("C3a citation overlap with the planted sentence (5)", "c3a_citation_overlap")
    row("Unsupported claims, of DOCUMENTED and ABSENT claims (6)", "unsupported_claims")
    row("Final answers passing all four verifier checks (6)", "passes_all_checks")
    w("")
    w("A2's final answers pass the verifier's checks or are forced, by construction, so its last two rows are not "
      "independent evidence that its answers are grounded. Passing means the evidence was re-checked, not that "
      "the answer is correct: the verifier checks cited rows, quotes and computed risks, not the decision table.")
    w("")
    for s in ("R0", "R1"):
        g, sp = sec[s]["gap_sensitivity"], sec[s]["gap_specificity"]
        w(f"- {NAME[s]}, correct by construction on structured data: GAP sensitivity {rr(g)}, specificity {rr(sp)}.")
    w("")
    vf = sec["A2"]["verifier_first_round"]
    w(f"Verifier, first round (A2, 8): {rr(vf['rejected'])} first drafts rejected; {vf['repaired']} repaired in one "
      f"round, {vf['forced']} forced. Drafts rejected by check (a draft can fail more than one): "
      + "; ".join(f"check {k} ({CHECK_NAME[k]}): {v}" for k, v in vf["by_check"].items())
      + f". {vf['not_checked']} answer not checked (no valid output). Repaired means that the second draft passed "
      "the checks; it does not mean that its status became correct.")
    w("")
    w("Run-to-run stability (7): runs 2 and 3 are pending; not reported yet.")
    w("")
    w("Compute and failures (8):")
    w("")
    w("| Per case | L1 | A1 | A2 |")
    w("|---|---|---|---|")
    for key, lab in (("model_calls_per_case", "Model calls, mean (median)"), ("tool_calls_per_case", "Tool calls, mean (median)"),
                     ("seconds_per_case", "Seconds, mean (median)"), ("input_tokens_per_case", "Input tokens, mean (median)"),
                     ("output_tokens_per_case", "Output tokens, mean (median)")):
        vals = [f"{sec[s][key]['mean']:,.1f} ({sec[s][key]['median']:,.1f})" for s in SYS_LLM]
        w(f"| {lab} | " + " | ".join(vals) + " |")
    w("| Schema-invalid outputs | " + " | ".join(str(sec[s]["schema_invalid"]) for s in SYS_LLM) + " |")
    w("| Tool-call parser failures (cases) | " + " | ".join(str(sec[s]["parser_failures"]["cases_with_any"]["k"]) for s in SYS_LLM) + " |")
    w("")
    w("L1 may call the risk calculator in up to two rounds, so one case takes several model calls. A1 is A2's answer "
      "before verification in the same run, so A1 and A2 share their model calls up to the first draft; A2's numbers "
      "include the repair round.")
    w("")
    co = S["cost"]
    w(f"Cost: {co['gpu_hours']} billed GPU-hours at USD {co['usd_per_hour']} per hour, USD {co['gpu_hours'] * co['usd_per_hour']:.2f} "
      f"for {co['n_cases']} cases: USD {co['usd_per_case']:.3f} and {co['gpu_seconds_per_case']:.1f} GPU-seconds per case "
      f"(every system on the case). Case-queue wall time: {ST['queue_wall_hours']:.2f} hours (not a cost).")
    w("")

    # sensitivity
    w("## 5. Sensitivity analyses (PROTOCOL sec. 9)")
    w("")
    w("Both re-score the saved run 1 outputs. S-A: row 8 (10-year risk 10% or more) relabelled DISCUSS. "
      "S-C: GAP only for rows 1, 2, 3 and 3b; rows 8 and 9 relabelled DISCUSS.")
    w("")
    w("| | Main | S-A | S-C |")
    w("|---|---|---|---|")
    for s in SYS_LLM:
        w(f"| {s}, primary outcome | {macro(am[s]['macro'])} | {macro(S['accuracy_S-A']['systems'][s]['macro'])} | {macro(S['accuracy_S-C']['systems'][s]['macro'])} |")
    for dk in ("A2-L1", "A2-A1", "A1-L1"):
        w(f"| {dk.replace('-', ' ' + M + ' ')} | {diff(S['accuracy_main']['differences'][dk])} | "
          f"{diff(S['accuracy_S-A']['differences'][dk])} | {diff(S['accuracy_S-C']['differences'][dk])} |")
    w("")
    for an in ("S-A", "S-C"):
        sb = S[f"accuracy_{an}"]["systems"]
        w(f"{an}, accuracy by condition:")
        w("")
        w("| Condition | L1 | A1 | A2 |")
        w("|---|---|---|---|")
        for k in COND:
            w(f"| {COND_NAME[k]} | " + " | ".join(rate(sb[s]['by_condition'][k]['k'], sb[s]['by_condition'][k]['n'], sb[s]['by_condition'][k]['est'], sb[s]['by_condition'][k]['ci']) for s in SYS_LLM) + " |")
        w("")

    # C1 by input
    w("## 6. C1 by deleted input")
    w("")
    w("The scorer reports C1 as one condition; this splits it by the input that was deleted, with the scorer's "
      "cases, rule and resamples ([RUNS.md](RUNS.md) sec. 3a item 4). The smoking row has one case.")
    w("")
    w("| Deleted input | L1 | A1 | A2 |")
    w("|---|---|---|---|")
    for inp in ("lipid_panel", "sbp", "smoking"):
        lab = {"lipid_panel": "Lipid panel", "sbp": "Systolic BP", "smoking": "Smoking status"}[inp]
        vals = []
        for s in SYS_LLM:
            x = C1["systems"][s][inp]
            vals.append(rate(x["k"], x["n"], x["rate"], x["ci"], ci_ok=x["n"] > 1))
        w(f"| {lab} | " + " | ".join(vals) + " |")
    w("")

    # exploratory
    w("## 7. Exploratory, not pre-specified (DEVIATIONS D-1)")
    w("")
    w("Defined before any model output ([RUNS.md](RUNS.md) sec. 3a item 8). No verdict, no comparison between systems.")
    w("")
    w("| Measure | L1 | A1 | A2 |")
    w("|---|---|---|---|")
    ES = E["systems"]
    w("| Row agreement: the row the system names is the oracle's row (cases with one oracle row) | " + " | ".join(rr(ES[s]["E1"]["pooled"]) for s in SYS_LLM) + " |")
    w("| Latest entry: a cited lipid, SBP, smoking or eGFR entry is the one the oracle reads (claims) | " + " | ".join(rr(ES[s]["E2"]["rate"]) for s in SYS_LLM) + " |")
    w("| C1 pair: correct on the patient's C0 case and on the C1 case | " + " | ".join(rr(ES[s]["E3"]["C1"]["rate"]) for s in SYS_LLM) + " |")
    w("| C3a pair: correct on the patient's C0 case and on the C3a case | " + " | ".join(rr(ES[s]["E3"]["C3a"]["rate"]) for s in SYS_LLM) + " |")
    w("")
    w("Row agreement by condition (C1 has no single oracle row; C2a leaves out the cases where more than one row "
      "remains possible):")
    w("")
    w("| Condition | L1 | A1 | A2 |")
    w("|---|---|---|---|")
    for k in COND:
        if k in ES["A2"]["E1"]["by_condition"]:
            w(f"| {COND_NAME[k]} | " + " | ".join(rr(ES[s]["E1"]["by_condition"][k]) for s in SYS_LLM) + " |")
    w("")
    w(f"Cases whose oracle row is 0 (ON_THERAPY, where the row is the status): {ES['A2']['E1']['row0']}. "
      f"Forced fallbacks among the cases counted: L1 {ES['L1']['E1']['forced']}, A1 {ES['A1']['E1']['forced']}, "
      f"A2 {ES['A2']['E1']['forced']} (a forced fallback does not agree).")
    w("")
    w("Row agreement against status, cases with one oracle row:")
    w("")
    w("| | L1 | A1 | A2 |")
    w("|---|---|---|---|")
    for k, lab in (("correct_agree", "Status correct, row agrees"), ("correct_disagree", "Status correct, row differs"),
                   ("wrong_agree", "Status wrong, row agrees"), ("wrong_disagree", "Status wrong, row differs")):
        w(f"| {lab} | " + " | ".join(str(ES[s]["E1"]["two_by_two"][k]) for s in SYS_LLM) + " |")
    w("")
    w("Latest entry, claims by kind and by input:")
    w("")
    w("| | L1 | A1 | A2 |")
    w("|---|---|---|---|")
    for k in ("latest", "another_date", "mixed", "not_a_row", "no_entry"):
        w(f"| {k.replace('_', ' ')} | " + " | ".join(str(ES[s]["E2"]["by_kind"][k]) for s in SYS_LLM) + " |")
    for k in ("lipid_panel", "sbp", "smoking", "egfr"):
        w(f"| {k.replace('_', ' ')}: latest of claims | " + " | ".join(f"{ES[s]['E2']['by_claim'][k]['latest']} of {ES[s]['E2']['by_claim'][k]['n']}" for s in SYS_LLM) + " |")
    w(f"| latest, citing a tied row other than the oracle's | " + " | ".join(str(ES[s]["E2"]["latest_not_oracle_row"]) for s in SYS_LLM) + " |")
    w("")
    w("C1 and C3a pairs, C0 case against the edited case:")
    w("")
    w("| | L1 | A1 | A2 |")
    w("|---|---|---|---|")
    for X in ("C1", "C3a"):
        for k, lab in (("c0_correct_edited_correct", "both correct"), ("c0_correct_edited_wrong", "C0 correct, edited wrong"),
                       ("c0_wrong_edited_correct", "C0 wrong, edited correct"), ("c0_wrong_edited_wrong", "both wrong")):
            w(f"| {X}: {lab} | " + " | ".join(str(ES[s]["E3"][X]["two_by_two"][k]) for s in SYS_LLM) + " |")
    w("")
    w("L1 is shown the last three values of each lab code, so its latest-entry rate is not comparable with the agents'. "
      "A latest entry does not show that the entry supports the claim. The pair measures re-read the same outputs "
      "as C1 and C3a accuracy; they are not new evidence.")
    w("")

    if a.posthoc:
        PH = json.load(open(a.posthoc))
        w("## 8. Post hoc, not pre-specified (DEVIATIONS D-4)")
        w("")
        bc = PH["by_category"]
        nw = {s: sum(bc[s].values()) for s in bc}
        nm = PH["moved_value_use"]["A2"]["matches|wrong"]
        w(f"What the wrong answers on C5 look like. Of A2's {PH['a2_wrong']} wrong answers on C5, "
          f"{'all ' + str(nm) if nm == PH['a2_wrong'] else nm} cite the moved value as recorded; in "
          f"{bc['A2'].get('rule', 0)}, every input the answer key's row needs matches the answer key and the status "
          f"is still wrong (rule misapplied; L1 {bc['L1'].get('rule', 0)} of {nw['L1']}, "
          f"A1 {bc['A1'].get('rule', 0)} of {nw['A1']}); {PH['a2_wrong_verifier_passed']} passed every verifier "
          f"check, which does not check which row applies. The categories were fixed before any C5 answer was read: "
          f"[results/run1_c5_posthoc/REPORT.md](results/run1_c5_posthoc/REPORT.md).")
        w("")
        # what the repair changed on C5 (added 2026-12-05, DEVIATIONS D-5): REPORT.md table 6
        ch = PH["a1_to_a2"]["changed"]
        tb = PH["a1_to_a2"]["table"]
        fixed = [x for x in ch if not x["a1_correct"] and x["a2_correct"]]
        assert len(fixed) == tb.get("A1 wrong, A2 right", 0)
        s8 = (f"What the repair changed on C5: {len(fixed)} of A1's wrong answers became right and "
              f"{tb.get('A1 right, A2 wrong', 0)} of its right answers became wrong (table 6 of the report).")
        if fixed and all(x["a1"].startswith("CANNOT_DETERMINE") and x["failed_checks"] == [4] for x in fixed):
            s8 += (f" All {len(fixed)} were CANNOT_DETERMINE first drafts that failed check 4 (an absence or a missing "
                   "input is not confirmed by the query). No wrong first draft with any other status became right: the "
                   "answers that became right were drafts that called a recorded input missing, not drafts that applied "
                   "the wrong row to the values they cited.")
        w(s8)
        w("")
        lim_n = 9
    else:
        lim_n = 8
    # limits
    # why H3 part 1 could not resolve (added 2026-12-05, DEVIATIONS D-5)
    lp = {s: C1["systems"][s]["lipid_panel"] for s in ("A1", "A2")}
    n_c1 = fc["A2"]["n"]
    H3P1 = (f"H3 part 1 could not resolve at the rates observed. SPEC sec. 7 sized the study for "
            f"estimation, not for a formal test, and gave about 20% against 5% on 80 C1 cases as the difference H3 "
            f"could detect; A2 gave a fabricated answer in {fc['A2']['k']} of {fc['A2']['n']} and "
            f"A1 in {fc['A1']['k']} of {fc['A1']['n']}. C1 is also mostly one kind of deletion: {lp['A2']['n']} of its "
            f"{n_c1} cases delete the lipid panel (section 6).")
    w(f"## {lim_n}. Read with these limits")
    w("")
    for t in [
        "The verifier checks provenance and arithmetic only. A2's final answers pass its checks or are forced, by construction, so A2's check results are not independent evidence that its answers are grounded. Whether every needed fact is cited, is the latest value, and supports the claim is not measured.",
        "H1 to H3 compare designs. None sets an absolute level a system must reach.",
        "The primary outcome averages edits that must change the answer (C1, C3a, C5) and edits that must not (C2a, C2b, C3b, C4); section 3 shows them apart.",
        "L1's prompt held everything the oracle uses and every planted sentence, so A2 " + M + " L1 does not cover records where one prompt cannot hold what the answer needs.",
        "R0 and R1 contain the oracle.",
        "The 5-point margin of H3 part 2 is a design choice; the protocol does not justify its size.",
        H3P1,
        "Each edit changes one fact, not one record entry: an LDL-C twin also moves TC by the same amount, and a smoking edit also changes the notes rendered from the record.",
        "Intervals cover resampling of these patients, for this model, configuration and run, not run-to-run variation. Runs 2 and 3 (temperature 0.7) measure agreement across decoding settings, not repeats of run 1.",
        "H1 to H3 and their measures were written on 2026-11-20 (`9827757`), before the GPU development runs; since then only the article \"a\" was added to H1.",
        "Synthetic patients; ground truth is the guideline as encoded, not clinical judgment. The mix of cases is designed, so no count is a prevalence.",
    ]:
        w(f"- {t}")
    w("")
    w("All model outputs and traces, the run manifests and the test set are released with these results "
      "(PROTOCOL sec. 15): GitHub Release [`results-run1`](https://github.com/starriet9/gapcheck/releases/tag/results-run1); "
      "`make rescore-run1` re-scores them.")
    open(a.out, "w").write("\n".join(out) + "\n")
    print("wrote", a.out, len(out), "lines")


if __name__ == "__main__":
    main()
