# DEVIATIONS

Departures from `PROTOCOL.md` after the protocol tag (policy: `PROTOCOL.md` sec. 12).

**7 entries as of 2026-12-09. No entry changes a result the protocol specifies: no pre-specified number, interval or verdict is computed differently, and `src/gapcheck/score.py` and the score file are unchanged.**

| Entry | What | Decided | Effect on results |
|---|---|---|---|
| D-1 | Three exploratory measures added to what is reported | before any model output | none (additions, labelled exploratory) |
| D-2 | Runner fix: run 1 on a second RunPod account | before any model output | none |
| D-3 | Results page brought in line with the reporting rules of sec. 10 | after model outputs were seen | none (display only) |
| D-4 | Post hoc description of the wrong answers on C5; the page's example taken from the test run by a fixed rule | after model outputs were seen | none (labelled post hoc) |
| D-5 | Four passages added to `RESULTS.md` after a review, one of which says that a protocol sentence about R1 is wrong; a check that thinking was off | after model outputs were seen | none |
| D-6 | The author's sentences on the page and in the README, and corrections after independent readings, before and after publication | after model outputs were seen | none |
| D-7 | The primary outcome on the page's first screen, before the three rows that sec. 10 names as the first display | after model outputs were seen | none (order, displays and wording) |

D-3 to D-7 changed reporting code and text outside the paths that sec. 12 allows for a code change after the tag; nothing that a run or the scorer executes changed. The dates of D-3 to D-7 are local dates (UTC+9). Two record-keeping lapses in run 1 that are not departures from the protocol are in `RUNS.md` secs. 4 and 6.

This file was shortened on 2026-12-09 to what a reader needs in order to judge the results. No entry was removed. The full text of every entry as first written, with its numbered items and every file and sentence it names, is [this file at commit `62497ff`](https://github.com/starriet9/gapcheck/blob/62497ff0494d625eb6704d07a913815593a1edc1/DEVIATIONS.md).

## What counts

- A deviation: anything done differently from the tagged protocol that touches the test set, the systems, the prompts, the model or its settings, the scoring, the analysis, or what is reported.
- Not a deviation, logged in `RUNS.md` instead: a crash and the resumed run; use of the fallback beacon under the rule in sec. 13; raising the served context length before any model call so that every test case fits (sec. 5).
- Entered here and in `RUNS.md`, marked "runner fix": a code change after the tag that changes only `gpu/`, `tests/gpu/` or `docs/` and alters neither the test set nor the scoring (`PROTOCOL.md` sec. 12).
- Not a deviation: changes made before the tag. They are in the commit history of `SPEC.md` and `PROTOCOL.md`.

## Entry format

```
### D-<n>: <short title> (<date, UTC>)
- Protocol says: <section and sentence>
- Done instead: <what>
- Reason: <why>
- Decided: before the test seed | after the seed, before any model output | after model outputs were seen
- Affects: test set | model outputs | scoring | analysis | reporting
- Effect on results: <the protocol-specified result and the deviating result, side by side, where both can be computed; otherwise why not>
- Commit: <sha>
```

Entries are numbered in the order they are written and are never removed. A deviation decided after model outputs were seen is marked as such wherever its result is shown.

## Entries

### D-1: Three exploratory measures added to what is reported (2026-11-25)
- Protocol says: sec. 8 lists the secondary outcomes 1–10, "All pre-specified"; secs. 7–9 name no other measure.
- Done instead: three measures are added for L1, A1 and A2 on run 1, as k of n with intervals, with no verdict and no comparison between systems: the row the system names is the oracle's row; a cited entry is the latest on record; the same system is correct on a patient's C0 case and on its C1 or C3a case (`RUNS.md` sec. 3a item 8). Nothing pre-specified is changed or dropped.
- Reason: correctness is scored on the status alone, and the verifier checks neither the named row nor whether a cited value is the latest.
- Decided: after the seed, before any model output. Development outputs and counts of the test set that involve no model output were known.
- Affects: analysis | reporting (additions only)
- Effect on results: none. Shown after the pre-specified outcomes, marked "exploratory, not pre-specified (D-1)".
- Commit: `b3413b5`

### D-2: Runner fix, so that run 1 can use a second RunPod account (2026-11-26)
- Protocol says: sec. 12 allows a code change that alters neither the test set nor the scoring, in `gpu/`, `tests/gpu/`, `docs/`, `RUNS.md`, `DEVIATIONS.md` and `results/` only, and asks for it to be logged here. This entry is that log; it is not a departure.
- Done instead: the runner reads its API key from a file that can be set, and a first session accepts commits after the tag that change only those paths (before, only a resumed session did).
- Reason: another project uses the RunPod account the runner read, and two runs on one account would mix the balance that each run's watchdog watches.
- Decided: after the seed, before any model output.
- Affects: none of the listed (the runner only)
- Effect on results: none.
- Commit: `b80be62`

### D-3: Reporting and release code after run 1 was scored: the results page brought in line with sec. 10 (2026-11-28)
- Protocol says: sec. 10 (counts as "k of n (p%, 95% CI lo to hi)"; A1 shown wherever A2 is; A2 − A1 reported wherever H1 is); sec. 12 (the paths named in D-2).
- Done instead: the page code, written before any result existed, was changed after run 1 was scored, outside the paths of sec. 12, so that the page follows sec. 10: the verdict words with their differences and intervals, A1's primary outcome beside A2's and L1's, and intervals in the three rows, the weakest condition and the verifier checks. L1 is named "whole record in one prompt"; "single model call" was wrong, because it may call the risk calculator. Rates are rounded with halves away from zero (81.25 shows as 81.3; before, 81.2), and an interval limit just off 0 is shown with two decimals (−0.04, not 0). Added for reporting only: `scripts/results_md.py`, which writes `RESULTS.md` from the score files, and `make rescore-run1`. Nothing a run executes changed; runs 2 and 3 start from a branch that descends from `2e65cd3` without this commit.
- Reason: a review on 2026-11-28 found that the page left out the verdict words, A1's primary outcome and most intervals that sec. 10 requires.
- Decided: after model outputs were seen.
- Affects: reporting
- Effect on results: none. On the page, the two changes of display above (exact halves, and a limit just off 0) are the only numeric changes.
- Commit: `b2369df` (the code); `e3c6f03` (`RESULTS.md`, Figure 1 and the rebuilt page)

### D-4: Post hoc description of the wrong answers on C5, and the page's example from the test run (2026-11-28)
- Protocol says: sec. 10, "Examples shown with the results are chosen by the author and labelled as such"; secs. 7 to 9 hold no analysis of why answers are wrong.
- Done instead: the wrong answers on C5, A2's weakest condition, are counted by category in `results/run1_c5_posthoc/`, labelled post hoc. The categories, the tables and the rule for the example were committed before the script read any model answer on C5. The page's "Where it failed" example is a wrong A2 answer from run 1, picked by that rule and not by hand, in place of a development example. After the script's first run on the test set, one tag was added and one table completed as the plan says; no category count changed. The report's summary paragraph is not script output: it was written after the tables were read, and the notes to the clinician of A2's wrong answers, except the smoking twin's, were read for it. The three C5 smoking twins hold planted test sentences; they are counted by code and not read by hand. The page and report code changed outside the paths of sec. 12.
- Reason: the pre-specified outcomes show where the agent is weakest, not what its wrong answers there look like.
- Decided: after model outputs were seen (the aggregate C5 rates and the D-1 measures). No model answer on a C5 case had been read.
- Affects: reporting only
- Effect on results: none.
- Commits: `bd0381f` (plan and script); `dbadac1` (output); `053dea6` (page and reports)

### D-5: Four passages added to the results page after a review, and a check that thinking was off (2026-12-05)
- Protocol says: sec. 5, "R0 and R1 contain the oracle, so they are correct by construction on C0, C1, C2a, C2b and C5"; sec. 6 fixes thinking off.
- Done instead: four passages were added to `RESULTS.md`, each computed from files already committed.
  1. A2 − A1 by condition: C5 gives +1.6 of the +1.5 points on the primary outcome, and the other seven conditions together −0.1.
  2. The sentence of sec. 5 quoted above holds for R0 only. R1's keyword rules read the notes of every case, and R1 scored 198 of 200 on C0 and 123 of 125 on C5. The sentence is left as tagged.
  3. Post hoc (D-4): all 16 answers that the verifier's repair turned from wrong to right on C5 were CANNOT_DETERMINE first drafts that failed check 4.
  4. H3 part 1 could not resolve: the study was sized for about 20% against 5%, and A1 and A2 each gave 1 fabricated answer in 79.
- Also: a check that thinking was off in run 1 (`RUNS.md` sec. 4). The server's command line carried `reasoning_effort: medium` and every request carried `enable_thinking: false`; no collected file shows which applied. This entry first said that the token counts "agree with thinking off"; more exactly, they are consistent with thinking off and cannot exclude a reasoning block inside a long turn.
- Reason: on 2026-12-04 an LLM that had not seen the project was asked to name the weakest points. Four were not stated plainly in `RESULTS.md`; a fifth asked whether thinking was really off.
- Decided: after model outputs were seen.
- Affects: reporting only (`scripts/results_md.py` and `RESULTS.md`, outside the paths of sec. 12; `RUNS.md` sec. 4 and `results/run1_thinking_check/`, allowed paths)
- Effect on results: none.
- Commit: `85f0d15`

### D-6: The author's sentences on the page and in the README, and corrections after an independent reading (2026-12-05)
- Protocol says: sec. 10 (k and n with every rate; A2's forced fallbacks with A2's result; A1 beside A2); sec. 12 (the paths named in D-2).
- Done instead: the author's sentences on the page and in the README were written after the results were seen. They give counts, A1 beside A2 and A2's forced fallbacks, and say which comparisons are descriptive or post hoc. Corrections followed independent readings; no number in the result files changed.
  - Before publication (2026-12-05 to 12-07): a sentence that was already public was wrong. The page said that the records and the model sat on the same machine; in run 1 the model ran on a rented GPU reached through the provider's HTTPS proxy, so the synthetic records were sent to it. The README's sentence on R0 and R1 was brought in line with D-5, and three passages of D-5 were reworded. The order and form of the page and the README were changed so that they read faster; the three rows still come first (sec. 10).
  - After publication (2026-12-09), when an LLM reader was given only the public repository: runs 2 and 3 are run at temperature 0.7 and are not "repeat" runs, as the README and the page called them. The README's sentence on R1 names C4 (116 of 120) beside C0 and C5. `RESULTS.md` and the README say that differences are computed before rounding (89.9% and 91.3% stand beside −1.3 points). `docs/TRIPOD-LLM.md` counted six entries here where there are seven. The README shows the page's figure of the primary outcome and Figure 1. Two pre-publication helper scripts that take no part in the test, the scoring or the page were removed. This file was shortened.
  - The full text numbers the changes before publication as items 1 to 10; other files cite them by number.
- Reason: before publication, the new text was given to an LLM with no access to the working context, asked to check every number against the result files and to name what a skeptical reader would object to. In the new sentences it found one wrong count and several places that did not follow sec. 10, corrected before the commit.
- Decided: after model outputs were seen.
- Affects: reporting only (outside the paths of sec. 12)
- Effect on results: none.
- Commit: `3832f6d`; the changes of 2026-12-09 in the commit that adds them

### D-7: The page states the primary outcome on its first screen, before the three rows (2026-12-08)
- Protocol says: sec. 10, "Results are shown first as three rows that follow one example patient's edits: record as is (C0), one sentence added to a note (C3a) and lipid panel deleted (C1, any deciding input)."
- Done instead: the three rows are still the first display of the results section, unchanged. Above them, under the page's title, the primary outcome is shown as a small figure (L1, A2 and A1 with their 95% intervals, headed "The agent did not beat the single prompt"), with A2 − L1 and A2 − A1 in words. It is not the bar chart of the five systems that sec. 10 rules out. Also changed:
  - three displays added, of numbers the page already gave: a bar of the 125 C5 records (83 right before and after the verifier, 16 turned right by it, 26 still wrong), the example of D-4 on a scale of LDL-C, and that example as a fourth tab of the first-screen card, labelled "Wrong answer";
  - numbers added in words, all less favourable to the agent than the three rows: L1 beside A2 and A1 on the weakest condition (112 of 125 against 99 and 83), a table of all eight conditions, and GAP sensitivity with the false gap alerts;
  - wording corrected, among it: a count that gave the +1.5 points of the primary outcome as if it were the gain on C5; "the verifier never sees the answer key" (it never sees a record's expected answer, and it knows which inputs each guideline row needs); a timeline entry that attached the physician's reply to the first upstream fix (it confirmed the two findings of the second); the sentence on L1's prompt, which now says that the comparison does not cover records where one prompt cannot hold what the answer needs (`RUNS.md` sec. 3a item 6); and Figure 1's label "by construction" for R1 (now "R1 where the answer key alone decides", see D-5).
- Reason: two LLM readers, given only the page and the README, read the old order as favourable numbers first (A2 has 94.0%, 90.0% and 98.7% on the three rows) and found no result on the first screen. Stating the primary outcome first departs from the sentence above in the direction of showing the unfavourable result earlier.
- Decided: after model outputs were seen.
- Affects: reporting only (outside the paths of sec. 12)
- Effect on results: none. Every number on the first screen and in the three displays is one the page already showed.
- Commit: `3832f6d`
