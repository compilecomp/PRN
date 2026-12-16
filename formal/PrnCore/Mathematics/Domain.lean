/- CEP:FILE: formal/PrnCore/Mathematics/Domain.lean
CEP:WHAT: The domain-condition representation and preservation module of the PRN mathematical core: the DomainCond inductive of variable conditions (equal to zero, nonzero, non-negative, positive, and conjunction), its Prop-valued semantics holds and decidable Bool-valued checker holdsB with the correctness theorem that holdsB decides holds, conjunction weakening and strengthening lemmas, cross-constructor weakening from positivity, the division-precondition preservation of the design.md section 60 rewrite (the divisor-nonzero condition composed with the Rewrite module's divSimplify theorem, including the bridge that the divisor x - 1 is nonzero exactly when x differs from one), and the absolute-value identities under non-negativity of design.md section 60.
CEP:WHY: design.md sections 12 and 42 require every mathematical problem to carry an explicit domain and every preconditioned transformation to have that precondition in its theorem statement; this module is the domain-side half of that contract for the initial mathematical core (Part XV section 58 domain and assumption tracking), and the decidability checker is the executable form of the condition for engine use.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: The division-preservation and abs identities carry their domain conditions as explicit hypotheses; no identity is claimed outside its condition. Every proof in this file is complete and kernel-checked; no unproven obligation and no compiler-bridge evaluation appear in it.
CEP:ASSUMES: Lean 4 core only (toolchain pinned as leanprover/lean4:v4.37.0); PrnCore.Mathematics.Rewrite supplies divSimplify and PrnCore.Mathematics.Expression supplies Expr and eval. Constructor names are lower camelCase (eqZero, neZero, nonneg, pos, conj) because Lean core's Init.Data.NeZero declares a root NeZero class that makes a capitalized NeZero constructor name ambiguous; the design's EqZero/NeZero/Nonneg/Pos/conjunction conditions are represented unchanged in meaning.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI.
CEP:SECURITY: no untrusted input.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Mathematics/Domain.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Mathematics.Expression
import PrnCore.Mathematics.Rewrite

open Expr

/- Section 1: the domain-condition representation (design.md section 12). -/

-- CEP:WHAT: The domain conditions of the initial mathematical core: equality to zero, nonzeroness, non-negativity, and positivity of a variable, closed under conjunction.
-- CEP:WHY: design.md section 12 requires every mathematical problem to have an explicit domain and section 52 lists domain tracking as Phase 2; these five constructors are the initial condition language of the mathematical core.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Conditions talk about single named variables; compound conditions are built with conj.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
inductive DomainCond where
  | eqZero (x : String)
  | neZero (x : String)
  | nonneg (x : String)
  | pos (x : String)
  | conj (c d : DomainCond)

open DomainCond

-- CEP:WHAT: The Prop-valued semantics of a domain condition under a valuation.
-- CEP:WHY: The declarative reading of the condition language that the theorems of this module are stated against (design.md section 12 explicit domains).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def holds : DomainCond → (String → Rat) → Prop
  | eqZero x, v => v x = 0
  | neZero x, v => v x ≠ 0
  | nonneg x, v => 0 ≤ v x
  | pos x, v => 0 < v x
  | conj c d, v => holds c v ∧ holds d v

-- CEP:WHAT: The decidable Bool-valued checker of a domain condition under a valuation.
-- CEP:WHY: The executable reading of the condition language: the engine checks declared domains with this function, and holdsBiff proves it correct against the declarative semantics.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat comparisons and equality are decidable in Lean core, so every condition is decidable.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; holdsBiff below.
def holdsB : DomainCond → (String → Rat) → Bool
  | eqZero x, v => decide (v x = 0)
  | neZero x, v => decide (v x ≠ 0)
  | nonneg x, v => decide (0 ≤ v x)
  | pos x, v => decide (0 < v x)
  | conj c d, v => holdsB c v && holdsB d v

-- CEP:WHAT: The checker decides the semantics: holdsB c v = true exactly when holds c v.
-- CEP:WHY: Correctness of the executable domain check against the declarative condition (design.md section 12); this is what licenses using holdsB as the engine-side domain gate.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem holdsBiff (c : DomainCond) (v : String → Rat) : holdsB c v = true ↔ holds c v := by
  induction c with
  | eqZero x => exact decide_eq_true_iff
  | neZero x => exact decide_eq_true_iff
  | nonneg x => exact decide_eq_true_iff
  | pos x => exact decide_eq_true_iff
  | conj c d ihc ihd =>
    show (holdsB c v && holdsB d v) = true ↔ holds c v ∧ holds d v
    rw [Bool.and_eq_true, ihc, ihd]

/- Section 2: conjunction weakening and strengthening. -/

-- CEP:WHAT: A conjunction of conditions implies its left component (weakening).
-- CEP:WHY: design.md section 12 requires domain conditions to be preserved under weakening and strengthening of the transformations that carry them; this is the projection of the conjunction.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem conjWeakenLeft (c d : DomainCond) (v : String → Rat) (h : holds (conj c d) v) :
    holds c v := h.left

-- CEP:WHAT: A conjunction of conditions implies its right component (weakening).
-- CEP:WHY: The right projection of the conjunction, the symmetric half of conjunction weakening.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem conjWeakenRight (c d : DomainCond) (v : String → Rat) (h : holds (conj c d) v) :
    holds d v := h.right

-- CEP:WHAT: Two held conditions strengthen to their conjunction.
-- CEP:WHY: The introduction direction of the conjunction lemma: combining two preserved domain conditions preserves the combined condition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem conjIntro (c d : DomainCond) (v : String → Rat) (hc : holds c v) (hd : holds d v) :
    holds (conj c d) v := ⟨hc, hd⟩

-- CEP:WHAT: Positivity weakens to non-negativity.
-- CEP:WHY: Cross-constructor weakening of the condition language: a strictly positive variable is non-negative, so any transformation valid under non-negativity is valid under positivity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem posImpliesNonneg (x : String) (v : String → Rat) (h : holds (pos x) v) :
    holds (nonneg x) v := Rat.le_of_lt h

-- CEP:WHAT: Positivity weakens to nonzeroness.
-- CEP:WHY: Cross-constructor weakening: a strictly positive variable is nonzero, so any transformation valid under nonzeroness (such as division by the variable) is valid under positivity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem posImpliesNeZero (x : String) (v : String → Rat) (h : holds (pos x) v) :
    holds (neZero x) v := Rat.ne_of_gt h

/- Section 3: division-precondition preservation (design.md section 42). -/

-- CEP:WHAT: A rational whose offset from one is nonzero differs from one.
-- CEP:WHY: The bridge between the divisor-level condition (the divisor x - 1 is nonzero) and the variable-level condition x ≠ 1 of the section 60 rewrite; this direction converts divisor nonvanishing into the rewrite precondition.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the divisor value to be nonzero, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratNeOneOfSubOneNe (x : Rat) (hx : x - 1 ≠ 0) : x ≠ 1 := by
  intro h
  apply hx
  calc x - 1 = 1 - 1 := by rw [h]
    _ = 0 := by rw [Rat.sub_self]

-- CEP:WHAT: The divisor of the section 60 rewrite is nonzero exactly when the variable x differs from one.
-- CEP:WHY: Domain preservation (design.md sections 12 and 42): the division-precondition NeZero on the divisor (x - 1) is equivalent to the variable-level precondition of the rewrite, so carrying either condition preserves the domain of the transformation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The divisor expression is the literal-offset subtraction of the section 60 problem.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem divisorNeOneIff (v : String → Rat) :
    eval (sub (var "x") (lit 1)) v ≠ 0 ↔ v "x" ≠ 1 := by
  rw [evalSub, evalVar, evalLit]
  exact Iff.intro (ratNeOneOfSubOneNe (v "x")) (ratSubOneNe (v "x"))

-- CEP:WHAT: THE division-precondition preservation theorem: if the division-precondition NeZero holds for the divisor of the section 60 expression (the divisor x - 1 evaluates to a nonzero value), then the rewrite (x * x - 1) / (x - 1) = x + 1 is valid, by composition with the Rewrite module's divSimplify.
-- CEP:WHY: design.md section 42 requires preconditions to be represented in theorem statements and design.md section 60 makes this the domain-preservation regression problem; this theorem is the composed statement: the divisor-level domain condition implies the variable-level precondition of the verified rewrite.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the divisor to evaluate to a nonzero value, stated as an explicit hypothesis; the divisor condition is equivalent to v x ≠ 1 by divisorNeOneIff.
-- CEP:ASSUMES: The divisor expression is the literal-offset subtraction of the section 60 problem; PrnCore.Mathematics.Rewrite supplies divSimplify.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem divRewriteDomainPreserved (v : String → Rat)
    (h : eval (sub (var "x") (lit 1)) v ≠ 0) :
    eval (div (sub (mul (var "x") (var "x")) (lit 1)) (sub (var "x") (lit 1))) v
      = v "x" + 1 := by
  apply divSimplify v
  exact ratNeOneOfSubOneNe (v "x") h

-- CEP:WHAT: Under the NeZero domain condition on the divisor variable, a division by that variable evaluates to the exact quotient, certified by multiplying back by the divisor.
-- CEP:WHY: The variable-divisor instance of division soundness under its NeZero precondition (design.md section 42): the condition is exactly what validates the quotient equation, and the theorem consumes it.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires holds (neZero x) v, stated as an explicit hypothesis.
-- CEP:ASSUMES: The divisor expression is the bare variable.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem divVarNeZeroSound (a : Expr) (x : String) (v : String → Rat)
    (h : holds (neZero x) v) : eval (div a (var x)) v * v x = eval a v := by
  rw [evalDiv, evalVar]
  exact Rat.div_mul_cancel h

/- Section 4: absolute-value identities under non-negativity (design.md section 60). -/

-- CEP:WHAT: Every rational square is non-negative.
-- CEP:WHY: The abs identities for the product expression x * x need the sign fact 0 ≤ x * x, which holds unconditionally by case analysis on the sign of x.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMulSelfNonneg (x : Rat) : 0 ≤ x * x := by
  rcases Rat.le_total (a := (0:Rat)) (b := x) with hx | hx
  · exact Rat.mul_nonneg hx hx
  · have hnx : (0:Rat) ≤ -x := by rw [Rat.le_neg_iff, Rat.neg_zero]; exact hx
    have heq : (-x) * (-x) = x * x := by
      rw [Rat.mul_neg, Rat.neg_mul, Rat.neg_neg]
    rw [← heq]
    exact Rat.mul_nonneg hnx hnx

-- CEP:WHAT: THE non-negativity regression theorem of design.md section 60 in its abs form: under the Nonneg domain condition on x, the absolute value of the variable x evaluates to x itself.
-- CEP:WHY: design.md section 60 requires testing x ≥ 0 ⇒ sqrt(x^2) = x; over the ordered-field fragment the magnitude operator is absolute value, and the assumption-aware identity is |x| = x under x ≥ 0, carried here as the DomainCond nonneg hypothesis (the literal claim |x * x| = x is false for general x ≥ 0, for instance x = 2, so the sound restriction is stated).
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires holds (nonneg x) v, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem absVarNonnegSound (v : String → Rat) (h : holds (nonneg "x") v) :
    eval (abs (var "x")) v = v "x" := by
  rw [evalAbs, evalVar, Rat.abs_of_nonneg h]

-- CEP:WHAT: The absolute value of the square expression x * x equals the square itself, unconditionally.
-- CEP:WHY: The other half of the design.md section 60 assumption-aware abs identities: the magnitude of x^2 is x^2 for every x, the abs-analogue of sqrt(x^2) = |x| restricted to the ordered-field fragment.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem absSquareSound (v : String → Rat) :
    eval (abs (mul (var "x") (var "x"))) v = eval (mul (var "x") (var "x")) v := by
  rw [evalAbs]
  have hn : (0:Rat) ≤ eval (mul (var "x") (var "x")) v := ratMulSelfNonneg (v "x")
  rw [Rat.abs_of_nonneg hn]

-- CEP:WHAT: Under the Nonneg condition on x, the absolute value of the square expression evaluates to the square of the value.
-- CEP:WHY: The composed form of the two abs identities of design.md section 60 for the square expression, stated in the assumption-aware style of the section's x ≥ 0 test.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The nonneg condition is carried in the statement per design.md section 42's assumption-aware style (named with an underscore because the underlying square identity is unconditional by absSquareSound).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem absSquareNonnegSound (v : String → Rat) (_h : holds (nonneg "x") v) :
    eval (abs (mul (var "x") (var "x"))) v = v "x" * v "x" := by
  rw [absSquareSound, evalMul, evalVar]
