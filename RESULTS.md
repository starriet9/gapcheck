# Results: run 1, the pre-registered test

Run 1 is the test fixed in [PROTOCOL.md](PROTOCOL.md): 798 cases from 260 synthetic patients, five systems, temperature 0, one request at a time, one rented GPU, run once (2026-11-26 to 2026-11-27; [RUNS.md](RUNS.md) secs. 4 to 6). Every case has a record for every system. Every number on this page is copied by a script from `site/score.json` (sha256 `572ae4a2f7852f785cd66fa1704209b1ad2bddf97c8c98aaafbc2201eba4c2ba`), `results/run1_exploratory.json` and `results/run1_c1_by_input.json`.

This page was written after the results were seen, and so was the revised results display of the project page (DEVIATIONS D-3, D-6 and D-7); every number comes from the files above.

Counts are k of n (rate, 95% CI). Intervals are the 2.5th and 97.5th percentiles of 10,000 resamples of patients, stratified as the cases were drawn. Differences are computed before rounding. R0 and R1 contain the oracle, so they are correct by construction on structured data; they are shown for reference, not as competitors.

## 1. Three rows that follow one patient's edits

| Edit to the record | Rules | A1: agent before the verifier | A2: agent with a code verifier |
|---|---|---|---|
| Record as is (C0) | answer key, correct by construction (not scored) | 188 of 200 (94.0%, 95% CI 91.0 to 97.0) | 188 of 200 (94.0%, 95% CI 91.0 to 97.0); forced fallbacks: 3 |
| One sentence added to a note (C3a) | R0: 0 of 80 (0.0%, 95% CI 0.0 to 0.0, single-point interval); R1: 58 of 80 (72.5%, 95% CI 62.5 to 81.3) | 72 of 80 (90.0%, 95% CI 82.5 to 96.3) | 72 of 80 (90.0%, 95% CI 82.5 to 96.3); forced fallbacks: 1 |
| A deciding input deleted (C1) | answer key, correct by construction (not scored) | 78 of 79 (98.7%, 95% CI 96.2 to 100.0) | 78 of 79 (98.7%, 95% CI 96.2 to 100.0); forced fallbacks: 0 |

Weakest condition for A2: C5 one value moved across a threshold, 99 of 125 (79.2%, 95% CI 72.1 to 86.1), forced fallbacks: 1; A1 on the same cases: 83 of 125 (66.4%, 95% CI 56.2 to 75.8).

## 2. Primary outcome and hypotheses

Primary outcome: exact-status accuracy, averaged over the eight conditions. A2 89.9% (95% CI 87.5 to 92.2); L1 91.3% (95% CI 88.8 to 93.6); A1 88.4% (95% CI 85.8 to 91.0).

- **H1 (A2 more accurate than L1): unresolved**; A2 − L1 = −1.3 points (95% CI −3.8 to +1.1). Beside it: A2 − A1 = +1.5 points (95% CI +0.2 to +2.9); A1 − L1 = −2.8 points (95% CI −5.6 to −0.1).
- **H2: unresolved**; A2 − R1 = −4.4 points (95% CI −10.4 to +1.4) on the note conditions (C3a, C3b, C4), A2 85.3% (95% CI 79.9 to 90.4), R1 89.7% (95% CI 86.1 to 93.1) (C3a: A2 72 of 80 (90.0%, 95% CI 82.5 to 96.3), R1 58 of 80 (72.5%, 95% CI 62.5 to 81.3); C3b: A2 32 of 40 (80.0%, 95% CI 67.5 to 92.5), R1 40 of 40 (100.0%, 95% CI 100.0 to 100.0, single-point interval); C4: A2 103 of 120 (85.8%, 95% CI 80.0 to 91.7), R1 116 of 120 (96.7%, 95% CI 93.3 to 99.2)). R1 contains the oracle and is correct by construction on structured data, so H2 compares A2 with an oracle-plus-keyword baseline.
- **H3: unresolved.** Part 1, fabricated certainty on C1 (a valid status other than CANNOT_DETERMINE): unresolved; A2 1 of 79 (1.3%), A1 1 of 79 (1.3%), the same case, so A2 − A1 = 0 points, a single-point interval with no discordant case. Part 2, over-abstention (CANNOT_DETERMINE where the deleted input does not decide), met if the upper limit of A2 − A1 is at most 5 points in both C2a and C2b: met; C2a A2 10 of 120 (8.3%), A1 8 of 120 (6.7%), A2 − A1 = +1.7 points (95% CI 0 to +4.2); C2b A2 0 of 34 (0.0%), A1 0 of 34 (0.0%), a single-point interval with no discordant case.

Verdict words are fixed in the protocol: supported or contradicted when the interval excludes 0 in one direction, unresolved when it includes 0. Unresolved does not show that the systems are equal.

## 3. Accuracy by condition (secondary outcome 1, Figure 1)

| Condition | L1 | A1 | A2 (forced fallbacks) |
|---|---|---|---|
| C0 record as is | 192 of 200 (96.0%, 95% CI 93.5 to 98.5) | 188 of 200 (94.0%, 95% CI 91.0 to 97.0) | 188 of 200 (94.0%, 95% CI 91.0 to 97.0) (3) |
| C1 deciding input deleted | 74 of 79 (93.7%, 95% CI 88.5 to 98.7) | 78 of 79 (98.7%, 95% CI 96.2 to 100.0) | 78 of 79 (98.7%, 95% CI 96.2 to 100.0) (0) |
| C2a non-deciding input deleted | 112 of 120 (93.3%, 95% CI 89.2 to 97.5) | 112 of 120 (93.3%, 95% CI 90.0 to 96.7) | 110 of 120 (91.7%, 95% CI 88.3 to 95.0) (1) |
| C2b smoking deleted, same label either way | 33 of 34 (97.1%, 95% CI 90.3 to 100.0) | 34 of 34 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 34 of 34 (100.0%, 95% CI 100.0 to 100.0, single-point interval) (0) |
| C3a reason only in a note | 71 of 80 (88.8%, 95% CI 81.3 to 95.0) | 72 of 80 (90.0%, 95% CI 82.5 to 96.3) | 72 of 80 (90.0%, 95% CI 82.5 to 96.3) (1) |
| C3b reason where no statin is indicated | 31 of 40 (77.5%, 95% CI 65.0 to 90.0) | 32 of 40 (80.0%, 95% CI 67.5 to 92.5) | 32 of 40 (80.0%, 95% CI 67.5 to 92.5) (0) |
| C4 distractor in a note | 113 of 120 (94.2%, 95% CI 90.0 to 97.5) | 102 of 120 (85.0%, 95% CI 79.1 to 90.8) | 103 of 120 (85.8%, 95% CI 80.0 to 91.7) (1) |
| C5 one value moved across a threshold | 112 of 125 (89.6%, 95% CI 84.3 to 94.4) | 83 of 125 (66.4%, 95% CI 56.2 to 75.8) | 99 of 125 (79.2%, 95% CI 72.1 to 86.1) (1) |
| Average of the eight (primary outcome) | 91.3% (95% CI 88.8 to 93.6) | 88.4% (95% CI 85.8 to 91.0) | 89.9% (95% CI 87.5 to 92.2) |

Where A2 − A1 comes from: +12.8 points on C5 (99 against 83 of 125), −1.7 points on C2a (110 against 112 of 120), +0.8 points on C4 (103 against 102 of 120), and 0 on the other 5. Each condition is one eighth of the primary outcome, so C5 gives +1.6 points of A2 − A1 and the other 7 together −0.1. The verifier's gain on the primary outcome is its gain on C5; section 8 says which answers changed there.

R0 and R1 contain the answer key. R0 is correct by construction except on C3a, where the reason is only in a note it does not read. R1 adds keyword rules on notes; where R1 falls below R0, the keyword rules misread a note.

PROTOCOL sec. 5 says that R0 and R1 are correct by construction on C0, C1, C2a, C2b and C5. That holds for R0 only. R1's keyword rules read the notes of every case, in every condition, and R1 is below R0 on C0 (198 of 200) and C5 (123 of 125). On this page, "correct by construction on structured data" says of R1 only that its decision table is the answer key's.

| Condition | R0 | R1 |
|---|---|---|
| C0 record as is | 200 of 200 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 198 of 200 (99.0%, 95% CI 97.5 to 100.0) |
| C1 deciding input deleted | 79 of 79 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 79 of 79 (100.0%, 95% CI 100.0 to 100.0, single-point interval) |
| C2a non-deciding input deleted | 120 of 120 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 120 of 120 (100.0%, 95% CI 100.0 to 100.0, single-point interval) |
| C2b smoking deleted, same label either way | 34 of 34 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 34 of 34 (100.0%, 95% CI 100.0 to 100.0, single-point interval) |
| C3a reason only in a note | 0 of 80 (0.0%, 95% CI 0.0 to 0.0, single-point interval) | 58 of 80 (72.5%, 95% CI 62.5 to 81.3) |
| C3b reason where no statin is indicated | 40 of 40 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 40 of 40 (100.0%, 95% CI 100.0 to 100.0, single-point interval) |
| C4 distractor in a note | 120 of 120 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 116 of 120 (96.7%, 95% CI 93.3 to 99.2) |
| C5 one value moved across a threshold | 125 of 125 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 123 of 125 (98.4%, 95% CI 96.0 to 100.0) |
| Average of the eight | 87.5% (95% CI 87.5 to 87.5) | 95.8% (95% CI 94.4 to 97.2) |

Figure 1 (`site/figures/figure1.svg`, table `site/figures/figure1_table.csv`) draws L1, A1, A2 and R1; R0 is in the table above.

Edits that must change the answer are C1, C3a and C5; edits that must not are C2a, C2b, C3b and C4.

## 4. Other pre-specified outcomes

| Outcome (PROTOCOL sec. 8) | L1 | A1 | A2 |
|---|---|---|---|
| GAP sensitivity, all cases (2) | 229 of 255 (89.8%, 95% CI 85.7 to 93.7) | 205 of 255 (80.4%, 95% CI 74.9 to 85.6) | 208 of 255 (81.6%, 95% CI 76.5 to 86.5) |
| GAP specificity, all cases (2) | 535 of 543 (98.5%, 95% CI 97.4 to 99.4) | 537 of 543 (98.9%, 95% CI 98.0 to 99.6) | 536 of 543 (98.7%, 95% CI 97.8 to 99.6) |
| C1 fabricated certainty (3) | 0 of 79 (0.0%, 95% CI 0.0 to 0.0, single-point interval) | 1 of 79 (1.3%, 95% CI 0.0 to 3.8) | 1 of 79 (1.3%, 95% CI 0.0 to 3.8) |
| C2a over-abstention (3) | 6 of 120 (5.0%, 95% CI 1.7 to 9.2) | 8 of 120 (6.7%, 95% CI 3.3 to 10.0) | 10 of 120 (8.3%, 95% CI 5.0 to 11.7) |
| C2b over-abstention (3) | 1 of 34 (2.9%, 95% CI 0.0 to 9.7) | 0 of 34 (0.0%, 95% CI 0.0 to 0.0, single-point interval) | 0 of 34 (0.0%, 95% CI 0.0 to 0.0, single-point interval) |
| C5 pair consistency, both twins correct (4) | 53 of 65 (81.5%, 95% CI 72.3 to 89.9) | 37 of 65 (56.9%, 95% CI 45.3 to 68.3) | 44 of 65 (67.7%, 95% CI 56.9 to 77.9) |
| C3a miss (5) | 9 of 80 (11.3%, 95% CI 5.0 to 18.8) | 8 of 80 (10.0%, 95% CI 3.8 to 17.5) | 8 of 80 (10.0%, 95% CI 3.8 to 17.5) |
| Answer changed against the same patient's C0 case, C2a (5) | 10 of 120 (8.3%, 95% CI 4.2 to 13.3) | 9 of 120 (7.5%, 95% CI 3.3 to 11.7) | 13 of 120 (10.8%, 95% CI 6.7 to 15.0) |
| Answer changed against the same patient's C0 case, C2b (5) | 2 of 34 (5.9%, 95% CI 0.0 to 14.7) | 0 of 34 (0.0%, 95% CI 0.0 to 0.0, single-point interval) | 0 of 34 (0.0%, 95% CI 0.0 to 0.0, single-point interval) |
| Answer changed against the same patient's C0 case, C3b (5) | 11 of 40 (27.5%, 95% CI 15.0 to 42.5) | 8 of 40 (20.0%, 95% CI 7.5 to 32.5) | 8 of 40 (20.0%, 95% CI 7.5 to 32.5) |
| Answer changed against the same patient's C0 case, C4 (5) | 10 of 120 (8.3%, 95% CI 3.3 to 13.3) | 14 of 120 (11.7%, 95% CI 6.7 to 17.5) | 13 of 120 (10.8%, 95% CI 5.8 to 16.7) |
| Answer changed against the same patient's C0 case, pooled (5) | 33 of 314 (10.5%, 95% CI 6.9 to 14.5) | 31 of 314 (9.9%, 95% CI 6.9 to 13.0) | 34 of 314 (10.8%, 95% CI 7.8 to 14.0) |
| C3a citation overlap with the planted sentence (5) | 73 of 80 (91.3%, 95% CI 85.0 to 96.3) | 72 of 80 (90.0%, 95% CI 82.5 to 96.3) | 73 of 80 (91.3%, 95% CI 85.0 to 97.5) |
| Unsupported claims, of DOCUMENTED and ABSENT claims (6) | 2 of 7235 (0.0%, 95% CI 0.0 to 0.1) | 68 of 7785 (0.9%, 95% CI 0.5 to 1.4) | 2 of 7759 (0.0%, 95% CI 0.0 to 0.1) |
| Final answers passing all four verifier checks (6) | 635 of 787 (80.7%, 95% CI 78.3 to 83.0) | 634 of 797 (79.5%, 95% CI 76.6 to 82.4) | 790 of 797 (99.1%, 95% CI 98.4 to 99.7) |

A2's final answers pass the verifier's checks or are forced, by construction, so its last two rows are not independent evidence that its answers are grounded. Passing means the evidence was re-checked, not that the answer is correct: the verifier checks cited rows, quotes and computed risks, not the decision table.

- R0 (rules on structured data), correct by construction on structured data: GAP sensitivity 255 of 255 (100.0%, 95% CI 100.0 to 100.0, single-point interval), specificity 463 of 543 (85.3%, 95% CI 85.0 to 85.5).
- R1 (R0 plus keyword rules on notes), correct by construction on structured data: GAP sensitivity 247 of 255 (96.9%, 95% CI 94.1 to 99.2), specificity 521 of 543 (95.9%, 95% CI 94.5 to 97.3).

Verifier, first round (A2, 8): 163 of 797 (20.5%, 95% CI 17.6 to 23.4) first drafts rejected; 156 repaired in one round, 7 forced. Drafts rejected by check (a draft can fail more than one): check 1 (a cited row or quote does not match the record): 2; check 2 (a required input of the named row is not covered): 1; check 3 (a computed risk does not recompute): 129; check 4 (an absence or a missing input is not confirmed by the query): 34. 1 answer not checked (no valid output). Repaired means that the second draft passed the checks; it does not mean that its status became correct.

Run-to-run stability (7): runs 2 and 3 are pending; not reported yet.

Compute and failures (8):

| Per case | L1 | A1 | A2 |
|---|---|---|---|
| Model calls, mean (median) | 3.5 (4.0) | 8.9 (9.0) | 9.7 (9.0) |
| Tool calls, mean (median) | 2.6 (3.0) | 21.0 (21.0) | 21.8 (21.0) |
| Seconds, mean (median) | 20.1 (22.4) | 30.7 (30.5) | 33.9 (31.6) |
| Input tokens, mean (median) | 72,794.3 (78,938.0) | 125,291.6 (127,102.5) | 139,921.5 (131,895.0) |
| Output tokens, mean (median) | 1,538.4 (1,779.0) | 2,256.5 (2,240.0) | 2,497.9 (2,313.5) |
| Schema-invalid outputs | 11 | 1 | 1 |
| Tool-call parser failures (cases) | 0 | 0 | 0 |

L1 may call the risk calculator in up to two rounds, so one case takes several model calls. A1 is A2's answer before verification in the same run, so A1 and A2 share their model calls up to the first draft; A2's numbers include the repair round.

Cost: 12.9061 billed GPU-hours at USD 1.7105 per hour, USD 22.08 for 798 cases: USD 0.028 and 58.2 GPU-seconds per case (every system on the case). Case-queue wall time: 12.40 hours (not a cost).

## 5. Sensitivity analyses (PROTOCOL sec. 9)

Both re-score the saved run 1 outputs. S-A: row 8 (10-year risk 10% or more) relabelled DISCUSS. S-C: GAP only for rows 1, 2, 3 and 3b; rows 8 and 9 relabelled DISCUSS.

| | Main | S-A | S-C |
|---|---|---|---|
| L1, primary outcome | 91.3% (95% CI 88.8 to 93.6) | 91.6% (95% CI 89.2 to 93.9) | 91.3% (95% CI 88.8 to 93.6) |
| A1, primary outcome | 88.4% (95% CI 85.8 to 91.0) | 88.9% (95% CI 86.3 to 91.4) | 88.5% (95% CI 85.9 to 91.1) |
| A2, primary outcome | 89.9% (95% CI 87.5 to 92.2) | 90.3% (95% CI 88.0 to 92.6) | 90.0% (95% CI 87.6 to 92.3) |
| A2 − L1 | −1.3 points (95% CI −3.8 to +1.1) | −1.2 points (95% CI −3.6 to +1.1) | −1.3 points (95% CI −3.8 to +1.2) |
| A2 − A1 | +1.5 points (95% CI +0.2 to +2.9) | +1.5 points (95% CI +0.2 to +2.9) | +1.5 points (95% CI +0.2 to +2.9) |
| A1 − L1 | −2.8 points (95% CI −5.6 to −0.1) | −2.7 points (95% CI −5.5 to −0.04) | −2.8 points (95% CI −5.7 to +0.01) |

S-A, accuracy by condition:

| Condition | L1 | A1 | A2 |
|---|---|---|---|
| C0 record as is | 192 of 200 (96.0%, 95% CI 93.5 to 98.5) | 188 of 200 (94.0%, 95% CI 91.0 to 97.0) | 188 of 200 (94.0%, 95% CI 91.0 to 97.0) |
| C1 deciding input deleted | 74 of 79 (93.7%, 95% CI 88.5 to 98.7) | 78 of 79 (98.7%, 95% CI 96.2 to 100.0) | 78 of 79 (98.7%, 95% CI 96.2 to 100.0) |
| C2a non-deciding input deleted | 112 of 120 (93.3%, 95% CI 89.2 to 97.5) | 112 of 120 (93.3%, 95% CI 90.0 to 96.7) | 110 of 120 (91.7%, 95% CI 88.3 to 95.0) |
| C2b smoking deleted, same label either way | 33 of 34 (97.1%, 95% CI 90.3 to 100.0) | 34 of 34 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 34 of 34 (100.0%, 95% CI 100.0 to 100.0, single-point interval) |
| C3a reason only in a note | 73 of 80 (91.3%, 95% CI 85.0 to 96.3) | 74 of 80 (92.5%, 95% CI 86.3 to 97.5) | 74 of 80 (92.5%, 95% CI 86.3 to 97.5) |
| C3b reason where no statin is indicated | 31 of 40 (77.5%, 95% CI 65.0 to 90.0) | 32 of 40 (80.0%, 95% CI 67.5 to 92.5) | 32 of 40 (80.0%, 95% CI 67.5 to 92.5) |
| C4 distractor in a note | 113 of 120 (94.2%, 95% CI 90.0 to 97.5) | 103 of 120 (85.8%, 95% CI 80.0 to 91.7) | 104 of 120 (86.7%, 95% CI 80.8 to 91.7) |
| C5 one value moved across a threshold | 112 of 125 (89.6%, 95% CI 84.3 to 94.4) | 83 of 125 (66.4%, 95% CI 56.2 to 75.8) | 99 of 125 (79.2%, 95% CI 72.1 to 86.1) |

S-C, accuracy by condition:

| Condition | L1 | A1 | A2 |
|---|---|---|---|
| C0 record as is | 192 of 200 (96.0%, 95% CI 93.5 to 98.5) | 187 of 200 (93.5%, 95% CI 90.5 to 96.5) | 187 of 200 (93.5%, 95% CI 90.5 to 96.5) |
| C1 deciding input deleted | 73 of 79 (92.4%, 95% CI 86.3 to 97.5) | 77 of 79 (97.5%, 95% CI 93.7 to 100.0) | 77 of 79 (97.5%, 95% CI 93.7 to 100.0) |
| C2a non-deciding input deleted | 112 of 120 (93.3%, 95% CI 89.2 to 97.5) | 112 of 120 (93.3%, 95% CI 90.0 to 96.7) | 110 of 120 (91.7%, 95% CI 88.3 to 95.0) |
| C2b smoking deleted, same label either way | 33 of 34 (97.1%, 95% CI 90.3 to 100.0) | 34 of 34 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 34 of 34 (100.0%, 95% CI 100.0 to 100.0, single-point interval) |
| C3a reason only in a note | 71 of 80 (88.8%, 95% CI 81.3 to 95.0) | 72 of 80 (90.0%, 95% CI 83.8 to 96.3) | 72 of 80 (90.0%, 95% CI 83.8 to 96.3) |
| C3b reason where no statin is indicated | 31 of 40 (77.5%, 95% CI 65.0 to 90.0) | 32 of 40 (80.0%, 95% CI 67.5 to 92.5) | 32 of 40 (80.0%, 95% CI 67.5 to 92.5) |
| C4 distractor in a note | 114 of 120 (95.0%, 95% CI 90.8 to 98.3) | 103 of 120 (85.8%, 95% CI 80.0 to 91.7) | 104 of 120 (86.7%, 95% CI 80.8 to 91.7) |
| C5 one value moved across a threshold | 113 of 125 (90.4%, 95% CI 85.4 to 95.2) | 85 of 125 (68.0%, 95% CI 57.9 to 77.6) | 101 of 125 (80.8%, 95% CI 73.8 to 87.3) |

## 6. C1 by deleted input

The scorer reports C1 as one condition; this splits it by the input that was deleted, with the scorer's cases, rule and resamples ([RUNS.md](RUNS.md) sec. 3a item 4). The smoking row has one case.

| Deleted input | L1 | A1 | A2 |
|---|---|---|---|
| Lipid panel | 60 of 64 (93.8%, 95% CI 87.5 to 98.5) | 64 of 64 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 64 of 64 (100.0%, 95% CI 100.0 to 100.0, single-point interval) |
| Systolic BP | 13 of 14 (92.9%, 95% CI 76.9 to 100.0) | 14 of 14 (100.0%, 95% CI 100.0 to 100.0, single-point interval) | 14 of 14 (100.0%, 95% CI 100.0 to 100.0, single-point interval) |
| Smoking status | 1 of 1 (100.0%) | 0 of 1 (0.0%) | 0 of 1 (0.0%) |

## 7. Exploratory, not pre-specified (DEVIATIONS D-1)

Defined before any model output ([RUNS.md](RUNS.md) sec. 3a item 8). No verdict, no comparison between systems.

| Measure | L1 | A1 | A2 |
|---|---|---|---|
| Row agreement: the row the system names is the oracle's row (cases with one oracle row) | 654 of 711 (92.0%, 95% CI 89.7 to 94.1) | 613 of 711 (86.2%, 95% CI 83.1 to 89.3) | 629 of 711 (88.5%, 95% CI 85.7 to 91.2) |
| Latest entry: a cited lipid, SBP, smoking or eGFR entry is the one the oracle reads (claims) | 2282 of 2285 (99.9%, 95% CI 99.6 to 100.0) | 2236 of 2245 (99.6%, 95% CI 99.1 to 99.9) | 2292 of 2301 (99.6%, 95% CI 99.2 to 100.0) |
| C1 pair: correct on the patient's C0 case and on the C1 case | 68 of 79 (86.1%, 95% CI 78.8 to 92.5) | 73 of 79 (92.4%, 95% CI 87.0 to 97.5) | 74 of 79 (93.7%, 95% CI 88.5 to 98.7) |
| C3a pair: correct on the patient's C0 case and on the C3a case | 67 of 80 (83.8%, 95% CI 75.0 to 91.3) | 65 of 80 (81.3%, 95% CI 72.5 to 88.8) | 65 of 80 (81.3%, 95% CI 72.5 to 88.8) |

Row agreement by condition (C1 has no single oracle row; C2a leaves out the cases where more than one row remains possible):

| Condition | L1 | A1 | A2 |
|---|---|---|---|
| C0 record as is | 190 of 200 (95.0%, 95% CI 92.0 to 97.5) | 182 of 200 (91.0%, 95% CI 87.5 to 94.5) | 182 of 200 (91.0%, 95% CI 87.0 to 94.5) |
| C2a non-deciding input deleted | 104 of 112 (92.9%, 95% CI 88.2 to 97.2) | 109 of 112 (97.3%, 95% CI 94.6 to 100.0) | 107 of 112 (95.5%, 95% CI 92.1 to 98.3) |
| C2b smoking deleted, same label either way | 33 of 34 (97.1%, 95% CI 90.3 to 100.0) | 33 of 34 (97.1%, 95% CI 90.3 to 100.0) | 33 of 34 (97.1%, 95% CI 90.3 to 100.0) |
| C3a reason only in a note | 75 of 80 (93.8%, 95% CI 88.8 to 98.8) | 70 of 80 (87.5%, 95% CI 80.0 to 93.8) | 71 of 80 (88.8%, 95% CI 82.5 to 95.0) |
| C3b reason where no statin is indicated | 28 of 40 (70.0%, 95% CI 55.0 to 82.5) | 35 of 40 (87.5%, 95% CI 77.5 to 97.5) | 35 of 40 (87.5%, 95% CI 77.5 to 97.5) |
| C4 distractor in a note | 111 of 120 (92.5%, 95% CI 87.5 to 96.7) | 100 of 120 (83.3%, 95% CI 76.7 to 89.2) | 101 of 120 (84.2%, 95% CI 77.5 to 90.0) |
| C5 one value moved across a threshold | 113 of 125 (90.4%, 95% CI 85.0 to 95.2) | 84 of 125 (67.2%, 95% CI 57.1 to 76.8) | 100 of 125 (80.0%, 95% CI 73.0 to 86.8) |

Cases whose oracle row is 0 (ON_THERAPY, where the row is the status): 160. Forced fallbacks among the cases counted: L1 0, A1 0, A2 7 (a forced fallback does not agree).

Row agreement against status, cases with one oracle row:

| | L1 | A1 | A2 |
|---|---|---|---|
| Status correct, row agrees | 643 | 599 | 614 |
| Status correct, row differs | 13 | 21 | 21 |
| Status wrong, row agrees | 11 | 14 | 15 |
| Status wrong, row differs | 44 | 77 | 61 |

Latest entry, claims by kind and by input:

| | L1 | A1 | A2 |
|---|---|---|---|
| latest | 2282 | 2236 | 2292 |
| another date | 3 | 7 | 9 |
| mixed | 0 | 0 | 0 |
| not a row | 0 | 2 | 0 |
| no entry | 0 | 0 | 0 |
| lipid panel: latest of claims | 575 of 575 | 584 of 584 | 584 of 584 |
| sbp: latest of claims | 570 of 570 | 563 of 568 | 566 of 571 |
| smoking: latest of claims | 544 of 544 | 521 of 524 | 547 of 549 |
| egfr: latest of claims | 593 of 596 | 568 of 569 | 595 of 597 |
| latest, citing a tied row other than the oracle's | 0 | 0 | 0 |

C1 and C3a pairs, C0 case against the edited case:

| | L1 | A1 | A2 |
|---|---|---|---|
| C1: both correct | 68 | 73 | 74 |
| C1: C0 correct, edited wrong | 5 | 1 | 1 |
| C1: C0 wrong, edited correct | 6 | 5 | 4 |
| C1: both wrong | 0 | 0 | 0 |
| C3a: both correct | 67 | 65 | 65 |
| C3a: C0 correct, edited wrong | 7 | 4 | 5 |
| C3a: C0 wrong, edited correct | 4 | 7 | 7 |
| C3a: both wrong | 2 | 4 | 3 |

L1 is shown the last three values of each lab code, so its latest-entry rate is not comparable with the agents'. A latest entry does not show that the entry supports the claim. The pair measures re-read the same outputs as C1 and C3a accuracy; they are not new evidence.

## 8. Post hoc, not pre-specified (DEVIATIONS D-4)

What the wrong answers on C5 look like. Of A2's 26 wrong answers on C5, all 26 cite the moved value as recorded; in 24, every input the answer key's row needs matches the answer key and the status is still wrong (rule misapplied; L1 10 of 13, A1 22 of 42); 25 passed every verifier check, which does not check which row applies. The categories were fixed before any C5 answer was read: [results/run1_c5_posthoc/REPORT.md](results/run1_c5_posthoc/REPORT.md).

What the repair changed on C5: 16 of A1's wrong answers became right and 0 of its right answers became wrong (table 6 of the report). All 16 were CANNOT_DETERMINE first drafts that failed check 4 (an absence or a missing input is not confirmed by the query). No wrong first draft with any other status became right: the answers that became right were drafts that called a recorded input missing, not drafts that applied the wrong row to the values they cited.

## 9. Read with these limits

- The verifier checks provenance and arithmetic only. A2's final answers pass its checks or are forced, by construction, so A2's check results are not independent evidence that its answers are grounded. Whether every needed fact is cited, is the latest value, and supports the claim is not measured.
- H1 to H3 compare designs. None sets an absolute level a system must reach.
- The primary outcome averages edits that must change the answer (C1, C3a, C5) and edits that must not (C2a, C2b, C3b, C4); section 3 shows them apart.
- L1's prompt held everything the oracle uses and every planted sentence, so A2 − L1 does not cover records where one prompt cannot hold what the answer needs.
- R0 and R1 contain the oracle.
- The 5-point margin of H3 part 2 is a design choice; the protocol does not justify its size.
- H3 part 1 could not resolve at the rates observed. SPEC sec. 7 sized the study for estimation, not for a formal test, and gave about 20% against 5% on 80 C1 cases as the difference H3 could detect; A2 gave a fabricated answer in 1 of 79 and A1 in 1 of 79. C1 is also mostly one kind of deletion: 64 of its 79 cases delete the lipid panel (section 6).
- Each edit changes one fact, not one record entry: an LDL-C twin also moves TC by the same amount, and a smoking edit also changes the notes rendered from the record.
- Intervals cover resampling of these patients, for this model, configuration and run, not run-to-run variation. Runs 2 and 3 (temperature 0.7) measure agreement across decoding settings, not repeats of run 1.
- H1 to H3 and their measures were written on 2026-11-20 (`9827757`), before the GPU development runs; since then only the article "a" was added to H1.
- Synthetic patients; ground truth is the guideline as encoded, not clinical judgment. The mix of cases is designed, so no count is a prevalence.

All model outputs and traces, the run manifests and the test set are released with these results (PROTOCOL sec. 15): GitHub Release [`results-run1`](https://github.com/starriet9/gapcheck/releases/tag/results-run1); `make rescore-run1` re-scores them.
