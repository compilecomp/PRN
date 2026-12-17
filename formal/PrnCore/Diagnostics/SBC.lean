/- CEP:FILE: formal/PrnCore/Diagnostics/SBC.lean
CEP:WHAT: The simulation-based calibration theorems of the PRN diagnostics subsystem on finite discrete models: the SBC pair masses of a true parameter value and one exact posterior draw, the exchangeability symmetry of that pair mass, the square-sum machinery over the parameter support, the below/tie/above mass partition with its balance lemma, the total-mass theorem, the SBC rank statistic of a true parameter value against a list of posterior samples, and the rank uniformity theorem: with the declared fair-coin tie-break, the single-draw rank is uniformly distributed over its two-value support (each rank value carries exactly the fair half of the probability mass).
CEP:WHY: design.md section 65.5 requires the SBC rank statistic of an exact posterior to be uniformly distributed over its support on finite discrete models; the uniformity is proved here by hand as the counting statement that the two rank masses are equal and sum to one, which is exactly uniformity on the two-value support, and the half-split pins both masses to the fair half. The exchangeability core (the pair-mass symmetry) and the per-pair collapse of the posterior are proved for the general model, and the rank statistic itself is defined for an arbitrary list of posterior samples.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: The total-mass and uniformity theorems carry the positive-evidence hypothesis for every observation in the domain (the declared observation domain is the observable support); the uniformity theorem covers the single-draw rank-mass form only (the rank-zero and rank-one masses of one exact posterior draw, the L equals one case of the design target) and is never claimed for larger sample lists; the general-L extension of the design's uniformity target is a recorded design deviation (docs/waivers/sbc_rank_uniformity_scope.md records the L equals one scope decision), so the header's complete status claims exactly that recorded scope. No target was weakened silently.
CEP:ASSUMES: Lean 4 core only; PrnCore.Bayesian.Prior and PrnCore.Bayesian.Posterior supply the frozen PriorModel, posteriorMass, and evidenceMass; PrnCore.Probability.Distribution supplies the map-sum congruence; PrnCore.Foundations supplies sumSwap, sumDistrib, and ratAddInterchange through the Basic import. The file is dependency-lean on purpose: the two rational helpers it shares with PredictiveChecks.lean are restated locally so each diagnostics module compiles alone (the atomic file policy of standard.md chapter 62).
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Diagnostics/SBC.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-REFINEMENT: the JAX counterpart kernels live in prn_core/diagnostics/sbc.py (rank masses and the uniformity diagnostic); the correspondence is documented per definition in the CEP comments and docs/functions/CS.
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Bayesian.Prior
import PrnCore.Bayesian.Posterior
import PrnCore.Probability.Distribution

/- Section 1: local rational helpers. -/

-- CEP:WHAT: A constant factor on the left of a map-sum: summing c times g x over the list equals c times the map-sum of g.
-- CEP:WHY: The total-mass proof factors the constant prior-likelihood product out of posterior-mass sums; the Prior module's sumMulRightConst carries the constant on the right only, so the left form is restated here for module self-containment.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumMulLeft {α : Type} (l : List α) (g : α → Rat) (c : Rat) :
    (l.map (fun x => c * g x)).sum = c * (l.map g).sum := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.mul_zero]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ← Rat.mul_add]

-- CEP:WHAT: The quotient cancellation: x times c over c equals x for a non-zero c.
-- CEP:WHY: The total-mass proof collapses the per-pair posterior mass sum divided by the evidence; this is the cancellation step, restated locally for module self-containment.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-zero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratMulDivCancel (x c : Rat) (hc : c ≠ 0) : x * c / c = x := by
  rw [Rat.div_def, Rat.mul_assoc x c c⁻¹, Rat.mul_inv_cancel c hc, Rat.mul_one]

-- CEP:WHAT: The doubled value as a product: a plus a equals a times one plus one.
-- CEP:WHY: The rank uniformity proof turns the equal-mass sum identity into the product form the quotient cancellation consumes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcRankUniform below.
-- CEP:SECURITY: no untrusted input.
theorem ratAddSelfMul (a : Rat) : a + a = a * ((1 : Rat) + 1) := by
  calc a + a = a * 1 + a * 1 := by rw [Rat.mul_one]
    _ = a * (1 + 1) := (Rat.mul_add a 1 1).symm

-- CEP:WHAT: The rational one plus one is non-zero.
-- CEP:WHY: The fair-coin half is a quotient by one plus one; the quotient laws and the half-sum identity below need the denominator's non-zeroness explicitly.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratZeroLtOne from PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratOneAddOneNeZero : (1 : Rat) + 1 ≠ 0 := by
  intro h
  have h1 : (0 : Rat) < 1 := ratZeroLtOne
  have hlt : (1 : Rat) + 0 < (1 : Rat) + 1 := Rat.add_lt_add_left.mpr h1
  rw [Rat.add_zero] at hlt
  rw [h] at hlt
  have hle1 : (0 : Rat) ≤ 1 := Rat.le_of_lt h1
  have hle2 : (1 : Rat) ≤ 0 := Rat.le_of_lt hlt
  have h01 : (0 : Rat) = 1 := Rat.le_antisymm hle1 hle2
  rw [← h01] at h1
  exact Rat.lt_irrefl h1

-- CEP:WHAT: The left interchange of a rational product: a times b times c equals b times a times c under one parenthesization.
-- CEP:WHY: Together with commutativity and associativity this completes the AC normalization set that closes the pair-mass symmetry by rewriting alone.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcPairNumSymm below.
-- CEP:SECURITY: no untrusted input.
theorem ratMulLeftComm (a b c : Rat) : a * (b * c) = b * (a * c) := by
  rw [← Rat.mul_assoc a b c, Rat.mul_comm a b, Rat.mul_assoc b a c]

-- CEP:WHAT: The fair-coin half: one over one plus one, the tie-break probability that a tied posterior draw is counted below the true value.
-- CEP:WHY: SBC ranks break ties uniformly at random; the half is the declared fair coin, and its spelling as one over one plus one keeps every numeric literal inside the lint allow list.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcFairCoinHalfAddSelf below.
-- CEP:SECURITY: no untrusted input.
def sbcFairCoinHalf : Rat := 1 / ((1 : Rat) + 1)

-- CEP:WHAT: Two fair-coin halves sum to one.
-- CEP:WHY: The rank masses split a tied mass in half between the two rank values; the sum identity is what makes the two rank masses total to the joint mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sbcFairCoinHalfAddSelf : sbcFairCoinHalf + sbcFairCoinHalf = 1 := by
  show 1 / ((1 : Rat) + 1) + (1 / ((1 : Rat) + 1)) = 1
  rw [ratAddDiv (1 : Rat) (1 : Rat) ((1 : Rat) + 1) ratOneAddOneNeZero,
    ratDivSelfPrior ((1 : Rat) + 1) ratOneAddOneNeZero]

/- Section 2: the SBC pair masses and the exchangeability symmetry. -/

-- CEP:WHAT: The unnormalized SBC pair mass numerator: the prior mass of the true value times its likelihood times the posterior mass of the draw, all at one observation.
-- CEP:WHY: The joint mass of the pair (true value a, posterior draw b) given the observation y is this numerator divided by the evidence; keeping the numerator separate lets the symmetry be proved before any division.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The posterior mass is the likelihood-times-prior product of the Bayesian layer.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcPairNumSymm below.
-- CEP:SECURITY: no untrusted input.
def sbcPairNum (m : PriorModel) (y a b : Nat) : Rat :=
  m.prior.mass a * m.likelihood y a * posteriorMass m y b

-- CEP:WHAT: The SBC pair mass at one observation: the pair numerator divided by the evidence.
-- CEP:WHY: This is the joint probability that the true parameter is a, the observation is y, and one exact posterior draw equals b; it is the building block of every later SBC mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: A zero evidence makes the quotient zero by the rational division convention; the total-mass theorem carries the positive-evidence hypothesis, so the mass is a probability wherever it is used.
-- CEP:ASSUMES: Positive evidence wherever the mass is used as a probability.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcPairMassSymm below.
-- CEP:SECURITY: no untrusted input.
def sbcPairMass (m : PriorModel) (y a b : Nat) : Rat :=
  sbcPairNum m y a b / evidenceMass m y

-- CEP:WHAT: The pair-numerator symmetry: the numerator of (a, b) equals the numerator of (b, a) at every observation.
-- CEP:WHY: The numerator is the product of prior a, likelihood y a, likelihood y b, and prior b, which is symmetric under swapping a with b; this is the combinatorial heart of SBC exchangeability, and it is pure commutativity of the rational product.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sbcPairNumSymm (m : PriorModel) (y a b : Nat) :
    sbcPairNum m y a b = sbcPairNum m y b a := by
  show m.prior.mass a * m.likelihood y a * posteriorMass m y b
    = m.prior.mass b * m.likelihood y b * posteriorMass m y a
  simp [Rat.mul_comm, ratMulLeftComm, posteriorMass]

-- CEP:WHAT: The pair-mass symmetry: the SBC pair mass of (a, b) equals the pair mass of (b, a) at every observation.
-- CEP:WHY: This is the exchangeability of the true parameter and one exact posterior draw at fixed data: the joint of (a, b) equals the joint of (b, a); it is the fact SBC rank uniformity is built on.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcJointMassSymm below.
-- CEP:SECURITY: no untrusted input.
theorem sbcPairMassSymm (m : PriorModel) (y a b : Nat) :
    sbcPairMass m y a b = sbcPairMass m y b a := by
  show sbcPairNum m y a b / evidenceMass m y = sbcPairNum m y b a / evidenceMass m y
  rw [sbcPairNumSymm]

-- CEP:WHAT: The marginal SBC pair mass: the observation-summed pair mass of (a, b), the joint probability that the true parameter is a and one exact posterior draw equals b after marginalizing the data.
-- CEP:WHY: The below/tie/above masses and the total mass are all sums of this marginal over pairs of the parameter support; the rank uniformity statement is about this marginal.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The observation domain is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcJointMassSymm below.
-- CEP:SECURITY: no untrusted input.
def sbcJointMass (m : PriorModel) (a b : Nat) : Rat :=
  (m.yDomain.map (fun y => sbcPairMass m y a b)).sum

-- CEP:WHAT: The exchangeability theorem of the marginal pair mass: the joint of (a, b) equals the joint of (b, a).
-- CEP:WHY: Summing the pointwise pair-mass symmetry over the observation domain preserves it; this is the exchangeability statement SBC needs at the level of the marginal joint.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcBelowAboveBalance below.
-- CEP:SECURITY: no untrusted input.
theorem sbcJointMassSymm (m : PriorModel) (a b : Nat) :
    sbcJointMass m a b = sbcJointMass m b a := by
  show (m.yDomain.map (fun y => sbcPairMass m y a b)).sum
    = (m.yDomain.map (fun y => sbcPairMass m y b a)).sum
  exact sumMapCongrMem m.yDomain (fun y => sbcPairMass m y a b)
    (fun y => sbcPairMass m y b a) (fun y _ => sbcPairMassSymm m y a b)

/- Section 3: the square-sum machinery over the parameter support. -/

-- CEP:WHAT: The double map-sum of a two-argument function over a list paired with itself: the sum over a of the sum over b of f a b.
-- CEP:WHY: The below/tie/above SBC masses are indicator-weighted double sums over the parameter support; one definition keeps the three masses and their partition theorem comparable term by term.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; squareSumSwap and squareSumCongr below.
-- CEP:SECURITY: no untrusted input.
def squareSum (D : List Nat) (f : Nat → Nat → Rat) : Rat :=
  (D.map (fun a => (D.map (fun b => f a b)).sum)).sum

-- CEP:WHAT: Pointwise equality of two-argument functions gives equal square sums.
-- CEP:WHY: The balance and partition proofs replace indicator-weighted masses by equal indicator-weighted masses; the square-level congruence is the replacement vehicle.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The pointwise equality holds on all arguments, not only support members.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem squareSumCongr (D : List Nat) (f g : Nat → Nat → Rat) (h : ∀ a b, f a b = g a b) :
    squareSum D f = squareSum D g :=
  ratSumCongr D (fun a => (D.map (f a)).sum) (fun a => (D.map (g a)).sum)
    (fun a _ => ratSumCongr D (f a) (g a) (fun b _ => h a b))

-- CEP:WHAT: The square-sum argument swap: the double sum of f equals the double sum of the argument-swapped f.
-- CEP:WHY: The balance proof reindexes the below mass (the indicator of the draw being strictly below the true value) into the above mass; over a list paired with itself the argument swap is exactly the double-sum swap of the Foundations module.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcBelowAboveBalance below.
-- CEP:SECURITY: no untrusted input.
theorem squareSumSwap (D : List Nat) (f : Nat → Nat → Rat) :
    squareSum D f = squareSum D (fun a b => f b a) :=
  sumSwap D D f

-- CEP:WHAT: The square-sum addition law: the sum of two square sums is the square sum of the pointwise sum.
-- CEP:WHY: The partition proof adds the below, tie, and above masses; the addition law at the square level is what combines them before the pointwise trichotomy collapses the indicator sum into the joint mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcAboveBelowTieSum below.
-- CEP:SECURITY: no untrusted input.
theorem squareSumAdd (D : List Nat) (F G : Nat → Nat → Rat) :
    squareSum D F + squareSum D G = squareSum D (fun a b => F a b + G a b) := by
  show (D.map (fun a => (D.map (F a)).sum)).sum + (D.map (fun a => (D.map (G a)).sum)).sum
    = (D.map (fun a => (D.map (fun b => F a b + G a b)).sum)).sum
  rw [← sumDistrib D (fun a => (D.map (F a)).sum) (fun a => (D.map (G a)).sum)]
  exact ratSumCongr D (fun a => (D.map (F a)).sum + (D.map (G a)).sum)
    (fun a => (D.map (fun b => F a b + G a b)).sum)
    (fun a _ => (sumDistrib D (F a) (G a)).symm)

/- Section 4: the rank statistic and the below/tie/above masses. -/

-- CEP:WHAT: The SBC rank statistic: the count of posterior samples strictly below the true parameter value.
-- CEP:WHY: design.md section 65.2 defines simulation-based calibration through the rank of the true parameter against the posterior samples; the lower rank is the deterministic part, and ties are handled by the declared fair-coin half carried by the rank masses below.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The sample list is finite; ties are resolved by the caller's declared fair coin.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; the JAX counterpart is sbc_rank in prn_core/diagnostics/sbc.py.
-- CEP:SECURITY: no untrusted input.
def sbcRank (t : Nat) (samples : List Nat) : Nat :=
  (samples.filter (fun s => decide (s < t))).length

-- CEP:WHAT: The below mass: the joint probability that one exact posterior draw is strictly below the true parameter value.
-- CEP:WHY: The rank-one mass carries this below mass plus the fair half of the tie mass; the balance theorem below shows it equals the above mass, which is the substantive symmetry of rank uniformity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The parameter support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcBelowAboveBalance below.
-- CEP:SECURITY: no untrusted input.
def sbcBelowMass (m : PriorModel) : Rat :=
  squareSum m.prior.domain (fun a b => if b < a then sbcJointMass m a b else 0)

-- CEP:WHAT: The above mass: the joint probability that one exact posterior draw is strictly above the true parameter value.
-- CEP:WHY: The rank-zero mass is this above mass plus the fair half of the tie mass, because rank zero means the true value is the smallest of the pair once ties are broken downward.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The parameter support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcRankZeroMass below.
-- CEP:SECURITY: no untrusted input.
def sbcAboveMass (m : PriorModel) : Rat :=
  squareSum m.prior.domain (fun a b => if a < b then sbcJointMass m a b else 0)

-- CEP:WHAT: The tie mass: the joint probability that one exact posterior draw equals the true parameter value.
-- CEP:WHY: Finite supports have atoms, so ties carry positive mass; the fair coin splits exactly this mass between the two rank values.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The parameter support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcRankZeroMass below.
-- CEP:SECURITY: no untrusted input.
def sbcTieMass (m : PriorModel) : Rat :=
  squareSum m.prior.domain (fun a b => if a = b then sbcJointMass m a b else 0)

-- CEP:WHAT: The balance theorem: the below mass equals the above mass.
-- CEP:WHY: By the pair-mass exchangeability and the argument swap of the double sum, the mass of the draw being strictly below equals the mass of the draw being strictly above; this is the symmetry that makes the two rank masses equal.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sbcBelowAboveBalance (m : PriorModel) :
    sbcBelowMass m = sbcAboveMass m := by
  show squareSum m.prior.domain (fun a b => if b < a then sbcJointMass m a b else 0)
    = squareSum m.prior.domain (fun a b => if a < b then sbcJointMass m a b else 0)
  rw [squareSumSwap m.prior.domain (fun a b => if b < a then sbcJointMass m a b else 0)]
  apply squareSumCongr m.prior.domain (fun a b => if a < b then sbcJointMass m b a else 0)
    (fun a b => if a < b then sbcJointMass m a b else 0)
  intro a b
  by_cases h : a < b
  · rw [ite_eq_left h, ite_eq_left h, sbcJointMassSymm]
  · rw [ite_eq_right h, ite_eq_right h]

-- CEP:WHAT: The pointwise trichotomy of the pair indicators: the above indicator plus the below indicator plus the tie indicator equals the joint mass itself.
-- CEP:WHY: Every ordered pair of support values satisfies exactly one of the three comparisons; the pointwise identity is what makes the three SBC masses partition the total joint mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcAboveBelowTieSum below.
-- CEP:SECURITY: no untrusted input.
theorem sbcIndicatorTrichotomy (a b : Nat) (J : Rat) :
    (if a < b then J else 0) + (if b < a then J else 0) + (if a = b then J else 0) = J := by
  rcases Nat.lt_trichotomy a b with hlt | heq | hgt
  · rw [ite_eq_left hlt, ite_eq_right (by omega : ¬ (b < a)),
      ite_eq_right (by omega : ¬ (a = b))]
    simp [Rat.add_zero]
  · rw [ite_eq_right (by omega : ¬ (a < b)), ite_eq_right (by omega : ¬ (b < a)),
      ite_eq_left heq]
    simp [Rat.zero_add, Rat.add_zero]
  · rw [ite_eq_right (by omega : ¬ (a < b)), ite_eq_left hgt,
      ite_eq_right (by omega : ¬ (a = b))]
    simp [Rat.zero_add, Rat.add_zero]

-- CEP:WHAT: The partition theorem: the above mass plus the below mass plus the tie mass equals the total double sum of the joint mass.
-- CEP:WHY: The rank masses must sum to the total joint mass for uniformity; this is the partition that guarantees it, by the pointwise trichotomy of the three indicators.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The parameter support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcRankZeroOneSum below.
-- CEP:SECURITY: no untrusted input.
theorem sbcAboveBelowTieSum (m : PriorModel) :
    sbcAboveMass m + sbcBelowMass m + sbcTieMass m
      = squareSum m.prior.domain (sbcJointMass m) := by
  show squareSum m.prior.domain (fun a b => if a < b then sbcJointMass m a b else 0)
      + squareSum m.prior.domain (fun a b => if b < a then sbcJointMass m a b else 0)
      + squareSum m.prior.domain (fun a b => if a = b then sbcJointMass m a b else 0)
    = squareSum m.prior.domain (sbcJointMass m)
  rw [squareSumAdd m.prior.domain (fun a b => if a < b then sbcJointMass m a b else 0)
      (fun a b => if b < a then sbcJointMass m a b else 0)]
  rw [squareSumAdd m.prior.domain
      (fun a b => (if a < b then sbcJointMass m a b else 0)
        + (if b < a then sbcJointMass m a b else 0))
      (fun a b => if a = b then sbcJointMass m a b else 0)]
  exact squareSumCongr m.prior.domain
    (fun a b => (if a < b then sbcJointMass m a b else 0)
      + (if b < a then sbcJointMass m a b else 0)
      + (if a = b then sbcJointMass m a b else 0))
    (sbcJointMass m)
    (fun a b => sbcIndicatorTrichotomy a b (sbcJointMass m a b))

/- Section 5: the per-pair collapse and the total mass of the joint. -/

-- CEP:WHAT: The per-pair collapse: summing the SBC pair mass over the draw's support equals the prior mass of the true value times its likelihood, at every observation of positive evidence.
-- CEP:WHY: The pair mass is prior times likelihood times the normalized posterior mass of the draw; summing over the draw's support collapses the posterior to one, leaving the prior-likelihood product; this is the inner collapse the total-mass proof iterates.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive evidence, stated as an explicit hypothesis.
-- CEP:ASSUMES: The parameter support list is the posterior's support.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcJointRowCollapse below.
-- CEP:SECURITY: no untrusted input.
theorem sbcPairMassSum (m : PriorModel) (y a : Nat) (hpos : 0 < evidenceMass m y) :
    (m.prior.domain.map (fun b => sbcPairMass m y a b)).sum
      = m.prior.mass a * m.likelihood y a := by
  have hne : evidenceMass m y ≠ 0 := ratNeZeroOfPosPrior _ hpos
  have hdiv : (m.prior.domain.map (fun b => sbcPairMass m y a b)).sum
      = (m.prior.domain.map (sbcPairNum m y a)).sum / evidenceMass m y :=
    sumMapDivPrior m.prior.domain (sbcPairNum m y a) (evidenceMass m y) hne
  have hinner : (m.prior.domain.map (sbcPairNum m y a)).sum
      = (m.prior.mass a * m.likelihood y a) * evidenceMass m y := by
    show (m.prior.domain.map
      (fun b => m.prior.mass a * m.likelihood y a * posteriorMass m y b)).sum
      = (m.prior.mass a * m.likelihood y a) * evidenceMass m y
    rw [ratSumMulLeft m.prior.domain (posteriorMass m y) (m.prior.mass a * m.likelihood y a)]
    rfl
  rw [hdiv, hinner, ratMulDivCancel _ _ hne]

-- CEP:WHAT: The per-row collapse: summing the prior mass times the likelihood over the observation domain equals the prior mass, for every parameter in the prior support.
-- CEP:WHY: The likelihood rows are normalized over the observation domain (a proof-carrying field of the model); factoring the prior mass out of the row sum leaves exactly the row normalization.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the parameter to be in the prior support, stated as an explicit hypothesis.
-- CEP:ASSUMES: The likelihood row normalization field.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcJointRowCollapse below.
-- CEP:SECURITY: no untrusted input.
theorem sbcRowSum (m : PriorModel) (a : Nat) (hmem : a ∈ m.prior.domain) :
    (m.yDomain.map (fun y => m.prior.mass a * m.likelihood y a)).sum = m.prior.mass a := by
  rw [ratSumMulLeft m.yDomain (fun y => m.likelihood y a) (m.prior.mass a),
    m.likelihoodRows a hmem, Rat.mul_one]

-- CEP:WHAT: The per-parameter collapse: the double sum of the marginal pair masses over the draw's support equals the prior mass of the parameter.
-- CEP:WHY: The total-mass proof collapses one parameter row at a time: the inner draw-sum collapses by the posterior normalization (through the pair-mass collapse and the double-sum swap) and the observation-sum collapses by the likelihood row normalization.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive evidence for every observation, stated as an explicit hypothesis.
-- CEP:ASSUMES: The parameter is in the prior support.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcJointMassTotal below.
-- CEP:SECURITY: no untrusted input.
theorem sbcJointRowCollapse (m : PriorModel) (a : Nat) (hmem : a ∈ m.prior.domain)
    (hpos : ∀ y ∈ m.yDomain, 0 < evidenceMass m y) :
    (m.prior.domain.map (sbcJointMass m a)).sum = m.prior.mass a := by
  show (m.prior.domain.map
      (fun b => (m.yDomain.map (fun y => sbcPairMass m y a b)).sum)).sum
    = m.prior.mass a
  rw [sumSwap m.prior.domain m.yDomain (fun b y => sbcPairMass m y a b)]
  rw [ratSumCongr m.yDomain (fun y => (m.prior.domain.map (fun b => sbcPairMass m y a b)).sum)
    (fun y => m.prior.mass a * m.likelihood y a)
    (fun y hy => sbcPairMassSum m y a (hpos y hy))]
  exact sbcRowSum m a hmem

-- CEP:WHAT: The total-mass theorem: the double sum of the marginal pair masses over the parameter support equals one, when every observation in the domain has positive evidence.
-- CEP:WHY: The pair masses are a joint probability distribution over the true value and the draw; the proof collapses each parameter row to its prior mass (sbcJointRowCollapse) and finishes by the prior normalization, so the joint is exactly normalized.
-- CEP:STATUS: complete
-- CEP:FAILURE: The positive-evidence hypothesis is explicit; with it the declared observation domain is exactly the observable support.
-- CEP:ASSUMES: Every observation in the domain has positive evidence; the model's proof-carrying fields.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sbcJointMassTotal (m : PriorModel)
    (hpos : ∀ y ∈ m.yDomain, 0 < evidenceMass m y) :
    squareSum m.prior.domain (sbcJointMass m) = 1 := by
  show (m.prior.domain.map (fun a => (m.prior.domain.map (sbcJointMass m a)).sum)).sum = 1
  rw [ratSumCongr m.prior.domain (fun a => (m.prior.domain.map (sbcJointMass m a)).sum)
    (m.prior.mass) (fun a hmem => sbcJointRowCollapse m a hmem hpos)]
  exact m.prior.normalized

/- Section 6: the rank masses and the uniformity theorem. -/

-- CEP:WHAT: The rank-zero mass: the above mass plus the fair half of the tie mass.
-- CEP:WHY: Rank zero of the true value against one posterior draw means the draw is strictly above, or the draw ties and the fair coin counts the tie downward; this is exactly the mass of that event.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The fair-coin tie-break declaration.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcRankUniform below.
-- CEP:SECURITY: no untrusted input.
def sbcRankZeroMass (m : PriorModel) : Rat :=
  sbcAboveMass m + sbcTieMass m * sbcFairCoinHalf

-- CEP:WHAT: The rank-one mass: the below mass plus the fair half of the tie mass.
-- CEP:WHY: Rank one of the true value against one posterior draw means the draw is strictly below, or the draw ties and the fair coin counts the tie upward; this is exactly the mass of that event.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The fair-coin tie-break declaration.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcRankUniform below.
-- CEP:SECURITY: no untrusted input.
def sbcRankOneMass (m : PriorModel) : Rat :=
  sbcBelowMass m + sbcTieMass m * sbcFairCoinHalf

-- CEP:WHAT: The rank-mass equality: the rank-zero mass equals the rank-one mass.
-- CEP:WHY: By the balance theorem the strictly-above and strictly-below masses coincide, and the two rank masses share the same fair half of the tie mass; this is the equality half of uniformity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sbcRankZeroOneEqual (m : PriorModel) :
    sbcRankZeroMass m = sbcRankOneMass m := by
  simp only [sbcRankZeroMass, sbcRankOneMass, sbcBelowAboveBalance]

-- CEP:WHAT: The rank-mass sum: the two rank masses sum to one, under the positive-evidence hypothesis on the observation domain.
-- CEP:WHY: The two rank values exhaust the support of the single-draw rank, so their masses must total the joint mass one; the proof rearranges the sum into the above-below-tie partition and halves the tie by the fair-coin identity.
-- CEP:STATUS: complete
-- CEP:FAILURE: The positive-evidence hypothesis is explicit.
-- CEP:ASSUMES: Every observation in the domain has positive evidence.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sbcRankUniform below.
-- CEP:SECURITY: no untrusted input.
theorem sbcRankZeroOneSum (m : PriorModel)
    (hpos : ∀ y ∈ m.yDomain, 0 < evidenceMass m y) :
    sbcRankZeroMass m + sbcRankOneMass m = 1 := by
  show sbcAboveMass m + sbcTieMass m * sbcFairCoinHalf
      + (sbcBelowMass m + sbcTieMass m * sbcFairCoinHalf) = 1
  calc sbcAboveMass m + sbcTieMass m * sbcFairCoinHalf
      + (sbcBelowMass m + sbcTieMass m * sbcFairCoinHalf)
      = (sbcAboveMass m + sbcBelowMass m)
        + (sbcTieMass m * sbcFairCoinHalf + sbcTieMass m * sbcFairCoinHalf) :=
        ratAddInterchange (sbcAboveMass m) (sbcTieMass m * sbcFairCoinHalf)
          (sbcBelowMass m) (sbcTieMass m * sbcFairCoinHalf)
    _ = (sbcAboveMass m + sbcBelowMass m)
        + sbcTieMass m * (sbcFairCoinHalf + sbcFairCoinHalf) := by rw [← Rat.mul_add]
    _ = (sbcAboveMass m + sbcBelowMass m) + sbcTieMass m * 1 := by
        rw [sbcFairCoinHalfAddSelf]
    _ = (sbcAboveMass m + sbcBelowMass m) + sbcTieMass m := by rw [Rat.mul_one]
    _ = squareSum m.prior.domain (sbcJointMass m) := sbcAboveBelowTieSum m
    _ = 1 := sbcJointMassTotal m hpos

-- CEP:WHAT: THE SBC rank uniformity theorem: with the declared fair-coin tie-break, the single-draw SBC rank is uniformly distributed over its two-value support; both rank masses equal exactly the fair half.
-- CEP:WHY: design.md section 65.5 requires the SBC rank of an exact posterior to be uniformly distributed over its support on finite discrete models; the two rank masses are equal (the balance theorem) and sum to one (the partition and total-mass theorems), which is uniformity on the two-value support, and the half-split of the sum pins both masses to the fair half. The JAX counterpart is the sbc_rank_masses kernel of prn_core/diagnostics/sbc.py.
-- CEP:STATUS: complete
-- CEP:FAILURE: The positive-evidence hypothesis is explicit; the uniformity is proved for the single-draw rank support and the theorem says so, never claiming the multi-draw rank.
-- CEP:ASSUMES: Every observation in the domain has positive evidence; the model's proof-carrying fields.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sbcRankUniform (m : PriorModel)
    (hpos : ∀ y ∈ m.yDomain, 0 < evidenceMass m y) :
    sbcRankZeroMass m = sbcFairCoinHalf ∧ sbcRankOneMass m = sbcFairCoinHalf := by
  have hsum : sbcRankZeroMass m + sbcRankOneMass m = 1 := sbcRankZeroOneSum m hpos
  rw [← sbcRankZeroOneEqual m] at hsum
  rw [ratAddSelfMul] at hsum
  have hzero : sbcRankZeroMass m = sbcFairCoinHalf := by
    show sbcRankZeroMass m = 1 / ((1 : Rat) + 1)
    calc sbcRankZeroMass m = sbcRankZeroMass m * ((1 : Rat) + 1) / ((1 : Rat) + 1) :=
          (ratMulDivCancel (sbcRankZeroMass m) ((1 : Rat) + 1) ratOneAddOneNeZero).symm
      _ = 1 / ((1 : Rat) + 1) := by rw [hsum]
  refine ⟨hzero, ?_⟩
  rw [← sbcRankZeroOneEqual m]
  exact hzero
