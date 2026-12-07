# Bounds on FRR and FAR as a function of the number of challenges (next steps, item 9b)

Status: 7 December 2026. A theorem with a proof, plus numbers recomputed from the stored data.
Every number below is printed by [`frr_far.py`](frr_far.py); its output is
[`frr-far-2026-12-07.txt`](frr-far-2026-12-07.txt) (section numbers `[0]`–`[6]` refer to it).
Run `python theory/frr_far.py` from the repository root. It exits with code 1 if any check fails.

**Short answer.**
- *The theorem.* If challenges are independent and the means are known, FRR and FAR fall
  exponentially in the number of challenges k.
- *The plug-in k.* With the means measured in this study, the rigorous bound needs about
  **770 challenges for 10⁻³** and about **1 540 for 10⁻⁶**.
  - That is against the closest impostor sample, with the Chernoff–KL form (the Hoeffding form
    needs 1 760 and 3 520).
  - The measured rates (a few percent at k = 16, about 0.4 % at k = 32) are far below the
    bound. The bound is valid and loose. The reason is that it uses only the mean and the
    range, while the real spread per challenge is about 3 times smaller than the range allows.
- *The estimated means.* The means come from only 34 challenges. With a distribution-free
  confidence bound on them, no rigorous k exists from these data.
- *Other impostors.* The bound holds for each impostor sample separately. It says nothing about
  impostor samples whose mean distance is below the threshold. How common those are cannot be
  estimated from 5 or 13 samples.

## 1. The protocol as the scripts implement it

Source: `scripts/auth_estimate.py` (34 challenges, impostors = samples 2–6) and
`scripts/auth_imp.py` (10 challenges, impostors = samples 2–14). Both use the same rule.

For each challenge c, the enrolled sample (sample 1) was measured three times:
- `ref`: the nominal fields;
- `jit0` and `jit1`: two repeats with field jitter.

| symbol | meaning |
| --- | --- |
| mask | the islands where `ref` and `jit0` agree (dark-bit masking at enrolment) |
| K_c | number of kept islands, 1 ≤ K_c ≤ L = 40 |
| G_c | mismatches between `ref` and the genuine attempt `jit1` on the kept islands, 0 ≤ G_c ≤ K_c |
| I_cj | mismatches between `ref` and impostor sample j on the same kept islands |

**Decision statistic.** k challenges are presented. The verifier computes the pooled
fractional Hamming distance

  D_k = (G_1 + … + G_k) / (K_1 + … + K_k)

and **accepts iff D_k ≤ τ**.

**Rates.**
- FRR = P(D_k > τ) for the genuine sample.
- FAR = P(D_k ≤ τ) for an impostor sample.
- The inequalities are as in the scripts: `>` for FRR, `<=` for FAR.

**Drawing.**
- The stored files draw the k challenges **without replacement** from the 34 (or 10)
  challenges, 20 000 times.
- Each draw takes **one** impostor sample at random for all k challenges, so the stored FAR is
  an average over impostor samples.
- τ is the value on a 0.5 % grid that minimises (FRR + FAR)/2 **on the same draws**.

**Where the descriptions differ.**
- *The statistic.* The task wording ("mean fractional Hamming distance over k challenges") is
  not what the scripts compute. They compute a ratio of sums, i.e. a mean of per-challenge
  fractions weighted by K_c. The README ("k challenges summed") and REPORT 2.4 describe it
  correctly.
  - The right "intra-distance" parameter is therefore the pooled ratio p_intra = ΣG/ΣK =
    8.21 %, not the mean of per-challenge fractions (8.13 %).
- *A rounding detail.* The README table shows "genuine 8.3 %" at k = 1. This is a Monte Carlo
  estimate of 8.127 %, the mean of per-challenge fractions. Replaying `auth_estimate.py`'s
  random stream gives 8.309 %, which is 2.4 standard errors (SE 0.076 %) high. Harmless.
- *Without vs. with replacement* (review C5). Without replacement estimates a verifier that
  reuses one fixed list of 34 challenges. With replacement estimates fresh challenges from the
  same population. The theorem below covers both (Remark 3).

## 2. Model and assumptions

Fix the enrolled sample and one presented sample: the genuine one, or impostor sample j.

| | assumption | what the data say |
| --- | --- | --- |
| A1 | The k challenges are drawn independently from a fixed population of challenges (here: informative challenges at 80–90 mT). | The protocol can enforce this: the verifier draws fresh random seeds. The 34 challenges mix two classes (26 near-diagonal, 8 random-angle), and "informative" is decided on the reference response (review C3). The 10 challenges of the impostor run are **not** a random subset (review C6 vii). |
| A2 | Given the challenge, the measurement noise of one attempt is independent across challenges. So the pairs (G_c, K_c), resp. (I_cj, K_c), are i.i.d. over c. | **Not testable from these data.** The whole study uses one jitter vector for all "first repeats" and one for all "second repeats" (review C1), so the 34 genuine distances share one noise realisation. Drift (temperature, ageing) during one attempt would also violate A2. A real check needs fresh jitter per challenge and several repeats. The genuine distance itself depends on the noise realisation: without the mask it is 9.56 % with one jitter vector and 12.57 % with the other. |
| A3 | Boundedness: 0 ≤ G_c ≤ K_c ≤ 40. | Holds by construction. **No assumption about the islands within a challenge is needed.** The theorem works at the level of challenges, so the strong correlation between islands (review C7: about 16 independent bits out of 40) does not enter. A bound that counted 40 independent bits per challenge would be wrong; check (c) below shows the data contradict it. |
| A4 | The means E[G]/40, E[I_j]/40 and E[K]/40 are known. | They are estimated from 34 (or 10) challenges; section 5. |
| A5 | The impostor is another honest sample of the same design that presents its own response (zero-effort impostor). The FAR statement is **per impostor sample**. | The samples differ: in scenario A the spread between samples is 4.1 % (F test p = 0.0001; review C5 iii), and sample 6 carries most false accepts. Pooling the samples into one mean is not allowed (section 6, check (d)). The same holds for the FRR: the data contain **one** enrolled sample with one enrolment, so the FRR statement is for that sample only (Remark 5). |
| A6 | τ is fixed before the attempt. | The scripts choose τ on the evaluated draws. The theorem holds for each fixed τ; the comparison in section 7 uses the scripts' τ. |

Under A1–A3, Y_c (defined below) are i.i.d. for each presented sample.

Two scenarios are computed:
- **Scenario A**: 34 challenges, impostors = samples 2–6.
  - p_intra = 8.21 %, E[K]/40 = 0.904.
  - Impostor samples at 21.3, 29.8, 20.0, 22.5 and 18.0 %.
  - Closest: sample 6 at 18.05 %.
- **Scenario B**: the 10 challenges of the impostor run, impostors = samples 2–14.
  - p_intra = 6.43 %, E[K]/40 = 0.973.
  - Closest: sample 4 at 15.94 %.
  - The challenges are selected, so this scenario is optimistic (review C6 vii).

## 3. Theorem and proof

Write L = 40, m = E[K]/L, and for a presented sample s ∈ {genuine, impostor j}:

  p_s = E[G^s] / E[K]   (the ratio-of-means distance; G^s = G for genuine, I_j for impostor j)

  μ_s(τ) = E[G^s]/L + τ (1 − m) = τ − m (τ − p_s).

**Theorem.** Assume A1–A3, let τ ∈ (0, 1) be fixed, and let KL(a‖q) = a ln(a/q) + (1−a)
ln((1−a)/(1−q)) be the Bernoulli relative entropy.

1. If p_intra < τ, then
   FRR(k, τ) ≤ exp(−k · KL(τ ‖ μ_g(τ))) ≤ exp(−2k m² (τ − p_intra)²).
2. For every impostor sample j with p_inter,j > τ,
   FAR_j(k, τ) ≤ exp(−k · KL(τ ‖ μ_j(τ))) ≤ exp(−2k m² (p_inter,j − τ)²).
3. Suppose each attempt picks impostor j with probability w_j, as the scripts do. Then the
   rate the scripts report, FAR = Σ w_j FAR_j, is at most Σ w_j × (the bound of item 2 for
   sample j). The bound for sample j is 1 if p_inter,j ≤ τ.
4. *Without masking* (K_c = L always, so m = 1 and μ = p), the bounds take the textbook form
   FRR ≤ exp(−k KL(τ‖p_intra)) ≤ exp(−2k(τ − p_intra)²), and likewise for FAR.

**Lemma 1 (linearisation; exact).** Put Y_c = (G_c − τK_c)/L + τ.
- Y_c ∈ [0, 1]. Its least value is τ(1 − K_c/L) ≥ 0, at G_c = 0. Its largest value is
  τ + (1−τ)K_c/L ≤ 1, at G_c = K_c.
- E[Y_c] = μ(τ).
- ΣG_c > τΣK_c ⟺ Σ(Y_c − τ) > 0 ⟺ Ȳ > τ, where Ȳ = (1/k)ΣY_c.
- So FRR = P(Ȳ_g > τ) and FAR_j = P(Ȳ_j ≤ τ).
- p < τ ⟺ μ(τ) < τ, because μ − τ = −m(τ − p) and m > 0.

The script checks that the exact rational decision equals the script's floating-point decision
on 50 000 draws: 0 disagreements, with 2 exact ties ΣG/ΣK = τ (section `[1]`).

**Lemma 2 (convexity).** If X ∈ [0, 1] has mean μ, then for every λ ∈ ℝ:
- E[e^{λX}] ≤ 1 − μ + μe^λ.
- *Proof.* x ↦ e^{λx} is convex, so on [0, 1] it lies below its chord:
  e^{λx} ≤ (1 − x)e^0 + x e^λ. Take expectations. ∎
- In words: among all [0,1]-valued variables with mean μ, the two-point (Bernoulli)
  distribution on {0, 1} has the largest moment generating function. This is exactly why the
  Bernoulli KL governs every bounded variable. It is also why the bound is loose for variables
  with a small spread.

**Lemma 3 (Chernoff).** Let X_1, …, X_k be i.i.d. in [0, 1] with mean μ, and let μ < a < 1.
- Then P(X̄ ≥ a) ≤ exp(−k KL(a‖μ)).
- *Proof.*
  - For λ ≥ 0, Markov's inequality and independence give
    P(X̄ ≥ a) ≤ e^{−λka} E[e^{λΣX_i}] ≤ (e^{−λa}(1 − μ + μe^λ))^k, using Lemma 2.
  - Choose e^λ = a(1−μ)/(μ(1−a)), which is > 1 because a > μ.
  - Then e^{−λa}(1 − μ + μe^λ) = (μ/a)^a ((1−μ)/(1−a))^{1−a} = exp(−KL(a‖μ)). ∎
- Lower tail: apply the lemma to 1 − X_i. For 0 < a < μ this gives
  P(X̄ ≤ a) ≤ exp(−k KL(a‖μ)).
- This is Hoeffding (1963), Theorem 1, inequality (2.1).

**Lemma 4 (Pinsker for Bernoulli).** KL(a‖q) ≥ 2(a − q)².
- *Proof.* Let f(q) = KL(a‖q) − 2(a − q)². Then f(a) = 0 and
  f′(q) = (q − a)[1/(q(1 − q)) − 4].
- The bracket is ≥ 0 because q(1−q) ≤ 1/4. So f decreases up to q = a and increases after
  it, and f ≥ 0. ∎

**Proof of the theorem.**
1. *FRR.* By Lemma 1, FRR = P(Ȳ_g > τ) ≤ P(Ȳ_g ≥ τ). Lemma 3 applies with a = τ > μ_g(τ).
   Lemma 4 gives the second inequality, since τ − μ_g = m(τ − p_intra).
2. *FAR.* Use the lower tail of Lemma 3 with a = τ < μ_j(τ).
3. *Mixture.* By the law of total probability over the choice of j.
4. *Without masking.* Put K_c = L. ∎

**Remark 1 (masks fixed in advance).** Suppose the verifier reuses a fixed list of enrolled
challenges, so the K_c are fixed numbers and only the noise is random.
- Hoeffding's inequality with per-term ranges [0, K_c] gives
  FRR ≤ exp(−2(τΣK_c − ΣE[G_c])² / ΣK_c²).
- This is the same form with an effective number of challenges (ΣK_c)²/ΣK_c² ≤ k.

**Remark 2 (do not ignore the mask).** Writing exp(−k KL(τ‖p_intra)) for the masked statistic,
with the ratio p in place of μ(τ), is not a theorem. When K varies a lot the ratio is a weighted
mean with fewer effective terms. Check (b) constructs such a case, and the naive form fails it.

**Remark 3 (without replacement).** Hoeffding (1963), Theorem 4 (section 6): for sampling
without replacement from a finite list, E[f(sum)] is at most its value with replacement for
every continuous convex f.
- Lemma 3 only uses f = exp(λ·), so all bounds hold for the stored without-replacement
  estimator too.
- In that case μ is the mean of the fixed list, not of the challenge population.
- The script checks this (section `[3]`, last check).

**Remark 4 (population of impostors).** Let the impostor sample be drawn from a population,
and let μ* > τ. Then
  FAR_pop ≤ P(μ_j(τ) ≤ μ*) + exp(−k KL(τ‖μ*)).
- The first term does not fall with k. Any sample with p_inter,j < τ is accepted with a
  probability that tends to 1 as k grows.
- The k-bounds can therefore only be as good as the knowledge of the lower tail of the
  per-sample means (section 6).

**Remark 5 (population of enrolled samples).** The FRR statement is per enrolled sample and
per enrolment.
- An enrolled sample whose p_intra is at or above τ is rejected with a probability that tends
  to 1 as k grows.
- So over a population of devices, the FRR has a floor: the share of devices (and enrolments)
  with p_intra ≥ τ. No number of challenges removes it.
- The data contain one enrolled sample, so this share cannot be estimated at all.

## 4. Choosing τ and the number of challenges

For a target ε on both rates, k(ε) = ⌈ln(1/ε)/E*⌉, where

  E* = max over τ of min(KL(τ‖μ_g(τ)), KL(τ‖μ_j(τ)))

and j is the closest impostor sample. (For Hoeffding, τ* is the midpoint between p_intra and
p_inter and E* = m²(p_inter − p_intra)²/2.) The optimal τ does not depend on ε.

Plug-in means, closest impostor sample (section `[2]`):

| scenario | method | τ* | E* | k for 10⁻³ | k for 10⁻⁶ | k for 10⁻⁹ |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A (sample 6, 18.0 %) | Hoeffding (theorem) | 13.2 % | 0.00393 | 1 760 | 3 520 | 5 279 |
| A | Chernoff–KL (theorem) | 12.7 % | 0.00895 | 772 | 1 543 | 2 315 |
| A | Bernstein, plug-in variance (not a bound) | 13.6 % | 0.0501 | 138 | 276 | 414 |
| A | normal approximation (not a bound) | | | 55 | 128 | 204 |
| B (sample 4, 15.9 %) | Hoeffding (theorem) | 11.2 % | 0.00425 | 1 627 | 3 254 | 4 880 |
| B | Chernoff–KL (theorem) | 10.6 % | 0.01123 | 616 | 1 231 | 1 846 |
| B | Bernstein, plug-in variance (not a bound) | 12.0 % | 0.0650 | 107 | 213 | 320 |
| B | normal approximation (not a bound) | | | 33 | 78 | 124 |

For context only, and **not valid** (A5): with the pooled impostor mean (22.3 % in A), the KL
bound would say 415 / 830 / 1 245 challenges. Without masking (m = 1), the scenario A midpoint
Hoeffding bound gives 1 428 / 2 856.

The review's normal approximation (28 challenges for 10⁻³, 65 for 10⁻⁶; review C5 vi) uses the
pooled impostor mean 22.6 %. Against the closest sample, the same kind of approximation gives
55 and 128.

## 5. The means are estimates

The theorem needs μ_g and μ_j. With probability at least 1 − δ_est, these hold together:
- an upper bound on E[G]/L;
- a lower bound on E[I_j]/L for every impostor sample j (the union covers all of them, because
  "closest" is chosen after looking);
- a two-sided bound on E[K]/L.

This is 3 + J statements, and δ_est = 0.05 is split equally between them (union bound). Then,
for every τ at once, the theorem with these values gives FRR, FAR_j ≤ the bound, except with
probability δ_est over the characterisation data. This also needs the characterisation
challenges to be drawn like future challenges (A1).

Section `[4]`:

| method (scenario A) | E[G]/L ≤ | E[I_6]/L ≥ | gap between genuine and impostor? |
| --- | ---: | ---: | --- |
| plug-in | 0.074 | 0.163 | yes |
| Hoeffding | 0.348 | 0.000 | none |
| empirical Bernstein (Maurer–Pontil 2009, Thm 4) | 0.538 | 0.000 | none |
| betting confidence sequence (Waudby-Smith & Ramdas 2024) | 0.241 | 0.084 | none |
| bootstrap over challenges, union-adjusted (approximate) | 0.117 | 0.116 | none |
| bootstrap, 95 % per statement, no union (approximate) | 0.102 | 0.131 | yes: τ* 12.8 %, k = 14 653 for 10⁻³ |

Scenario B (10 challenges) has no gap under any method that includes the union over 13 samples.

**Why no distribution-free method can work at n = 34.** A [0,1]-valued variable could put a
small mass near 1, and 34 draws cannot rule that out. Lemma 2 shows this is the case that
matters.
- The betting bound is the tightest of the three rigorous methods. Even so, when it tests a
  candidate mean c, its bet is capped at λ ≤ 1/(1 − c) to stay solvent if a value of 1
  appears, and that caps its growth.
- With Hoeffding intervals, the gap opens only at about **1 300 characterisation challenges**
  (scenario A means, 8 statements, δ_est = 0.05).
- Conclusion: **no rigorous number of challenges follows from these data.** The k table in
  section 4 is conditional on the measured means being the true ones.

## 6. Impostor samples whose mean distance is below the threshold

The theorem is per impostor sample (A5, Remark 4). Section `[5]`:

- **Scenario A.** The between-sample standard deviation is 4.1 % around a mean of 22.6 %, the
  same as review C5 iii.
  - If the per-sample means were normally distributed, 8.4 × 10⁻³ of all samples would have a
    mean distance ≤ τ* = 12.7 %.
  - Those samples are accepted with probability tending to 1. The population FAR would
    therefore have a floor near **10⁻²** that no number of challenges removes.
- **Scenario B.** The spread is 1.7 % (F test p = 0.27). Under the same normal model the share
  would be 10⁻¹¹.
- **Neither estimate is reliable.** Five or thirteen samples cannot show the lower tail.
  - By exchangeability, a fresh sample is closer than all 13 measured ones with probability
    1/14 = 0.07.
  - 0 of 13 accepted bounds the FAR only to < 21 % (95 %); 0 of 5 bounds it to < 45 %.
- Check (d) shows that a bound computed from the pooled impostor mean is not valid.
  - At τ = 19 %, which is above sample 6's mean, the pooled-mean KL bound for k = 1024 is
    0.060.
  - The rate is 0.199: sample 6 is accepted in 99 % of its draws.
  - The per-sample bounds hold (their mean is 0.41).
- **The genuine side has the same gap (Remark 5).** One enrolled sample was simulated, so the
  share of devices whose p_intra is at or above τ, and hence the FRR floor, is unknown.

## 7. Comparison with the measured rates

These are the scripts' own decision rule and thresholds, with challenges drawn with
replacement from the stored challenges (200 000 draws, section `[3]`).
- The "FAR" column is the average over impostor samples, as in the scripts. Its bound is the
  mean of the per-sample KL bounds.
- The 11 rows reproduce the review's with-replacement values within Monte Carlo error
  (checked).

| scen. | k | τ | FRR measured | FRR KL bound | FAR measured | FAR KL bound | FAR closest sample | its KL bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 8 | 14.0 % | 6.8 % | 0.89 | 6.7 % | 0.85 | 19.2 % | 0.96 |
| A | 16 | 14.0 % | 1.8 % | 0.79 | 2.6 % | 0.74 | 10.2 % | 0.92 |
| A | 32 | 13.5 % | 0.35 % | 0.67 | 0.41 % | 0.54 | 2.0 % | 0.82 |
| B | 10 | 12.0 % | 1.1 % | 0.82 | 1.5 % | 0.73 | 9.7 % | 0.94 |
| B | 16 | 12.0 % | 0.19 % | 0.73 | 0.60 % | 0.62 | 5.0 % | 0.91 |
| B | 32 | 11.5 % | 0.01 % | 0.59 | 0.04 % | 0.38 | 0.43 % | 0.78 |

- Every measured rate is below its bound. This must be so: resampling with replacement draws
  i.i.d. from the empirical distribution, and the theorem holds for any distribution.
- The bounds are **loose by one to three orders of magnitude** at these k. The reasons:
  1. *Only mean and range.* The theorem treats each Y_c as if it could be a two-point {0,1}
     variable (Lemma 2), with standard deviation √(μ(1−μ)) ≈ 0.28 (genuine) and 0.38 (closest
     impostor). The measured standard deviations of Y_c are 0.094 and 0.117, about 3 times
     smaller. The k needed scales roughly with the variance, so this alone costs a factor of
     about 9. Bernstein with the plug-in variance (138 instead of 772 challenges for 10⁻³)
     shows the size of this effect. It is not a theorem as computed, because the variance is
     estimated.
  2. *No prefactor.* Chernoff bounds have no prefactor. Even for a true Bernoulli variable the
     exact tail is 2–8 times smaller (check (a)).
  3. *Optimal τ.* The τ that minimises the bound (12.7 %) is not the one used by the scripts.
- The measured rates are not reliable either. They rest on 34 (or 10, selected) challenges, one
  noise realisation per challenge (A2, review C1), and 5 or 13 samples. The normal
  approximation (55 challenges for 10⁻³ against sample 6) matches the measured fall-off.
  However, it is not a bound, and check (a) shows it underestimates the tails of skewed
  distributions.
- *13 impostors, none accepted.* With all 10 challenges this only says FAR < 21 % at 95 %,
  because the 13 outcomes are 13 trials.

**Honest summary.**
- Under A1–A3 with the measured means, a rigorous guarantee of 10⁻⁶ against the closest
  measured sample needs about 1 500 challenges (KL). The measured behaviour suggests about 130.
  The difference is the price of making no assumption on the shape of the per-challenge
  distribution.
- A rigorous statement at the 10⁻⁶ level needs:
  - fresh noise per challenge (A2);
  - on the order of 10³ characterisation challenges (section 5);
  - many more impostor samples (section 6).

## 8. Checks that can fail (section `[6]`)

**Input guards (section `[0]`).** These cover:
- 42 rows, 34 informative challenges, 10 complete impostor challenges;
- the pooled 8.2 % and 22.3 %, the five per-sample values, the closest sample 4 at 15.9 %;
- the kept-island list of the 10 challenges.

**Data checks.**
- Monte Carlo of the scripts' rule on the data, with and without replacement, stays below the
  KL and Hoeffding bounds.
- It reproduces the review's rates.

**(a) Extremal Bernoulli case.** This is where Lemma 2 is an equality.
- Checked: exact binomial tail ≤ KL bound ≤ Hoeffding bound, and 2 × 10⁶-draw Monte Carlo
  agrees with the exact tail.
- A deliberately too small bound, exp(−1.5 k KL), is caught by the Monte Carlo at 5 of 8
  settings.
- The normal approximation is caught as not a bound at 5 of 8 settings.

**(b) Masked statistic.** The setting has strongly varying K (1 or 40) and extremal G ∈ {0, K}.
- The bound with μ(τ) holds.
- The naive bound with p instead of μ(τ) is caught (Remark 2).

**(c) Data against independent bits.** Suppose the kept islands were independent bits. Then
Hoeffding over the N = ΣK ≈ 40·k·m kept bits would give exp(−2N(τ − p)²) = 0.0015 at k = 32,
τ = 13.5 %. The data give FRR 0.35 %, so the bit-level bound is contradicted (C7).
- The factor is about 2. With 16 bits per challenge it is not contradicted.

**(d) Pooled impostor mean.** The bound computed from the pooled impostor mean is contradicted
by impostor heterogeneity; the per-sample bounds hold.

**Mutation test (7 December 2026, on a scratch copy).** Each of these mutations turned the run
red:
- the KL exponent × 1.6;
- the Hoeffding exponent × 2, in either tail;
- dropping the mask term τ(1 − m) from μ(τ);
- removing the informative-challenge filter;
- breaking the threshold match against the review.

The unmutated file passes.

## 9. Inconsistencies found in the repository

1. *Statistic.* "Mean fractional Hamming distance" is not the statistic. The scripts use the
   ratio of summed mismatches to summed kept islands (section 1). The README and REPORT state
   this correctly; only the shorthand differs.
2. *k = 1 genuine mean.* The README / `authentication-rates-pooled.json` give 8.3 %. The exact
   value of what that column estimates is 8.13 %; the pooled ratio is 8.21 %. Monte Carlo
   noise, harmless.
3. *Review normal approximation.* The review labels its 28 / 65 challenges (C5 vi) "a model,
   not a result". The model uses one impostor mean of 22.6 % for all samples, so it ignores the
   between-sample spread the review measured in C5 iii. Against the closest sample, the same
   kind of approximation gives 55 / 128 (scenario A).
4. *README result 16.* "About 16 challenges … near 0.5 %" is corrected by C5 in place. Nothing
   new.

## 10. Machine-checked proof (Lean)

Lean 4 / mathlib is **not installed** on this machine (`lake` not found). Nothing was
installed. These are the statements that would be worth formalising, in this order:
1. Lemma 1: a purely algebraic statement over ℚ (ΣG > τΣK ⟺ Σ((G − τK)/L + τ) > kτ, and
   0 ≤ Y ≤ 1 given 0 ≤ G ≤ K ≤ L).
2. Lemma 4 (Bernoulli Pinsker): a real-analysis statement about one function.
3. Lemma 2 (the chord bound for exp on [0,1]): convexity of exp.
4. Lemma 3 (Chernoff with the optimal λ): Markov's inequality and independence of a finite
   product.

Whether mathlib already contains Hoeffding's lemma or a Chernoff bound for bounded variables
was not checked here, because it could not be looked up locally. The probabilistic part (3–4)
is the larger effort. The statistical parts (sections 5–7) are not candidates.

## References

- W. Hoeffding, Probability inequalities for sums of bounded random variables, J. Amer. Stat.
  Assoc. 58 (1963) 13–30. Theorem 1 (inequality 2.1, the KL form, and 2.3, the quadratic
  form); Theorem 4 and section 6 (sampling without replacement).
- A. Maurer, M. Pontil, Empirical Bernstein bounds and sample variance penalization, COLT 2009,
  Theorem 4.
- I. Waudby-Smith, A. Ramdas, Estimating means of bounded random variables by betting,
  J. R. Stat. Soc. B 86 (2024) 1–27. The implementation here is a simplified one-sided
  predictable-plug-in version; it takes the largest grid value not rejected, which is
  conservative.
- Repository: README results 14 and 16; REPORT sections 2.4 and 4.4; review C1, C3, C5, C6, C7.
