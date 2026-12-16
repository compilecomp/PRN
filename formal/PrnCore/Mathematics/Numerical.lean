/- CEP:FILE: formal/PrnCore/Mathematics/Numerical.lean
CEP:WHAT: The numerical-methods soundness certificate module of the PRN mathematical core over Rat: the bisection midpoint in increment form midPoint lo hi = lo + (hi - lo) / 2 with its two-sided containment theorem for ordered endpoints; the root-bracket predicate rootBracket (ordered endpoints carrying the sign change f a ≤ 0 ≤ f b) with the two bisection-step preservation theorems (the right half [m, b] keeps the sign change when f m ≤ 0, the left half [a, m] keeps it when 0 ≤ f m); the Bool-directed halving step bracketHalve and the oracle-driven n-step iterate bisectIter with the exact width theorem bisectIterWidth (the width after n halvings equals (b - a) / 2 ^ n, proved by Nat induction on n with Rat powers) and its at-most corollary bisectWidthBound; the nestedness theorems bracketHalveInvariant, bisectIterInvariant, and bisectIterNested (every iterate stays inside the original bracket [a, b]); and the quadrature-order theorem leftRiemannLeRightRiemann (for a grid lo ≤ m ≤ hi with f nondecreasing at the three grid points, the two-cell left-endpoint Riemann sum is bounded above by the right-endpoint Riemann sum).
CEP:WHY: design.md section 54 (Phase 4 numerical mathematics) lists root finding and numerical integration among the numerical capabilities to implement, section 15 requires numerical algorithms to expose stopping criteria and convergence status, and section 21 lists "bounds for selected numerical methods" and "error guarantees under declared assumptions" among the formalization targets; these theorems are exactly those bounds over exact rationals — bisection keeps its sign-change bracket invariant across every step, halves its bracket width geometrically — the width-decay identity behind arbitrary-precision bisection (the archimedean epsilon step is future Lean work) — nests every iterate inside the starting bracket, and orders its quadrature sums — so the README's "remaining numerical certificates are later Lean work" row acquires its first certificates.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: The containment, invariant, nestedness, and quadrature theorems require their ordering or monotonicity hypotheses, all stated explicitly (midPointMem needs lo ≤ hi; the step-preservation theorems need a valid rootBracket plus the sign of f at the midpoint; the nestedness theorems need a ≤ b; the quadrature theorem needs the grid order and the three monotonicity hypotheses); the width theorems carry no ordering hypothesis because the halving algebra is an unconditional identity. Every proof in this file is complete and kernel-checked; no unproven obligation and no compiler-bridge evaluation appear in it.
CEP:ASSUMES: Lean 4 core only (toolchain pinned as leanprover/lean4:v4.37.0); PrnCore.Mathematics.Interval supplies the rational doubling identity ratTwoMul used by the halving helpers. The bisection step and iterate are pure structural definitions over Rat and Nat with no rounding, so the width and nestedness certificates are exact rather than estimates.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI.
CEP:SECURITY: no untrusted input.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Mathematics/Numerical.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-REFINEMENT: none; standalone mathematical certificate over exact Rat; no Python/float refinement claimed (design.md section 22).
CEP:FV-AXIOMS: Lean logical foundation only (propext, Classical.choice, Quot.sound); no compiler-bridge axiom (verified by #print axioms).
-/

import PrnCore.Basic
import PrnCore.Mathematics.Interval

/- Section 1: halving arithmetic helpers (design.md section 54). -/

-- CEP:WHAT: Dividing a rational by one is the identity.
-- CEP:WHY: The zero case of the bisection width induction closes over 2 ^ 0 = 1; this is the division-by-one identity it needs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratDivOne (x : Rat) : x / 1 = x := by
  have h : x / 1 * 1 = x := Rat.div_mul_cancel (by decide)
  rwa [Rat.mul_one] at h

-- CEP:WHAT: The quotient of a nonnegative rational by a positive rational is nonnegative.
-- CEP:WHY: The midpoint containment and quadrature-order proofs need the nonnegativity of the half-width (hi - lo) / 2 of an ordered bracket; sibling modules (Distribution, Prior, Energy) carry their own tagged copies of this fact, and this is the Numerical-module copy.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratDivNonnegNumerical (a c : Rat) (ha : 0 ≤ a) (hc : 0 < c) : 0 ≤ a / c := by
  rw [Rat.div_def]
  exact Rat.mul_nonneg ha (Rat.le_of_lt (Rat.inv_pos.mpr hc))

-- CEP:WHAT: Two halves of a rational sum back to the whole: t / 2 + t / 2 = t.
-- CEP:WHY: The half-width computation of the right bisection half (b - midPoint a b = (b - a) / 2) subtracts one half from the whole and needs to recognize the result as the remaining half.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The divisor two is nonzero.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratHalfAddSelf (t : Rat) : t / 2 + t / 2 = t := by
  calc t / 2 + t / 2 = 2 * (t / 2) := (ratTwoMul (t / 2)).symm
    _ = t / 2 * 2 := Rat.mul_comm (2:Rat) (t / 2)
    _ = t := Rat.div_mul_cancel (by decide)

-- CEP:WHAT: Subtracting a half from the whole leaves the other half: t - t / 2 = t / 2.
-- CEP:WHY: The right bisection half bracket [m, b] has width b - (a + (b - a) / 2), which reduces to the half-width (b - a) / 2 through this identity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSubHalfSelf (t : Rat) : t - t / 2 = t / 2 := by
  refine Rat.add_left_cancel (a := t / 2) ?_
  calc t / 2 + (t - t / 2) = (t - t / 2) + t / 2 := Rat.add_comm (t / 2) (t - t / 2)
    _ = t := Rat.sub_add_cancel
    _ = t / 2 + t / 2 := (ratHalfAddSelf t).symm

-- CEP:WHAT: Subtracting a two-term sum distributes over the subtrahends: x - (y + z) = (x - y) - z.
-- CEP:WHY: The right bisection half-width computation subtracts the midpoint a + (b - a) / 2 from b and first pushes the subtraction past the sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSubAdd (x y z : Rat) : x - (y + z) = (x - y) - z := by
  rw [Rat.sub_eq_add_neg x (y + z), Rat.sub_eq_add_neg x y,
      Rat.sub_eq_add_neg (x + -y) z, Rat.neg_add, ← Rat.add_assoc]

-- CEP:WHAT: Adding a difference to its own minuend cancels: a + (b - a) = b.
-- CEP:WHY: The upper containment of the bisection midpoint closes with lo + (hi - lo) = hi; this is that cancellation identity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratAddSubCancelLeft (a b : Rat) : a + (b - a) = b := by
  rw [Rat.sub_eq_add_neg, ← Rat.add_assoc, Rat.add_comm a b, Rat.add_assoc,
      Rat.add_neg_cancel, Rat.add_zero]

-- CEP:WHAT: Halving a nonnegative rational never exceeds the whole: 0 ≤ t → t / 2 ≤ t.
-- CEP:WHY: The upper containment of the bisection midpoint compares lo + (hi - lo) / 2 against lo + (hi - lo) through this half-versus-whole bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires 0 ≤ t, stated as an explicit hypothesis; for negative t the halved value exceeds the whole.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratHalfLeSelf (t : Rat) (h : 0 ≤ t) : t / 2 ≤ t := by
  have h2 : (2:Rat) ≠ 0 := by decide
  have hle : t ≤ t * 2 := by
    calc t = t + 0 := (Rat.add_zero t).symm
      _ ≤ t + t := (Rat.add_le_add_left (a := (0:Rat)) (b := t) (c := t)).mpr h
      _ = 2 * t := (ratTwoMul t).symm
      _ = t * 2 := Rat.mul_comm (2:Rat) t
  refine Rat.le_of_mul_le_mul_right (c := (2:Rat)) ?_ (by decide)
  calc t / 2 * 2 = t := Rat.div_mul_cancel h2
    _ ≤ t * 2 := hle

-- CEP:WHAT: Halving a quotient twice divides by the doubled divisor: x / d / 2 = x / (d * 2).
-- CEP:WHY: The bisection width induction passes from the n-step width (b - a) / 2 ^ n to the (n + 1)-step width through exactly this divisor-doubling identity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratDivDiv (x d : Rat) : x / d / 2 = x / (d * 2) := by
  show x * d⁻¹ * 2⁻¹ = x * (d * 2)⁻¹
  rw [Rat.inv_mul_rev d (2:Rat), Rat.mul_assoc, Rat.mul_comm d⁻¹ (2:Rat)⁻¹]

/- Section 2: the bisection midpoint and its containment (design.md sections 15 and 54). -/

-- CEP:WHAT: The bisection midpoint of a bracket in increment form: lo + (hi - lo) / 2.
-- CEP:WHY: The bisection iteration of design.md section 54's root finding evaluates its next candidate at the bracket midpoint; the increment form (rather than the average (lo + hi) / 2 of Interval's midOf) is the form whose halving arithmetic the width certificates in Section 4 consume.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The divisor two is nonzero.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; midPointMem below.
def midPoint (lo hi : Rat) : Rat :=
  lo + (hi - lo) / 2

-- CEP:WHAT: THE midpoint containment theorem: for an ordered bracket lo ≤ hi, the bisection midpoint lies inside the bracket, lo ≤ midPoint lo hi ≤ hi.
-- CEP:WHY: design.md section 15 requires numerical algorithms to keep their working state consistent, and the bisection invariant is that the next candidate point stays inside the current bracket; this two-sided bound is that invariant for one step, proved by the nonnegativity of the half-increment for the lower bound and the half-versus-whole bound for the upper bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires lo ≤ hi, stated as an explicit hypothesis; for an inverted bracket the statement is false.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem midPointMem (lo hi : Rat) (h : lo ≤ hi) :
    lo ≤ midPoint lo hi ∧ midPoint lo hi ≤ hi := by
  have hsub : (0:Rat) ≤ hi - lo := (Rat.le_iff_sub_nonneg lo hi).mp h
  have hhalf : (0:Rat) ≤ (hi - lo) / 2 := ratDivNonnegNumerical (hi - lo) (2:Rat) hsub (by decide)
  refine ⟨?_, ?_⟩
  · calc lo = lo + 0 := (Rat.add_zero lo).symm
      _ ≤ midPoint lo hi :=
        (Rat.add_le_add_left (a := (0:Rat)) (b := (hi - lo) / 2) (c := lo)).mpr hhalf
  · have hle : (hi - lo) / 2 ≤ hi - lo := ratHalfLeSelf (hi - lo) hsub
    calc midPoint lo hi = lo + (hi - lo) / 2 := rfl
      _ ≤ lo + (hi - lo) :=
        (Rat.add_le_add_left (a := (hi - lo) / 2) (b := hi - lo) (c := lo)).mpr hle
      _ = hi := ratAddSubCancelLeft lo hi

/- Section 3: root brackets and the bisection step certificate (design.md sections 15 and 54). -/

-- CEP:WHAT: A root bracket of a function on a pair of rationals: ordered endpoints carrying a sign change, a ≤ b ∧ f a ≤ 0 ∧ 0 ≤ f b.
-- CEP:WHY: The bisection method of design.md section 54 root finding iterates on a bracket in which the function changes sign; this predicate is the invariant the iteration must preserve, stated as a definition so both step theorems below and future termination work share it.
-- CEP:STATUS: complete
-- CEP:FAILURE: A pair with f a > 0 or f b < 0 is not a root bracket; the predicate makes the sign condition explicit instead of hiding it.
-- CEP:ASSUMES: The function f is a hypothesis-level function Rat → Rat; no continuity is required for the step certificate.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def rootBracket (f : Rat → Rat) (a b : Rat) : Prop :=
  a ≤ b ∧ f a ≤ 0 ∧ 0 ≤ f b

-- CEP:WHAT: THE right-half bisection step certificate: if [a, b] is a root bracket of f and the midpoint has nonpositive value, then the right half bracket [midPoint a b, b] is again a root bracket of f.
-- CEP:WHY: design.md section 54's root finding halves the bracket toward the side that still carries the sign change; when f is nonpositive at the midpoint, the sign change lives in the right half, and this theorem certifies that the iteration's choice keeps the invariant (the geometric content is the midpoint ordering a ≤ m ≤ b supplied by midPointMem, plus the sign inheritance).
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the sign f (midPoint a b) ≤ 0 of the midpoint, stated as an explicit hypothesis; with the midpoint positive the right half carries no sign change.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bisectStepRight (f : Rat → Rat) (a b : Rat) (h : rootBracket f a b)
    (hm : f (midPoint a b) ≤ 0) : rootBracket f (midPoint a b) b :=
  ⟨(midPointMem a b h.1).2, hm, h.2.2⟩

-- CEP:WHAT: THE left-half bisection step certificate: if [a, b] is a root bracket of f and the midpoint has nonnegative value, then the left half bracket [a, midPoint a b] is again a root bracket of f.
-- CEP:WHY: The symmetric bisection choice of design.md section 54 root finding: when f is nonnegative at the midpoint, the sign change lives in the left half, and this theorem certifies the invariant is kept (the geometric content is again the midpoint ordering supplied by midPointMem, plus the sign inheritance).
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the sign 0 ≤ f (midPoint a b) of the midpoint, stated as an explicit hypothesis; with the midpoint negative the left half carries no sign change.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bisectStepLeft (f : Rat → Rat) (a b : Rat) (h : rootBracket f a b)
    (hm : 0 ≤ f (midPoint a b)) : rootBracket f a (midPoint a b) :=
  ⟨(midPointMem a b h.1).1, h.2.1, hm⟩

/- Section 4: the halving step, the iterate, and the width and nestedness certificates (design.md sections 15 and 54). -/

-- CEP:WHAT: The width of the left bisection half: midPoint a b - a = (b - a) / 2.
-- CEP:WHY: Both halves of a bracket after one bisection step have width exactly half of the original width; this is the left-half identity used by the halving-step width theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem midSubLeft (a b : Rat) : midPoint a b - a = (b - a) / 2 := by
  show a + (b - a) / 2 - a = (b - a) / 2
  rw [Rat.add_comm a ((b - a) / 2), Rat.add_sub_cancel]

-- CEP:WHAT: The width of the right bisection half: b - midPoint a b = (b - a) / 2.
-- CEP:WHY: The right-half identity used by the halving-step width theorem; it subtracts the midpoint sum through the distribution helper and recognizes the remaining half.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bSubMid (a b : Rat) : b - midPoint a b = (b - a) / 2 := by
  show b - (a + (b - a) / 2) = (b - a) / 2
  rw [ratSubAdd b a ((b - a) / 2)]
  exact ratSubHalfSelf (b - a)

-- CEP:WHAT: The Bool-directed halving step of bisection: goRight selects the right half [midPoint a b, b], its negation the left half [a, midPoint a b].
-- CEP:WHY: The bisection iteration of design.md section 54 is a sequence of such choices driven by the sign of f at the midpoint; isolating the geometric step from the sign oracle lets the width and nestedness certificates quantify over every possible choice sequence.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The choice is a pure Bool; no function evaluation happens inside the step.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; bracketHalveWidth and bracketHalveInvariant below.
def bracketHalve : Bool → Rat → Rat → Rat × Rat
  | true, a, b => (midPoint a b, b)
  | false, a, b => (a, midPoint a b)

-- CEP:WHAT: THE halving-step width theorem: whichever half bracketHalve returns, its width is exactly half the input width, (bracketHalve goRight a b).2 - (bracketHalve goRight a b).1 = (b - a) / 2.
-- CEP:WHY: The one-step instance of the geometric width decay of bisection; it is the induction step engine of the iterate width theorem and holds unconditionally because the two half-width identities are pure algebra.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bracketHalveWidth (goRight : Bool) (a b : Rat) :
    (bracketHalve goRight a b).2 - (bracketHalve goRight a b).1 = (b - a) / 2 := by
  cases goRight with
  | true => exact bSubMid a b
  | false => exact midSubLeft a b

-- CEP:WHAT: The n-step bisection iterate: bisectIter choice n a b applies the halving step n times to the starting bracket, with the Bool oracle choice picking the half at each step index.
-- CEP:WHY: The iterate turns the informal "after n halvings" of design.md section 54 into a structurally recursive function over Nat; the oracle is an explicit parameter so the certificates below hold for every possible choice sequence the sign logic could produce.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Structural recursion on the step count only; the oracle is a pure function and no evaluation occurs in the definition.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; bisectIterWidth, bisectWidthBound, and bisectIterNested below.
def bisectIter (choice : Nat → Bool) : Nat → Rat → Rat → Rat × Rat
  | 0, a, b => (a, b)
  | n + 1, a, b =>
    bracketHalve (choice n) (bisectIter choice n a b).1 (bisectIter choice n a b).2

-- CEP:WHAT: THE bisection width theorem: after n halvings of the bracket [a, b], the iterate's width equals the initial width divided by 2 to the n, (bisectIter choice n a b).2 - (bisectIter choice n a b).1 = (b - a) / 2 ^ n.
-- CEP:WHY: design.md section 15 requires convergence status and error information from numerical algorithms, and bisection's error bound is exactly the geometric width decay w / 2^n; this is the exact identity form of that bound (stronger than the at-most form), proved by Nat induction on n with Rat powers — the induction step chains the halving-step width identity with the divisor-doubling identity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Holds for every choice oracle; no ordering of a and b is required because the halving algebra is an unconditional identity.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bisectIterWidth (choice : Nat → Bool) (n : Nat) (a b : Rat) :
    (bisectIter choice n a b).2 - (bisectIter choice n a b).1 = (b - a) / 2 ^ n := by
  induction n with
  | zero =>
    show b - a = (b - a) / 2 ^ 0
    rw [Rat.pow_zero, ratDivOne]
  | succ n ih =>
    show (bracketHalve (choice n) (bisectIter choice n a b).1 (bisectIter choice n a b).2).2
        - (bracketHalve (choice n) (bisectIter choice n a b).1 (bisectIter choice n a b).2).1
        = (b - a) / 2 ^ (n + 1)
    rw [bracketHalveWidth (choice n) (bisectIter choice n a b).1 (bisectIter choice n a b).2,
        ih, Rat.pow_succ]
    exact ratDivDiv (b - a) (2 ^ n)

-- CEP:WHAT: THE bisection width bound: after n halvings of the bracket [a, b], the iterate's width is at most the initial width divided by 2 to the n.
-- CEP:WHY: The at-most phrasing of the width decay that design.md section 15's stopping-criterion requirement consumes: to reach width ε it suffices to take n with (b - a) / 2 ^ n ≤ ε; the corollary reads off the exact identity of bisectIterWidth.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Holds for every choice oracle.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bisectWidthBound (choice : Nat → Bool) (n : Nat) (a b : Rat) :
    (bisectIter choice n a b).2 - (bisectIter choice n a b).1 ≤ (b - a) / 2 ^ n := by
  rw [bisectIterWidth]
  exact Rat.le_refl

-- CEP:WHAT: The one-step nesting invariant of the halving step: for p ≤ q the returned bracket is ordered and nested, p ≤ (bracketHalve goRight p q).1 ≤ (bracketHalve goRight p q).2 ≤ q.
-- CEP:WHY: The local statement that one bisection step cannot escape the current bracket; it is the induction-step engine of the iterate nestedness theorem, with the interior ordering supplied by the midpoint containment.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires p ≤ q, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bracketHalveInvariant (goRight : Bool) (p q : Rat) (hpq : p ≤ q) :
    p ≤ (bracketHalve goRight p q).1 ∧ (bracketHalve goRight p q).1 ≤ (bracketHalve goRight p q).2
      ∧ (bracketHalve goRight p q).2 ≤ q := by
  cases goRight with
  | true =>
    exact ⟨(midPointMem p q hpq).1, (midPointMem p q hpq).2, Rat.le_refl⟩
  | false =>
    exact ⟨Rat.le_refl, (midPointMem p q hpq).1, (midPointMem p q hpq).2⟩

-- CEP:WHAT: THE iterate nesting invariant: for an ordered start bracket a ≤ b, every n-step bisection iterate is an ordered bracket inside the original, a ≤ (bisectIter choice n a b).1 ≤ (bisectIter choice n a b).2 ≤ b.
-- CEP:WHY: design.md section 15 requires numerical algorithms to keep their working state consistent; for bisection the invariant is that no iterate ever leaves the starting bracket, and this is that invariant for every step count and every choice sequence, proved by Nat induction chaining the one-step nesting invariant.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a ≤ b, stated as an explicit hypothesis; for an inverted start bracket the ordering claim is false.
-- CEP:ASSUMES: Holds for every choice oracle.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bisectIterInvariant (choice : Nat → Bool) (n : Nat) (a b : Rat) (h : a ≤ b) :
    a ≤ (bisectIter choice n a b).1 ∧ (bisectIter choice n a b).1 ≤ (bisectIter choice n a b).2
      ∧ (bisectIter choice n a b).2 ≤ b := by
  induction n with
  | zero =>
    show a ≤ a ∧ a ≤ b ∧ b ≤ b
    exact ⟨Rat.le_refl, h, Rat.le_refl⟩
  | succ n ih =>
    show a ≤ (bracketHalve (choice n) (bisectIter choice n a b).1 (bisectIter choice n a b).2).1
        ∧ (bracketHalve (choice n) (bisectIter choice n a b).1 (bisectIter choice n a b).2).1
            ≤ (bracketHalve (choice n) (bisectIter choice n a b).1 (bisectIter choice n a b).2).2
        ∧ (bracketHalve (choice n) (bisectIter choice n a b).1 (bisectIter choice n a b).2).2 ≤ b
    have step := bracketHalveInvariant (choice n) (bisectIter choice n a b).1
      (bisectIter choice n a b).2 ih.2.1
    exact ⟨Rat.le_trans ih.1 step.1, step.2.1, Rat.le_trans step.2.2 ih.2.2⟩

-- CEP:WHAT: THE iterate nestedness certificate: for an ordered start bracket a ≤ b, every n-step bisection iterate stays inside the original bracket, a ≤ (bisectIter choice n a b).1 and (bisectIter choice n a b).2 ≤ b.
-- CEP:WHY: The two-sided "never outside [a, b]" phrasing of the nesting invariant — the numerical-soundness guarantee that the bisection candidates always remain in the problem's declared domain, read off from the full invariant.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a ≤ b, stated as an explicit hypothesis.
-- CEP:ASSUMES: Holds for every choice oracle.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bisectIterNested (choice : Nat → Bool) (n : Nat) (a b : Rat) (h : a ≤ b) :
    a ≤ (bisectIter choice n a b).1 ∧ (bisectIter choice n a b).2 ≤ b :=
  ⟨(bisectIterInvariant choice n a b h).1, (bisectIterInvariant choice n a b h).2.2⟩

/- Section 5: the quadrature-order certificate (design.md sections 15, 21, and 54). -/

-- CEP:WHAT: The two-cell left-endpoint Riemann sum on the grid lo, m, hi with the true cell widths: (m - lo) * f lo + (hi - m) * f m.
-- CEP:WHY: design.md section 54 lists numerical integration and its rule family includes the left-endpoint rule; the two cells [lo, m] and [m, hi] have the widths m - lo and hi - m, and the width-weighted sum of the left cell endpoints f lo and f m is the left rule's value on that grid for every intermediate m.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The grid is lo, m, hi with m between the endpoints; the sum definition itself is unconditional, using the true cell widths m - lo and hi - m rather than a common width, so no midpoint condition is built into the definition.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; leftRiemannLeRightRiemann below.
def leftRiemannSum (f : Rat → Rat) (lo m hi : Rat) : Rat :=
  (m - lo) * f lo + (hi - m) * f m

-- CEP:WHAT: The two-cell right-endpoint Riemann sum on the grid lo, m, hi with the true cell widths: (m - lo) * f m + (hi - m) * f hi.
-- CEP:WHY: The right-endpoint rule's value on the same grid: the cell widths m - lo and hi - m weight the right cell endpoints f m and f hi; the order certificate compares the two.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The grid is lo, m, hi with m between the endpoints; the sum definition itself is unconditional, using the same true cell widths m - lo and hi - m as the left rule.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; leftRiemannLeRightRiemann below.
def rightRiemannSum (f : Rat → Rat) (lo m hi : Rat) : Rat :=
  (m - lo) * f m + (hi - m) * f hi

-- CEP:WHAT: THE quadrature-order certificate: for a grid lo ≤ m ≤ hi and a function nondecreasing at the three grid points (f lo ≤ f m ≤ f hi), the left-endpoint Riemann sum is bounded above by the right-endpoint Riemann sum.
-- CEP:WHY: design.md section 21 lists "error guarantees under declared assumptions" as a formalization target and section 54 lists numerical integration; for monotone integrands the left rule underestimates and the right rule overestimates, so their order is the first quadrature error guarantee — proved by chaining the grid order lo ≤ m ≤ hi to the nonnegativity of the two true cell widths m - lo and hi - m, scaling each monotone link f lo ≤ f m and f m ≤ f hi by its own nonnegative cell width, and closing the two scaled inequalities by order transitivity.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the grid order and both monotonicity hypotheses, stated as explicit hypotheses; without them the order of the two sums is not determined.
-- CEP:ASSUMES: The function is nondecreasing only at the three grid points; no global monotonicity or continuity is required.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem leftRiemannLeRightRiemann (f : Rat → Rat) (lo m hi : Rat)
    (hlm : lo ≤ m) (hmh : m ≤ hi) (hflm : f lo ≤ f m) (hfmh : f m ≤ f hi) :
    leftRiemannSum f lo m hi ≤ rightRiemannSum f lo m hi := by
  have hwlm : (0:Rat) ≤ m - lo := (Rat.le_iff_sub_nonneg lo m).mp hlm
  have hwmh : (0:Rat) ≤ hi - m := (Rat.le_iff_sub_nonneg m hi).mp hmh
  have hleftcell : (m - lo) * f lo ≤ (m - lo) * f m :=
    Rat.mul_le_mul_of_nonneg_left hflm hwlm
  have hrightcell : (hi - m) * f m ≤ (hi - m) * f hi :=
    Rat.mul_le_mul_of_nonneg_left hfmh hwmh
  have hfirst : (m - lo) * f lo + (hi - m) * f m ≤ (m - lo) * f m + (hi - m) * f m :=
    (Rat.add_le_add_right (a := (m - lo) * f lo) (b := (m - lo) * f m)
      (c := (hi - m) * f m)).mpr hleftcell
  have hsecond : (m - lo) * f m + (hi - m) * f m ≤ (m - lo) * f m + (hi - m) * f hi :=
    (Rat.add_le_add_left (a := (hi - m) * f m) (b := (hi - m) * f hi)
      (c := (m - lo) * f m)).mpr hrightcell
  exact Rat.le_trans hfirst hsecond
