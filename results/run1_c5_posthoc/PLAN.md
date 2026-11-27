# Post hoc analysis of run 1: what the wrong answers on C5 look like (plan, fixed before any C5 answer was read)

**Status: post hoc, not pre-specified** (`DEVIATIONS.md` D-4). Run 1 was scored on 2026-11-27. C5 (one value moved across a threshold) is A2's weakest condition (99 of 125) and the condition where the agent trails L1 the most (A1 83, A2 99, L1 112 of 125). This file fixes how the C5 answers are described, and how one wrong answer is chosen for the page. It is committed together with the script `analyze.py`, which was tried on development runs only, before the script reads any model answer on C5. Nothing here changes a pre-specified number, interval or verdict. The categories describe the wrong answers; they do not show what caused them.

## What had been seen when this was written

- The aggregate C5 rates per system (`site/score.json`, `RESULTS.md`).
- The exploratory measures of D-1 (`RESULTS.md` sec. 7, computed on all 798 cases): A2 cites an entry other than the latest in 9 of 2,301 input claims (lipid panel 0 of 584, SBP 5 of 571, smoking 2 of 549, eGFR 2 of 597); on C5, A2 names the answer key's row in 100 of 125 cases.
- The metadata of the 125 C5 cases in the test set's `cases.jsonl`: the value moved (LDL-C to 185 or 195: 40; SBP so that the risk lands just below or above 3%: 40, or 5%: 38; TC near 5%: 2; SBP for S4 patients: 2; smoking set to current: 3), the answer key's row and status, and the pairs (60 pairs of two C5 twins on either side of a cut; 5 C5 twins paired with the patient's C0 record).
- C5 errors in development runs (the development set only): the answer's inputs and risk match the answer key, but the row is wrong (for example a risk of 4.1% given the 5% to 10% row, or LDL-C 195 given the LDL-C 160 to 189 row), or the answer is CANNOT_DETERMINE.

No model answer (L1, A1 or A2) on a C5 test case had been read. `scripts/select_failures.py` had not been run on run 1.

## Test phrasings stay unread

- Three C5 records, the smoking twins, each hold one planted test sentence (type `smoking_current`; `src/gapcheck/edits.py`); the other 122 hold none. For those three the script uses only the status, the row, the risk, `missing`, the verifier result, and each evidence item's claim name, support, cited ids and non-note values, with smoking as current or not. It never prints or writes a quote, `note_for_clinician` or trace text of any case. Nobody reads the three by hand, and they are left out of the example pool; the report says how many of them were wrong.
- The script loads the test set by code, as the harness and the scorer do: `cases.jsonl`, and through `case_inputs` of `results/exploratory.py` (the D-1 definition of an input's entries and of the latest one, fixed before any model output) the record of each C5 case, which the code rebuilds from the test set's files, `deltas.jsonl` included. It keeps the merged run 1 outputs of R0, L1, A1 and A2 for the C5 cases and the status of the 5 C0 partners only, checks that every record it kept is one of these, and stops otherwise. Only case ids, statuses, rows, risks, observation row ids, dates and values, and the categories are printed or written; an error prints case ids only.
- No person or agent opens `deltas.jsonl`, `edit_ledger.csv` or the phrase files. Records read by hand are C5 records other than the three smoking twins. The page's example is built by `scripts/site_card.py`, which, like the harness, rebuilds that one record from the test set's files and writes only that case.
- So the statement of `PROTOCOL.md` sec. 4, that the agent that wrote the prompts has read none of the test phrasings, stays true.

## The answer key and the values used

- The answer key is R0, which is correct on all 125 C5 cases. Its evidence names the rows and values it used, and its COMPUTED claim the inputs of its 10-year risk.
- The value a system used for an input: for LDL-C, the `ldl` of its DOCUMENTED lipid-panel claim; for SBP, TC and smoking, the input of its COMPUTED risk claim whose value equals the answer's `risk_10y` (within 0.001), else its DOCUMENTED claim for that input. A DOCUMENTED value matches the answer key's within 0.05 and a COMPUTED input within 0.5 (the verifier's `VALUE_TOLERANCE` and `INPUT_TOLERANCE`); smoking is compared as current or not. If the claims for one input disagree, or no single risk claim can be named, the answer goes to Other, tagged "ambiguous".
- The entry a system cited for an input, and whether it is the latest, by `kind_of` of `results/exploratory.py` on the case record (D-1): "earlier" means every cited row of that input is dated before the answer key's entry.

## Categories of a wrong answer

A C5 answer is correct if it is schema-valid and its status equals the answer key's (the scorer's rule). Each wrong answer of L1, A1 and A2 gets the first category that applies:

1. **No valid output**: no schema-valid answer after the one re-ask.
2. **CANNOT_DETERMINE, forced by the verifier** (A2 only): two failed checks.
3. **CANNOT_DETERMINE, by the system**: no C5 case has a missing input; the inputs it named are listed.
4. **Earlier entry used**: the value used for the moved input differs from the answer key's, and the entry cited for it is an earlier one.
5. **Other value used**: the value used for the moved input differs from the answer key's, and its entry is not an earlier one.
6. **Moved input not cited**: the answer holds no value for the moved input. Tagged when the answer key's row needs the 10-year risk and the answer has none.
7. **No risk computed**: the moved value matches, the answer key's row needs the 10-year risk (rows 8 to 11b), and the answer has none.
8. **Another input differs**: the moved value matches, but another input that the answer key's row needs differs (named).
9. **Rule misapplied**: every input the answer key's row needs matches, so the risk matches within 0.1 point (and so does the 30-year risk, computed from the same inputs, where row 11a uses it), but the status is wrong. Tagged by how the row given differs, judged against the system's own values: "LDL-C 190 or above, row 2 not given"; "row 2 given with LDL-C below 190"; "row does not match its own risk" (for example 4.1% given the 5% to 10% row); "risk band right, other row in it" (11a against 11b); else the row given.
10. **Other**: none of the above (including "ambiguous"); described in words for A2.

Tags on every wrong answer: whether its status is the answer key's label for the other member of its pair (the label on the other side of the cut; the two labels of a pair always differ); for A2, whether the final answer passed every verifier check.

## Tables

1. Accuracy per system by moved value and side (LDL-C 185, LDL-C 195, near 3% below and above, near 5% below and above, the 7 others).
2. All 125 answers per system: the moved value used (matches / differs / not cited, or no answer to read) by correct and wrong. This shows whether a category also occurs in right answers.
3. Wrong answers per system by category, with the tags.
4. Answer key's status by the status given, per system (which way the wrong answers go).
5. The 65 pairs per system: both right, only the twin below the cut right, only the one above right, both wrong; and how many pairs got the same status on both members (the answer did not move with the value). For the 5 C5–C0 pairs, only the C0 record's status is read.
6. A1 to A2: the 2×2 of right and wrong, and for each answer the repair changed, the verifier check that failed (1 to 4).
7. Every wrong A2 answer: case id, moved value, answer key, A2's status and row, category, tags.

Counts only, no new intervals or tests. The 125 cases come from 65 patients, and twins differ in one value, so the counts are not independent; the report gives the number of patients beside the number of wrong answers. Every count can be recomputed from the released outputs with `analyze.py`.

## Expectation, written before the analysis

A first draft of this plan expected most wrong answers to use an earlier entry of the moved value. A review before the commit pointed out that the D-1 numbers above already bound that category from above: across all 798 cases A2 cites a non-latest SBP entry 5 times, a non-latest smoking entry twice and a non-latest lipid panel never, so at most 7 of A2's 26 wrong answers on C5 can be "earlier entry used" (at most 5 where SBP, TC or LDL-C was moved). The expectation is therefore: most of A2's wrong answers on C5 will be **rule misapplied**, with the inputs and the risk right and the row on the wrong side of the cut, which the verifier cannot catch by design (`SPEC.md` sec. 6.2: it checks facts and arithmetic, not which row applies). L1 will have fewer of them. If the counts say otherwise, the report says so.

## The example on the page

`PROTOCOL.md` sec. 10 lets the author choose the examples shown with the results. This one is not chosen by hand:

- Pool: A2's wrong answers on C5 that passed every verifier check (schema-valid, not forced), except the three smoking twins.
- Category: the most common category in the pool. A tie goes to the tied category whose first case comes first in the order below.
- Case: within that category, case ids ordered by `sha256("1314604188:c5-example:" + case_id)` (UTF-8, hex digest, ascending), with the test seed of `RUNS.md` sec. 2, drawn from a public randomness beacon after the protocol was released; the first is shown.
- If the page builder fails on that case (an error, not a judgment), the next case in that order is taken, and the page says so. If the builder's fixed sentences do not describe the chosen answer, the sentences are changed, not the case.
- `scripts/select_failures.py` (written before the tag) lists cases for the author to read, one per weak condition by smallest case id; it is a reading list, not a rule for the example, and it is not used here. The report gives the category of its C5 candidate beside the chosen one.
- The page says how the example was chosen and how many wrong answers there were, and links this file and the full list.

## Changes after the script runs

If a category turns out not to fit, the change and its reason are written in the report with a date, and the counts under the categories above are kept beside the new ones. Nothing is changed silently.

## Files

- `PLAN.md` (this file) and `analyze.py`, committed before the script runs on the test set. `analyze.py` writes `c5_posthoc.json` and `REPORT.md` in this folder.
- The analysis files are in `results/`, a path `PROTOCOL.md` sec. 12 allows after the tag. The page change (`site/card_pick.json`, `site/config.json`, `scripts/site_card.py`, `scripts/site_build.py`) is outside those paths, like D-3; `DEVIATIONS.md` D-4 records it.
