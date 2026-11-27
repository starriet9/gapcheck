# Run 1, condition C5: what the wrong answers look like (post hoc)

**Post hoc, not pre-specified** (`DEVIATIONS.md` D-4). The categories and the rule for the example were fixed in [`PLAN.md`](PLAN.md) and committed with [`analyze.py`](analyze.py) before the script read any model answer on C5. No pre-specified number, interval or verdict changes. Counts only, no new intervals or tests. The categories describe the wrong answers; they do not show what caused them.

125 C5 cases from 65 patients; twins differ in one value, so the counts are not independent.

## Summary

Written on 2026-11-28 after reading the tables below; not script output. For it, the notes to the clinician of A2's wrong answers were read, except the smoking twin's (25 of 26); three are quoted.

`PLAN.md` expected most wrong answers to be *rule misapplied*, after a review had bounded the alternative, and so they are. All 26 of A2's wrong answers (from 21 patients) cite the moved value as recorded (table 2). No wrong answer of any system used an earlier or a different value (categories 4 and 5: 0 of 81), which the plan's first draft had expected most. In 24 of A2's 26, every input the answer key's row needs matches the answer key, and the status is still wrong. The 10-year risk matches too in the 14 whose row needs one; row 2, the other 10, needs none. 25 of the 26 passed every verifier check, which by design does not check which row applies. The most common forms (tags; table 7):

- LDL-C 195 mg/dL not given row 2 (LDL-C 190 or above): 10.
- Row 11b instead of 11a with LDL-C 185 mg/dL, which is inside row 11a's range of 160 to 189: 6 (of the 8 tagged "risk band right, other row in it").
- A risk placed in the wrong band, such as 4.2% given the 5% to 10% row: 5.

In several of the notes read, the agent states the value and then places it outside the range it is in:

- "LDL-C 195 mg/dL ..., so he does not meet the LDL-C >= 190 threshold" (`case_669b0c6d7998`).
- "risk is 4.2% ..., placing him in the class 1 recommendation for a statin at 5% to <10% risk" (`case_1715bb32512a`).
- "Her LDL-C of 185 mg/dL on 2024-02-10 is just below the 160-189 range that would trigger discussion" (`case_03ae2ea69f08`, the page's example).

Not every note does this. In some, the note says LDL-C is at or above 190 and the answer still gives another row (for example `case_f8ebcfd20627`). In 14 of the 60 twin pairs A2 gave both twins the same status: its answer did not move with the value.

The verifier's repair turned 16 of A1's wrong answers into right ones. All 16 were CANNOT_DETERMINE answers with no input missing, caught by check 4. It also turned three wrong answers into other wrong answers:

- Two CANNOT_DETERMINE answers failed check 4 and became DISCUSS by row 10 at a risk of 2.47% (`case_1ba88db8c163`, `case_591e138d5ed2`). This is why A2 has 24 rule-misapplied answers and A1 has 22.
- One wrong DISCUSS failed check 3 and ended as a forced CANNOT_DETERMINE (`case_79a111822c37`).

None of A1's 22 rule-misapplied answers failed a check, so none was sent back. No right answer became wrong (0 of 83).

L1, which reads the whole record in one prompt, has 13 wrong answers, 10 of them rule misapplied.

These counts describe the answers. They do not show why a value cited correctly ends in the wrong row.

## 1. Accuracy by moved value

| Moved value | L1 | A1 | A2 |
|---|---|---|---|
| LDL-C moved to 185 (below 190) | 18 of 20 | 13 of 20 | 14 of 20 |
| LDL-C moved to 195 (190 or above) | 13 of 20 | 8 of 20 | 9 of 20 |
| SBP moved: risk just below 3% | 18 of 20 | 11 of 20 | 15 of 20 |
| SBP moved: risk just above 3% | 20 of 20 | 14 of 20 | 20 of 20 |
| SBP moved: risk just below 5% | 17 of 19 | 14 of 19 | 16 of 19 |
| SBP moved: risk just above 5% | 19 of 19 | 17 of 19 | 19 of 19 |
| Other: TC near 5% (2), SBP for S4 patients (2), smoking set to current (3) | 7 of 7 | 6 of 7 | 6 of 7 |
| All C5 | 112 of 125 | 83 of 125 | 99 of 125 |

## 2. The moved value in every answer

The value each answer used for the moved input (PLAN.md), against the answer key's.

| Moved value used | L1 right | L1 wrong | A1 right | A1 wrong | A2 right | A2 wrong |
|---|---|---|---|---|---|---|
| matches | 112 | 12 | 82 | 40 | 99 | 26 |
| not cited | 0 | 1 | 0 | 2 | 0 | 0 |
| ambiguous | 0 | 0 | 1 | 0 | 0 | 0 |

## 3. Wrong answers by category

First matching category (PLAN.md); tags below the table.

| Category | L1 | A1 | A2 |
|---|---|---|---|
| CANNOT_DETERMINE, forced by the verifier | 0 | 0 | 1 |
| CANNOT_DETERMINE, by the system | 2 | 19 | 1 |
| Moved input not cited | 1 | 0 | 0 |
| Rule misapplied | 10 | 22 | 24 |
| Other | 0 | 1 | 0 |
| All wrong answers | 13 | 42 | 26 |
| Patients with a wrong answer | 12 | 28 | 21 |
| Wrong answers that give the label of the other side of the cut | 9 | 16 | 17 |
| Wrong answers that passed every verifier check | – | – | 25 |
| Smoking twins among the wrong answers (not read by hand) | 0 | 1 | 1 |

Tags:

- L1, Rule misapplied: LDL-C 190 or above, row 2 not given (4)
- L1, Rule misapplied: risk band right, other row in it (2)
- L1, Rule misapplied: row does not match its own risk (2)
- L1, Moved input not cited: no COMPUTED risk, the answer key's row needs one (1)
- L1, Rule misapplied: row 2 given with LDL-C below 190 (1)
- L1, Rule misapplied: the answer key's row, with another status (1)
- A1, Rule misapplied: LDL-C 190 or above, row 2 not given (10)
- A1, Rule misapplied: risk band right, other row in it (8)
- A1, Rule misapplied: row does not match its own risk (3)
- A1, Rule misapplied: the answer key's row, with another status (1)
- A1, Other: ambiguous (no single risk claim) (1)
- A2, Rule misapplied: LDL-C 190 or above, row 2 not given (10)
- A2, Rule misapplied: risk band right, other row in it (8)
- A2, Rule misapplied: row does not match its own risk (5)
- A2, Rule misapplied: the answer key's row, with another status (1)

## 4. Which way the wrong answers go

| Answer key -> answer | L1 | A1 | A2 |
|---|---|---|---|
| DISCUSS -> CANNOT_DETERMINE | 0 | 9 | 0 |
| DISCUSS -> GAP | 2 | 3 | 3 |
| DISCUSS -> NOT_INDICATED | 2 | 7 | 7 |
| GAP -> CANNOT_DETERMINE | 2 | 3 | 1 |
| GAP -> DISCUSS | 5 | 10 | 9 |
| GAP -> NOT_INDICATED | 0 | 1 | 1 |
| NOT_INDICATED -> CANNOT_DETERMINE | 0 | 7 | 1 |
| NOT_INDICATED -> DISCUSS | 2 | 2 | 4 |

## 5. Pairs

| | L1 | A1 | A2 |
|---|---|---|---|
| C5-C5 both right | 48 | 33 | 40 |
| C5-C5 only the twin below the cut right | 6 | 6 | 6 |
| C5-C5 only the twin above the cut right | 5 | 7 | 9 |
| C5-C5 both wrong | 1 | 14 | 5 |
| C5-C5 same status on both | 9 | 21 | 14 |
| C5-C0 both right | 5 | 4 | 4 |
| C5-C0 only the C0 record right | 0 | 1 | 1 |

## 6. What the verifier's repair changed (A1 to A2)

| | Cases |
|---|---|
| A1 right, A2 right | 83 |
| A1 wrong, A2 right | 16 |
| A1 right, A2 wrong | 0 |
| A1 wrong, A2 wrong | 26 |

Answers the repair changed, with the checks that failed in the first round:

- `case_003bbac77271`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_0891cdea4000`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_197fda71d962`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_1ba88db8c163`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to another wrong answer; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_31c1e52ccc61`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_49968fd66c8e`: CANNOT_DETERMINE (row None) to GAP (row 2), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_591e138d5ed2`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to another wrong answer; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_7824fafe17d1`: CANNOT_DETERMINE (row None) to GAP (row 9), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_79a111822c37`: DISCUSS (row 11a) to CANNOT_DETERMINE (row None), wrong to another wrong answer; A1's category: Other; failed checks: 3
- `case_8cf9edbc6199`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_91d9384ba02c`: CANNOT_DETERMINE (row None) to DISCUSS (row 11a), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_923b35dd2e86`: CANNOT_DETERMINE (row None) to NOT_INDICATED (row 11b), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_b5107a85f3d9`: CANNOT_DETERMINE (row None) to NOT_INDICATED (row 11b), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_c85fa4b28bef`: CANNOT_DETERMINE (row None) to NOT_INDICATED (row 11b), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_cb5cbf8e9076`: CANNOT_DETERMINE (row None) to GAP (row 9), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_d3ee58ebac00`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_daad77cbd707`: CANNOT_DETERMINE (row None) to NOT_INDICATED (row 11b), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_f0f4fd4b3e01`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4
- `case_fbe73e2f3f6c`: CANNOT_DETERMINE (row None) to DISCUSS (row 10), wrong to right; A1's category: CANNOT_DETERMINE, by the system; failed checks: 4

## 7. Every wrong A2 answer

| Case | Moved value | Answer key | A2 | Category | Tag | Passed the verifier | Other side's label |
|---|---|---|---|---|---|---|---|
| `case_03ae2ea69f08` | ldl185 | DISCUSS (row 11a) | NOT_INDICATED (row 11b) | Rule misapplied | risk band right, other row in it | yes | no |
| `case_0bb15e0c4532` | ldl195 | GAP (row 2) | DISCUSS (row 11a) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |
| `case_0cdd4092612d` | near5_below_sbp | DISCUSS (row 10) | GAP (row 10) | Rule misapplied | the answer key's row, with another status | yes | yes |
| `case_1715bb32512a` | near5_below_sbp | DISCUSS (row 10) | GAP (row 9) | Rule misapplied | row does not match its own risk | yes | yes |
| `case_1ba88db8c163` | near3_below_sbp | NOT_INDICATED (row 11b) | DISCUSS (row 10) | Rule misapplied | row does not match its own risk | yes | yes |
| `case_36d94fed5ad8` | ldl195 | GAP (row 2) | DISCUSS (row 11a) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |
| `case_48ab6b267e3a` | ldl185 | DISCUSS (row 11a) | NOT_INDICATED (row 11b) | Rule misapplied | risk band right, other row in it | yes | no |
| `case_52bbfa0b3cc7` | smoking | DISCUSS (row 11a) | NOT_INDICATED (row 11b) | Rule misapplied | risk band right, other row in it | yes | yes |
| `case_591e138d5ed2` | near3_below_sbp | NOT_INDICATED (row 11b) | DISCUSS (row 10) | Rule misapplied | row does not match its own risk | yes | yes |
| `case_5c8b1cc617d9` | ldl185 | DISCUSS (row 11a) | NOT_INDICATED (row 11b) | Rule misapplied | risk band right, other row in it | yes | no |
| `case_62c702a571a8` | near3_below_sbp | NOT_INDICATED (row 11b) | DISCUSS (row 11a) | Rule misapplied | risk band right, other row in it | yes | yes |
| `case_65ab245ca1fb` | ldl195 | GAP (row 2) | NOT_INDICATED (row 11b) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | no |
| `case_669b0c6d7998` | ldl195 | GAP (row 2) | DISCUSS (row 11a) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |
| `case_718b13f53598` | ldl195 | GAP (row 2) | DISCUSS (row 11a) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |
| `case_797712b5d437` | ldl195 | GAP (row 2) | DISCUSS (row 11a) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |
| `case_79a111822c37` | ldl195 | GAP (row 2) | CANNOT_DETERMINE (row None) | CANNOT_DETERMINE, forced by the verifier |  | no | no |
| `case_85a5988645a8` | ldl195 | GAP (row 2) | DISCUSS (row 11a) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |
| `case_874b434c42fa` | ldl195 | GAP (row 2) | DISCUSS (row 10) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |
| `case_a7862a7bd189` | near3_below_sbp | NOT_INDICATED (row 11b) | DISCUSS (row 10) | Rule misapplied | row does not match its own risk | yes | yes |
| `case_a9b042a05252` | near5_below_sbp | DISCUSS (row 10) | GAP (row 9) | Rule misapplied | row does not match its own risk | yes | yes |
| `case_ab490950a3fd` | ldl185 | DISCUSS (row 11a) | NOT_INDICATED (row 11b) | Rule misapplied | risk band right, other row in it | yes | no |
| `case_bb4bf8f2a154` | ldl185 | DISCUSS (row 11a) | NOT_INDICATED (row 11b) | Rule misapplied | risk band right, other row in it | yes | no |
| `case_d77e217afa67` | ldl185 | DISCUSS (row 11a) | NOT_INDICATED (row 11b) | Rule misapplied | risk band right, other row in it | yes | no |
| `case_df561b6faa67` | near3_below_sbp | NOT_INDICATED (row 11b) | CANNOT_DETERMINE (row None) | CANNOT_DETERMINE, by the system |  | yes | no |
| `case_e6e92346a9b0` | ldl195 | GAP (row 2) | DISCUSS (row 10) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |
| `case_f8ebcfd20627` | ldl195 | GAP (row 2) | DISCUSS (row 11a) | Rule misapplied | LDL-C 190 or above, row 2 not given | yes | yes |

## Changes after the first run

- 2026-11-28: one tag of category 9 added, "the answer key's row, with another status": the row given is the answer key's, but the status is not that row's. The first run tagged these answers "risk band right, other row in it" (A1 1, A2 1) and "row given: 2" (L1 1), which does not describe them. No category and no count of a category changed. Before and after: "risk band right, other row in it" A1 9 to 8, A2 9 to 8; "row given: 2" L1 1 to 0; the new tag A1 1, A2 1, L1 1.
- 2026-11-28: table 6 lists every answer whose status or row the repair changed, as PLAN.md says. The first run listed only the answers that went from wrong to right or from right to wrong (16), and left out three that went from one wrong answer to another. The counts of the 2x2 table did not change.

## 8. The example on the page

Pool: A2's wrong answers on C5 that passed every verifier check, smoking twins excepted (24): Rule misapplied 23; CANNOT_DETERMINE, by the system 1. Most common: Rule misapplied. Order within it by `sha256("1314604188:c5-example:" + case_id)`: `case_03ae2ea69f08`, `case_5c8b1cc617d9`, `case_a7862a7bd189`, `case_1715bb32512a`, `case_f8ebcfd20627`, `case_85a5988645a8`, `case_e6e92346a9b0`, `case_ab490950a3fd`, `case_718b13f53598`, `case_65ab245ca1fb`, `case_1ba88db8c163`, `case_a9b042a05252`, `case_797712b5d437`, `case_36d94fed5ad8`, `case_669b0c6d7998`, `case_62c702a571a8`, `case_874b434c42fa`, `case_0cdd4092612d`, `case_bb4bf8f2a154`, `case_0bb15e0c4532`, `case_48ab6b267e3a`, `case_591e138d5ed2`, `case_d77e217afa67`. Shown: `case_03ae2ea69f08`.

`scripts/select_failures.py` (a reading list written before the tag, not used for the example) lists `case_03ae2ea69f08` for C5 (category: Rule misapplied).

Recompute: `python results/run1_c5_posthoc/analyze.py --cases <test set> --run <run 1 merged outputs> --score site/score.json --out <folder>` (both are in the GitHub Release `results-run1`).
