/- CEP:FILE: formal/PrnCore/Diagnostics/PredictiveChecks.lean
CEP:WHAT: The predictive-check theorems of the PRN diagnostics subsystem on finite discrete models: the prior predictive distribution as a well-formed FiniteDistribution record, the equality of the evidence mass and the prior predictive, the credible-region joint coverage theorem (an exact posterior credible region covers at least its nominal level under the prior-predictive joint), and the posterior-predictive discrepancy functional (non-negative, and zero exactly when the observed statistic equals its posterior expected value).
CEP:WHY: design.md section 65.5 requires the Lean formalization to cover, on finite discrete models, prior predictive normalization, credible-region coverage at the nominal level under the prior-predictive joint, and the non-negativity and zero condition of the PPC discrepancy functional; all three are proved here over exact rational arithmetic on the frozen PriorModel of the Bayesian layer.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every division is by an evidence mass and carries its positivity as an explicit hypothesis; the coverage theorem carries the per-observation coverage condition as an explicit hypothesis. No target was weakened or dropped.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.Bayesian.Prior and PrnCore.Bayesian.Posterior supply the frozen PriorModel, posteriorMass, evidenceMass, and posteriorPredictive; PrnCore.Probability.Distribution supplies the rational sum congruence. Parameters and observations are natural numbers in the discrete core.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Diagnostics/PredictiveChecks.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-REFINEMENT: the JAX counterpart kernels live in prn_core/diagnostics (prior_predictive, posterior_predictive); the correspondence is documented per definition in the CEP comments and docs/functions/CS.
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Bayesian.Prior
import PrnCore.Bayesian.Posterior
import PrnCore.Probability.Distribution

/- Section 1: rational sum helpers shared by the coverage and SBC proofs. -/

-- CEP:WHAT: Pointwise dominance of map-sums: if every image of f is at most the image of g on the list members, the map-sum of f is at most the map-sum of g.
-- CEP:WHY: The credible-region coverage theorem sums a per-observation coverage inequality over the observation domain; this is the monotonicity that lifting needs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratMapSumLe {α : Type} (l : List α) (f g : α → Rat)
    (h : ∀ x ∈ l, f x ≤ g x) : (l.map f).sum ≤ (l.map g).sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    have hhead : f head ≤ g head := h head List.mem_cons_self
    have htail : (tail.map f).sum ≤ (tail.map g).sum :=
      ih (fun x hx => h x (List.mem_cons_of_mem _ hx))
    have hfirst : f head + (tail.map f).sum ≤ g head + (tail.map f).sum :=
      Rat.add_le_add_right.mpr hhead
    have hsecond : g head + (tail.map f).sum ≤ g head + (tail.map g).sum :=
      Rat.add_le_add_left.mpr htail
    exact Rat.le_trans hfirst hsecond

-- CEP:WHAT: A constant factor on the left of a map-sum: summing c * g x over the list equals c times the map-sum of g.
-- CEP:WHY: The coverage proof factors the nominal level out of the summed per-observation coverage masses, and the SBC module factors the constant prior-likelihood product out of posterior-mass sums; the existing sumMulRightConst of the Prior module only carries the constant on the right.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; also imported by PrnCore/Diagnostics/SBC.lean.
-- CEP:SECURITY: no untrusted input.
theorem sumMulLeftConst {α : Type} (l : List α) (g : α → Rat) (c : Rat) :
    (l.map (fun x => c * g x)).sum = c * (l.map g).sum := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.mul_zero]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ← Rat.mul_add]

-- CEP:WHAT: The quotient cancellation x * c / c = x for a non-zero c.
-- CEP:WHY: The SBC total-mass proof collapses the per-pair posterior mass sum divided by the evidence; this is the cancellation step.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-zero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; also imported by PrnCore/Diagnostics/SBC.lean.
-- CEP:SECURITY: no untrusted input.
theorem ratMulDivSelf (x c : Rat) (hc : c ≠ 0) : x * c / c = x := by
  rw [Rat.div_def, Rat.mul_assoc x c c⁻¹, Rat.mul_inv_cancel c hc, Rat.mul_one]

/- Section 2: the prior predictive distribution as a FiniteDistribution. -/

-- CEP:WHAT: The prior predictive distribution record: the observation domain with the prior predictive mass, carrying its non-negativity and normalization proofs as structure fields.
-- CEP:WHY: design.md section 65.5 requires the prior predictive distribution to be normalized; assembling the mass function into the frozen FiniteDistribution record makes the claim a type-checked property (an ill-formed predictive cannot be constructed) rather than a bare equation.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying; construction cannot fail.
-- CEP:ASSUMES: The prior and likelihood fields of the model carry their proof obligations.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; priorPredictiveDistNormalized below.
-- CEP:SECURITY: no untrusted input.
def priorPredictiveDist (m : PriorModel) : FiniteDistribution Nat where
  domain := m.yDomain
  mass := priorPredictive m
  nonneg := fun y => nonnegSumMap m.prior.domain
    (fun θ => m.likelihood y θ * m.prior.mass θ)
    (fun θ _ => Rat.mul_nonneg (m.likelihoodNonneg y θ) (m.prior.nonneg θ))
  normalized := priorPredictiveNormalized m

-- CEP:WHAT: THE prior predictive normalization theorem of design.md section 65.5: the masses of the prior predictive distribution record sum to exactly one over the observation domain.
-- CEP:WHY: The prior predictive must be a well-formed distribution before any plausibility or conflict statement over it is meaningful; this is the restatement of the record's normalization field through the FiniteDistribution interface.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The likelihood rows are normalized, a proof-carrying field of the model.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem priorPredictiveDistNormalized (m : PriorModel) :
    ((priorPredictiveDist m).domain.map (priorPredictiveDist m).mass).sum = 1 :=
  (priorPredictiveDist m).normalized

-- CEP:WHAT: The evidence mass of an observation equals its prior predictive mass.
-- CEP:WHY: The two are the same sum of likelihood-times-prior over the parameter support written in two orders; the identity lets the coverage proof total the evidence over the observation domain through the prior predictive normalization theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem evidenceMass_eq_priorPredictive (m : PriorModel) (y : Nat) :
    evidenceMass m y = priorPredictive m y := by
  show (m.prior.domain.map (posteriorMass m y)).sum
    = (m.prior.domain.map (fun θ => m.likelihood y θ * m.prior.mass θ)).sum
  exact ratSumCongr m.prior.domain (posteriorMass m y)
    (fun θ => m.likelihood y θ * m.prior.mass θ) (fun θ _ => rfl)

-- CEP:WHAT: The evidence masses over the observation domain sum to one.
-- CEP:WHY: The credible-region coverage proof needs the total of the per-observation evidence masses; by the equality with the prior predictive this is exactly the prior predictive normalization.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The model's proof-carrying fields.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem evidenceSumNormalized (m : PriorModel) :
    (m.yDomain.map (evidenceMass m)).sum = 1 := by
  rw [ratSumCongr m.yDomain (evidenceMass m) (priorPredictive m)
    (fun y _ => evidenceMass_eq_priorPredictive m y)]
  exact priorPredictiveNormalized m

/- Section 3: credible-region coverage under the prior-predictive joint. -/

-- CEP:WHAT: The region numerator of an observation: the sum over the parameter support of the posterior masses inside the credible region (zero outside it).
-- CEP:WHY: The multiplicative form of the region's posterior coverage: regionNumerator divided by the evidence is the posterior probability of the region; stating the numerator keeps every division out of the definition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The region predicate is total on parameters.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def regionNumerator (m : PriorModel) (region : Nat → Nat → Bool) (y : Nat) : Rat :=
  (m.prior.domain.map (fun θ => if region y θ then posteriorMass m y θ else 0)).sum

-- CEP:WHAT: The region numerator is non-negative for every observation.
-- CEP:WHY: The coverage hypothesis below is stated for every observation in the domain, including observations of zero evidence; this lemma is what makes that extension harmless (a zero-evidence observation satisfies level * 0 is at most the numerator automatically), so the hypothesis is exactly the posterior coverage condition on the observable support.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Non-negative likelihoods and prior masses, proof-carrying fields of the model.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem regionNumeratorNonneg (m : PriorModel) (region : Nat → Nat → Bool) (y : Nat) :
    0 ≤ regionNumerator m region y := by
  apply nonnegSumMap m.prior.domain
  intro θ _
  show 0 ≤ (if region y θ then posteriorMass m y θ else 0)
  by_cases h : region y θ = true
  · rw [ite_eq_left h]
    exact Rat.mul_nonneg (m.likelihoodNonneg y θ) (m.prior.nonneg θ)
  · rw [ite_eq_right h]
    exact Rat.le_refl

-- CEP:WHAT: The joint mass of the credible-region event: the sum over the observation domain of the region numerators, which is the prior-predictive joint mass of the event that the parameter lies in the region selected by the co-observed data.
-- CEP:WHY: The coverage statement of design.md section 65.5 is about the prior-predictive joint of parameter and observation; this double sum of posterior numerators (each posteriorMass is likelihood times prior) is exactly that joint event mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The region predicate is total.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; credibleRegionJointCoverage below.
-- CEP:SECURITY: no untrusted input.
def regionJointMass (m : PriorModel) (region : Nat → Nat → Bool) : Rat :=
  (m.yDomain.map (fun y => regionNumerator m region y)).sum

-- CEP:WHAT: THE credible-region coverage theorem: if the region covers at the nominal level in the exact posterior for every observation in the domain (level times the evidence is at most the region numerator), then the region's mass under the prior-predictive joint is at least the nominal level.
-- CEP:WHY: design.md section 65.5: an exact posterior credible region has coverage at least its nominal level under the prior-predictive joint; the proof sums the per-observation inequality over the observation domain (ratMapSumLe), factors the level out of the sum (sumMulLeftConst), and totals the evidence through the prior predictive normalization (evidenceSumNormalized).
-- CEP:STATUS: complete
-- CEP:FAILURE: The coverage condition is carried as an explicit hypothesis; observations of zero evidence satisfy it automatically by regionNumeratorNonneg, so it is not weakened by their inclusion.
-- CEP:ASSUMES: The region predicate and level are declared by the caller; the model's proof-carrying fields.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem credibleRegionJointCoverage (m : PriorModel) (region : Nat → Nat → Bool) (level : Rat)
    (hcov : ∀ y ∈ m.yDomain, level * evidenceMass m y ≤ regionNumerator m region y) :
    level ≤ regionJointMass m region := by
  have hle : (m.yDomain.map (fun y => level * evidenceMass m y)).sum
      ≤ regionJointMass m region := by
    show (m.yDomain.map (fun y => level * evidenceMass m y)).sum
      ≤ (m.yDomain.map (fun y => regionNumerator m region y)).sum
    exact ratMapSumLe m.yDomain (fun y => level * evidenceMass m y)
      (fun y => regionNumerator m region y) hcov
  have hfactor : (m.yDomain.map (fun y => level * evidenceMass m y)).sum
      = level * (m.yDomain.map (evidenceMass m)).sum :=
    sumMulLeftConst m.yDomain (evidenceMass m) level
  calc level = level * 1 := by rw [Rat.mul_one]
    _ = level * (m.yDomain.map (evidenceMass m)).sum := by rw [← evidenceSumNormalized m]
    _ = (m.yDomain.map (fun y => level * evidenceMass m y)).sum := by rw [← hfactor]
    _ ≤ regionJointMass m region := hle

/- Section 4: the posterior-predictive discrepancy functional. -/

-- CEP:WHAT: The posterior expectation of a statistic over the posterior predictive distribution: the map-sum of the statistic times the posterior predictive mass over the observation domain.
-- CEP:WHY: The discrepancy functional of design.md section 65.5 compares the observed statistic against its posterior expected value; this is that expectation, reusing the frozen posteriorPredictive distribution of the Bayesian module.
-- CEP:STATUS: complete
-- CEP:FAILURE: The construction of the posterior predictive requires positive evidence, carried as an explicit hypothesis.
-- CEP:ASSUMES: The statistic is a total function on observations.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def statExpect (m : PriorModel) (y : Nat) (hpos : 0 < evidenceMass m y)
    (T : Nat → Rat) : Rat :=
  (m.yDomain.map (fun y' => T y' * (posteriorPredictive m y hpos).mass y')).sum

-- CEP:WHAT: The posterior-predictive discrepancy functional: the absolute deviation of the observed statistic from its posterior expected value.
-- CEP:WHY: The PPC discrepancy of design.md sections 65.2 and 65.5: non-negative by the absolute value, and zero exactly when the observed statistic equals its posterior expectation, which the two theorems below prove.
-- CEP:STATUS: complete
-- CEP:FAILURE: The construction requires positive evidence, an explicit hypothesis.
-- CEP:ASSUMES: The statistic is total on observations.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; ppcDiscrepancyNonneg and ppcDiscrepancyEqZeroIff below.
-- CEP:SECURITY: no untrusted input.
def ppcDiscrepancy (m : PriorModel) (y : Nat) (hpos : 0 < evidenceMass m y)
    (T : Nat → Rat) : Rat :=
  (T y - statExpect m y hpos T).abs

-- CEP:WHAT: A zero difference has zero difference-subjects: a minus b equals zero implies a equals b.
-- CEP:WHY: The zero-condition converse of the discrepancy functional reduces the absolute-value condition to this rational subtraction fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSubZero (a b : Rat) (h : a - b = 0) : a = b := by
  rw [Rat.sub_eq_add_neg] at h
  calc a = a + (-b + b) := by rw [Rat.neg_add_cancel, Rat.add_zero]
    _ = (a + -b) + b := by rw [Rat.add_assoc]
    _ = 0 + b := by rw [h]
    _ = b := by rw [Rat.zero_add]

-- CEP:WHAT: THE non-negativity theorem of design.md section 65.5: the posterior-expected discrepancy functional is non-negative.
-- CEP:WHY: A discrepancy that could go negative could not be read as a distance; the absolute value carries the property.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ppcDiscrepancyNonneg (m : PriorModel) (y : Nat) (hpos : 0 < evidenceMass m y)
    (T : Nat → Rat) : 0 ≤ ppcDiscrepancy m y hpos T :=
  Rat.abs_nonneg

-- CEP:WHAT: THE zero condition of design.md section 65.5: the posterior-expected discrepancy is zero exactly when the observed statistic equals its posterior expected value.
-- CEP:WHY: The forward direction is the design's requirement; the converse makes the condition exact (a discrepancy of zero forces equality), so the functional never silently reports a zero for a mismatched statistic.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Positive evidence for the posterior predictive construction.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ppcDiscrepancyEqZeroIff (m : PriorModel) (y : Nat) (hpos : 0 < evidenceMass m y)
    (T : Nat → Rat) :
    ppcDiscrepancy m y hpos T = 0 ↔ T y = statExpect m y hpos T := by
  constructor
  · intro hzero
    rw [ppcDiscrepancy] at hzero
    exact ratSubZero (T y) (statExpect m y hpos T) (Rat.abs_eq_zero_iff.mp hzero)
  · intro heq
    rw [ppcDiscrepancy, heq, Rat.sub_self, Rat.abs_zero]
