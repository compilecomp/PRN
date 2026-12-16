/- CEP:FILE: formal/PrnCore/Mathematics/Expression.lean
CEP:WHAT: The typed mathematical expression AST of the PRN mathematical core: an inductive Expr over Rat with literal, variable, add, sub, mul, div, pow (natural exponent), neg, and abs constructors; an exact evaluation function eval : Expr -> (String -> Rat) -> Rat substituting variables from a valuation; a size measure; one evaluation equation per constructor; evaluation determinism under pointwise-equal valuations; the pow recursion equations; size positivity; and the exact rational anchor of design.md section 60 that the literal expression for 1/3 + 1/6 evaluates to 1/2.
CEP:WHY: This is the design.md section 13 mathematical expression representation and the Part XIV section 52 Phase 2 typed expression AST of PRN v0.1: evaluation over exact rationals (section 13.1) is the reference semantics against which the Rewrite module's verified rewrite rules are stated, and the anchor theorem reproduces the design's initial mathematical regression value exactly rather than through floating-point approximation. Kernel decidability is unavailable for Rat arithmetic (Rat.add, Rat.mul, and Rat.inv are irreducible to the kernel), so the anchor is proved by an explicit rational computation chain.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Evaluation of a division node whose divisor evaluates to zero yields the Rat convention 0 / 0 = 0 rather than an error; every division-dependent theorem of the Rewrite and Domain modules therefore carries its divisor-nonzero precondition explicitly in its statement per design.md section 42. Every proof in this file is complete and kernel-checked; no unproven obligation and no compiler-bridge evaluation appear in it.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain as leanprover/lean4:v4.37.0); PrnCore.Basic supplies the exact rational type Rat and the frozen import surface. Evaluation is total: every expression evaluates to a Rat under every valuation.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI.
CEP:SECURITY: no untrusted input.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Mathematics/Expression.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Basic

/- Section 1: the expression AST (design.md section 13). -/

-- CEP:WHAT: The typed abstract syntax tree of mathematical expressions over the rationals with the nine constructors of the PRN v0.1 mathematical core.
-- CEP:WHY: design.md section 13 requires a typed expression representation supporting integers, rationals, variables, the four arithmetic operations, exponentiation, and absolute value; this inductive is the Phase 2 (section 52) typed expression AST that the rest of the mathematical core is built on.
-- CEP:STATUS: complete
-- CEP:FAILURE: Division by zero is representable in the AST; the semantic precondition is carried by the theorems that reason about div nodes (design.md section 42), not by the type.
-- CEP:ASSUMES: The value domain is Rat (exact rational arithmetic) per design.md section 13.1; the exponent of pow is a natural number.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
inductive Expr where
  | lit (r : Rat)
  | var (x : String)
  | add (a b : Expr)
  | sub (a b : Expr)
  | mul (a b : Expr)
  | div (a b : Expr)
  | pow (a : Expr) (n : Nat)
  | neg (a : Expr)
  | abs (a : Expr)

open Expr

/- Section 2: evaluation (design.md section 13.1 exact arithmetic). -/

-- CEP:WHAT: The exact evaluation function of an expression under a valuation substituting its variables.
-- CEP:WHY: design.md section 21 lists expression evaluation as a formalization target; eval is the reference semantics of the AST, computed in exact rational arithmetic with no floating-point step.
-- CEP:STATUS: complete
-- CEP:FAILURE: A div node whose divisor evaluates to zero yields Rat's convention 0 / 0 = 0; the semantic precondition of division is carried by the Rewrite and Domain module theorems per design.md section 42.
-- CEP:ASSUMES: The valuation supplies a Rat for every variable name; unknown variables evaluate to whatever the valuation assigns.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; the constructor equations evalLit through evalAbs below.
def eval : Expr → (String → Rat) → Rat
  | lit r, _ => r
  | var x, v => v x
  | add a b, v => eval a v + eval b v
  | sub a b, v => eval a v - eval b v
  | mul a b, v => eval a v * eval b v
  | div a b, v => eval a v / eval b v
  | pow a n, v => eval a v ^ n
  | neg a, v => -(eval a v)
  | abs a, v => Rat.abs (eval a v)

/- Section 3: the size measure of an expression. -/

-- CEP:WHAT: The node-count size measure of an expression: one per literal or variable, the sum of the sizes of both children plus one for each binary node, and the size of the child plus one for pow, neg, and abs.
-- CEP:WHY: A structural size measure supports induction ordering and termination reasoning for future recursive simplification passes over the AST.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; sizePositive below.
def size : Expr → Nat
  | lit _ => 1
  | var _ => 1
  | add a b => size a + size b + 1
  | sub a b => size a + size b + 1
  | mul a b => size a + size b + 1
  | div a b => size a + size b + 1
  | pow a _ => size a + 1
  | neg a => size a + 1
  | abs a => size a + 1

/- Section 4: the constructor evaluation equations. -/

-- CEP:WHAT: Evaluation of a literal ignores the valuation and returns the literal.
-- CEP:WHY: The per-constructor evaluation equations let later proofs unfold eval node by node instead of relying on definitional unfolding of the match.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalLit (r : Rat) (v : String → Rat) : eval (lit r) v = r := rfl

-- CEP:WHAT: Evaluation of a variable reads the valuation.
-- CEP:WHY: The per-constructor evaluation equation for the variable node, which is the case the substitution lemma of the Rewrite module reasons about.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalVar (x : String) (v : String → Rat) : eval (var x) v = v x := rfl

-- CEP:WHAT: Evaluation of an addition node is the addition of the evaluations.
-- CEP:WHY: Evaluation respects the algebraic structure: this is the add case of design.md section 21's expression evaluation target.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalAdd (a b : Expr) (v : String → Rat) : eval (add a b) v = eval a v + eval b v := rfl

-- CEP:WHAT: Evaluation of a subtraction node is the subtraction of the evaluations.
-- CEP:WHY: Evaluation respects the algebraic structure: the sub case of design.md section 21's expression evaluation target.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalSub (a b : Expr) (v : String → Rat) : eval (sub a b) v = eval a v - eval b v := rfl

-- CEP:WHAT: Evaluation of a multiplication node is the multiplication of the evaluations.
-- CEP:WHY: Evaluation respects the algebraic structure: the mul case of design.md section 21's expression evaluation target.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalMul (a b : Expr) (v : String → Rat) : eval (mul a b) v = eval a v * eval b v := rfl

-- CEP:WHAT: Evaluation of a division node is the exact quotient of the evaluations.
-- CEP:WHY: Evaluation respects the algebraic structure: the div case of design.md section 21's expression evaluation target; the divisor-nonzero precondition of this operation is carried by the Rewrite and Domain module theorems per design.md section 42.
-- CEP:STATUS: complete
-- CEP:FAILURE: A divisor evaluating to zero yields Rat's convention 0 / 0 = 0; the semantic precondition is not an error path here but is stated wherever division soundness is claimed.
-- CEP:ASSUMES: Exact rational division.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalDiv (a b : Expr) (v : String → Rat) : eval (div a b) v = eval a v / eval b v := rfl

-- CEP:WHAT: Evaluation of a power node raises the evaluation to the natural exponent.
-- CEP:WHY: Evaluation respects the algebraic structure: the pow case of design.md section 21's expression evaluation target, using Lean core's exact Rat power.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The exponent is a natural number, so no branch or domain condition arises.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalPow (a : Expr) (n : Nat) (v : String → Rat) : eval (pow a n) v = eval a v ^ n := rfl

-- CEP:WHAT: Evaluation of a negation node is the negation of the evaluation.
-- CEP:WHY: Evaluation respects the algebraic structure: the neg case of design.md section 21's expression evaluation target.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalNeg (a : Expr) (v : String → Rat) : eval (neg a) v = -(eval a v) := rfl

-- CEP:WHAT: Evaluation of an absolute-value node is the absolute value of the evaluation.
-- CEP:WHY: Evaluation respects the algebraic structure: the abs case of design.md section 21's expression evaluation target, using Lean core's Rat.abs; the assumption-aware identities of abs are proved in the Rewrite and Domain modules (the sqrt(x^2) regression of design.md section 60).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalAbs (a : Expr) (v : String → Rat) : eval (abs a) v = Rat.abs (eval a v) := rfl

-- CEP:WHAT: Evaluation of a zeroth power is one.
-- CEP:WHY: The base case of the pow recursion equations used to reason about exponent nodes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalPowZero (a : Expr) (v : String → Rat) : eval (pow a 0) v = 1 := by
  rw [evalPow, Rat.pow_zero]

-- CEP:WHAT: Evaluation of a successor power multiplies by the evaluation of the base.
-- CEP:WHY: The inductive case of the pow recursion equations used to reason about exponent nodes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalPowSucc (a : Expr) (n : Nat) (v : String → Rat) :
    eval (pow a (n + 1)) v = eval (pow a n) v * eval a v := by
  rw [evalPow, evalPow, Rat.pow_succ]

/- Section 5: evaluation determinism. -/

-- CEP:WHAT: Evaluation is a deterministic function of the valuation: pointwise-equal valuations give equal results.
-- CEP:WHY: design.md section 21 lists expression evaluation as a formalization target; this congruence theorem is the precise determinism statement (the result depends on the valuation only through the values it assigns).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The two valuations agree on every variable name.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalCongruence (e : Expr) {v w : String → Rat} (h : ∀ x, v x = w x) :
    eval e v = eval e w := by
  induction e with
  | lit r => rfl
  | var x => exact h x
  | add a b iha ihb => rw [evalAdd, evalAdd, iha, ihb]
  | sub a b iha ihb => rw [evalSub, evalSub, iha, ihb]
  | mul a b iha ihb => rw [evalMul, evalMul, iha, ihb]
  | div a b iha ihb => rw [evalDiv, evalDiv, iha, ihb]
  | pow a n ih => rw [evalPow, evalPow, ih]
  | neg a ih => rw [evalNeg, evalNeg, ih]
  | abs a ih => rw [evalAbs, evalAbs, ih]

/- Section 6: size sanity. -/

-- CEP:WHAT: Every expression has positive size.
-- CEP:WHY: The size measure is a well-founded structural measure; positivity is the sanity anchor for future induction on size.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem sizePositive (e : Expr) : 0 < size e := by
  induction e with
  | lit r => exact Nat.zero_lt_succ 0
  | var x => exact Nat.zero_lt_succ 0
  | add a b iha ihb => have h : size (add a b) = size a + size b + 1 := rfl; omega
  | sub a b iha ihb => have h : size (sub a b) = size a + size b + 1 := rfl; omega
  | mul a b iha ihb => have h : size (mul a b) = size a + size b + 1 := rfl; omega
  | div a b iha ihb => have h : size (div a b) = size a + size b + 1 := rfl; omega
  | pow a n ih => have h : size (pow a n) = size a + 1 := rfl; omega
  | neg a ih => have h : size (neg a) = size a + 1 := rfl; omega
  | abs a ih => have h : size (abs a) = size a + 1 := rfl; omega

/- Section 7: the exact rational anchor (design.md sections 13.1 and 60). -/

-- CEP:WHAT: Right cancellation of exact rational equality: if a * c = b * c and c is nonzero then a = b.
-- CEP:WHY: Exact arithmetic anchors and the div-simplify rewrite of the Rewrite module are proved by multiplying both sides by a nonzero witness and cancelling; this is the shared cancellation law.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a nonzero cancellation factor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratEqOfMulEq {a b c : Rat} (h : a * c = b * c) (hc : c ≠ 0) : a = b := by
  have e1 : a * c / c = b := by rw [h]; exact Rat.mul_div_cancel hc
  rw [Rat.mul_div_cancel hc] at e1
  exact e1

-- CEP:WHAT: The exact arithmetic anchor 1/3 + 1/6 = 1/2 of design.md sections 13.1 and 60.
-- CEP:WHY: The design requires this sum to be computed exactly, not by floating-point approximation; kernel decidability cannot evaluate it (Rat operations are irreducible to the kernel), so the identity is proved by explicit rational computation: both sides are multiplied by the nonzero witness 6 and the resulting integer-valued products are compared through norm_cast integer arithmetic.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Exact rational arithmetic; the witness 6 is nonzero.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; independent exact-rational cross-check of 1/3 + 1/6 = 1/2.
theorem ratOneThirdAddOneSixth : (1:Rat) / 3 + (1:Rat) / 6 = (1:Rat) / 2 := by
  have h6 : (6:Rat) = (3:Rat) * (2:Rat) := by norm_cast
  have h6' : (6:Rat) = (2:Rat) * (3:Rat) := by norm_cast
  have h13 : (1:Rat) / 3 * 6 = (2:Rat) := by
    rw [h6, ← Rat.mul_assoc, Rat.div_mul_cancel (a := 1) (b := 3) (by decide), Rat.one_mul]
  have h16 : (1:Rat) / 6 * 6 = (1:Rat) := Rat.div_mul_cancel (a := 1) (b := 6) (by decide)
  have h12 : (1:Rat) / 2 * 6 = (3:Rat) := by
    rw [h6', ← Rat.mul_assoc, Rat.div_mul_cancel (a := 1) (b := 2) (by decide), Rat.one_mul]
  refine ratEqOfMulEq (c := (6:Rat)) ?_ (by decide)
  rw [Rat.add_mul]
  calc (1:Rat) / 3 * 6 + (1:Rat) / 6 * 6
      = (2:Rat) + (1:Rat) := by rw [h13, h16]
    _ = (3:Rat) := by norm_cast
    _ = (1:Rat) / 2 * 6 := h12.symm

-- CEP:WHAT: THE exact-arithmetic regression theorem of design.md section 60 at the expression level: the literal expression for 1/3 + 1/6 evaluates to 1/2 under every valuation.
-- CEP:WHY: design.md section 60 makes 1/3 + 1/6 = 1/2 the first initial mathematical regression problem and requires it in exact arithmetic; stating it through eval makes the AST's evaluation the certified producer of the value, independent of the valuation (literals do not read it).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Exact rational arithmetic; the underlying rational anchor ratOneThirdAddOneSixth.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalOneThirdPlusOneSixth (v : String → Rat) :
    eval (add (lit ((1:Rat) / 3)) (lit ((1:Rat) / 6))) v = (1:Rat) / 2 := by
  rw [evalAdd, evalLit, evalLit]
  exact ratOneThirdAddOneSixth
