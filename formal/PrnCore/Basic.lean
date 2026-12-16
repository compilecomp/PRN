/- CEP:FILE: formal/PrnCore/Basic.lean
CEP:WHAT: Arithmetic and enumeration foundation for the PRN Lean formalization: rational helpers, cartesian assignment enumeration, the frozen core structures (FiniteDistribution, Factor, FactorGraph, LogSpec), and the Gibbs pipeline definitions (jointWeight, partitionZ, gibbsMass).
CEP:WHY: All five PRN formalization modules (Probability, Graph, Energy, Inference, Bayesian) are built on these frozen definitions; pinning them in one dependency-free foundation lets the modules be developed concurrently against a stable contract. Rational arithmetic is used instead of real numbers so that every probability in the discrete core is exact (the design regression P(C=1) = 21/50 and P(A=1|C=1) = 37/70 is decided by kernel-backed compiler evaluation, not by a floating-point approximation).
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every declaration in this file is a definition or a complete proof; there is no failure path. Division helpers assume non-zero denominators as explicit hypotheses.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain as leanprover/lean4:v4.37.0); no external dependencies, so proofs are reproducible with the pinned toolchain alone. Probabilities live in Rat because the target scope of PRN v0.1 is the finite discrete core. The module root is PrnCore rather than PRN because PRN is a reserved device name on some operating systems and the Lean module system rejects it.
CEP:COST: compile-time only; definitions evaluate through the Lean compiler with rational arithmetic of unbounded precision, so runtime cost is irrelevant to correctness and not measured here.
CEP:EVIDENCE: lake build in CI (formal/); zero sorry enforced by the FV gate grepping for sorry and by #print axioms review of the emitted axioms.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:OPTIMAL: not applicable; definitional foundation, no performance claim.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Basic.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-REFINEMENT: probabilities are rational; extending to continuous measures over reals is a documented future milestone and requires a real-number library.
CEP:FV-AXIOMS: Lean logical foundation only (propext, Classical.choice, Quot.sound); ratZeroLtOne closes by native_decide and therefore adds the Lean compiler bridge axiom (ofReduceBool), disclosed here per CEP&CC 54.3.3.
-/

import PrnCore.Foundations

/- Section 1: rational arithmetic helpers used across all modules. -/

/-- Probability values are exact rationals in the finite discrete core of PRN. -/
abbrev Prob := Rat

-- CEP:WHAT: Positivity of the rational unit interval base.
-- CEP:WHY: Normalization and conditioning proofs divide by positive constants such as 1; this is the base positivity fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; closed by compiler-backed evaluation of rational comparison.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratZeroLtOne : (0 : Rat) < 1 := by native_decide

-- CEP:WHAT: Sum of two equal-denominator quotients equals the quotient of the sum.
-- CEP:WHY: Distribution normalization and partition-function proofs repeatedly fold sums of quotients by a common positive denominator.
-- CEP:STATUS: complete
-- CEP:FAILURE: The division helpers below require a non-zero divisor; this theorem itself cannot fail.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAddDiv (a b c : Rat) (_hc : c ≠ 0) : a / c + b / c = (a + b) / c := by
  rw [Rat.div_def, Rat.div_def, Rat.div_def, ← Rat.add_mul]

-- CEP:WHAT: Folding a division by a constant out of a finite list sum.
-- CEP:WHY: The Gibbs normalization theorem divides a whole finite sum of weights by the partition function; this lemma performs the division term by term in reverse.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-zero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: The list is finite; all PRN domains are finite by construction.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumDiv (l : List Rat) (c : Rat) (hc : c ≠ 0) :
    (l.map (fun x => x / c)).sum = l.sum / c := by
  induction l with
  | nil =>
    rw [List.map_nil, List.sum_nil]
    rw [Rat.div_def, Rat.zero_mul]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.sum_cons, ih, ← ratAddDiv _ _ _ hc]

-- CEP:WHAT: Finite sums of non-negative rationals are non-negative.
-- CEP:WHY: Distribution mass non-negativity survives marginalization and normalization, which are finite sums.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumNonneg (l : List Rat) (h : ∀ x ∈ l, 0 ≤ x) : 0 ≤ l.sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons head tail ih =>
    rw [List.sum_cons]
    exact Rat.add_nonneg (h head List.mem_cons_self)
      (ih (fun x hx => h x (List.mem_cons_of_mem _ hx)))


/- Section 3: finite distributions. -/

-- CEP:WHAT: A probability distribution over a finite domain: a mass function with non-negativity and normalization proofs.
-- CEP:WHY: This is the canonical object of the PRN probabilistic core; Level 2 correctness (nonnegative mass, normalization, valid marginalization) is stated over this structure.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed distribution cannot be constructed.
-- CEP:ASSUMES: The domain list enumerates the support; the mass of values outside the domain is not constrained.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; theorems in PrnCore/Probability/Distribution.lean.
-- CEP:SECURITY: no untrusted input.
structure FiniteDistribution (α : Type) where
  domain : List α
  mass : α → Prob
  nonneg : ∀ x, 0 ≤ mass x
  normalized : (domain.map mass).sum = 1

/- Section 4: factor graphs over positional finite variables. -/

-- CEP:WHAT: A factor: a variable scope plus a non-negative potential function on the assignment restricted to that scope.
-- CEP:WHY: Function-table potentials avoid index arithmetic in proofs while matching the mathematical definition of a factor as a function on the scope product space.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The scope lists variable indices; the weight function consumes the scope values positionally.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; theorems in PrnCore/Graph/FactorGraph.lean and PrnCore/Energy/Partition.lean.
-- CEP:SECURITY: no untrusted input.
structure Factor where
  scope : List Nat
  weight : List Nat → Prob

-- CEP:WHAT: A factor graph: positional variable domain sizes and a list of factors.
-- CEP:WHY: The frozen graph structure shared by the Graph, Energy, and Inference modules.
-- CEP:STATUS: complete
-- CEP:FAILURE: Structural validity (scopes in range) is a predicate proved by the Graph module, not a type constraint, so that partially specified graphs remain constructible for analysis.
-- CEP:ASSUMES: Variable i has domain size domains[i]; assignments are lists of values positionally aligned with the variables.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; theorems in PrnCore/Graph/FactorGraph.lean.
-- CEP:SECURITY: no untrusted input.
structure FactorGraph where
  domains : List Nat
  factors : List Factor

-- CEP:WHAT: Every weight of a factor is non-negative.
-- CEP:WHY: Level 3 energy correctness requires non-negative factor potentials before the partition function can be normalized.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def factorNonneg (f : Factor) : Prop := ∀ vals, 0 ≤ f.weight vals

-- CEP:WHAT: Every factor scope index is within the variable range of the graph.
-- CEP:WHY: Level 1 graph correctness: every factor has a valid scope and every edge connects existing variables.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; theorems in PrnCore/Graph/FactorGraph.lean.
-- CEP:SECURITY: no untrusted input.
def factorScopeValid (g : FactorGraph) (f : Factor) : Prop :=
  ∀ v ∈ f.scope, v < g.domains.length

-- CEP:WHAT: The full validity predicate of a factor graph: all scopes valid and all factors non-negative.
-- CEP:WHY: The partition function normalization theorem (design 11.2) is stated for valid graphs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; theorems in PrnCore/Energy/Partition.lean.
-- CEP:SECURITY: no untrusted input.
def factorGraphValid (g : FactorGraph) : Prop :=
  (∀ f ∈ g.factors, factorScopeValid g f) ∧ (∀ f ∈ g.factors, factorNonneg f)

/- Section 5: the Gibbs pipeline definitions. -/

-- CEP:WHAT: The restriction of a full assignment to a factor scope.
-- CEP:WHY: A factor weight is evaluated on the values of its scope variables, taken positionally from the full assignment.
-- CEP:STATUS: complete
-- CEP:FAILURE: Out-of-range scope indices fall back to value 0 through List.getD; scope validity is therefore proved before any weight evaluation in the pipeline theorems.
-- CEP:ASSUMES: Scope indices are within the assignment length for well-formed graphs.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def restrict (a : List Nat) (scope : List Nat) : List Nat :=
  scope.map (fun v => a.getD v 0)

-- CEP:WHAT: The joint weight of a full assignment: the sum of factor weights evaluated on the assignment restriction.
-- CEP:WHY: This is the unnormalized mass of the Gibbs distribution defined by the factor graph (design section 2).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The assignment aligns positionally with the graph domains.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def jointWeight (g : FactorGraph) (a : List Nat) : Prob :=
  (g.factors.map (fun f => f.weight (restrict a f.scope))).sum

-- CEP:WHAT: All joint assignments of a graph: the cartesian enumeration of its domain sizes.
-- CEP:WHY: Exact inference and the partition function are defined by finite sums over this enumeration.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: All domains are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def allAssignments (g : FactorGraph) : List (List Nat) :=
  assignments g.domains

-- CEP:WHAT: The partition function: the sum of joint weights over all assignments.
-- CEP:WHY: The normalizer of the Gibbs distribution; design theorem 11.2 requires Z > 0 for a valid distribution.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: All domains are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; normalization theorem in PrnCore/Energy/Partition.lean.
-- CEP:SECURITY: no untrusted input.
def partitionZ (g : FactorGraph) : Prob :=
  (allAssignments g).map (jointWeight g) |>.sum

-- CEP:WHAT: The Gibbs mass of one assignment: joint weight divided by the partition function.
-- CEP:WHY: This is the probability mass function of the model p(x) = w(x)/Z (design section 2); the normalization theorem proves these masses sum to one.
-- CEP:STATUS: complete
-- CEP:FAILURE: Division requires a non-zero partition function; the positivity of Z is a hypothesis of the normalization theorem.
-- CEP:ASSUMES: partitionZ g ≠ 0.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; normalization theorem in PrnCore/Energy/Partition.lean.
-- CEP:SECURITY: no untrusted input.
def gibbsMass (g : FactorGraph) (a : List Nat) : Prob :=
  jointWeight g a / partitionZ g

/- Section 6: the abstract logarithm interface for KL divergence and the ELBO. -/

-- CEP:WHAT: An abstract ordered rational vector space carrying a logarithm: values support addition, negation, a zero, an embedding of rationals, a rational scalar action, an order, and a log function on positive rationals, with the logarithm laws and the tangent-line lower bound.
-- CEP:WHY: KL divergence and the ELBO contain logarithms of rationals, which are not rational; the theorems (KL non-negativity, the ELBO identity) are proved once against this interface and hold for every realization, including the real logarithm of a future continuous extension.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the laws are hypotheses of the structure.
-- CEP:ASSUMES: The logarithm laws are required only on positive arguments; lg of non-positive rationals carries no guarantee.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; KL theorems in PrnCore/Probability/KL.lean.
-- CEP:SECURITY: no untrusted input.
structure LogSpec where
  V : Type
  add : V → V → V
  neg : V → V
  zero : V
  eta : Prob → V
  smul : Prob → V → V
  le : V → V → Prop
  lg : Prob → V
  add_comm : ∀ a b, add a b = add b a
  add_assoc : ∀ a b c, add (add a b) c = add a (add b c)
  add_zero : ∀ a, add a zero = a
  add_neg : ∀ a, add a (neg a) = zero
  eta_add : ∀ a b, eta (a + b) = add (eta a) (eta b)
  eta_mono : ∀ a b, a ≤ b → le (eta a) (eta b)
  smul_add : ∀ q a b, smul q (add a b) = add (smul q a) (smul q b)
  smul_eta : ∀ q r, smul q (eta r) = eta (q * r)
  smul_mono : ∀ q a b, 0 ≤ q → le a b → le (smul q a) (smul q b)
  lg_mul : ∀ x y, 0 < x → 0 < y → lg (x * y) = add (lg x) (lg y)
  lg_one : lg 1 = zero
  lg_lower : ∀ x, 0 < x → le (eta (1 - 1 / x)) (lg x)
