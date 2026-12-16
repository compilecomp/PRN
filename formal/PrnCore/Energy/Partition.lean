/- CEP:FILE: formal/PrnCore/Energy/Partition.lean
CEP:WHAT: The partition function normalization theory of the PRN discrete core: the domain indicator-sum lemma, the generalized double-sum swap, the Gibbs distribution normalization theorem (design 11.2: the Gibbs masses over all assignments form a normalized FiniteDistribution), and exact marginalization correctness (marginal indicator sums reassemble the partition function and normalize into a FiniteDistribution over one variable domain).
CEP:WHY: The design (theorem 11.2) requires that p(x) = w(x)/Z is a genuine probability distribution whenever Z > 0, and Level 4 requires that exact marginal calculations are correct, i.e. summing the unnormalized marginals of variable i over its domain returns exactly Z. Both statements are proved here against the frozen foundation and the energy facts of PrnCore/Energy/Energy.lean.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration is a complete proof. Lean 4 only admits `def` (not `theorem`) for the two structure-valued statements gibbsIsDistribution and marginalIsDistribution because FiniteDistribution is data, not a proposition; the mathematical content of design theorem 11.2 is unchanged. No target was dropped.
CEP:ASSUMES: Lean 4 core only, on top of PrnCore/Basic.lean and PrnCore/Energy/Energy.lean; positivity of the partition function is an explicit hypothesis of the distribution theorems, exactly as design 11.2 requires.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:OPTIMAL: not applicable; correctness theory, no performance claim.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Energy/Partition.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Basic
import PrnCore.Energy.Energy

/- Section 1: indicator and congruence lemmas for finite sums. -/

-- CEP:WHAT: An indicator sum over a list none of whose members equals the indicator value is zero.
-- CEP:WHY: The positive branch of the domain indicator-sum lemma (the tail of valuesN when the head is matched) reduces to this.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumZerosWhenNone (l : List Nat) (x : Nat) (w : Prob)
    (h : ∀ a ∈ l, x ≠ a) : (l.map (fun a => if x = a then w else 0)).sum = 0 := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons]
    by_cases hxe : x = head
    · exact absurd hxe (h head List.mem_cons_self)
    · rw [ite_eq_right hxe, ih (fun a ha => h a (List.mem_cons_of_mem _ ha)), Rat.zero_add]

-- CEP:WHAT: The indicator-sum lemma over a domain: summing the indicator of one domain value weighted by w over valuesN d returns w.
-- CEP:WHY: This is the combinatorial heart of exact marginalization: for each assignment, the sum over the domain values of the indicator (assignment[i] = a) times the joint weight reassembles the joint weight.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the indicated value lies in the domain (x < d).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumIndValuesN (x d : Nat) (hx : x < d) (w : Prob) :
    ((valuesN d).map (fun a => if x = a then w else 0)).sum = w := by
  induction d with
  | zero => exact absurd hx (Nat.not_lt_zero x)
  | succ d ih =>
    show ((d :: valuesN d).map (fun a => if x = a then w else 0)).sum = w
    rw [List.map_cons, List.sum_cons]
    by_cases hxd : x = d
    · rw [ite_eq_left hxd]
      have hnone : ∀ a ∈ valuesN d, x ≠ a := by
        intro a ha
        have hlt : a < d := (mem_valuesN_iff a d).mp ha
        omega
      rw [sumZerosWhenNone (valuesN d) x w hnone]
      exact Rat.add_zero w
    · have hlt : x < d := by omega
      rw [ite_eq_right hxd, ih hlt]
      exact Rat.zero_add w

-- CEP:WHAT: Folding a division by a nonzero constant out of a mapped finite sum, for any element type.
-- CEP:WHY: Both normalization proofs (Gibbs and marginal) divide a mapped sum of masses by the partition function; this performs the division term by term in reverse.
-- CEP:STATUS: complete
-- CEP:FAILURE: requires a nonzero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: the list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumMapDivPartition {α : Type} (l : List α) (f : α → Prob) (c : Prob) (hc : c ≠ 0) :
    (l.map (fun a => f a / c)).sum = (l.map f).sum / c := by
  induction l with
  | nil =>
    rw [List.map_nil, List.map_nil, List.sum_nil, Rat.div_def, Rat.zero_mul]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih,
      ← ratAddDiv _ _ _ hc]

/- Section 2: double-sum commutation over a list of assignments. -/

-- CEP:WHAT: Auxiliary nil split for the generalized double-sum swap.
-- CEP:WHY: Isolated lemma so the inner induction runs in a clean context; generalizes sumSwapNil of the foundation from Nat lists to assignment lists.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumSwapGenNil {α : Type} (m : List α) (f : Nat → α → Rat) :
    (m.map (fun x => ([].map (fun a => f a x)).sum)).sum = 0 := by
  induction m with
  | nil => rw [List.map_nil, List.sum_nil]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_nil, List.sum_nil, ih, Rat.zero_add]

-- CEP:WHAT: Auxiliary cons split for the generalized double-sum swap.
-- CEP:WHY: Isolated lemma so the inner induction runs in a clean context; generalizes sumSwapCons of the foundation from Nat lists to assignment lists.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumSwapGenCons {α : Type} (head : Nat) (tail : List Nat) (m : List α)
    (f : Nat → α → Rat) :
    (m.map (fun x => ((head :: tail).map (fun a => f a x)).sum)).sum
    = (m.map (f head)).sum + (m.map (fun x => (tail.map (fun a => f a x)).sum)).sum := by
  induction m with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil,
      Rat.add_zero]
  | cons headx tailx ihx =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons,
      List.sum_cons, ihx, List.map_cons, List.sum_cons]
    exact ratAddInterchange (f head headx) ((tail.map (fun a => f a headx)).sum)
      (tailx.map (f head)).sum (tailx.map (fun x => (tail.map (fun a => f a x)).sum)).sum

-- CEP:WHAT: Double sums over a domain value list and an assignment list commute.
-- CEP:WHY: The exact marginalization theorem sums marginals over domain values and needs to swap that sum past the assignment sum; this is the swap over List (List Nat), generalizing sumSwap of the foundation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: both lists are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumSwapGen {α : Type} (l : List Nat) (m : List α) (f : Nat → α → Rat) :
    (l.map (fun a => (m.map (f a)).sum)).sum
    = (m.map (fun x => (l.map (fun a => f a x)).sum)).sum := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, sumSwapGenNil]
  | cons head tail ih => rw [List.map_cons, List.sum_cons, ih, sumSwapGenCons]

-- CEP:WHAT: Pointwise-equal mapped sums are equal.
-- CEP:WHY: After the double-sum swap, each assignment's inner indicator sum equals its joint weight; this congruence replaces the inner sums wholesale.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumMapCongrPartition {α : Type} (l : List α) (F G : α → Rat) (h : ∀ x ∈ l, F x = G x) :
    (l.map F).sum = (l.map G).sum := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, h head
        List.mem_cons_self,
      ih (fun x hx => h x (List.mem_cons_of_mem _ hx))]

/- Section 3: the Gibbs distribution (design theorem 11.2). -/

-- CEP:WHAT: The Gibbs masses of a valid factor graph with positive partition function form a normalized finite distribution over all assignments.
-- CEP:WHY: This is design theorem 11.2: p(x) = w(x)/Z is a probability distribution; nonnegativity comes from nonnegative joint weights divided by a positive Z, and normalization from folding the division through the sum and Z/Z = 1.
-- CEP:STATUS: complete
-- CEP:FAILURE: stated as a `def` because FiniteDistribution is data; Lean 4 rejects `theorem` for non-proposition types.
-- CEP:ASSUMES: the graph is valid (nonnegative factors) and the partition function is strictly positive.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def gibbsIsDistribution (g : FactorGraph) (hvalid : factorGraphValid g)
    (hpos : 0 < partitionZ g) : FiniteDistribution (List Nat) where
  domain := allAssignments g
  mass := gibbsMass g
  nonneg := fun a =>
    ratDivNonnegEnergy (jointWeight g a) (partitionZ g) (jointWeightNonneg g hvalid.2 a) hpos
  normalized := by
    show ((allAssignments g).map (fun a => jointWeight g a / partitionZ g)).sum = 1
    rw [sumMapDivPartition (allAssignments g) (jointWeight g) (partitionZ g)
      (ratNeZeroOfPosEnergy (partitionZ g) hpos)]
    exact ratDivSelfEnergy (partitionZ g) (ratNeZeroOfPosEnergy (partitionZ g) hpos)

/- Section 4: exact marginalization correctness. -/

-- CEP:WHAT: The exact (unnormalized) marginal of variable i at value a: the sum of joint weights over all assignments with assignment[i] = a.
-- CEP:WHY: This is the reference semantics of the exact marginal calculation whose correctness Level 4 requires.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: all domains are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def exactMarginal (g : FactorGraph) (i a : Nat) : Prob :=
  (allAssignments g).map (fun l => if l.getD i 0 = a then jointWeight g l else 0) |>.sum

-- CEP:WHAT: The exact marginal is nonnegative under nonnegative factors.
-- CEP:WHY: Normalized marginal masses are quotients of the exact marginal; their nonnegativity needs this numerator nonnegative.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: every factor of the graph has nonnegative weights (the second conjunct of factorGraphValid).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem exactMarginalNonneg (g : FactorGraph) (i a : Nat)
    (hvalid : ∀ f ∈ g.factors, factorNonneg f) : 0 ≤ exactMarginal g i a := by
  show 0 ≤ ((allAssignments g).map
    (fun l => if l.getD i 0 = a then jointWeight g l else 0)).sum
  apply ratSumNonneg
  intro x hx
  rcases List.mem_map.mp hx with ⟨l, hl, hxe⟩
  rw [← hxe]
  by_cases h : l.getD i 0 = a
  · rw [ite_eq_left h]
    exact jointWeightNonneg g hvalid l
  · rw [ite_eq_right h]
    exact Rat.le_refl

-- CEP:WHAT: Summing the exact marginals of variable i over its whole domain returns exactly the partition function.
-- CEP:WHY: This is the correctness theorem of exact marginal calculation (Level 4): the marginals are a lossless reassembly of Z; the proof swaps the domain-value sum past the assignment sum and collapses each assignment's indicators through the indicator-sum lemma.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: i is a valid variable index of the graph.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem marginalSumTotal (g : FactorGraph) (i : Nat) (hi : i < g.domains.length) :
    ((valuesN (g.domains.getD i 0)).map (exactMarginal g i)).sum = partitionZ g := by
  have hswap := sumSwapGen (valuesN (g.domains.getD i 0)) (allAssignments g)
    (fun a l => if l.getD i 0 = a then jointWeight g l else 0)
  have hcongr := sumMapCongrPartition (allAssignments g)
    (fun l =>
      ((valuesN (g.domains.getD i 0)).map
        (fun a => if l.getD i 0 = a then jointWeight g l else 0)).sum)
    (jointWeight g)
    (fun l hl =>
      sumIndValuesN (l.getD i 0) (g.domains.getD i 0)
        (assignmentsBounded g.domains l hl i hi) (jointWeight g l))
  calc ((valuesN (g.domains.getD i 0)).map (exactMarginal g i)).sum
      = ((allAssignments g).map (fun l =>
          ((valuesN (g.domains.getD i 0)).map
            (fun a => if l.getD i 0 = a then jointWeight g l else 0)).sum)).sum := hswap
    _ = ((allAssignments g).map (jointWeight g)).sum := hcongr
    _ = partitionZ g := rfl

-- CEP:WHAT: The normalized exact marginals of variable i form a finite distribution over its domain.
-- CEP:WHY: Conditioning/marginalization in the PRN core must produce a probability distribution; nonnegativity divides nonnegative marginals by positive Z and normalization is marginalSumTotal together with Z/Z = 1.
-- CEP:STATUS: complete
-- CEP:FAILURE: stated as a `def` because FiniteDistribution is data; Lean 4 rejects `theorem` for non-proposition types.
-- CEP:ASSUMES: the graph is valid, the partition function is strictly positive, and i is a valid variable index.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def marginalIsDistribution (g : FactorGraph) (hvalid : factorGraphValid g)
    (hpos : 0 < partitionZ g) (i : Nat) (hi : i < g.domains.length) :
    FiniteDistribution Nat where
  domain := valuesN (g.domains.getD i 0)
  mass := fun a => exactMarginal g i a / partitionZ g
  nonneg := fun a =>
    ratDivNonnegEnergy (exactMarginal g i a) (partitionZ g)
      (exactMarginalNonneg g i a hvalid.2) hpos
  normalized := by
    rw [sumMapDivPartition (valuesN (g.domains.getD i 0)) (exactMarginal g i) (partitionZ g)
      (ratNeZeroOfPosEnergy (partitionZ g) hpos)]
    rw [marginalSumTotal g i hi]
    exact ratDivSelfEnergy (partitionZ g) (ratNeZeroOfPosEnergy (partitionZ g) hpos)
