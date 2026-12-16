/- CEP:FILE: formal/PrnCore/Energy/Energy.lean
CEP:WHAT: Nonnegative energy and potential theory for the PRN discrete core: nonnegativity of the joint weight and of the partition function of a valid graph, and the rational division facts (positivity implies distinctness from zero, self-quotient, nonnegativity of a quotient with a positive divisor) consumed by the partition normalization theorem in PrnCore/Energy/Partition.lean.
CEP:WHY: Design theorem 11.2 normalizes the Gibbs distribution by dividing joint weights by the partition function; every step of that theorem needs the numerators nonnegative and the divisor positive and nonzero, which are exactly the obligations discharged here so that the normalization theorem remains a thin consequence of the frozen foundation.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration is a complete proof; the division facts carry positivity or nonzero-divisor hypotheses as explicit assumptions, and there is no failure path.
CEP:ASSUMES: Lean 4 core only, on top of the frozen foundation PrnCore/Basic.lean (toolchain pinned in lean-toolchain as leanprover/lean4:v4.37.0); probabilities are exact rationals so every arithmetic step is kernel-checkable.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:OPTIMAL: not applicable; foundational theory, no performance claim.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Energy/Energy.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Basic

/- Section 1: nonnegativity of the joint weight and the partition function. -/

-- CEP:WHAT: The joint weight of any assignment of a graph with nonnegative factors is nonnegative.
-- CEP:WHY: Every Gibbs mass is a quotient of a joint weight; distribution nonnegativity (design theorem 11.2) needs the numerator nonnegative.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: every factor of the graph has nonnegative weights (the second conjunct of factorGraphValid).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem jointWeightNonneg (g : FactorGraph) (hvalid : ∀ f ∈ g.factors, factorNonneg f)
    (a : List Nat) : 0 ≤ jointWeight g a := by
  show 0 ≤ (g.factors.map (fun f => f.weight (restrict a f.scope))).sum
  apply ratSumNonneg
  intro x hx
  rcases List.mem_map.mp hx with ⟨f, hf, hxe⟩
  rw [← hxe]
  exact hvalid f hf (restrict a f.scope)

-- CEP:WHAT: The partition function of a graph with nonnegative factors is nonnegative.
-- CEP:WHY: The Gibbs divisor must be positive for the distribution to exist; nonnegativity is the base half and the positivity is a hypothesis of the normalization theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: every factor of the graph has nonnegative weights (the second conjunct of factorGraphValid).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem partitionZNonneg (g : FactorGraph) (hvalid : ∀ f ∈ g.factors, factorNonneg f) :
    0 ≤ partitionZ g := by
  show 0 ≤ ((allAssignments g).map (jointWeight g)).sum
  apply ratSumNonneg
  intro x hx
  rcases List.mem_map.mp hx with ⟨l, hl, hxe⟩
  rw [← hxe]
  exact jointWeightNonneg g hvalid l

/- Section 2: rational division facts for the normalization theorem. -/

-- CEP:WHAT: A positive rational is distinct from zero.
-- CEP:WHY: The partition function is divided by itself in the normalization theorem; a positive divisor is nonzero, and every division helper below requires a nonzero divisor.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratNeZeroOfPosEnergy (c : Rat) (h : 0 < c) : c ≠ 0 := by
  intro h'
  rw [h'] at h
  exact absurd h Rat.lt_irrefl

-- CEP:WHAT: Every nonzero rational is its own self-quotient.
-- CEP:WHY: The normalization theorem ends with partitionZ g / partitionZ g = 1; this is the closing step.
-- CEP:STATUS: complete
-- CEP:FAILURE: requires a nonzero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratDivSelfEnergy (c : Rat) (hc : c ≠ 0) : c / c = 1 := by
  rw [Rat.div_def, Rat.mul_inv_cancel c hc]

-- CEP:WHAT: The quotient of a nonnegative rational by a positive rational is nonnegative.
-- CEP:WHY: The Gibbs masses and the marginal masses are quotients of nonnegative weights by the positive partition function; their nonnegativity is the first conjunct of the distribution predicate.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the divisor is strictly positive, an explicit hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratDivNonnegEnergy (w c : Rat) (hw : 0 ≤ w) (hc : 0 < c) : 0 ≤ w / c := by
  have hinv : 0 ≤ c⁻¹ := by
    have htot : (0 : Rat) ≤ c⁻¹ ∨ c⁻¹ ≤ 0 := Rat.le_total
    rcases htot with hpos | hneg
    · exact hpos
    · have hne : c ≠ 0 := ratNeZeroOfPosEnergy c hc
      have hprod : c * c⁻¹ = 1 := Rat.mul_inv_cancel c hne
      have hmul : c * c⁻¹ ≤ c * 0 :=
        Rat.mul_le_mul_of_nonneg_left hneg (Rat.le_of_lt hc)
      rw [Rat.mul_zero, hprod] at hmul
      exact absurd hmul (Rat.not_le.mpr ratZeroLtOne)
  rw [Rat.div_def]
  exact Rat.mul_nonneg hw hinv
