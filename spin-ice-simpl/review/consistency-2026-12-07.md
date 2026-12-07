# Consistency review, 7 December 2026

Scope: `README.md` (running log, results 1–16), the first draft of `REPORT.md`, `results/`,
`scripts/` and `literature/` of this folder. No simulation was run for this review: no MuMax3,
no flatspin run, no cloud job. Statistics were recomputed on a CPU from the stored JSON and
JSONL files.

This is not an independent review. It was produced with Claude (Anthropic) in Claude Code, in a
separate session from the one that produced the study, and it has not been checked by a third
party.

**How to reproduce it.** `python review/recompute.py` writes
[`recompute-2026-12-07.json`](recompute-2026-12-07.json). Every "evidence" line below names the
key in that file. The script reruns the six analysis scripts of `scripts/` and compares their
output with the stored files, then recomputes the rest. It carries 40 checks and exits 1 if one
fails; a deliberately wrong expectation made it fail as it should.

**Status of an entry.**
- CONFIRMED: recomputed from the data files, or read directly in the code or in `literature/`.
- SUSPECTED: plausible from what is in the repository, but not provable without a new run or a
  source that is not here.

**Line numbers.** `README.md:N` refers to the README at commit `080d24b`, before the edits of
this review. The draft `REPORT.md` was never committed and is replaced by the rewrite, so it is
cited by section.

**What was done with a finding.** "Fixed" means changed in the file. "Annotated" means a
correction note was added to the README next to the original sentence, in the README's own
style; nothing in the log was deleted. "Proposal" means not applied.

---

## A. Numbers that do not match the data

**A1. Result 12: 2 nm and 2.5 nm agree exactly in 6 of 10 challenges, not 7.** CONFIRMED. Fixed.
- Where: `README.md:315`.
- Evidence: seeds 4108, 4110 and 4112 differ by one island (2.5 %), seed 4113 by eight (20 %);
  the other six are identical. The mean of 2.75 % is right. Key
  `result12.2nm_vs_2.5nm_per_seed_pct`, `result12.2nm_identical_to_2.5nm` = [6, 10].
- Fix: "6 of 10".

**A2. Results 13 and 15: the model was fitted on 32 challenges, not 30.** CONFIRMED. Fixed.
- Where: `README.md:330-332`; draft REPORT, section 4.5 ("fitted on 30 challenges").
- Evidence: `scripts/fs_attack.py:77-78` takes every even seed for calibration and every odd
  seed for the test. Of the 60 challenges 32 are even and 28 odd. Key
  `cheap_model_test_set.calibration_challenges_even_seeds` = 32.
- Fix: "32 challenges".

**A3. Result 10: the quasi-static response does not flip "nothing".** CONFIRMED. Fixed.
- Where: `README.md:234-235` ("the quasi-static answer flips nothing: its distance equals the
  share of islands the pulses flipped").
- Evidence: no island flips in 18 of the 20 challenges (15 of the 17 useful ones), one island
  flips in the other two. Mean distance 46.0 % against 46.3 % of islands flipped by the 5 ns
  pulses. Key `pulsed_rounds.result10.quasi_static_response_flips_no_island`.
- Fix: "flips almost nothing (no island in 18 of 20 challenges, one island in two)".

**A4. Result 14: the row "both repeats are closer than every other sample" measures something
else.** CONFIRMED. Fixed (label and added numbers).
- Where: `README.md:366` (13 % and 12 %); `scripts/stats_analyse.py:49`.
- What is wrong: the script compares the two repeats with the smallest of all 15 sample-pair
  distances, including the 10 pairs that do not involve the reference sample.
- Evidence: against the five other samples' distance to the reference the share is 23 % (all
  30) and 19 % (26 informative). Keys `statistics_runs.near_diagonal.*.
  share_both_repeats_below_closest_of_15_pairs` (0.13, 0.12) and
  `…share_both_repeats_below_closest_other_sample` (0.23, 0.19).
- Fix: label the row as what it is and give both.

**A5. Result 15: the comparison with "another sample" is not like for like, and the conclusion
drawn from it is too strong.** CONFIRMED. Annotated in the README; fixed in the report.
- Where: `README.md:387` (heading "still further off than another sample"), `README.md:419-423`;
  draft REPORT, section 4.5 (row "another sample 20.2 %").
- What is wrong: 20.2 % and 3.8 % come from result 12, i.e. from 10 other challenges at
  80–90 mT. They stand in the column "all 28" and are then compared with 32.3 %, a number from
  the column "15 informative". The 15 informative test challenges lie at 80–90 mT (3),
  85–95 mT (6) and 90–100 mT (6), where all distances are larger.
- Evidence, on the test challenges themselves (other samples exist there only at 5 nm): another
  sample 20.4 % over all 28 and 28.2 % over the 15 informative ones (28.7 % against the 2.5 nm
  reference); jittered repeat 6.2 % and 11.1 %. Key `cheap_model_test_set`.
- Consequence: on informative challenges the fitted point-dipole model (32.3 %) is about as far
  from the micromagnetic response as another sample of the design (about 28 %), not clearly
  further. With 15 challenges the difference is inside the scatter. The stored attack files hold
  no per-challenge predictions, so no interval can be given.
- Fix: like-for-like rows; heading "about as far off as another sample".

**A6. Result 12: "3 nm is worse than 4 nm (11.5 % against 5.7 %)" compares two challenge sets.**
CONFIRMED. Fixed.
- Where: `README.md:318`.
- Evidence: 5.7 % is the 4 nm–2.5 nm difference over all 36 informative challenges of result
  11. On the same 10 challenges it is 3.0 %. Key `result12.mean_distance_to_2.5nm_pct`.
- Fix: "11.5 % against 3.0 % on the same 10 challenges". The conclusion (not monotonic) gets
  stronger.

**A7. Time per micromagnetic response: "18 s" is the unconverged mesh, "140 s" is one run of
four.** CONFIRMED. Annotated in the README; fixed in the report.
- Where: `README.md:505-506` ("about 18 s per response on an L4"); draft REPORT, section 5
  ("140 s on an L4").
- Evidence: median per 2.5 nm response 142–143 s (results 11 and 12), 194 s (near-diagonal
  run), 149 s (random-angle run), 167 s (impostor run). 18 s is the 5 nm mesh. Keys
  `result11.seconds_per_response_median`, `time_and_cost.seconds_per_2.5nm_response_median`,
  `authentication_13_impostors.seconds_per_response_median`.
- Fix: "140–195 s at 2.5 nm".

**A8. Draft REPORT, abstract: "differs from another sample by 22–27 %".** CONFIRMED. Fixed in
the rewrite.
- Evidence: at 2.5 nm the inter-distance is 20.2 % (result 12, one other sample, 10
  challenges); 26.7 % and 29.9 % over all 15 sample pairs (results 14, 16); 23.5 % and 27.6 %
  for the reference against the five others; 21.3 % and 24.4 % on the kept islands. Pooled over
  the 34 informative challenges: reference against others 24.5 % [21.4, 27.7]. Key
  `statistics_runs.pooled.informative_34`.
- Fix: one number with its definition.

**A9. Draft REPORT: "13 impostor samples" (abstract) and "14 in section 4.4" (limitations) were
written before the run existed.** CONFIRMED. Fixed in the rewrite.
- Evidence: the run now exists: 13 other samples on 10 challenges
  (`results/mumax-modal-impostors-80-90mT.jsonl`, 80 rows, no error rows, no duplicates).

**A10. Draft REPORT, section 1: the inequality t_Pred ≥ 2·t_Lat + k·t_Meas is attributed to
Rührmair 2009.** CONFIRMED. Fixed in the rewrite.
- Evidence: `literature/03-simpl-attacks-protocols.md` gives it for Rührmair 2022 (full text
  read) and says of the 2009 abstract: "Nothing on model accuracy, noise or calibration".
  `README.md:562-563` cites it correctly.

**A11. Draft REPORT: "about 0.045 $ per response" and "about 27 $".** CONFIRMED as arithmetic;
the costs themselves are in no data file (see I1). Fixed in the rewrite.
- Evidence: 0.045 $ is 10.75 $ / 240 responses of the near-diagonal run. The other two costed
  runs give 0.035 $ and 0.041 $. The maintainer's total is 26.73 $. Recorded simulation time in
  the seven Modal files is 31.9 GPU-hours; at the rate of the three costed runs (0.82 $ per
  recorded hour) that is 26.2 $. Key `time_and_cost`.
- Fix: "0.035–0.045 $ per response", "26.73 $".

**A12. Result 1: "four to five times".** CONFIRMED. Proposal (minor).
- Where: `README.md:46-47`.
- Evidence: in the 75–80 mT band the ratio of model error to thermal distance is 3.7, 4.5 and
  3.8 for 840, 1860 and 5100 magnets. Key `flatspin_round.result1_model_error_over_thermal`.
- Fix: "about four times (3.7 to 4.5)".

**A13. Result 2: "grows about with the square of the array".** CONFIRMED. Proposal.
- Where: `README.md:61`.
- Evidence: between successive sizes the exponent of time against the number of magnets is
  0.58, 1.19, 1.25, 1.77 and 2.22; from 220 to 20 200 magnets it is 1.24 overall. Steps per
  magnet stay at 1.11–1.18. Key `flatspin_round.result2_time_exponent`.
- Fix: "between linear and quadratic in the measured range; near quadratic only for the
  largest arrays". This matters for any statement on how the gap scales.

**A14. Result 12: "about 55 s at 3 nm".** CONFIRMED. Proposal (minor).
- Where: `README.md:324`. Evidence: median 58 s. Key `result12.seconds_per_response_median`.

**A15. Result 16: the table leaves out k = 2.** CONFIRMED. Proposal (minor).
- Where: `README.md:456-461`.
- Evidence: `results/authentication-rates-pooled.json` has k = 2 with FRR 22.8 % and FAR
  18.8 %. The false-accept rate rises from 9 % (k = 1) to 19 % (k = 2) because the best
  threshold jumps from 5.5 % to 13 %. Without the row the table looks monotonic.

---

## B. Later corrections that are not carried back

Result 16 corrects the intra-distance of results 11 and 12, and results 13 and 15 answer a
question left open after result 11. Several earlier passages still state the old picture.

**B1. Results 11 and 12 still read "intra about 3 %" without a pointer.** CONFIRMED. Annotated.
- Where: `README.md:268-270` ("80–90 mT is the best band (intra about 3 %, inter about
  22 %)"), `README.md:320-321` ("Result 11 holds on the converged mesh: intra 3.8 %").
- Fix: forward reference to result 16 at both places.

**B2. Result 14, first bullet, still gives the withdrawn explanation.** CONFIRMED. Annotated.
- Where: `README.md:368-372` ("about three times that of results 11 and 12 … Fields near 45°
  sit near the array's coercive field"). Only the last bullet (`README.md:384-385`) carries the
  withdrawal.
- Fix: forward reference in the first bullet.

**B3. "Where this leaves the two models" is dated "after result 11" and is only partly
updated.** CONFIRMED. Annotated.
- `README.md:479-481`: "Without it, the generic model is as far off as another sample" was an
  expectation. Results 13 and 15 measured it (34.3 % against about 28 % on informative
  challenges, see A5).
- `README.md:482-485`: "the uniqueness run, next steps 3a, estimates how many [islands]". The
  run (results 14 and 16) gave distances and masking, not an array size.
- `README.md:505-510`: "18 s per response" (see A7); "Result 11 suggests approximate models may
  pass" has since been tested for the obvious model, which does not pass (results 13 and 15).
  flatspin 2.6 took 0.4–1.1 s per response on a CPU there.

**B4. "What this does not show" still describes the first round.** CONFIRMED.
- `README.md:530-531`: "with a mesh that is not yet converged". Stale since result 12.
  Annotated.
- `README.md:514`: "The gap is against flatspin". Since the third round the reference is
  MuMax3, and no time gap has been shown against any simulator. Proposal.
- `README.md:525-527`: "the verifier must simulate warm" rests on flatspin (19 %); no thermal
  micromagnetic run exists. Proposal: say so.

**B5. "Next steps".** CONFIRMED.
- `README.md:537-539`, item 1: "(intra about 3 %, inter about 22 % at 80–90 mT)". Stale since
  result 16. Annotated.
- `README.md:551`: "Modal budget left in December: about 6.5 $" predates the impostor run
  (3.24 $). Proposal; the budget is in no file (I1).
- `README.md:557-558`, item 4: "the published clocking amplitudes for the same islands". The
  clocking paper's islands are stadia in a pinwheel lattice (`literature/04`); this study
  simulates ellipses in square ice (D1). Proposal: "for islands of the same size".

**B6. The README header does not point to the report or to this review.** CONFIRMED. Fixed (one
line added at `README.md:11`).

**B7. Result 16: "authentication needs about 16 challenges … at the 0.5 % level".** CONFIRMED
(see C5). Annotated.
- Where: `README.md:432-433`, `README.md:463-466`.
- The number reproduces the stored file, but it comes from drawing 16 of only 34 challenges
  without replacement. Drawn with replacement the rates at k = 16 are about 2–3 %.

---

## C. Statistical reasoning

**C1. The whole study uses two jitter vectors.** CONFIRMED (code and regenerated stream).
Proposal; stated as a limitation in the report.
- Where: `scripts/cloud/modal_final.py:40-43`, `scripts/cloud/modal_next.py:45-48`. The
  generator is seeded with `20_000 + seed`, seed 0 or 1, and does not depend on the challenge.
- Evidence: every "first repeat" gets the amplitude offsets −0.35, 0.43, 0.84, −0.29, −0.44,
  0.66, 0.31, −0.91 mT, every "second repeat" −1.04, −0.74, 1.46, 0.63, −1.39, 0.53, 0.06,
  0.58 mT. Their rms is 0.57 and 0.92 mT against a nominal 1 mT; the angle rms is 0.38° and
  0.41° against 0.5°. Key `statistics_runs.jitter_vectors`. That numpy's normal stream on this
  machine equals the one used in the cloud is shown in H4.
- Consequences: (i) the intra-distance is an average over challenges for two fixed
  perturbations, not over perturbations; the two vectors give 9.6 % and 12.6 % on the 34
  informative challenges. (ii) The first vector is weaker than nominal, so numbers based on it
  alone (result 12) understate a 1 mT jitter. (iii) The repeats are not independent across
  challenges, which every interval below ignores. (iv) The reference is the response to the
  exact nominal field, which no real enrolment measurement would be.
- Fix: seed the jitter with challenge and repeat, e.g. `default_rng([20_000, challenge_seed,
  repeat])`, and draw at least 10 repeats per challenge. Needs a new run.

**C2. The bootstrap of the intra-distance resamples single repeats.** CONFIRMED. Proposal for
the README; the report uses the corrected intervals.
- Where: `scripts/stats_analyse.py:24-30` and `:53`; `README.md:363`, `README.md:441`; draft
  REPORT, section 4.2.
- What is wrong: the two repeats of one challenge are treated as independent draws. The
  inter-distance interval already resamples challenges.
- Evidence, resampling challenges: near-diagonal 10.7 % [7.1, 14.8] instead of [7.4, 14.0];
  random angles 12.3 % [4.7, 21.7] instead of [6.2, 19.4]; pooled 11.1 % [7.6, 14.9]. Key
  `statistics_runs.*.informative.intra_ci95_resampling_challenges`.

**C3. "Informative" has three definitions, and the filter looks only at the reference.**
CONFIRMED. Proposal; the report names the definition used.
- Where: `scripts/cloud/final_analyse.py:34` (5 nm reference flips 10–90 % and is not plain
  saturation: 36 of 60); `scripts/fs_attack.py:79` (2.5 nm response flips 10–90 %, no
  saturation test: 34 of 60, and 2 of the 15 informative test challenges are plain saturation);
  `scripts/stats_analyse.py:44` (2.5 nm reference flips 10–90 %; none of the 34 is saturated).
- Selection effect 1: a challenge is dropped when the reference at the exact nominal field
  flips too little. Seed 6011 is dropped (the reference flips nothing) although both repeats
  flip 37.5 % and the other samples 7.5–50 %. That is a challenge on which the genuine sample
  would be rejected. Over all 42 challenges the intra-distance is 10.3 %. Key
  `statistics_runs.excluded_as_not_informative`.
- Selection effect 2: "inter-distance over 15 sample pairs" (26.7 %, 29.9 %) mixes two things.
  Reference against the five others gives 24.5 % (pooled), the others among themselves 29.0 %.
  A verifier sees the first.

**C4. Masking: four comparisons flatter the result.** CONFIRMED. Proposal for the README; used
in the report.
- Where: `README.md:378-383`, `README.md:443-444`; `scripts/mask_analyse.py:15`, `:21`, `:30`.
- (i) "10.7 % → 6.5 %" compares two sets. On the same held-out comparisons without a mask the
  error is 9.9 % (near-diagonal), 12.6 % (random angles) and 10.6 % (pooled). Key
  `masking.*.same_comparisons_without_mask_pct`.
- (ii) The mean over three rotations hides a factor of two. Near-diagonal: 9.3 %, 5.0 %, 5.1 %;
  random: 4.4 %, 6.1 %, 8.8 %. The rotation a verifier would use (enrol on the reference and the
  first repeat, test on the second) gives 8.1 % pooled. Key `masking.*.per_rotation_error_pct`.
- (iii) "The error is below the inter-distance in 91 % of cases" compares with the mean of five
  other samples. Against the closest of the five it is 54 % strictly below (76 % and 71 % at or
  below). Key `masking.*.share_error_below_closest_other`.
- (iv) The tail: 11 of 102 cases, on 9 of 34 challenges, have a held-out error of 20 % or more;
  the 95th percentile is 29 %, the maximum 38.5 %.
- (v) Two measurements find few of the unstable islands. An island that disagreed at enrolment
  differs in the test with probability 0.54 (70 of 130); one that agreed with 0.08 (101 of
  1230). So 59 % of the test errors sit on islands the mask kept. Key `masking.island_level`.
- (vi) The mask removes the most sample-specific islands: 0.45–0.47 bit per kept island against
  0.76–0.86 bit per dropped island (plug-in estimate over six samples). Key `masking.entropy`.

**C5. Authentication with 5 impostors: the "0.5 % at 16 challenges" is an artefact of the
estimator.** CONFIRMED. Annotated in the README; both estimates are in the report.
- Where: `scripts/auth_estimate.py:27`, `:30`, `:33`; `README.md:452-466`;
  `results/authentication-rates-pooled.json`.
- (i) k challenges are drawn without replacement from 34. At k = 16 two draws share 47 % of
  their challenges on average and the variance is cut by (34 − 16)/(34 − 1) = 0.55. Drawing
  with replacement, which estimates fresh challenges from the same population: k = 8: FRR
  6.8 %, FAR 6.7 % (stored 3.3 %, 6.6 %); k = 16: FRR 1.9 %, FAR 2.6 % (stored 0.18 %,
  0.53 %); k = 32: 0.4 %, 0.4 %. Key `authentication_5_impostors.draws_of_k_challenges`.
- (ii) The threshold is chosen on the draws it is evaluated on. Threshold from one half of the
  challenges, rates on the other half (200 splits), k = 8: FRR 10.1 %, FAR 7.7 %, against 2.4 %
  and 4.5 % in sample; the 5–95 % range of the FRR is 0–47 %. Key
  `…threshold_from_one_half_rates_on_the_other`.
- (iii) One sample carries the false accepts. At k = 16 sample 6 is accepted in 2.6 % of its
  draws (10.2 % with replacement), no other sample in more than 0.1 % (2.0 %). The pooled
  distance per sample is 21.3, 29.8, 20.0, 22.5 and 18.0 %; the spread between samples is 4.1 %
  (F test p = 0.0001). Five samples cannot give the tail of that distribution. Key
  `…impostor_distance_variance_components`.
- (iv) One genuine sample, one enrolment pair, one held-out jitter vector (C1).
- (v) The "impostor" is another honest sample of the same design that presents its own
  response. That is a zero-effort impostor, not an attacker with a model or a clone.
- (vi) Normal approximation with independent challenges: equal error rate 0.9 % at k = 16,
  28 challenges for 10⁻³, 65 for 10⁻⁶. Key `…normal_approximation_independent_challenges`.
- Fix: report both estimators; say "a few percent at 16 challenges, about 0.4 % at 32".

**C6. Authentication with 13 impostors: correct as computed, and its caveats are larger than
the note in the file says.** CONFIRMED, except the cause of (vii).
- Where: `scripts/auth_imp.py`, `results/authentication-rates-13-impostors.json` (reproduced
  exactly, key `reproduce_stored_analysis_files`).
- (i) Only C(10, k) subsets exist (10, 45, 120, 210, 252, 210, 120, 45, 10, 1), so the 20 000
  random draws repeat them. Exact enumeration gives the same picture: k = 1: FRR 30.0 %, FAR
  10.8 %; k = 4: 4.3 %, 2.5 % at a threshold of 11.5 % (the stored 1.2 %, 5.6 % at 13 % is a
  second threshold with almost the same sum); k = 6: 0 %, 0.29 %; k ≥ 7: 0 %, 0 %. Key
  `authentication_13_impostors.exact_over_all_subsets`.
- (ii) "0" for k ≥ 7 rests on one genuine measurement per challenge and 13 other samples. With
  all 10 challenges the genuine error is 6.4 % and the closest sample is at 15.9 %: 0 of 13
  accepted. The 95 % upper bound on the false-accept rate from 0 of 13 is 21 %. The subsets are
  not independent trials. Key `…all_10_challenges_together`.
- (iii) With replacement: k = 10: FRR 1.1 %, FAR 1.6 % (closest sample 9.7 %); k = 16: 0.2 %,
  0.6 % (4.8 %); k = 32: 0.01 %, 0.05 %. Key `…challenges_drawn_with_replacement`.
- (iv) A test the data allow: threshold from samples 2–6, false accepts of the unseen samples
  7–14: 8.8 % (k = 1), 10.6 % (2), 5.9 % (3), 1.1 % (4), 1.0 % (5), 0.1 % (6), none for
  k ≥ 7. The new samples are not closer than the old ones.
- (v) The range of the per-sample means, 15.9–29.8 %, is what 10 challenges give by chance.
  The spread between samples is 1.7 % against a residual of 10.8 % per challenge and sample
  (F test p = 0.27). Sample 4 is at 15.9 % on these 10 challenges and at 20.0 % on all 34.
- (vi) Single challenges do not authenticate: in 5 of 130 pairs of challenge and sample the
  other sample is identical to the reference on the kept islands, and in 15 of 130 it is at or
  below the genuine error of that challenge.
- (vii) The 10 challenges are not a random subset of the 34. All of them keep at least 36
  islands at enrolment; a random 10 of 34 does so with probability 0.008. The three worst
  challenges (29–38.5 % genuine error) are not among them. The genuine error is 6.3 % on the 10
  and 8.9 % on the other 24 (a random 10 gives 6.3 % or less with probability 0.28). The rule
  by which `IMP_SEEDS` was chosen is not in `scripts/cloud/modal_next.py:39`. SUSPECTED as a
  bias; the fact is CONFIRMED. Key `…selection_of_the_10_challenges`.
- Fix: record the rule; state (ii) and (vii) wherever the table is shown.

**C7. The islands are far from independent.** CONFIRMED. Stated in the report.
- Evidence: the variance of the inter-distance within a challenge is 2.5 times binomial, which
  corresponds to about 16 independent bits out of 40 (per challenge: median 18.7). In 29 of 34
  challenges the six samples give six different responses; 7 of 510 sample pairs are identical.
  Key `authentication_5_impostors.inter_distance_degrees_of_freedom`. Islands flip in strings,
  for example whole rows of four horizontal islands
  (`results/mumax-modal-mesh-80-90mT.jsonl`, seed 4107).
- Consequence: any count of "bits" per response that multiplies by 40 or 35.5 overstates it.

**C8. Key sketch: "about 5 bits per challenge, an upper estimate" is neither stable nor an
upper estimate.** CONFIRMED (numbers); the direction of the net bias is SUSPECTED. Annotated in
the README; restated in the report.
- Where: `README.md:467-470`, `README.md:373-377`; `scripts/stats_analyse.py:79-84`; draft
  REPORT, section 5.
- (i) The formula uses 0.5 bit per island. The kept islands carry 0.451 bit (near-diagonal) and
  0.473 bit (random angles). That gives 3.7 and 4.6 bits per challenge, i.e. 35 and 28
  challenges for 128 bits instead of about 25. Key `masking.code_offset_sketch_bits_per_challenge`.
- (ii) Per rotation the sketch gives 0.2, 5.7, 5.6 bits (near-diagonal) and 7.4, 5.0, 1.6 bits
  (random angles). The result depends on which measurement is held out.
- (iii) Biases in both directions. A plug-in entropy from six samples is biased low: a fair bit
  gives 0.865 on average, and the Miller–Madow correction lifts 0.478 to 0.549. Ignoring the
  correlations of C7 biases high. Shannon entropy is at least the min-entropy that a fuzzy
  extractor needs.
- (iv) n·(H − h₂(mean error)) assumes errors spread evenly. Here they come in bursts per
  challenge (C4 iv): 8 of 34 challenges have a held-out error of 15 % or more, where a code
  sized for the mean of 6.5 % would fail.
- Fix: "between about 0 and 5 bits per challenge; not a bound in either direction".

**C9. Why results 11 and 12 found 3–4 %: the stated cause is not shown.** Numbers CONFIRMED;
the cause stays open. Proposal.
- Where: `README.md:446-449` ("It came from one jitter draw per challenge on 10–15 challenges,
  partly pre-selected as informative").
- Evidence: result 11 used two draws at 5 nm; only result 12 used one. With the same first
  jitter vector, the 42 challenges of the statistics runs give 9.2 % (17 of 42 repeats
  identical) against 3.75 % (8 of 10) in result 12. A random 10 of the 42 give 3.75 % or less
  with probability 0.05; Fisher's test on the identical counts gives p = 0.04. Pre-selection
  does not explain it: on the 7 of the 10 challenges that are informative at 2.5 nm the
  distance is 1.4 %. Key `statistics_runs.results_11_12_low_intra`,
  `result12.on_those_mean_pct`.
- Fix: "the 34 challenges outweigh the 10; whether the 10 were a lucky draw is not settled".

**C10. "The intra-distance is bimodal" overstates the shape.** CONFIRMED. Proposal; the report
describes the histogram.
- Where: `README.md:369-370`.
- Evidence, 68 repeats on 34 informative challenges: 21 identical; 12 at 2.5–5 %; 9 at
  7.5–10 %; 10 at 12.5–17.5 %; 7 at 20–27.5 %; 9 at 30 % or more. A spike at zero and a long
  tail, with a third of the repeats in between. "15 of 26 challenges have an identical repeat"
  is right. Key `statistics_runs.pooled.informative_34.repeat_distance_histogram`.

**C11. Result 15: the fit is coarse and shows no use of the sample's disorder.** CONFIRMED.
Stated in the report.
- Where: `README.md:410-425`; `results/flatspin-vs-mumax-fitted-astroid.json`, key `grid`.
- Evidence: the threshold grid has steps of 10 mT and the lowest calibration error per
  threshold goes 24.0 %, 17.4 %, 21.0 % at 160, 170, 180 mT, so the minimum is not resolved. At
  170 mT coupling 0 beats 0.0005 T by 0.7 points on 32 challenges; at 180 mT the best coupling
  is 0.001 T. The best threshold is 0.87 of the single-island fit, i.e. the
  model lowers every threshold to make up for the missing neighbour effect. With the thresholds
  of the wrong sample the model gives 21.0 % instead of 19.6 %; with equal thresholds 18.7 %.
  Keys `cheap_model_test_set.attack_result15`, `astroid.attack_threshold_over_single_island_fit`.
  In result 13 every one of the 72 grid points is 48.4–52.0 % off on the calibration
  challenges. Key `cheap_model_test_set.attack_result13.grid`.
- Consequence: "the best coupling is 0" is weak evidence, and the test says little about a
  better-fitted model of the same kind. The README already says it is no bound.

**C12. "The challenge class is not the cause" is "no difference detected".** CONFIRMED.
Proposal (wording).
- Where: `README.md:450-451`.
- Evidence: 26 near-diagonal against 8 random-angle challenges; Mann–Whitney p = 0.87; the
  interval of the random class is [4.7, 21.7]. A difference of a factor of two either way
  would not have been seen. Key `statistics_runs.class_difference_intra_mann_whitney_p`.

---

## D. Physics and model assumptions

**D1. The simulated islands are ellipses; the "published astroid" belongs to stadium-shaped
islands, and its four numbers are not one published set.** Facts CONFIRMED; the two
explanations at the end are SUSPECTED. Stated in the report as interpretation.
- Where: `scripts/mm_asi.py:48` and `scripts/astroid.py:20` (`Ellipse`); `README.md:397-400`
  ("The published astroid (h_k 0.186 T, b 0.41, β 1.5, γ 3.9)"); `scripts/astroid_fit.py:27`;
  `README.md:343-347`; `README.md:242-244`.
- Evidence 1: b 0.41, β 1.5, γ 3.9 are the defaults of the flatspin 2.6 software (with hc
  0.2 T). `literature/` gives two sets for the flatspin paper (b 0.4, β = γ = 3 at h_k 0.186 T;
  b 0.38, β 1.5, γ 3.2) and one for the clocking paper (b 0.38, β 1.3, γ 3.6, h_k 0.2 T). None
  has the four values of the README. Key `astroid.flatspin_package_defaults`.
- Evidence 2: the table shipped with flatspin 2.6 (`flatspin/astroids.csv`) lists, for
  220 × 80 nm, b = 0.367 for a 25 nm stadium and b = 1.02–1.04 for ellipses of 5–20 nm. The fit
  to this study's MuMax3 ellipse gives b = 0.856. `literature/04` describes the clocking
  paper's islands as stadia. Key `astroid.flatspin_package_table_220x80nm`,
  `astroid.fit_b_parallel_over_perpendicular`.
- Evidence 3: the stadium entry has its lowest switching field at 70.7 mT (78 mT at 45°); the
  simulated ellipse at 101 mT.
- SUSPECTED consequence 1: result 13 is mainly a shape mismatch, not a failure of published
  parameters "to transfer to this protocol".
- SUSPECTED consequence 2: that the simulated band (80–100 mT) lies above the measured
  coercivity (about 65 mT) and the clocking fields (62–76.5 mT) need not come from missing
  thermal activation and edge roughness alone; the island shape may account for much of it.
- Test: the single-island sweep of `scripts/astroid.py` with a stadium of the same size (local
  GPU, about as long as the ellipse run).

**D2. The thickness is one cell.** SUSPECTED. Proposal; limitation in the report.
- Where: `scripts/mm_asi.py:44` (`SetGridSize(N, N, 1)`, cells 2.5 × 2.5 × 25 nm);
  `scripts/astroid.py:18-19`.
- Evidence: the only run with layers (`scripts/mumax-single-island.mx3`: 4 × 4 × 3.125 nm,
  eight layers) reverses between 125 and 130 mT at 5°
  (`results/mumax-single-island-sweep.txt`); the one-layer 2.5 nm run at 146 mT
  (`results/mumax-single-island-astroid-2.5nm.jsonl`). The two runs also differ in the in-plane
  cell, the minimiser and the field step, so the 12–15 % cannot be assigned. "2.5 nm is
  converged" (result 12) is in-plane convergence only.
- Test: one island at 2.5 nm in plane with 1, 2, 4 and 8 layers.

**D3. "Quasi-static" means a field step followed by an energy minimisation.** SUSPECTED.
Limitation in the report.
- Where: `scripts/mm_asi.py:58-63`. Each field is set at full value from zero, `Relax()` runs,
  the field is set to zero, `Relax()` runs again. There is no ramp.
- Why it matters: `Relax()` follows the energy downhill without precession. Whether that ends
  in the state a slowly ramped field with real dynamics would reach is untested. Result 10
  shows that the path matters: 5 ns pulses flip 46 % of the islands where this protocol flips
  almost none. No training loops are simulated either, although Gilbert et al. 2015 report that
  several are needed near the coercive field (`literature/01`, source 14).

**D4. A perfect reset is assumed.** CONFIRMED (code). Limitation in the report.
- Where: `scripts/mm_asi.py:52`: every challenge starts from the same fully polarised state. A
  device needs a saturating reset before each challenge; its reproducibility is not simulated.

**D5. Result 10: the field scan ran one sample.** CONFIRMED. Proposal (wording).
- Where: `README.md:238-240` ("saturation along some direction, the same for every sample");
  `scripts/cloud/modal_final.py:56` (`QS[:1]`). Key `pulsed_rounds.result10.
  scan_samples_per_challenge` = [1].
- That saturation is the same for every sample is an inference. It is a safe one: all 20
  responses at 110 mT and above equal saturation along the last field of the challenge.
- Fix: "which cannot depend on the sample".

**D6. Result 7: "a window at the same field" is two different mechanisms.** Numbers CONFIRMED,
reading SUSPECTED. Proposal.
- Where: `README.md:128`.
- Evidence: flatspin's window (75–80 mT) sits just above the minimum of its default astroid
  (75.7 mT, a stadium-type shape, D1). The MuMax3 window (70–80 mT) was found with 0.5 ns
  pulses, damping 0.02 and 5 nm cells on ellipses whose quasi-static minimum is 101 mT; at
  70–80 mT the quasi-static protocol flips almost nothing (A3). Key `astroid.parameter_sets`.

**D7. "A magnetic force microscope takes minutes" has no source here.** CONFIRMED. Proposal.
- Where: `README.md:496`, `README.md:522-524`.
- Evidence: `literature/02`, section 5: "No per-image acquisition times found". The only
  readout time in `literature/` is an unverified snippet (NV imaging of up to 10⁴ micromagnets
  in a few seconds, `literature/01`, re-check).
- Fix: mark as an assumption.

**D8. "A 1 % model error is as large as the honest noise" follows from the jitter that was
chosen.** SUSPECTED (interpretation). Stated in the report.
- Where: `README.md:248`, `README.md:271-276`.
- Reasoning: 1 mT on 80–90 mT changes the drive by 1.1–1.25 %. The model error changes every
  island's Msat by 1 %, and the response follows Msat (H4). Both shift the ratio of field to
  threshold by about 1 %. The result therefore says "a model is indistinguishable once its
  threshold error is below the reader's relative field tolerance", not that 1 % is a property
  of the array.
- Test: jitter of 0.25, 0.5 and 2 mT against model errors of 0.25, 0.5 and 2 %.

**D9. No informative challenge was ever simulated twice with identical input.** CONFIRMED as a
gap; its size is unknown.
- Evidence: the only replicates are of a challenge that flips every horizontal island
  (`results/mumax-cloud-l4-bench.jsonl`, `"same_answer": true`), as `README.md:212-214` says.
  If MuMax3 runs near a switching threshold are not reproducible bit for bit across cards or
  runs, part of the "0 K intra-distance" is numerical.
- Test: rerun five informative challenges unchanged (about 0.2 $).

---

## E. Reproducibility and file names

**E1. The cloud scripts cannot build their image from a clean checkout.** CONFIRMED. Proposal.
- Where: `scripts/cloud/modal_final.py:25-26`, `scripts/cloud/modal_next.py:29-30` take
  `mm_asi.py` and `mm_exp.py` from their own folder; the files are in `scripts/`.
  `scripts/cloud/final_analyse.py:12` imports `mm_asi` the same way.
- Fix: `os.path.join(HERE, "..", "mm_asi.py")`, or say in the docstring that the two files must
  be copied.

**E2. Working file names in scripts and docstrings.** CONFIRMED. Proposal.
- `scripts/fs_attack_fitted.py:83` reads `astroid-fit.json` from the current directory; the
  stored file is `results/mumax-single-island-astroid-fit.json`.
- `scripts/cloud/final_analyse.py:70` writes `final-analysis.json`; the stored files are
  `results/mumax-modal-qs-75-100mT-analysis.json` and `results/mumax-modal-regime-5ns-
  analysis.json`, each with an empty block for the other test.
- Docstrings name `qs-final.jsonl`, `stats.jsonl`, `astroid.jsonl`.
  `scripts/cloud/modal_final.py:3-4` says the quasi-static bands are "55-65 ... 70-80 mT"; the
  stored data are 75–100 mT.

**E3. Numbers in the README that no script produced.** CONFIRMED. Now covered by
`review/recompute.py`.
- `results/mumax-modal-qs-75-100mT-symmetric.json`; the bootstrap intervals, the correlation
  0.59 and the per-island 17 % of result 11 (`README.md:286-293`); both tables of result 12;
  the baseline "nothing flips" of results 13 and 15 (26.5 %, 42.3 %). All reproduce: keys
  `result11`, `result12`, `cheap_model_test_set`.

**E4. The "Reproduce" section covers the first round only.** CONFIRMED. Proposal.
- Where: `README.md:573-584`. The report's section 8 lists the commands for all analyses.

**E5. The selection rule of the 10 impostor challenges is not recorded.** CONFIRMED (see C6 vii).

**E6. Every file named in the README and in the draft report exists.** CONFIRMED. No fix needed.

**E7. The note in `results/authentication-rates-13-impostors.json` says "Modal cost of the run:
see README", and the README did not give it.** CONFIRMED. Fixed (cross-reference added).
- Fix: the Review note under result 16 now names the run, its cost (3.24 $) and the December
  total (26.73 $), both as stated by the maintainer (I1).

---

## F. Terminology

The log grew its own words in results 1–10. None of them is wrong in context, but a PUF reader
will stumble. CONFIRMED by reading; all proposals. The report uses the standard terms and has a
table that maps them.

- **F1.** "answer" (results 1–10) for the response; "challenge/answer pairs" for CRPs (CRP is
  first used undefined at `README.md:427`).
- **F2.** "warmth" for the thermal intra-distance; "other sample" for the inter-distance.
- **F3.** "object", "device", "chip" and "sample" for the same thing. A PUF text separates the
  sample (the physical instance), the prover (who holds it) and the verifier.
- **F4.** "signature" (`README.md:17-18`, `:94`, `:115`). A SIMPL system gives time-bounded
  identification. A signature is a different primitive.
- **F5.** "key" for the physical object (`README.md:115-116`, `:524`) and for a cryptographic
  key (`README.md:467`). Authentication and key generation are separate uses and need separate
  numbers; the log keeps them apart from result 14 on.
- **F6.** "inter-distance" is reference against others in results 11 and 12 and all 15 pairs in
  results 14 and 16 (C3).
- **F7.** "false accept" is against a zero-effort impostor (C5 v), never against a model.
- **F8.** "model error" is a 1 % parameter error of the right model in results 1–12 and a
  wrong model class in results 13 and 15.
- **F9.** The mask of results 14 and 16 is helper data, one 40-bit mask per CRP. The log does
  not call it that, and "fuzzy extractor" appears only as a possible use (`README.md:482`).
  The "key" bullets compute a code-offset secure sketch, which is half of a fuzzy extractor.
- **F10.** The log never confuses authentication with encryption. No fix needed.

---

## G. Literature

**G1. Three sources carry different markings in different files.** CONFIRMED. Proposal: align.
- Rührmair et al. 2010 (ePrint 2009/278): UNVERIFIED in search 1, VERIFIED (abstract) in
  search 3. Budrikis et al. 2012: UNVERIFIED in search 1, VERIFIED in search 2. Gartside et
  al. 2022: UNVERIFIED in search 1, VERIFIED (abstract) in search 4. The report's reference
  list gives both markings.
- All five search reports are headed "not yet re-checked by hand".

**G2. "Gilbert et al. 2015 saw the same in experiment".** SUSPECTED overstatement. Proposal.
- Where: `README.md:371-372`.
- `literature/01` (source 14) and `literature/02` record reproducible microstates after field
  cycling and the need for several training loops near the coercive field. That supports
  "states near the coercive field are hard to reproduce", not differences of 20–40 % under
  0.5° of jitter.

**G3. The "published astroid" of result 15 has no source** (see D1).

**G4. `literature/pq-lattice-attack-2026-12.md` is built on news pages**; it says itself that
the primary papers were not read. The report mentions it once, as a note, and takes no number
from it.

---

## H. Checked and found correct

- **H1.** The six stored analysis files are reproduced exactly by the scripts in `scripts/`:
  both `…-analysis.json`, both `…-masking.json`, `authentication-rates-pooled.json` and
  `authentication-rates-13-impostors.json` (apart from its hand-written note). Key
  `reproduce_stored_analysis_files`.
- **H2.** Every other number in results 1–16 that is not listed in A matches its file to the
  rounding shown: the tables of results 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 and 16, the
  bootstrap intervals of result 11, the mesh times, the astroid table and both fits.
- **H3.** The challenge generator gives the same challenges on this machine (numpy 2.5.5) as in
  the cloud runs (numpy 1.26.4): the 20 scan responses at 110 mT and above equal saturation
  along the last field of the regenerated challenge in 100 % of islands, against 47.5 % with a
  wrong seed. Key `pulsed_rounds.challenge_generator_check`.
- **H4.** The same holds for the disorder pattern, and it shows that the response follows the
  disorder. Per island and sample, the share of challenges in which the island flips (minus the
  island's mean over samples) correlates with its regenerated Msat deviation at −0.39 (14
  samples, 10 challenges; the 95 % range under shuffled sample labels is ±0.10) and −0.49
  (6 samples, 34 challenges; none of the 265 derangements is below −0.05). An island with
  lower Msat flips more often. Key `disorder_and_response`.
- **H5.** No row of any Modal file is an error row or a duplicate. Key `row_checks`.

---

## I. Could not be verified from the repository

- **I1.** Costs: 10.75 $, 3.33 $, 3.24 $, the total of 26.73 $ and the remaining budget are in
  no data file. They are consistent with the recorded simulation time (A11).
- **I2.** The jitter vectors of C1 come from the same generator call as the disorder of H4, so
  they are very likely right, but no response reveals them directly.
- **I3.** Numerical repeatability of MuMax3 near a switching threshold (D9) and the effect of
  discretising the thickness (D2).
- **I4.** The stadium explanation of D1, the ramp question of D3 and the scaling of D8: each
  needs a run.
- **I5.** Per-challenge predictions of the flatspin attacks were not stored, so the 32.3 % and
  37.0 % have no interval and the comparison of A5 has no test.
- **I6.** The source of the 1 mT amplitude jitter. `literature/02` gives 0.5° as an alignment
  tolerance and "≈ 1 mT" without a source.
- **I7.** The definitions of t_Pred, t_Lat and t_Meas. `literature/03` gives the inequality and
  the remark on k computers, not the symbols.
- **I8.** Whether `scripts/cloud/modal_next.py` as it stands in the working copy (its `imp`
  mode was not yet committed when this review was written) is the code that produced the
  impostor run, and how its 10 challenges were chosen (C6 vii).
- **I9.** Which Claude model produced which part. The README names one model; this review and
  the rewrite of the report were produced with another. The report names none.

---

## J. Changes made

**`README.md`** (number fixes and cross-references only; every original sentence of the log is
still there):
1. Header: one line pointing to `REPORT.md` and to this file (B6).
2. Result 10: "flips nothing" corrected (A3).
3. Result 11: forward reference to result 16 at the "best band" bullet (B1).
4. Result 12: "7 of 10" → "6 of 10" (A1); 3 nm against 4 nm on the same challenges (A6);
   forward reference to result 16 (B1).
5. Result 13: "30 challenges" → "32 challenges" (A2).
6. Result 14: row label corrected and the like-for-like share added (A4); forward reference in
   the first bullet (B2).
7. Result 15: like-for-like comparison added below the table, and a pointer to it in the
   bullet that draws the conclusion (A5).
8. Result 16: notes on C5 and C8; pointer to the 13-impostor run with its files, its cost and
   the December total (B7, E7).
9. "Where this leaves the two models": pointers to results 13–16, to C5 and to the 2.5 nm run
   time (B3, A5, A7).
10. "What this does not show": mesh sentence (B4, D2).
11. "Next steps": intra-distance in item 1 (B5); number of challenges in item 3a (C5).

**`REPORT.md`**: rewritten as a preprint-style paper (sections 1–9: introduction with related
work, model and protocol, preliminary studies, results, discussion, limitations, conclusion,
reproducibility, references). A2, A5, A7–A11 are fixed there; C1–C12 and D1–D9 are stated as
limitations or as marked interpretations.

**New files:** `review/recompute.py`, `review/recompute-2026-12-07.json`, this file.

**Not touched:** `scripts/`, `results/`, `literature/`. The proposals of E1 and E2 change code
and are left to the maintainer.

**Proposed for the README, not applied:** A12–A15, the rest of B4 and B5, the wording of C2–C4,
C9, C10 and C12, D5–D7, a glossary for F1–F9, G1 and G2, and a result 17 for the impostor run
with the caveats of C6.
