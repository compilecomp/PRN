/- CEP:FILE: formal/PrnCore/Mathematics/Rewrite.lean
CEP:WHAT: The verified basic rewrite rules of the PRN mathematical core over the Expr AST: the design.md section 60 domain-preservation rewrite (x*x - 1) / (x - 1) = x + 1 under the explicit precondition x - 1 nonzero (equivalently x ≠ 1); add and mul commutativity and associativity of expressions under eval; constant-folding soundness for add, sub, mul, div (carrying its divisor-nonzero precondition), neg, abs, and pow of literals; the substitution lemma eval (subst x t e) v = eval e (update v x (eval t v)); and negation/absolute-value sanity theorems.
CEP:WHY: design.md section 42 requires that every rewrite rule valid only under an assumption carries that assumption in its theorem statement, and Part XV section 58 lists verified basic rewrite rules as the formal core of PRN v0.1; each theorem here is that soundness statement for one rule of the section 13.2 normalization set (constant folding, associative and commutative normalization, substitution, assumption-aware simplification).
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: The div-simplify rewrite and the div constant fold carry their divisor-nonzero precondition as an explicit hypothesis; the abs non-negativity identity carries its non-negativity hypothesis; no rewrite is claimed outside its stated domain. Every proof in this file is complete and kernel-checked; no unproven obligation and no compiler-bridge evaluation appear in it.
CEP:ASSUMES: Lean 4 core only (toolchain pinned as leanprover/lean4:v4.37.0); PrnCore.Mathematics.Expression supplies Expr, eval, the constructor evaluation equations, and the rational cancellation helper ratEqOfMulEq. Exact rational arithmetic throughout.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI.
CEP:SECURITY: no untrusted input.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Mathematics/Rewrite.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Mathematics.Expression

open Expr

/- Section 1: rational helpers for the preconditioned rewrites. -/

-- CEP:WHAT: A rational differing from one has a nonzero offset from one.
-- CEP:WHY: The divisor x - 1 of the section 60 rewrite vanishes exactly at x = 1; this bridge converts the variable-level precondition x ≠ 1 into the divisor-level precondition x - 1 ≠ 0.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires x ≠ 1, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSubOneNe (x : Rat) (hx : x ≠ 1) : x - 1 ≠ 0 := by
  intro h
  apply hx
  calc x = x - 1 + 1 := by rw [Rat.sub_add_cancel]
    _ = 0 + 1 := by rw [h]
    _ = 1 := by rw [Rat.zero_add]

-- CEP:WHAT: The conjugate identity (x + 1) * (x - 1) = x * x - 1 (difference of squares).
-- CEP:WHY: The numerator x * x - 1 of the section 60 rewrite factors as (x + 1) * (x - 1); this identity is the factored form used by the div-simplify proof.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratConjMul (x : Rat) : (x + 1) * (x - 1) = x * x - 1 := by
  rw [Rat.sub_eq_add_neg]
  calc (x + 1) * (x + -(1:Rat))
      = (x + 1) * x + (x + 1) * -(1:Rat) := Rat.mul_add (x + 1) x (-(1:Rat))
    _ = x * x + (1:Rat) * x + (x * -(1:Rat) + (1:Rat) * -(1:Rat)) := by
        rw [Rat.add_mul, Rat.add_mul]
    _ = x * x + x + (-(x * 1) + -((1:Rat) * 1)) := by
        rw [Rat.mul_neg, Rat.mul_neg, Rat.one_mul, Rat.one_mul]
    _ = x * x + x + (-x + -(1:Rat)) := by rw [Rat.mul_one, Rat.mul_one]
    _ = x * x + (x + (-x + -(1:Rat))) := by rw [Rat.add_assoc]
    _ = x * x + ((x + -x) + -(1:Rat)) := by rw [← Rat.add_assoc x (-x) (-(1:Rat))]
    _ = x * x + -(1:Rat) := by rw [Rat.add_neg_cancel, Rat.zero_add]
    _ = x * x - 1 := by rw [Rat.sub_eq_add_neg]

-- CEP:WHAT: The rational identity underlying the section 60 rewrite: (x * x - 1) / (x - 1) = x + 1 under the precondition x ≠ 1.
-- CEP:WHY: design.md section 14 gives this transformation as the canonical example of a rewrite that requires an explicit precondition (x ≠ 1) and is valid on its declared domain only; this is the domain-conditioned identity at the level of exact rational arithmetic.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires x ≠ 1, stated as an explicit hypothesis; at x = 1 the identity is 0 / 0 = 2 under Rat's convention, which is false.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratDivSimplify (x : Rat) (hx : x ≠ 1) : (x * x - 1) / (x - 1) = x + 1 := by
  have hd : x - 1 ≠ 0 := ratSubOneNe x hx
  refine ratEqOfMulEq (c := x - 1) ?_ hd
  calc (x * x - 1) / (x - 1) * (x - 1)
      = x * x - 1 := Rat.div_mul_cancel hd
    _ = (x + 1) * (x - 1) := (ratConjMul x).symm

/- Section 2: the div-simplify rewrite (design.md section 60 domain preservation). -/

-- CEP:WHAT: THE domain-preservation regression rewrite of design.md section 60: for every valuation with v x ≠ 1, the expression (x * x - 1) / (x - 1) evaluates to v x + 1.
-- CEP:WHY: design.md sections 14 and 42 require transformations to report their preconditions, and section 60 makes this rewrite the domain-preservation regression problem; the theorem is the soundness statement of the rewrite at the AST level: it may replace the quotient expression by x + 1 wherever the carried condition v x ≠ 1 holds.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires v x ≠ 1, stated as an explicit hypothesis; the rewrite is claimed nowhere else.
-- CEP:ASSUMES: The valuation reads the variable name x; exact rational arithmetic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem divSimplify (v : String → Rat) (hx : v "x" ≠ 1) :
    eval (div (sub (mul (var "x") (var "x")) (lit 1)) (sub (var "x") (lit 1))) v
      = v "x" + 1 := by
  rw [evalDiv, evalSub, evalMul, evalVar, evalLit, evalSub, evalVar, evalLit]
  exact ratDivSimplify (v "x") hx

/- Section 3: commutativity and associativity under eval (design.md section 13.2). -/

-- CEP:WHAT: Addition of expressions commutes under evaluation.
-- CEP:WHY: Associative and commutative normalization is a design.md section 13.2 normalization capability; this is its soundness for the add node.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalAddComm (a b : Expr) (v : String → Rat) :
    eval (add a b) v = eval (add b a) v := by
  rw [evalAdd, evalAdd, Rat.add_comm]

-- CEP:WHAT: Multiplication of expressions commutes under evaluation.
-- CEP:WHY: Soundness of associative and commutative normalization for the mul node (design.md section 13.2).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalMulComm (a b : Expr) (v : String → Rat) :
    eval (mul a b) v = eval (mul b a) v := by
  rw [evalMul, evalMul, Rat.mul_comm]

-- CEP:WHAT: Addition of expressions associates under evaluation.
-- CEP:WHY: Soundness of associative normalization for the add node (design.md section 13.2): the two association orders evaluate equally.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalAddAssoc (a b c : Expr) (v : String → Rat) :
    eval (add (add a b) c) v = eval (add a (add b c)) v := by
  rw [evalAdd, evalAdd, evalAdd, evalAdd, Rat.add_assoc]

-- CEP:WHAT: Multiplication of expressions associates under evaluation.
-- CEP:WHY: Soundness of associative normalization for the mul node (design.md section 13.2): the two association orders evaluate equally.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem evalMulAssoc (a b c : Expr) (v : String → Rat) :
    eval (mul (mul a b) c) v = eval (mul a (mul b c)) v := by
  rw [evalMul, evalMul, evalMul, evalMul, Rat.mul_assoc]

/- Section 4: constant folding soundness (design.md section 13.2). -/

-- CEP:WHAT: Folding the addition of two literal expressions evaluates to the rational sum.
-- CEP:WHY: Constant folding is a design.md section 13.2 normalization capability; this is its soundness for add.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem foldAddLit (a b : Rat) (v : String → Rat) : eval (add (lit a) (lit b)) v = a + b := rfl

-- CEP:WHAT: Folding the subtraction of two literal expressions evaluates to the rational difference.
-- CEP:WHY: Constant folding soundness for sub (design.md section 13.2).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem foldSubLit (a b : Rat) (v : String → Rat) : eval (sub (lit a) (lit b)) v = a - b := rfl

-- CEP:WHAT: Folding the multiplication of two literal expressions evaluates to the rational product.
-- CEP:WHY: Constant folding soundness for mul (design.md section 13.2).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem foldMulLit (a b : Rat) (v : String → Rat) : eval (mul (lit a) (lit b)) v = a * b := rfl

-- CEP:WHAT: Folding the division of two literal expressions evaluates to the rational quotient, carrying the divisor-nonzero precondition.
-- CEP:WHY: Constant folding soundness for div (design.md section 13.2); per design.md section 42 the divisor-nonzero precondition of the division is carried in the statement even though the folded equality is definitional, because the fold is offered as a rewrite only on the domain where division is semantically well-formed.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires b ≠ 0, stated as an explicit hypothesis; the hypothesis is the domain precondition of the division node, named with an underscore because the definitional equality does not consume it.
-- CEP:ASSUMES: Exact rational division.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem foldDivLit (a b : Rat) (v : String → Rat) (_hb : b ≠ 0) :
    eval (div (lit a) (lit b)) v = a / b := rfl

-- CEP:WHAT: Folding the negation of a literal expression evaluates to the negated rational.
-- CEP:WHY: Constant folding soundness for neg (design.md section 13.2).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem foldNegLit (a : Rat) (v : String → Rat) : eval (neg (lit a)) v = -a := rfl

-- CEP:WHAT: Folding the absolute value of a literal expression evaluates to the rational absolute value.
-- CEP:WHY: Constant folding soundness for abs (design.md section 13.2).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem foldAbsLit (a : Rat) (v : String → Rat) : eval (abs (lit a)) v = Rat.abs a := rfl

-- CEP:WHAT: Folding the power of a literal expression evaluates to the rational power.
-- CEP:WHY: Constant folding soundness for pow (design.md section 13.2), with the natural-exponent power of Lean core.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The exponent is a natural number.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem foldPowLit (a : Rat) (n : Nat) (v : String → Rat) :
    eval (pow (lit a) n) v = a ^ n := rfl

/- Section 5: substitution (design.md section 14). -/

-- CEP:WHAT: The valuation update: overriding one variable name with a value.
-- CEP:WHY: Substitution into an expression is the composition of a syntactic replacement with a valuation update; the update function is the semantic half of that pair (design.md section 14 lists substitution as an initial symbolic capability).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: String equality decides the switch.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; updateSelf and updateOther below.
def update (v : String → Rat) (x : String) (r : Rat) : String → Rat :=
  fun y => if y = x then r else v y

-- CEP:WHAT: An update reads back the overridden value at the updated variable.
-- CEP:WHY: The substitution lemma's variable case reduces to this back-read equation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem updateSelf (v : String → Rat) (x : String) (r : Rat) : update v x r x = r := by
  simp only [update]
  rfl

-- CEP:WHAT: An update preserves the underlying valuation away from the updated variable.
-- CEP:WHY: The substitution lemma's variable case reduces to this preservation equation.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires y ≠ x, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem updateOther (v : String → Rat) (x y : String) (r : Rat) (hy : y ≠ x) :
    update v x r y = v y := by
  simp only [update]
  exact ite_eq_right hy

-- CEP:WHAT: The syntactic substitution of a term for a variable in an expression.
-- CEP:WHY: design.md section 14 lists substitution among the initial symbolic capabilities; subst is its syntactic half, recursing through every constructor and replacing the variable node when the name matches.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: String equality decides the replacement.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; substSound below.
def subst (x : String) (t : Expr) : Expr → Expr
  | lit r => lit r
  | var y => if y = x then t else var y
  | add a b => add (subst x t a) (subst x t b)
  | sub a b => sub (subst x t a) (subst x t b)
  | mul a b => mul (subst x t a) (subst x t b)
  | div a b => div (subst x t a) (subst x t b)
  | pow a n => pow (subst x t a) n
  | neg a => neg (subst x t a)
  | abs a => abs (subst x t a)

-- CEP:WHAT: THE substitution lemma: evaluating a substituted expression equals evaluating the original under the updated valuation.
-- CEP:WHY: design.md section 42 lists correct substitution into well-typed expressions as a formalization target; this theorem is that correctness statement: syntax replacement and valuation update are two views of one operation, proved by structural induction over every constructor.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem substSound (x : String) (t e : Expr) (v : String → Rat) :
    eval (subst x t e) v = eval e (update v x (eval t v)) := by
  induction e with
  | lit r => rfl
  | var y =>
    show eval (if y = x then t else Expr.var y) v
      = eval (Expr.var y) (update v x (eval t v))
    by_cases hy : y = x
    · rw [ite_eq_left hy, evalVar, hy, updateSelf]
    · rw [ite_eq_right hy, evalVar, evalVar, updateOther v x y (eval t v) hy]
  | add a b iha ihb =>
    show eval (Expr.add (subst x t a) (subst x t b)) v
      = eval (Expr.add a b) (update v x (eval t v))
    rw [evalAdd, evalAdd, iha, ihb]
  | sub a b iha ihb =>
    show eval (Expr.sub (subst x t a) (subst x t b)) v
      = eval (Expr.sub a b) (update v x (eval t v))
    rw [evalSub, evalSub, iha, ihb]
  | mul a b iha ihb =>
    show eval (Expr.mul (subst x t a) (subst x t b)) v
      = eval (Expr.mul a b) (update v x (eval t v))
    rw [evalMul, evalMul, iha, ihb]
  | div a b iha ihb =>
    show eval (Expr.div (subst x t a) (subst x t b)) v
      = eval (Expr.div a b) (update v x (eval t v))
    rw [evalDiv, evalDiv, iha, ihb]
  | pow a n ih =>
    show eval (Expr.pow (subst x t a) n) v
      = eval (Expr.pow a n) (update v x (eval t v))
    rw [evalPow, evalPow, ih]
  | neg a ih =>
    show eval (Expr.neg (subst x t a)) v
      = eval (Expr.neg a) (update v x (eval t v))
    rw [evalNeg, evalNeg, ih]
  | abs a ih =>
    show eval (Expr.abs (subst x t a)) v
      = eval (Expr.abs a) (update v x (eval t v))
    rw [evalAbs, evalAbs, ih]

-- CEP:WHAT: Substituting a term for its own variable in that variable node evaluates to the term.
-- CEP:WHY: The self-substitution sanity corollary of the substitution lemma: substituting t for x in the node var x recovers the value of t.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem substVarSelf (x : String) (t : Expr) (v : String → Rat) :
    eval (subst x t (var x)) v = eval t v := by
  rw [substSound, evalVar, updateSelf]

/- Section 6: negation and absolute-value sanity (design.md section 60). -/

-- CEP:WHAT: The absolute value of an expression that evaluates non-negative evaluates to the expression itself.
-- CEP:WHY: design.md section 60's assumption-aware simplification needs the abs identities under explicit sign conditions; this is the non-negativity case carried as a hypothesis (the assumption-aware rule abs e to e under 0 ≤ eval e v).
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires 0 ≤ eval a v, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem absNonnegSound (a : Expr) (v : String → Rat) (h : 0 ≤ eval a v) :
    eval (abs a) v = eval a v := by
  rw [evalAbs, Rat.abs_of_nonneg h]

-- CEP:WHAT: The absolute value of a negation equals the absolute value of the operand.
-- CEP:WHY: The abs sign-duplication sanity identity |−a| = |a| at the AST level, part of the assumption-aware abs rules of design.md section 60.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem absNegSound (a : Expr) (v : String → Rat) :
    eval (abs (neg a)) v = eval (abs a) v := by
  rw [evalAbs, evalAbs, evalNeg, Rat.abs_neg]

-- CEP:WHAT: Double negation cancels under evaluation.
-- CEP:WHY: The negation sanity identity −(−a) = a at the AST level for the neg rules of design.md section 13.2.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem negNegSound (a : Expr) (v : String → Rat) :
    eval (neg (neg a)) v = eval a v := by
  rw [evalNeg, evalNeg, Rat.neg_neg]
