# DEVIATIONS

Departures from `PROTOCOL.md` after the protocol tag (policy: `PROTOCOL.md` sec. 12).

**4 entries as of 2026-11-28. D-1 adds three exploratory measures and D-2 is a runner fix, both made before any model output; D-3 is reporting and release code changed after the results were seen, outside the paths sec. 12 allows for a code change after the tag (no number changes); D-4 is a post hoc description of the wrong answers on C5 and an example on the page from the test run, chosen by a rule fixed before any C5 answer was read. No entry changes a result the protocol specifies. Two record-keeping lapses in run 1 that are not departures from the protocol (the model table of `RUNS.md` sec. 4 was filled after the run; the pod's own log files were not collected) are in `RUNS.md` secs. 4 and 6.** This line is re-dated every time results or this file are updated. Records made after the tag and before any model output are in `RUNS.md` sec. 3a.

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
- Protocol says: sec. 8, "All pre-specified, all with 95% intervals from the same bootstrap, all on run 1 unless stated", followed by secondary outcomes 1–10. Secs. 7–9 name no other measure.
- Done instead: nothing pre-specified is changed or dropped. Three measures are added and reported as exploratory, for L1, A1 and A2 on run 1, each as k of n with the interval of sec. 7, with no verdict and no comparison between systems: (a) row agreement, the row the system names (`benefit_group`) is the oracle's row; (b) latest entry, a cited lipid, systolic BP, smoking or eGFR entry is the latest on record; (c) C1 and C3a pair consistency, the same system is correct on the patient's C0 case and on the edited case. Definitions: `RUNS.md` sec. 3a item 8. Code: `results/exploratory.py`, sha256 in `RUNS.md`.
- Reason: the sec. 1 question asks whether each part of the statement is documented and whether the answer changes with the deciding entry. Two reviews of the protocol's logic (2026-11-24) and the author's own reading found parts that the pre-specified measures leave open: correctness is scored on the status alone, the verifier does not check the named row or whether a cited value is the latest (`SPEC.md` sec. 6.2), and C1 and C3a are scored on the edited case alone. All three can be computed from the saved outputs without a model call.
- Decided: after the seed, before any model output. Known at the time: every development output (the definitions were checked on development runs) and counts of the test set that involve no model output: cases per condition and, from `--inputs-only`, the cases left out of row agreement, the row-0 cases, the cases with no entry per input, the cases with a tie, and the C1 and C3a pairs.
- Affects: analysis | reporting (additions only)
- Effect on results: none on any protocol-specified result. No pre-specified number, interval or verdict is computed differently, and `src/gapcheck/score.py` is unchanged. The added measures have no protocol-specified counterpart, so nothing is shown side by side. They are shown after the pre-specified outcomes, marked "exploratory, not pre-specified (D-1)".
- Commit: `b3413b5`

### D-2: Runner fix, so that run 1 can use a second RunPod account (2026-11-26)
- Protocol says: sec. 12, "A code change that alters neither the test set nor the scoring (for example a crash fix in the runner) is logged in `RUNS.md` and `DEVIATIONS.md` with its commit. Such a fix may change only `gpu/`, `tests/gpu/`, `docs/`, `RUNS.md`, `DEVIATIONS.md` and `results/`". The protocol names no RunPod account. This entry is that log; it is not a departure from the protocol.
- Done instead: (1) `gpu/rpapi.py` reads the API key from the file named by `GAPCHECK_RUNPOD_KEY_FILE` when it is set, and from `~/.config/runpod/api_key` otherwise, as before. A session records the file's path (never the key) and refuses a resume that reads another file. (2) The runner refused a first session at a commit that changes `gpu/` after the tag, and allowed such a commit only for a resume (`--runner-fix`). With `--runner-fix`, a first session now accepts commits after the tag that change only the paths sec. 12 allows, and records them (`tag_runner_fix` in `session.json` and `status.json`, and the merged manifest's note). A change to `src/`, `scripts/`, `configs/`, the prompts or the protocol is still refused. (3) Two related fixes: a rename after the tag is now checked under its old path as well as its new one (before, moving a file into `gpu/` would have been checked as a `gpu/` change only), and the key file must be an absolute path or start with `~/`, so that the watchdog, which runs in `gpu/`, reads the same file. (4) `wait.log`, released with the run, is scrubbed of local paths like the other released files. Tests in `tests/gpu/`; `docs/SERVING.md`, `gpu/README.md`.
- Reason: another project uses the RunPod account the runner read, and two runs on one account would mix the balance that each run's watchdog watches (`docs/SERVING.md`). Run 1 therefore uses a second account. Its key path was fixed in the code, and the runner's first-session check was stricter than sec. 12.
- Decided: after the seed, before any model output.
- Affects: none of the listed (the runner only: which RunPod account the pods are billed to)
- Effect on results: none. The test set, the systems, the prompts, the model, the server and decoding settings, the GPU type and the scoring are unchanged.
- Commit: b80be62

### D-3: Reporting and release code after run 1 was scored: the results page brought in line with sec. 10 (2026-11-28)
- Protocol says: sec. 10, "Counts are written with their denominator first and then the rate: 'k of n (p%, 95% CI lo to hi)'" and "Wherever A2's accuracy is shown, A1's (the same run before verification) is shown with it, and the difference A2 − A1 on the primary outcome is reported wherever H1 is reported"; `RUNS.md` sec. 3a item 7: each verdict is written as the verdict word, then the paired difference with its interval. Sec. 12 also limits a code change after the tag to `gpu/`, `tests/gpu/`, `docs/`, `RUNS.md`, `DEVIATIONS.md` and `results/`. This change is outside that list (`scripts/`, `Makefile`, `tests/test_site_build.py`, `RESULTS.md`), so it departs from that path list, and from no rule on the test set, the systems, the scoring or the analysis. It was made after run 1 was complete, and nothing a run executes (`src/`, `gpu/`, `configs/`, the run and scoring scripts) changed. The runner refuses a run at a commit that contains it, and that check is not loosened: runs 2 and 3 start from a branch that descends from `2e65cd3` without this commit.
- Done instead: `scripts/site_build.py` (written before the tag), `site/config.json`, `site/log.json` and `site/style.css` were changed after run 1 was scored, so that the page shows the verdict words of H1, H2 and H3 with their differences and intervals; A1's primary outcome beside A2's and L1's; an interval with every rate in the three rows, the weakest condition and the verifier checks; L1 named "whole record in one prompt" (it may call the risk calculator, so a case takes several model calls, and "single model call" was wrong); a link to `RESULTS.md`; Figure 1 open by default, with a caption that says where R1 falls below the answer key; the timeline heading as whole days from the first commit to the scored run (9, where it said 10); the header line ("pre-registered test run" in place of "open source") and its link ("Test results"); the verifier tile ("passed the checks on the second draft" in place of "repaired"); the timeline rows for the release and for run 1 (cost, and the log files that were not collected); the labels "Tools alone" and "The verifier and its one repair" removed; L1 described as one conversation in the list of systems (`SPEC.md` keeps "One model call"); a limit just off 0 shown with two decimals (−0.04, not 0); Figure 1's hover text with the same names and rounding; and a line on the page that says the display was revised after the results were seen. Rates and differences are rounded to one decimal with halves away from zero (81.25 shows as 81.3; before, 81.2). `tests/test_site_build.py` follows the new text. Added after the results, for reporting and release only: `scripts/results_md.py`, which writes `RESULTS.md` and copies every number from the score files; and `make rescore-run1` (`Makefile`, `docs/REPRODUCE.md`), which re-scores run 1 from its released outputs (sec. 15).
- Reason: a review of the drafts on 2026-11-28 found that the page code, written before any result existed, left out the verdict words, A1's primary outcome and most intervals that sec. 10 and `RUNS.md` sec. 3a item 7 require, and called L1 a single model call.
- Decided: after model outputs were seen.
- Affects: reporting (how the page shows the numbers; no scoring code changes)
- Effect on results: none. No number, interval or verdict is computed differently; `src/gapcheck/score.py` and the score file are unchanged. The only numeric change on the page is the rounding of exact halves in the last decimal.
- Commit: `b2369df` (the code); `RESULTS.md`, Figure 1 and the rebuilt page that this code wrote: `e3c6f03`

### D-4: Post hoc description of the wrong answers on C5, and the page's example from the test run (2026-11-28)
- Protocol says: sec. 10, "Examples shown with the results are chosen by the author and labelled as such"; the outcomes and analyses are those of secs. 7 to 9, and none of them describes why answers are wrong. Sec. 12 limits a code change after the tag to `gpu/`, `tests/gpu/`, `docs/`, `RUNS.md`, `DEVIATIONS.md` and `results/`.
- Done instead: the wrong answers of L1, A1 and A2 on C5, A2's weakest condition, are counted by category in `results/run1_c5_posthoc/`. The categories, the tables and the rule for the example are fixed in `PLAN.md`, committed with the script `analyze.py` (tried on development runs only) before the script read any model answer on C5; `REPORT.md` and `c5_posthoc.json` are its output, labelled post hoc. The page's "Where it failed" entry shows one wrong A2 answer on C5 from run 1, in place of a development example. It is not chosen by hand: it is the first, in an order set by the test seed, of the most common category among A2's wrong answers that passed the verifier (`PLAN.md`). `scripts/select_failures.py`, written before the tag, lists cases for the author to read; it is not used for the example, and the report gives the category of its C5 candidate. The analysis files are in `results/`. The page change (`site/card_pick.json`, `site/config.json`, `scripts/site_card.py`, `scripts/site_build.py`) is outside the paths of sec. 12, like D-3.
- Test phrasings: the three C5 smoking twins each hold a planted test sentence. They are counted by code but not read by hand, and they cannot be the example. No person or agent opens `deltas.jsonl`, `edit_ledger.csv` or the phrase files (`PLAN.md`).
- Reason: the pre-specified outcomes show where the agent is weakest, not what its wrong answers there look like; and a test-run example chosen by a fixed rule says more than a development example.
- Decided: after model outputs were seen (the aggregate C5 rates and the D-1 measures). No model answer on a C5 case had been read, and `scripts/select_failures.py` had not been run on run 1.
- Affects: reporting only (a labelled post hoc section, and the page's example).
- Effect on results: none. No pre-specified number, interval or verdict changes.
- Commits: plan and script <to be filled>; output <to be filled>; page <to be filled>
