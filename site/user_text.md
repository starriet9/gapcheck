<!--
Text the author writes in their own words. scripts/site_build.py puts each
section where it belongs on the page. A section that still holds only its
USER placeholder comment is shown as a marked placeholder, and
`site_build.py --strict` (use it before publishing) stops on it.
Plain paragraphs; [text](url) links and *emphasis* work. Keep it short.
-->

## how_fast
How it was built: I came up with the idea and the design, and developed them in discussion with several AI agents. I decided the protocol, checked all 28 items of the answer key against the guideline text and labeled 30 development cases by hand. The code was written by AI coding agents under my direction.

## upstream
The first of these came from a count made before any model ran: 81% of adults had no usable kidney-function result. Tracing one cause led to a diagnosis code that the generator had not created since 2019, so patients with hypertension were never tested. I sent each fix to Synthea because a patch kept in my own repository helps only me; the test here still runs on the released v4.0.0, with every patch listed in [SPEC sec. 4.1](https://github.com/starriet9/gapcheck/blob/main/SPEC.md#41-known-synthea-limits-measured-at-day-0-9862-adults-aged-3079-and-patches).

## result
**What I take from the test:**

- **The agent did not beat the whole record in one prompt.** A2 − L1 = −1.3 points (95% CI −3.8 to +1.1), so H1 is unresolved: the test shows neither that the agent is better nor that the two are equal. Before the verifier the agent was behind (A1 − L1 = −2.8 points, 95% CI −5.6 to −0.1). By condition (descriptive only, not a pre-registered comparison): A2 was ahead of L1 where a deciding input was deleted (C1) and behind on distractor sentences (C4) and threshold edits (C5); Figure 1 has each. L1's prompt held everything the answer key uses, so this test does not cover records where one prompt cannot hold what the answer needs.
- **The verifier added 1.5 points, all in one place.** A2 − A1 = +1.5 points (95% CI +0.2 to +2.9): +1.6 where one value was moved across a threshold (C5) and −0.1 on the other seven conditions together. Post hoc, on C5: all 16 answers that its repair turned from wrong to right were drafts that called a recorded input missing.
- **On threshold edits, what remained were rule errors, not reading errors** (post hoc). In 24 of A2's 26 wrong answers on C5 (A2 99 of 125 correct, 1 forced fallback; A1 83), every value the answer key's row needs was right and the status was still wrong. The verifier re-checks the evidence; it does not check which guideline row applies. One of the 24 is shown below: the agent cites an LDL-C of 185 mg/dL correctly and then calls it "just below the 160-189 range".

## next
**Next: give the rule to code.** The model finds and cites the values, and code applies the decision table to them. That code would be the answer key's own table, so a new pre-registered test would measure whether the model finds and cites the right values, not whether it applies the guideline. I would read it first on the threshold edits (C5) and on GAP sensitivity, with the other conditions as a check that nothing got worse. This is a plan, not a result.

**Then real notes.** The same test on real clinical notes (MIMIC-IV-Note), with a local model only, following PhysioNet's policy on LLM use (2025-09-24), which restricts sending this data to outside services.

## author
Jun-Young Cha, DDS, PhD. I study whether a model's output follows the evidence in front of it, or falls back on what is typical or on what it is told. Four public tests ask this:

- **[follow-the-heart](https://github.com/starriet9/follow-the-heart)**: does a fine-tuned vision-language model's box follow each patient's own heart motion on echocardiograms, or the average motion?
- **[between-the-cuffs](https://github.com/starriet9/between-the-cuffs)**: does a blood-pressure forecast after spinal anesthesia gain from the patient's own heart rate and pulse-oximeter waveform, or do as well with another patient's?
- **[if-you-say-so](https://github.com/starriet9/if-you-say-so)**: does a tool-using agent correct a user's wrong figure, or go along with it?
- **gapcheck** (this project): does a statin care-gap agent change its answer when, and only when, a deciding fact in the patient record changes?

My doctoral work at Seoul National University was on deep learning for radiographs (keypoint detection and panoptic segmentation), and I came to it from clinical practice as a dentist.

Contact: starriet9@gmail.com · [Google Scholar](https://scholar.google.com/citations?user=3o4upREAAAAJ) · [github.com/starriet9](https://github.com/starriet9)
