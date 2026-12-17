/- CEP:FILE: formal/PrnCore/Robustness/Sensitivity.lean
CEP:WHAT: The prior-sensitivity layer of PRN-Robustness (design.md 66.4 and 66.5): the declared prior perturbation model (a likelihood, a prior, a perturbed prior on the same support, a cell bound delta), the unnormalized posterior numerators and evidences of both priors, the perturbed-posterior normalization, the prior perturbation bound (perturbing the prior by at most delta in each support cell moves the posterior by at most delta times the summed likelihood over the evidence, measured in total-variation distance), and the continuity corollary of that bound (the epsilon-delta statement that a vanishing prior perturbation vanishes in the posterior, with the cell radius epsilon times the evidence over the summed likelihood as the explicit modulus).
CEP:WHY: design.md section 66.5 requires a posterior over a finite support with nonnegative likelihoods to be continuous in the prior, with a computable perturbation bound; the bound proved here (TV(posterior, perturbed posterior) ≤ delta * sum(likelihood) / evidence) is exactly the finite-support continuity statement, sensPosteriorContinuous is its epsilon-delta form with an explicit modulus, and both are what tests/test_robustness.py checks numerically against prn_core/robustness/sensitivity.py.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: none; every declaration below is a definition or a complete proof with zero sorry.
CEP:ASSUMES: Lean 4 core only (toolchain pinned); PrnCore.Robustness.ModelAveraging supplies the TV distance, the halving lemma, and the shared rational-list helpers. The prior and the perturbed prior share one declared support; positive evidences are explicit hypotheses wherever division occurs; the cell bound delta is nonnegative.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Robustness/Sensitivity.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-REFINEMENT: the perturbation model is finite-support with rational fidelity: finite shared support lists and exact rational likelihoods, priors, perturbed priors, evidences, and cell deltas; the JAX counterpart kernels live in prn_core/robustness/sensitivity.py (grid_posterior, prior_sensitivity with its Lean bound check, likelihood_sensitivity, and structural_sensitivity), so the bound and continuity theorems here certify the exact rational facts that file regresses against on float grids rather than verifying the float code itself; the correspondence is documented per definition in the CEP comments and docs/functions/CS (CS-301 through CS-303).
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Robustness.ModelAveraging

/- Section 1: rational helpers of the perturbation bound. -/

-- CEP:WHAT: Negation distributes over the quotient as the quotient of the negated numerator.
-- CEP:WHY: The subtraction-to-addition step of the quotient-splitting identities.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratNegDiv (a b : Rat) : -(a / b) = (-a) / b := by
  rw [Rat.div_def, Rat.div_def, ← Rat.neg_mul]

-- CEP:WHAT: Subtracting quotients of a common divisor equals the quotient of the difference.
-- CEP:WHY: The per-cell posterior difference splits the perturbed numerator over the two evidences through their common divisor.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a nonzero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSubDiv (a b c : Rat) (hc : c ≠ 0) : a / c - b / c = (a - b) / c := by
  rw [Rat.sub_eq_add_neg, ratNegDiv b c, ratAddDiv a (-b) c hc, Rat.sub_eq_add_neg]

-- CEP:WHAT: A product of nonzero rationals is nonzero.
-- CEP:WHY: The common divisor of the two evidences is their product; its division lemmas need the nonzero hypothesis.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires both factors nonzero, stated as explicit hypotheses.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratMulNeZero (n m : Rat) (hn : n ≠ 0) (hm : m ≠ 0) : n * m ≠ 0 := by
  intro h
  rcases (Rat.mul_eq_zero.mp h) with h' | h'
  · exact hn h'
  · exact hm h'

-- CEP:WHAT: Cancelling the shared right factor of a quotient's numerator and divisor.
-- CEP:WHY: The perturbation bound reduces evidence-scaled terms back to the evidence quotient; this is the cancellation used.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires both factors nonzero, stated as explicit hypotheses.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratMulDivCancelCommon (a m n : Rat) (_hn : n ≠ 0) (hm : m ≠ 0) :
    a * m / (n * m) = a / n := by
  rw [Rat.div_def, Rat.div_def, Rat.inv_mul_rev n m, Rat.mul_assoc a m (m⁻¹ * n⁻¹),
    ← Rat.mul_assoc m m⁻¹ n⁻¹, Rat.mul_inv_cancel m hm, Rat.one_mul]

-- CEP:WHAT: Multiplying into a quotient: the scale times the quotient equals the quotient of the scaled numerator.
-- CEP:WHY: The perturbed evidence scales the evidence-gap quotient before the common-factor cancellation returns it to the evidence quotient.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a nonzero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratMulDivAssoc (a b c : Rat) (_hc : c ≠ 0) : a * (b / c) = a * b / c := by
  rw [Rat.div_def, Rat.div_def, ← Rat.mul_assoc a b c⁻¹]

-- CEP:WHAT: The negation of a nonpositive rational is nonnegative.
-- CEP:WHY: The triangle inequality's sign case analysis needs the negated sign facts.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratNegNonnegOfNonpos (y : Rat) (h : y ≤ 0) : 0 ≤ -y := by
  rw [← Rat.neg_zero]
  exact Rat.neg_le_neg h

-- CEP:WHAT: The negation of a nonnegative rational is nonpositive.
-- CEP:WHY: The triangle inequality's sign case analysis needs the negated sign facts.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratNegLeZeroOfNonneg (x : Rat) (h : 0 ≤ x) : -x ≤ 0 := by
  rw [← Rat.neg_zero]
  exact Rat.neg_le_neg h

-- CEP:WHAT: The triangle inequality for rational absolute values: the absolute value of a sum is at most the sum of the absolute values.
-- CEP:WHY: The per-cell posterior difference is a sum of two terms; the bound splits it into the two absolute bounds through the triangle inequality.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAbsAddLe (x y : Rat) : Rat.abs (x + y) ≤ Rat.abs x + Rat.abs y := by
  rcases (show 0 ≤ x ∨ x ≤ 0 from Rat.le_total) with hx | hx
  · rcases (show 0 ≤ y ∨ y ≤ 0 from Rat.le_total) with hy | hy
    · rw [Rat.abs_of_nonneg hx, Rat.abs_of_nonneg hy, Rat.abs_of_nonneg (Rat.add_nonneg hx hy)]
      exact Rat.le_refl
    · rcases (show x + y ≤ 0 ∨ 0 ≤ x + y from Rat.le_total) with hxy | hxy
      · rw [Rat.abs_of_nonpos hxy, Rat.abs_of_nonneg hx, Rat.abs_of_nonpos hy, Rat.neg_add]
        exact (Rat.add_le_add_right (a := -x) (b := x) (c := -y)).mpr
          (Rat.le_trans (ratNegLeZeroOfNonneg x hx) hx)
      · rw [Rat.abs_of_nonneg hxy, Rat.abs_of_nonneg hx, Rat.abs_of_nonpos hy]
        exact (Rat.add_le_add_left (a := y) (b := -y) (c := x)).mpr
          (Rat.le_trans hy (ratNegNonnegOfNonpos y hy))
  · rcases (show 0 ≤ y ∨ y ≤ 0 from Rat.le_total) with hy | hy
    · rcases (show x + y ≤ 0 ∨ 0 ≤ x + y from Rat.le_total) with hxy | hxy
      · rw [Rat.abs_of_nonpos hxy, Rat.abs_of_nonpos hx, Rat.abs_of_nonneg hy, Rat.neg_add]
        exact (Rat.add_le_add_left (a := -y) (b := y) (c := -x)).mpr
          (Rat.le_trans (ratNegLeZeroOfNonneg y hy) hy)
      · rw [Rat.abs_of_nonneg hxy, Rat.abs_of_nonpos hx, Rat.abs_of_nonneg hy]
        exact (Rat.add_le_add_right (a := x) (b := -x) (c := y)).mpr
          (Rat.le_trans hx (ratNegNonnegOfNonpos x hx))
    · have hxy : x + y ≤ 0 := by
        have h1 : (0 : Rat) ≤ -x + -y :=
          Rat.add_nonneg (ratNegNonnegOfNonpos x hx) (ratNegNonnegOfNonpos y hy)
        rw [← Rat.neg_add] at h1
        have h2 : -(-(x + y)) ≤ -(0 : Rat) := Rat.neg_le_neg h1
        rw [Rat.neg_neg, Rat.neg_zero] at h2
        exact h2
      rw [Rat.abs_of_nonpos hxy, Rat.abs_of_nonpos hx, Rat.abs_of_nonpos hy, Rat.neg_add]
      exact Rat.le_refl

-- CEP:WHAT: The absolute value of a nonnegative-scaled product is the scale times the absolute value.
-- CEP:WHY: The likelihood factors out of the absolute cell differences and the evidence differences.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The scale is nonnegative, stated as an explicit hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAbsMulNonneg (c x : Rat) (hc : 0 ≤ c) : Rat.abs (c * x) = c * Rat.abs x := by
  rcases (show 0 ≤ x ∨ x ≤ 0 from Rat.le_total) with hx | hx
  · rw [Rat.abs_of_nonneg (Rat.mul_nonneg hc hx), Rat.abs_of_nonneg hx]
  · have hcx : c * x ≤ 0 := by
      have h1 : c * x ≤ c * 0 := Rat.mul_le_mul_of_nonneg_left hx hc
      rw [Rat.mul_zero] at h1
      exact h1
    rw [Rat.abs_of_nonpos hcx, Rat.abs_of_nonpos hx, Rat.mul_neg]

-- CEP:WHAT: The absolute value of a quotient by a positive divisor is the quotient of the absolute value.
-- CEP:WHY: The per-cell posterior difference is a quotient by the evidence product; its absolute value splits through this homogeneity.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAbsDivPos (x d : Rat) (hd : 0 < d) : Rat.abs (x / d) = Rat.abs x / d := by
  have hinv : 0 ≤ d⁻¹ := Rat.le_of_lt (Rat.inv_pos.mpr hd)
  rw [Rat.div_def, Rat.div_def, Rat.mul_comm x d⁻¹, ratAbsMulNonneg d⁻¹ x hinv, Rat.mul_comm]

-- CEP:WHAT: Dividing both sides of an inequality by a positive divisor preserves the order.
-- CEP:WHY: The moved-mass and evidence-difference bounds are divided by the evidence to become the final posterior bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratDivLeOfLe (a b d : Rat) (h : a ≤ b) (hd : 0 < d) : a / d ≤ b / d := by
  have hinv : 0 ≤ d⁻¹ := Rat.le_of_lt (Rat.inv_pos.mpr hd)
  rw [Rat.div_def, Rat.div_def]
  exact Rat.mul_le_mul_of_nonneg_right h hinv

-- CEP:WHAT: The telescope identity of ordered differences: subtracting the middle twice lands at the outer difference.
-- CEP:WHY: The per-cell posterior difference splits into the numerator difference quotient plus the perturbed numerator's evidence correction; the split recombines through this telescope.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSubAddSubCancel (x y z : Rat) : x - y + (y - z) = x - z := by
  rw [Rat.sub_eq_add_neg, Rat.sub_eq_add_neg, Rat.sub_eq_add_neg,
    Rat.add_comm y (-z), ratAddInterchange x (-y) (-z) y, Rat.neg_add_cancel y, Rat.add_zero]

-- CEP:WHAT: Distributing a left factor over a difference.
-- CEP:WHY: The likelihood factors out of the prior cell difference and of the evidence correction.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratMulSub (k x y : Rat) : k * (x - y) = k * x - k * y := by
  rw [Rat.sub_eq_add_neg, Rat.mul_add, Rat.mul_neg, Rat.sub_eq_add_neg]

-- CEP:WHAT: The two-quotient difference split: a/n - b/m equals the difference quotient over n plus the perturbed numerator scaled by the evidence gap over the evidence product.
-- CEP:WHY: The per-cell posterior difference is exactly this split with n and m the two evidences; the triangle inequality then bounds the two parts separately.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires both divisors nonzero, stated as explicit hypotheses.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratDivSubDivSplit (a b n m : Rat) (hn : n ≠ 0) (hm : m ≠ 0) :
    a / n - b / m = (a - b) / n + b * ((m - n) / (n * m)) := by
  have hne : n * m ≠ 0 := ratMulNeZero n m hn hm
  have h1 : b * ((m - n) / (n * m)) = b / n - b / m := by
    rw [← ratSubDiv m n (n * m) hne]
    rw [ratMulSub b (m / (n * m)) (n / (n * m))]
    rw [ratMulDivAssoc b m (n * m) hne]
    rw [ratMulDivCancelCommon b m n hn hm]
    rw [Rat.mul_comm n m]
    rw [ratMulDivAssoc b n (m * n) (ratMulNeZero m n hm hn)]
    rw [ratMulDivCancelCommon b n m hm hn]
  rw [h1, ← ratSubDiv a b n hn, ratSubAddSubCancel (a / n) (b / n) (b / m)]

-- CEP:WHAT: The absolute value of a finite map sum is at most the sum of the absolute values.
-- CEP:WHY: The evidence difference is a difference of two map sums; its absolute value is bounded by the moved mass through this list-level triangle inequality.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAbsSumLe {α : Type} (l : List α) (f : α → Rat) :
    Rat.abs (l.map f).sum ≤ (l.map (fun x => Rat.abs (f x))).sum := by
  induction l with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.abs_zero]
    exact Rat.le_refl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    exact Rat.le_trans (ratAbsAddLe (f head) ((tail.map f).sum)) (Rat.add_le_add_left.mpr ih)

-- CEP:WHAT: The difference of two map sums is the map sum of the pointwise differences.
-- CEP:WHY: The evidence difference is the sum of the per-cell numerator differences through this identity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumSubSum {α : Type} (l : List α) (f g : α → Rat) :
    (l.map f).sum - (l.map g).sum = (l.map (fun x => f x - g x)).sum := by
  induction l with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil,
      Rat.sub_self]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    calc f head + (tail.map f).sum - (g head + (tail.map g).sum)
        = (f head + (tail.map f).sum) + (-g head + -((tail.map g).sum)) := by
            rw [Rat.sub_eq_add_neg, Rat.neg_add]
      _ = (f head + -g head) + ((tail.map f).sum + -((tail.map g).sum)) :=
            ratAddInterchange (f head) ((tail.map f).sum) (-g head) (-(tail.map g).sum)
      _ = (f head - g head) + ((tail.map f).sum - (tail.map g).sum) := by
            rw [← Rat.sub_eq_add_neg, ← Rat.sub_eq_add_neg]
      _ = (f head - g head) + (tail.map (fun x => f x - g x)).sum := by rw [ih]

/- Section 2: the declared prior perturbation model. -/

-- CEP:WHAT: A declared prior perturbation: a nonnegative likelihood on the support, a prior, a perturbed prior on the same support, and a nonnegative cell bound delta with the prior perturbed by at most delta in each support cell.
-- CEP:WHY: design.md 66.4 declares sensitivity analyses over declared perturbation sets; this structure is the prior perturbation set of the finite discrete core, with the cell bound as the declared neighborhood and the perturbed prior as the declared alternative.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed perturbation cannot be constructed.
-- CEP:ASSUMES: The support is finite; the perturbed prior lives on the same domain list.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sensPosteriorTvBound below.
-- CEP:SECURITY: no untrusted input.
structure PriorSensitivity (α : Type) where
  likelihood : α → Prob
  likelihoodNonneg : ∀ θ, 0 ≤ likelihood θ
  prior : FiniteDistribution α
  perturbed : FiniteDistribution α
  domainEq : perturbed.domain = prior.domain
  delta : Prob
  deltaNonneg : 0 ≤ delta
  cellBound : ∀ θ ∈ prior.domain, Rat.abs (prior.mass θ - perturbed.mass θ) ≤ delta

-- CEP:WHAT: The unnormalized posterior numerator under the original prior: likelihood times prior mass.
-- CEP:WHY: The Bayes numerator of the unperturbed posterior; its support sum is the evidence.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def sensNumerator {α : Type} (s : PriorSensitivity α) (θ : α) : Prob :=
  s.likelihood θ * s.prior.mass θ

-- CEP:WHAT: The unnormalized posterior numerator under the perturbed prior: likelihood times perturbed mass.
-- CEP:WHY: The Bayes numerator of the perturbed posterior; its support sum is the perturbed evidence.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def sensNumeratorPerturbed {α : Type} (s : PriorSensitivity α) (θ : α) : Prob :=
  s.likelihood θ * s.perturbed.mass θ

-- CEP:WHAT: The evidence under the original prior: the support sum of the original numerators.
-- CEP:WHY: The normalizer of the unperturbed posterior and the denominator of the perturbation bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def sensEvidence {α : Type} (s : PriorSensitivity α) : Prob :=
  (s.prior.domain.map (sensNumerator s)).sum

-- CEP:WHAT: The evidence under the perturbed prior: the support sum of the perturbed numerators.
-- CEP:WHY: The normalizer of the perturbed posterior.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def sensEvidencePerturbed {α : Type} (s : PriorSensitivity α) : Prob :=
  (s.prior.domain.map (sensNumeratorPerturbed s)).sum

-- CEP:WHAT: The posterior mass under the original prior: the numerator over the evidence.
-- CEP:WHY: The first argument of the perturbation bound's TV distance.
-- CEP:STATUS: complete
-- CEP:FAILURE: Division requires a nonzero evidence, stated as an explicit hypothesis wherever used.
-- CEP:ASSUMES: The evidence is positive wherever the quotient is used.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def sensPosterior {α : Type} (s : PriorSensitivity α) (θ : α) : Prob :=
  sensNumerator s θ / sensEvidence s

-- CEP:WHAT: The posterior mass under the perturbed prior: the perturbed numerator over the perturbed evidence.
-- CEP:WHY: The second argument of the perturbation bound's TV distance.
-- CEP:STATUS: complete
-- CEP:FAILURE: Division requires a nonzero perturbed evidence, stated as an explicit hypothesis wherever used.
-- CEP:ASSUMES: The perturbed evidence is positive wherever the quotient is used.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def sensPosteriorPerturbed {α : Type} (s : PriorSensitivity α) (θ : α) : Prob :=
  sensNumeratorPerturbed s θ / sensEvidencePerturbed s

-- CEP:WHAT: The summed likelihood over the support.
-- CEP:WHY: The numerator of the computable perturbation bound: delta times this sum divided by the evidence.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def sensLikelihoodTotal {α : Type} (s : PriorSensitivity α) : Prob :=
  (s.prior.domain.map s.likelihood).sum

-- CEP:WHAT: The moved mass: the support sum of the absolute numerator differences.
-- CEP:WHY: The intermediate bound of the perturbation theorem: the moved posterior mass is at most delta times the summed likelihood, and the evidence difference is at most the moved mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def sensMovedMass {α : Type} (s : PriorSensitivity α) : Prob :=
  (s.prior.domain.map (fun θ => Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ))).sum

-- CEP:WHAT: The perturbed posterior is a distribution: its masses sum to one over the support.
-- CEP:WHY: The perturbation bound compares two posteriors; the perturbed one is well-formed exactly when its evidence is positive, mirroring the posteriorValid construction of the Bayesian layer.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive perturbed evidence, stated as an explicit hypothesis.
-- CEP:ASSUMES: The support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sensPosteriorPerturbedNormalized {α : Type} (s : PriorSensitivity α)
    (hpos' : 0 < sensEvidencePerturbed s) :
    (s.prior.domain.map (sensPosteriorPerturbed s)).sum = 1 := by
  show (s.prior.domain.map
    (fun θ => sensNumeratorPerturbed s θ / sensEvidencePerturbed s)).sum = 1
  rw [sumMapDivPrior s.prior.domain (sensNumeratorPerturbed s) (sensEvidencePerturbed s)
    (ratNeZeroOfPosPrior _ hpos')]
  show sensEvidencePerturbed s / sensEvidencePerturbed s = 1
  rw [ratDivSelfPrior (sensEvidencePerturbed s) (ratNeZeroOfPosPrior (sensEvidencePerturbed s) hpos')]

/- Section 3: the prior perturbation bound. -/

-- CEP:WHAT: THE prior perturbation bound: with the prior perturbed by at most delta in each support cell and both evidences positive, the TV distance between the two posteriors is at most delta times the summed likelihood over the evidence.
-- CEP:WHY: design.md 66.5 fourth target: the posterior over a finite support with nonnegative likelihoods is continuous in the prior, and this is its computable bound. Per cell the posterior difference splits into the numerator difference over the evidence plus the perturbed numerator times the evidence gap over the evidence product; the triangle inequality bounds the two parts, the moved mass bounds the numerator differences and the evidence gap, and summing over the support gives the bound doubled, which the halving lemma turns into the TV form.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive evidences under both priors, stated as explicit hypotheses.
-- CEP:ASSUMES: The support is finite; the cell bound holds on every support cell, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sensPosteriorTvBound {α : Type} (s : PriorSensitivity α)
    (hpos : 0 < sensEvidence s) (hpos' : 0 < sensEvidencePerturbed s) :
    tvDistance s.prior.domain (sensPosterior s) (sensPosteriorPerturbed s)
      ≤ s.delta * sensLikelihoodTotal s / sensEvidence s := by
  have hne : sensEvidence s ≠ 0 := ratNeZeroOfPosPrior _ hpos
  have hne' : sensEvidencePerturbed s ≠ 0 := ratNeZeroOfPosPrior _ hpos'
  have hA : sensMovedMass s ≤ s.delta * sensLikelihoodTotal s := by
    unfold sensMovedMass
    have hcellA : ∀ θ ∈ s.prior.domain,
        Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ)
          ≤ s.likelihood θ * s.delta := by
      intro θ hθ
      unfold sensNumerator sensNumeratorPerturbed
      rw [← ratMulSub (s.likelihood θ) (s.prior.mass θ) (s.perturbed.mass θ)]
      rw [ratAbsMulNonneg (s.likelihood θ) (s.prior.mass θ - s.perturbed.mass θ)
        (s.likelihoodNonneg θ)]
      exact Rat.mul_le_mul_of_nonneg_left (s.cellBound θ hθ) (s.likelihoodNonneg θ)
    have hleA := ratSumLe s.prior.domain
      (fun θ => Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ))
      (fun θ => s.likelihood θ * s.delta) hcellA
    rw [sumMulRightConst s.prior.domain s.likelihood s.delta] at hleA
    refine Rat.le_trans hleA ?_
    rw [Rat.mul_comm (s.prior.domain.map s.likelihood).sum s.delta]
    unfold sensLikelihoodTotal
    exact Rat.le_refl
  have hNdiff : Rat.abs (sensEvidencePerturbed s - sensEvidence s) ≤ sensMovedMass s := by
    unfold sensEvidencePerturbed sensEvidence
    rw [sumSubSum s.prior.domain (sensNumeratorPerturbed s) (sensNumerator s)]
    calc Rat.abs ((s.prior.domain.map
          (fun θ => sensNumeratorPerturbed s θ - sensNumerator s θ)).sum)
        ≤ (s.prior.domain.map
          (fun θ => Rat.abs (sensNumeratorPerturbed s θ - sensNumerator s θ))).sum :=
            ratAbsSumLe s.prior.domain (fun θ => sensNumeratorPerturbed s θ - sensNumerator s θ)
      _ = (s.prior.domain.map
          (fun θ => Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ))).sum :=
            ratSumCongr s.prior.domain
              (fun θ => Rat.abs (sensNumeratorPerturbed s θ - sensNumerator s θ))
              (fun θ => Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ))
              (fun θ _ => @Rat.abs_sub_comm (sensNumeratorPerturbed s θ) (sensNumerator s θ))
      _ ≤ sensMovedMass s := by
            unfold sensMovedMass
            exact Rat.le_refl
  have hcell : ∀ θ ∈ s.prior.domain,
      Rat.abs (sensPosterior s θ - sensPosteriorPerturbed s θ)
        ≤ Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ) / sensEvidence s
          + sensNumeratorPerturbed s θ
            * (Rat.abs (sensEvidencePerturbed s - sensEvidence s)
              / (sensEvidence s * sensEvidencePerturbed s)) := by
    intro θ _
    unfold sensPosterior sensPosteriorPerturbed
    rw [ratDivSubDivSplit (sensNumerator s θ) (sensNumeratorPerturbed s θ)
      (sensEvidence s) (sensEvidencePerturbed s) hne hne']
    refine Rat.le_trans (ratAbsAddLe
      ((sensNumerator s θ - sensNumeratorPerturbed s θ) / sensEvidence s)
      (sensNumeratorPerturbed s θ * ((sensEvidencePerturbed s - sensEvidence s)
        / (sensEvidence s * sensEvidencePerturbed s)))) ?_
    rw [ratAbsDivPos (sensNumerator s θ - sensNumeratorPerturbed s θ) (sensEvidence s) hpos,
      ratAbsMulNonneg (sensNumeratorPerturbed s θ)
        ((sensEvidencePerturbed s - sensEvidence s) / (sensEvidence s * sensEvidencePerturbed s))
        (Rat.mul_nonneg (s.likelihoodNonneg θ) (s.perturbed.nonneg θ)),
      ratAbsDivPos (sensEvidencePerturbed s - sensEvidence s)
        (sensEvidence s * sensEvidencePerturbed s) (Rat.mul_pos hpos hpos')]
    exact Rat.le_refl
  have hsum : (s.prior.domain.map
      (fun θ => Rat.abs (sensPosterior s θ - sensPosteriorPerturbed s θ))).sum
      ≤ sensMovedMass s / sensEvidence s
        + Rat.abs (sensEvidencePerturbed s - sensEvidence s) / sensEvidence s := by
    have hle := ratSumLe s.prior.domain
      (fun θ => Rat.abs (sensPosterior s θ - sensPosteriorPerturbed s θ))
      (fun θ => Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ) / sensEvidence s
        + sensNumeratorPerturbed s θ
          * (Rat.abs (sensEvidencePerturbed s - sensEvidence s)
            / (sensEvidence s * sensEvidencePerturbed s))) hcell
    rw [sumDistribGen s.prior.domain
      (fun θ => Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ) / sensEvidence s)
      (fun θ => sensNumeratorPerturbed s θ
        * (Rat.abs (sensEvidencePerturbed s - sensEvidence s)
          / (sensEvidence s * sensEvidencePerturbed s)))] at hle
    rw [ratMapSumDiv s.prior.domain
      (fun θ => Rat.abs (sensNumerator s θ - sensNumeratorPerturbed s θ))
      (sensEvidence s) hne] at hle
    rw [sumMulRightConst s.prior.domain (fun θ => sensNumeratorPerturbed s θ)
      (Rat.abs (sensEvidencePerturbed s - sensEvidence s)
        / (sensEvidence s * sensEvidencePerturbed s))] at hle
    have hle2 : (s.prior.domain.map
        (fun θ => Rat.abs (sensPosterior s θ - sensPosteriorPerturbed s θ))).sum
        ≤ sensMovedMass s / sensEvidence s
          + sensEvidencePerturbed s
            * (Rat.abs (sensEvidencePerturbed s - sensEvidence s)
              / (sensEvidence s * sensEvidencePerturbed s)) := hle
    rw [ratMulDivAssoc (sensEvidencePerturbed s)
      (Rat.abs (sensEvidencePerturbed s - sensEvidence s))
      (sensEvidence s * sensEvidencePerturbed s)
      (ratMulNeZero (sensEvidence s) (sensEvidencePerturbed s) hne hne')] at hle2
    rw [Rat.mul_comm (sensEvidencePerturbed s)
      (Rat.abs (sensEvidencePerturbed s - sensEvidence s))] at hle2
    rw [ratMulDivCancelCommon (Rat.abs (sensEvidencePerturbed s - sensEvidence s))
      (sensEvidencePerturbed s) (sensEvidence s) hne hne'] at hle2
    exact hle2
  have hbound1 : sensMovedMass s / sensEvidence s
      ≤ s.delta * sensLikelihoodTotal s / sensEvidence s :=
    ratDivLeOfLe (sensMovedMass s) (s.delta * sensLikelihoodTotal s) (sensEvidence s) hA hpos
  have hbound2 : Rat.abs (sensEvidencePerturbed s - sensEvidence s) / sensEvidence s
      ≤ s.delta * sensLikelihoodTotal s / sensEvidence s :=
    ratDivLeOfLe (Rat.abs (sensEvidencePerturbed s - sensEvidence s))
      (s.delta * sensLikelihoodTotal s) (sensEvidence s) (Rat.le_trans hNdiff hA) hpos
  have hsum' : (s.prior.domain.map
      (fun θ => Rat.abs (sensPosterior s θ - sensPosteriorPerturbed s θ))).sum
      ≤ s.delta * sensLikelihoodTotal s / sensEvidence s
        + s.delta * sensLikelihoodTotal s / sensEvidence s := by
    have hstep1 : sensMovedMass s / sensEvidence s
        + Rat.abs (sensEvidencePerturbed s - sensEvidence s) / sensEvidence s
        ≤ s.delta * sensLikelihoodTotal s / sensEvidence s
          + Rat.abs (sensEvidencePerturbed s - sensEvidence s) / sensEvidence s :=
      (Rat.add_le_add_right (a := sensMovedMass s / sensEvidence s)
        (b := s.delta * sensLikelihoodTotal s / sensEvidence s)
        (c := Rat.abs (sensEvidencePerturbed s - sensEvidence s) / sensEvidence s)).mpr
        hbound1
    have hstep2 : s.delta * sensLikelihoodTotal s / sensEvidence s
        + Rat.abs (sensEvidencePerturbed s - sensEvidence s) / sensEvidence s
        ≤ s.delta * sensLikelihoodTotal s / sensEvidence s
          + s.delta * sensLikelihoodTotal s / sensEvidence s :=
      (Rat.add_le_add_left
        (a := Rat.abs (sensEvidencePerturbed s - sensEvidence s) / sensEvidence s)
        (b := s.delta * sensLikelihoodTotal s / sensEvidence s)
        (c := s.delta * sensLikelihoodTotal s / sensEvidence s)).mpr hbound2
    exact Rat.le_trans hsum (Rat.le_trans hstep1 hstep2)
  unfold tvDistance
  exact ratHalfLeOfDouble _ _ hsum'

/- Section 4: continuity of the posterior in the prior. -/

-- CEP:WHAT: THE posterior continuity theorem: for every positive epsilon there is a positive cell radius (epsilon times the evidence over the summed likelihood) such that every declared perturbation sharing the same likelihood and prior whose cell bound stays inside that radius moves the posterior by at most epsilon in total-variation distance.
-- CEP:WHY: design.md 66.5 states the posterior over a finite support is continuous in the prior and in particular obeys a computable perturbation bound; sensPosteriorTvBound is that bound and this corollary is its epsilon-delta form: the radius eps * sensEvidence / sensLikelihoodTotal is the explicit modulus of continuity, so a vanishing prior perturbation provably vanishes in the posterior.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The evidence and the summed likelihood of the base model are positive, stated as explicit hypotheses; every perturbation keeps a positive perturbed evidence, stated as a hypothesis of the universal quantifier; the shared likelihood and prior are stated as equalities on the perturbation.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; the radius is the delta * sensLikelihoodTotal / sensEvidence bound of sensPosteriorTvBound solved for delta.
-- CEP:SECURITY: no untrusted input.
theorem sensPosteriorContinuous {α : Type} (s : PriorSensitivity α)
    (hpos : 0 < sensEvidence s) (hL : 0 < sensLikelihoodTotal s)
    (eps : Rat) (heps : 0 < eps) :
    ∃ d : Rat, 0 < d ∧ ∀ t : PriorSensitivity α,
      t.likelihood = s.likelihood → t.prior = s.prior →
      0 < sensEvidencePerturbed t → t.delta ≤ d →
      tvDistance t.prior.domain (sensPosterior t) (sensPosteriorPerturbed t) ≤ eps := by
  refine ⟨eps * sensEvidence s / sensLikelihoodTotal s,
    ratDivPosPrior _ _ (Rat.mul_pos heps hpos) hL, ?_⟩
  intro t hlik hprior hpos' hdelta
  have hEne : sensEvidence s ≠ 0 := ratNeZeroOfPosPrior _ hpos
  have hLne : sensLikelihoodTotal s ≠ 0 := ratNeZeroOfPosPrior _ hL
  have hLnn : 0 ≤ sensLikelihoodTotal s := by
    unfold sensLikelihoodTotal
    exact nonnegSumMap _ _ (fun _ _ => s.likelihoodNonneg _)
  have hE : sensEvidence t = sensEvidence s := by
    unfold sensEvidence sensNumerator
    rw [hlik, hprior]
  have hL : sensLikelihoodTotal t = sensLikelihoodTotal s := by
    unfold sensLikelihoodTotal
    rw [hlik, hprior]
  have hEt : 0 < sensEvidence t := by rw [hE]; exact hpos
  have hbound := sensPosteriorTvBound t hEt hpos'
  rw [hL, hE] at hbound
  have hprod : (eps * sensEvidence s / sensLikelihoodTotal s) * sensLikelihoodTotal s
      = eps * sensEvidence s := by
    rw [Rat.div_mul_cancel hLne]
  have hdt : t.delta * sensLikelihoodTotal s ≤ eps * sensEvidence s := by
    rw [← hprod]
    exact Rat.mul_le_mul_of_nonneg_right hdelta hLnn
  have hdiv : t.delta * sensLikelihoodTotal s / sensEvidence s ≤ eps := by
    refine Rat.le_trans
      (ratDivLeOfLe (t.delta * sensLikelihoodTotal s) (eps * sensEvidence s)
        (sensEvidence s) hdt hpos) ?_
    rw [← ratMulDivAssoc eps (sensEvidence s) (sensEvidence s) hEne,
      ratDivSelfPrior (sensEvidence s) hEne, Rat.mul_one]
    exact Rat.le_refl
  exact Rat.le_trans hbound hdiv
