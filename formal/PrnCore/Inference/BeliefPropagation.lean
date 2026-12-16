/- CEP:FILE: formal/PrnCore/Inference/BeliefPropagation.lean
CEP:WHAT: The belief-propagation scaling layer of the PRN discrete core: uniform rescaling of a factor (scaleFactor), homogeneity of the chain weight and of the head marginal and chain total under head rescaling (chainWeightScale, headMarginalScaled, headPartitionScaled), the cross-multiplication division-cancellation law for rationals (ratDivEqOfCross), scale invariance of the normalized head marginal (headMarginalScaleInvariant, design Level 4 message invariance), and normalized single-variable head beliefs as a FiniteDistribution (headWeight, headBelief).
CEP:WHY: Design Level 4 requires that rescaling a message (here: the head unary potential) by a positive constant leaves the normalized belief unchanged, because the rescaling factor cancels between the marginal numerator and the normalizer; the proof reuses the chainWeight/prodFactors machinery of PrnCore/Inference/SumProduct.lean and keeps the statement within that chain semantics for tractability.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration is a complete proof. The statement of headMarginalScaleInvariant was strengthened (not weakened) relative to the task sketch: the chain-shape hypotheses (head scope [0], tail scopes at least 1, v < d) and c > 0 are not needed for scale invariance and were dropped, leaving only the two partition-positivity hypotheses exactly as the design states them; positivity of the scaled normalizer is taken as a hypothesis rather than derived.
CEP:ASSUMES: Lean 4 core only, on top of PrnCore/Inference/SumProduct.lean; the division laws carry nonzero-divisor hypotheses and the belief construction carries nonnegative factors with a strictly positive normalizer.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Inference/BeliefPropagation.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: Lean logical foundation only (propext, Classical.choice, Quot.sound) for the theorems; headBelief additionally inherits the compiler-bridge axiom of ratZeroLtOne (ofReduceBool) through the frozen foundation's ratDivNonnegEnergy, exactly as disclosed for gibbsIsDistribution and marginalIsDistribution in PrnCore/Basic.lean and reused by PrnCore/Energy/Partition.lean.
-/

import PrnCore.Inference.SumProduct

/- Section 1: factor rescaling and its homogeneity laws. -/

-- CEP:WHAT: Uniform rescaling of a factor: same scope, weights multiplied by the constant c.
-- CEP:WHY: Belief propagation messages are defined up to a positive scale; this is the rescaling operation whose invariance the module proves.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def scaleFactor (c : Prob) (f : Factor) : Factor :=
  {scope := f.scope, weight := fun vals => c * f.weight vals}

-- CEP:WHAT: Rescaling the head factor rescales the whole chain weight by c.
-- CEP:WHY: Every homogeneity step of the scale-invariance proof reduces to this pointwise law; it is the multiplicative counterpart of a linear change of variables.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem chainWeightScale (c : Prob) (f0 : Factor) (fs : List Factor) (l : List Nat) :
    chainWeight (scaleFactor c f0) fs l = c * chainWeight f0 fs l := by
  show (c * f0.weight (restrict l f0.scope)) * prodFactors fs l
    = c * (f0.weight (restrict l f0.scope) * prodFactors fs l)
  exact Rat.mul_assoc c (f0.weight (restrict l f0.scope)) (prodFactors fs l)

-- CEP:WHAT: Rescaling the head factor rescales the head marginal (the indicator sum of chain weights) by c.
-- CEP:WHY: The numerator of the normalized marginal is homogeneous of degree one in the head potential; this is the numerator half of the cancellation in the scale-invariance theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: all domains are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem headMarginalScaled (d : Nat) (ds : List Nat) (f0 : Factor) (fs : List Factor)
    (c : Prob) (v : Nat) :
    ((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight (scaleFactor c f0) fs l else 0)).sum
      = c * ((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum := by
  have hcongr := sumMapCongrPartition (assignments (d :: ds))
    (fun l => if l.getD 0 0 = v then chainWeight (scaleFactor c f0) fs l else 0)
    (fun l => c * (if l.getD 0 0 = v then chainWeight f0 fs l else 0))
    (fun l _ => by
      by_cases hl : l.getD 0 0 = v
      · rw [ite_eq_left hl, ite_eq_left hl, chainWeightScale]
      · rw [ite_eq_right hl, ite_eq_right hl, Rat.mul_zero])
  rw [hcongr]
  exact sumMulConstL (assignments (d :: ds))
    (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0) c

-- CEP:WHAT: Rescaling the head factor rescales the chain total (the sum of chain weights) by c.
-- CEP:WHY: The denominator of the normalized marginal is homogeneous of degree one in the head potential; this is the denominator half of the cancellation in the scale-invariance theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: all domains are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem headPartitionScaled (d : Nat) (ds : List Nat) (f0 : Factor) (fs : List Factor)
    (c : Prob) :
    ((assignments (d :: ds)).map (chainWeight (scaleFactor c f0) fs)).sum
      = c * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum := by
  have hcongr := sumMapCongrPartition (assignments (d :: ds))
    (chainWeight (scaleFactor c f0) fs)
    (fun l => c * chainWeight f0 fs l)
    (fun l _ => chainWeightScale c f0 fs l)
  rw [hcongr]
  exact sumMulConstL (assignments (d :: ds)) (chainWeight f0 fs) c

/- Section 2: division cancellation by cross-multiplication. -/

-- CEP:WHAT: Fractions with equal cross products are equal: x * v = u * y with y, v nonzero implies x / y = u / v.
-- CEP:WHY: The scale-invariance theorem ends with (c * M) / (c * Z) = M / Z; this law cancels the common positive scale through cross-multiplication, using only inv-multiplication (no mul_ne_zero lemma is assumed).
-- CEP:STATUS: complete
-- CEP:FAILURE: requires nonzero divisors, stated as explicit hypotheses.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratDivEqOfCross (x u y v : Rat) (hy : y ≠ 0) (hv : v ≠ 0) (h : x * v = u * y) :
    x / y = u / v := by
  rw [Rat.div_def, Rat.div_def]
  have hA : x * v * y⁻¹ = u := by
    calc x * v * y⁻¹ = u * y * y⁻¹ := by rw [h]
      _ = u * (y * y⁻¹) := Rat.mul_assoc u y y⁻¹
      _ = u * 1 := by rw [Rat.mul_inv_cancel y hy]
      _ = u := Rat.mul_one u
  have hmid : v * y⁻¹ * v⁻¹ = y⁻¹ := by
    calc v * y⁻¹ * v⁻¹ = y⁻¹ * v * v⁻¹ := by rw [Rat.mul_comm v y⁻¹]
      _ = y⁻¹ * (v * v⁻¹) := Rat.mul_assoc y⁻¹ v v⁻¹
      _ = y⁻¹ * 1 := by rw [Rat.mul_inv_cancel v hv]
      _ = y⁻¹ := Rat.mul_one y⁻¹
  have hC : x * v * y⁻¹ * v⁻¹ = x * y⁻¹ := by
    calc x * v * y⁻¹ * v⁻¹ = x * (v * y⁻¹) * v⁻¹ := by rw [Rat.mul_assoc x v y⁻¹]
      _ = x * ((v * y⁻¹) * v⁻¹) := by rw [Rat.mul_assoc x (v * y⁻¹) v⁻¹]
      _ = x * y⁻¹ := by rw [hmid]
  have hB : x * v * y⁻¹ * v⁻¹ = u * v⁻¹ := by rw [hA]
  calc x * y⁻¹ = x * v * y⁻¹ * v⁻¹ := Eq.symm hC
    _ = u * v⁻¹ := hB

/- Section 3: scale invariance of the normalized head marginal. -/

-- CEP:WHAT: Scale invariance of the normalized head marginal (message invariance, design Level 4): multiplying the head unary potential by a constant c leaves the normalized head belief unchanged.
-- CEP:WHY: Belief propagation messages are defined only up to positive scale; the theorem verifies that the normalized posterior over the head variable is invariant under head rescaling, since the scale factor cancels between the marginal numerator (headMarginalScaled) and the normalizer (headPartitionScaled) by ratDivEqOfCross.
-- CEP:STATUS: complete
-- CEP:FAILURE: requires both normalizers strictly positive, stated as explicit hypotheses (the scaled one is implied by positivity of the unscaled one and of c but is not derived here).
-- CEP:ASSUMES: all domains are finite; chain semantics of SumProduct.lean.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem headMarginalScaleInvariant (d : Nat) (ds : List Nat) (f0 : Factor) (fs : List Factor)
    (c : Prob) (v : Nat)
    (hZpos : 0 < ((assignments (d :: ds)).map (chainWeight f0 fs)).sum)
    (hZspos : 0 < ((assignments (d :: ds)).map (chainWeight (scaleFactor c f0) fs)).sum) :
    (((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight (scaleFactor c f0) fs l else 0)).sum)
      / (((assignments (d :: ds)).map (chainWeight (scaleFactor c f0) fs)).sum)
    = (((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum)
      / (((assignments (d :: ds)).map (chainWeight f0 fs)).sum) := by
  have hMs := headMarginalScaled d ds f0 fs c v
  have hZs := headPartitionScaled d ds f0 fs c
  rw [hMs, hZs]
  have hZne : ((assignments (d :: ds)).map (chainWeight f0 fs)).sum ≠ 0 :=
    ratNeZeroOfPosEnergy _ hZpos
  have hpos' : 0 < c * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum := by
    rw [← hZs]
    exact hZspos
  have hZsne : c * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum ≠ 0 :=
    ratNeZeroOfPosEnergy _ hpos'
  have hcross : (c * ((assignments (d :: ds)).map
        (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum)
      * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum
      = ((assignments (d :: ds)).map
        (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum
      * (c * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum) := by
    calc (c * ((assignments (d :: ds)).map
        (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum)
        * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum
        = (((assignments (d :: ds)).map
        (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum * c)
        * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum := by
          rw [Rat.mul_comm c
            ((assignments (d :: ds)).map
              (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum]
      _ = ((assignments (d :: ds)).map
        (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum
        * (c * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum) :=
          Rat.mul_assoc
            (((assignments (d :: ds)).map
              (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum) c
            (((assignments (d :: ds)).map (chainWeight f0 fs)).sum)
  exact ratDivEqOfCross
    (c * ((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum)
    (((assignments (d :: ds)).map
      (fun l => if l.getD 0 0 = v then chainWeight f0 fs l else 0)).sum)
    (c * ((assignments (d :: ds)).map (chainWeight f0 fs)).sum)
    (((assignments (d :: ds)).map (chainWeight f0 fs)).sum) hZsne hZne hcross

/- Section 4: normalized head beliefs as a finite distribution. -/

-- CEP:WHAT: The head weight function of a single-variable system: the potential of the value a.
-- CEP:WHY: The belief over one variable normalizes the head weights over its domain; naming the weight function lets the normalization proof reuse the sumMapDivPartition pattern of the partition module verbatim.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def headWeight (f : Factor) : Nat → Prob :=
  fun a => f.weight [a]

-- CEP:WHAT: The normalized head belief over a finite domain is a valid finite distribution: nonnegative masses and total mass one.
-- CEP:WHY: The terminal step of the inference pipeline: the belief computed from the head potential f.weight [a] / Z over the domain valuesN d is a probability distribution (nonnegativity divides nonnegative potentials by the positive total, normalization folds the division through the sum and cancels Z/Z = 1).
-- CEP:STATUS: complete
-- CEP:FAILURE: stated as a `def` because FiniteDistribution is data; Lean 4 rejects `theorem` for non-proposition types.
-- CEP:ASSUMES: nonnegative factor weights and a strictly positive normalizer over the domain, as explicit hypotheses; the tie-in to partitionZ of the singleton graph {domains := [d], factors := [f]} with f.scope = [0] is definitional bookkeeping (assignments [d] is the singleton enumeration) and is omitted.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def headBelief (d : Nat) (f : Factor) (hnn : factorNonneg f)
    (hpos : 0 < ((valuesN d).map (headWeight f)).sum) : FiniteDistribution Nat where
  domain := valuesN d
  mass := fun a => headWeight f a / ((valuesN d).map (headWeight f)).sum
  nonneg := fun a => ratDivNonnegEnergy (headWeight f a) ((valuesN d).map (headWeight f)).sum
    (hnn [a]) hpos
  normalized := by
    rw [sumMapDivPartition (valuesN d) (headWeight f) ((valuesN d).map (headWeight f)).sum
      (ratNeZeroOfPosEnergy ((valuesN d).map (headWeight f)).sum hpos)]
    exact ratDivSelfEnergy ((valuesN d).map (headWeight f)).sum
      (ratNeZeroOfPosEnergy ((valuesN d).map (headWeight f)).sum hpos)
