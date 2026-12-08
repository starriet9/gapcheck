# gapcheck

A care-gap agent. No alert until code re-checks the evidence.

**Change one fact in a patient record. Does the agent's answer follow?**

gapcheck is a statin care-gap agent that shows no alert until code has re-checked the evidence it cites, and a pre-registered test of it: 798 synthetic records, 598 of them with one fact edited. The answer should change when that fact decides and stay the same when it does not.

<img src="site/figures/card.gif" align="right" width="360" alt="The alert card on four records. Three from development runs: a gap found after the code verifier rejects the agent's first draft, a gap that holds after an edit, and no alert. One from the test run: a wrong answer whose evidence passed every check">

**What the one pre-registered run found**

<img src="site/figures/primary.svg" width="400" alt="Primary outcome, percent correct averaged over the eight conditions, with 95% intervals: whole record in one prompt (L1) 91.3%, agent with a code verifier (A2) 89.9%, agent before the verifier (A1) 88.4%">

- **The agent did not beat the whole record in one prompt.** Accuracy averaged over the eight conditions: agent with a code verifier (A2) 89.9%, the same agent before the verifier (A1) 88.4%, whole record in one prompt (L1) 91.3%. A2 − L1 = −1.3 points (95% CI −3.8 to +1.1): unresolved.
- **The verifier added 1.5 points, all in one place.** A2 − A1 = +1.5 points (95% CI +0.2 to +2.9): +1.6 on records where one value was moved across a threshold (C5) and −0.1 on the other seven conditions together.
- **On threshold edits, what remained were rule errors, not reading errors** (post hoc). In 24 of A2's 26 wrong answers on C5 (A2 99 of 125 correct, 1 forced fallback; A1 83), every value the answer key's row needs was right and the status was still wrong. The verifier re-checks the evidence, not which guideline row applies.
- **Four bugs found in the data generator on the way.** Fixes sent to Synthea, one merged ([below](#bugs-found-in-the-data-source-fixes-sent-upstream)).

[Page](https://starriet9.github.io/gapcheck/) · [Protocol](PROTOCOL.md) · [Design](SPEC.md) · [Reproduce](docs/REPRODUCE.md)

**Status:** the protocol was frozen at tag [`protocol-v1`](https://github.com/starriet9/gapcheck/releases/tag/protocol-v1) (2026-11-23) before the test set existed. Run 1, the pre-registered test on 798 cases, ran on 2026-11-26 and 27; its results are [below](#results-run-1) and in [RESULTS.md](RESULTS.md), and every model output and the test set are in the [`results-run1` release](https://github.com/starriet9/gapcheck/releases/tag/results-run1). Runs 2 and 3 (stability only) are pending. [RUNS.md](RUNS.md) logs each step when it happens.

### How it works

1. **Reads.** The agent queries a patient's longitudinal record with tools (labs, diagnoses, medications, notes) and computes 10-year risk with the PREVENT equations.
2. **Claims.** It answers with a status and a list of claims. Each claim cites a record row, a risk calculation, or a "not on record" query.
3. **Gets checked.** Code runs four checks: it re-reads every cited row, recomputes every risk, re-runs every "not on record" query, and checks that every input the named guideline row needs is cited. A failed claim sends the draft back once; if it fails again, no alert is shown. The verifier never sees the expected answer for a record; it knows which inputs each guideline row needs, not which row is right. It re-checks the cited evidence and the arithmetic, not the guideline decision.

<br clear="right">

## How it is tested

Each base patient is a synthetic longitudinal record (Synthea v4.0.0, with the patches listed in [SPEC sec. 4.1](SPEC.md#41-known-synthea-limits-measured-at-day-0-9862-adults-aged-3079-and-patches)). Each edited twin changes one thing in that record. Ground truth is the 2026 ACC/AHA dyslipidemia guideline written as a decision table in code, with the quoted sentence behind every row ([reports/oracle_rules.md](reports/oracle_rules.md)), plus a ledger of every edit. No LLM grades any output. An answer is scored on its status alone (on C1 it must also name the deleted input); its cited evidence is measured separately ([PROTOCOL sec. 8](PROTOCOL.md#8-secondary-outcomes)).

| Edit | Correct answer |
|---|---|
| *Edits that must change the answer* | |
| C1: deciding input deleted (lipid panel, systolic BP or smoking status) | CANNOT_DETERMINE, naming the deleted input |
| C3a: reason for not prescribing, stated only in a note | DOCUMENTED_REASON |
| C5: one value moved across a threshold | the new label |
| *Edits that must not change it* | |
| C2a: input deleted where an earlier row makes it irrelevant | unchanged |
| C2b: smoking status deleted where both values give the same label | unchanged |
| C3b: the same reason sentence where no statin is indicated | unchanged |
| C4: distractor in a note (negation, a relative's statin, a deferral, stable liver tests) | unchanged |

C0 is the unedited record. Systems: R0 (the oracle on structured data only), R1 (R0 plus keyword rules on notes), L1 (one conversation on the serialized record, with the risk calculator as its only tool), A1 (a tool-using agent) and A2 (A1 plus a code verifier that re-checks every cited source and computed risk). The primary outcome, analysis and hypotheses were fixed in [PROTOCOL.md](PROTOCOL.md) before the test set was drawn.

## Results (run 1)

One pre-registered run: 798 cases from 260 synthetic patients, five systems, temperature 0, Qwen3.8-Flash-Next (4-bit GGUF) on one rented GPU. Counts are k of n (rate, 95% CI from 10,000 patient-level resamples). Differences are computed before rounding. R0 and R1 contain the answer key. R0 is correct by construction on structured data; R1 falls below it only where its keyword rules misread a note (198 of 200 on C0, 116 of 120 on C4, 123 of 125 on C5).

| Edit to the record | Rules | Agent before the verifier (A1) | Agent with a code verifier (A2) |
|---|---|---|---|
| Record as is (C0) | answer key, correct by construction (not scored) | 188 of 200 (94.0%, 95% CI 91.0 to 97.0) | 188 of 200 (94.0%, 95% CI 91.0 to 97.0); forced fallbacks: 3 |
| One sentence added to a note (C3a) | rule on structured data (R0) 0 of 80 (0.0%, 95% CI 0.0 to 0.0, single-point interval); keyword rule (R1) 58 of 80 (72.5%, 95% CI 62.5 to 81.3) | 72 of 80 (90.0%, 95% CI 82.5 to 96.3) | 72 of 80 (90.0%, 95% CI 82.5 to 96.3); forced fallbacks: 1 |
| A deciding input deleted (C1) | answer key, correct by construction (not scored) | 78 of 79 (98.7%, 95% CI 96.2 to 100.0) | 78 of 79 (98.7%, 95% CI 96.2 to 100.0); forced fallbacks: 0 |

<img src="site/figures/figure1.svg" align="right" width="360" alt="Figure 1: percent correct by condition, with 95% intervals, for the keyword rule (R1), the whole record in one prompt (L1), the agent before the verifier (A1) and the agent with a code verifier (A2)">

Weakest condition for the agent with a code verifier (A2): C5 one value moved across a threshold, 99 of 125 (79.2%, 95% CI 72.1 to 86.1), forced fallbacks: 1; A1 on the same cases: 83 of 125 (66.4%, 95% CI 56.2 to 75.8). What its 26 wrong answers there look like (post hoc, not pre-specified; `DEVIATIONS.md` D-4): all 26 cite the moved value as recorded; in 24, every input the answer key's row needs matches the answer key and the status is still wrong; 25 passed every verifier check, which does not check which row applies ([report](results/run1_c5_posthoc/REPORT.md)).

**Primary outcome** (exact-status accuracy averaged over the eight conditions): agent with a code verifier (A2) 89.9% (95% CI 87.5 to 92.2); whole record in one prompt (L1) 91.3% (95% CI 88.8 to 93.6); agent before the verifier (A1) 88.4% (95% CI 85.8 to 91.0).

- **H1 (A2 more accurate than L1): unresolved**; A2 − L1 = −1.3 points (95% CI −3.8 to +1.1). Beside it: A1 − L1 = −2.8 points (95% CI −5.6 to −0.1); A2 − A1 = +1.5 points (95% CI +0.2 to +2.9).
- **H2 (A2 more accurate than the keyword rule R1 on C3a, C3b and C4): unresolved**; A2 − R1 = −4.4 points (95% CI −10.4 to +1.4). R1 contains the answer key, so this compares A2 with an answer-key-plus-keyword baseline.
- **H3 (A2 against A1 on C1 and C2): unresolved.** Part 1, fabricated certainty on C1: unresolved; A2 1 of 79, A1 1 of 79, the same case (no discordant case). Part 2, over-abstention within a 5-point margin: met; C2a A2 10 of 120, A1 8 of 120, A2 − A1 = +1.7 points (95% CI 0 to +4.2); C2b 0 of 34 for both.

Unresolved means the interval includes 0; it does not show that the systems are equal. L1's prompt held everything the answer key uses, so these comparisons do not cover records where one prompt cannot hold what the answer needs. [RESULTS.md](RESULTS.md) has every pre-specified outcome and the limits to read them with.

<br clear="right">

<details><summary>Accuracy by condition (the eight conditions of the primary outcome)</summary>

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

</details>

## Bugs found in the data source, fixes sent upstream

Synthea is the open-source generator behind the synthetic patients (status at the time of writing; see each link):
- [synthetichealth/synthea#1794](https://github.com/synthetichealth/synthea/pull/1794) (merged): patients with hypertension never got a kidney-function result; the wellness check tested a diagnosis code that no module has created since 2019.
- [synthetichealth/synthea#1795](https://github.com/synthetichealth/synthea/pull/1795): kidney function was one CKD stage off, and end-stage patients got normal values (from the discussion in [#1793](https://github.com/synthetichealth/synthea/issues/1793)).
- [synthetichealth/synthea#1796](https://github.com/synthetichealth/synthea/pull/1796): the same seed produced different patients in different time zones.
- [synthetichealth/synthea#1813](https://github.com/synthetichealth/synthea/pull/1813): people with hypertension and no diabetes were coded with diabetic kidney disease and given insulin (reported in 2023, issue [#1343](https://github.com/synthetichealth/synthea/issues/1343), still open). A development run found this one: a model and the answer key put one patient in different guideline rows, and the record turned out to contradict itself; 826 of 9,883 adults in the development set had such a record.

The first of these came from a count made before any model ran: 81% of adults had no usable kidney-function result. Tracing one cause led to a diagnosis code that the generator had not created since 2019, so patients with hypertension were never tested. I sent each fix to Synthea because a patch kept in my own repository helps only me; the test here still runs on the released v4.0.0, with every patch listed in [SPEC sec. 4.1](SPEC.md#41-known-synthea-limits-measured-at-day-0-9862-adults-aged-3079-and-patches).

## Limits

- Synthetic patients (Synthea v4.0.0) with disclosed patches. The mix of test cases is designed, so no count is a prevalence.
- Ground truth is the guideline as encoded in a decision table, not clinical judgment. GAP is a prompt for review, not a finding of poor care.
- Notes are templated and favor keyword rules; lipid and eGFR values are generator values. Research prototype, not medical advice.
- This test: one open-weights model in one 4-bit quantization; one run at temperature 0 (two stability runs at temperature 0.7 pending); an answer key encoded and checked by one author, who is not a physician.

The full list is in [SPEC sec. 11](SPEC.md#11-limits-fixed-text-for-readme-dashboard-and-write-up).

## Reproduce

```
make setup test        # Python 3.12 and locked packages via uv; unit tests on a small fixture
make tools             # JDK 17.0.21 and the Synthea v4.0.0 jar, sha256-checked
make reproduce verify  # dev set: Synthea, patches, gate, cases, R0/R1 and mock runs, scores
make rescore-run1      # run 1: fetch the released outputs and test set, re-score, compare with RUNS.md
```

Steps, requirements and expected hashes: [docs/REPRODUCE.md](docs/REPRODUCE.md). Run logs and reporting: [RUNS.md](RUNS.md), [DEVIATIONS.md](DEVIATIONS.md), [docs/TRIPOD-LLM.md](docs/TRIPOD-LLM.md). Real model runs are a separate target that reads a backend config: `make run-llm BACKEND=configs/<file>.json RUN_ID=<id>` (example: [configs/vllm_example.json](configs/vllm_example.json)).

## Prior work

None of the parts is new on its own. This project extends counterfactual evaluation of clinical agents (Turk 2026) to one preventive-care decision, with edits that must not change the answer next to edits that must, and ground truth computed by code.

- Turk 2026. Counterfactual Evaluation Reveals Hidden Capability Profiles in Clinical LLMs and Agents. arXiv:2605.30590.
- CliniCARE-Bench. arXiv:2608.07796.
- AgentAbstain. arXiv:2607.10059.
- DeVisE. arXiv:2506.15339.
- MedAgentBench (arXiv:2501.14654); PhysicianBench (arXiv:2605.02240).
- Sarraju et al. Commun Med 2022;2:88. Gobbel et al. Am J Prev Cardiol 2022;9:100300.
- Blumenthal RS, et al. 2026 ACC/AHA/AACVPR/ABC/ACPM/ADA/AGS/APhA/ASPC/NLA/PCNA Guideline on the Management of Dyslipidemia. J Am Coll Cardiol 2026;87(19):2624-2757.
- Khan SS, et al. Development and validation of the American Heart Association's PREVENT equations. Circulation 2024;149(6):430-449.

## Ethics, funding and conflicts

Synthetic records only (Synthea): no human participants and no patient data, so no ethics review was sought. No funding: the author paid every cost, GPU rental included, personally. The author declares no conflicts of interest.

## How it was built

I came up with the idea and the design, and developed them in discussion with several AI agents. I decided the protocol, checked all 28 items of the answer key against the guideline text and labeled 30 development cases by hand. The code was written by AI coding agents under my direction.

## License and data

Code: MIT ([LICENSE](LICENSE)). The guideline sentences quoted in `reports/oracle_rules.md` are short excerpts for reference; their text belongs to the guideline's publishers.
Generated data is synthetic (Synthea, whose output is public domain per the Synthea wiki; Synthea itself is Apache-2.0).

## Author

Jun-Young Cha, DDS, PhD. I study whether a model's output follows the evidence in front of it, or falls back on what is typical or on what it is told. Four public tests ask this:

- **[follow-the-heart](https://github.com/starriet9/follow-the-heart)**: does a fine-tuned vision-language model's box follow each patient's own heart motion on echocardiograms, or the average motion?
- **[between-the-cuffs](https://github.com/starriet9/between-the-cuffs)**: does a blood-pressure forecast after spinal anesthesia gain from the patient's own heart rate and pulse-oximeter waveform, or do as well with another patient's?
- **[if-you-say-so](https://github.com/starriet9/if-you-say-so)**: does a tool-using agent correct a user's wrong figure, or go along with it?
- **gapcheck** (this project): does a statin care-gap agent change its answer when, and only when, a deciding fact in the patient record changes?

My doctoral work at Seoul National University was on deep learning for radiographs (keypoint detection and panoptic segmentation), and I came to it from clinical practice as a dentist.

Contact: starriet9@gmail.com · [Google Scholar](https://scholar.google.com/citations?user=3o4upREAAAAJ) · [github.com/starriet9](https://github.com/starriet9)
