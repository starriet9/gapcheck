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
