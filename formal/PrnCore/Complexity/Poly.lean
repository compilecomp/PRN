/- CEP:FILE: formal/PrnCore/Complexity/Poly.lean
CEP:WHAT: The polynomial-bound machinery of the P versus NP campaign (plan.md sections 3.1 and 7.2): the polynomial bound convention fixed here as the c times (n plus one) to the k form over the natural numbers (the formulation plan.md section 3.1 permits), with the domination, closure, and monotonicity laws the complexity layer consumes: the power-monotonicity helper, the constant and identity bounds, the pointwise domination law, and the closure laws under pointwise addition, multiplication, successor, and maximum, plus the fixed-power bound.
CEP:WHY: plan.md section 3.1 fixes the polynomial-bound convention precisely as c times (n plus one) to the k with constants and exponents explicitly quantified and requires the convention to handle small input lengths without accidental edge-case gaps (the plus one exists exactly so that the length-zero input keeps the bound positive), and section 7.2 requires natural-number polynomial bounds with asymptotic and explicit domination lemmas; isolating the convention and its laws in one machine-checked module means every later class definition (DTIME, NTIME, P, NP) inherits the same bound discipline with no silent convention change.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); no Mathlib and no other PrnCore module. All bounds are natural-number functions, so no positivity hypothesis is ever needed; the (n plus one) base makes every bound non-degenerate at n equal zero exactly as plan.md section 3.1 demands.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/Poly.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/Poly.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; only Lean's own logical foundation through core lemmas.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

/- Section 1: the explicit polynomial bound convention (plan.md section 3.1). -/

-- CEP:WHAT: The polynomial bound predicate: f is polynomially bounded when there exist constants c and k such that f n is at most c times (n plus one) to the k for every n.
-- CEP:WHY: plan.md section 3.1 requires a precise polynomial-bound convention handling small input lengths without accidental edge-case gaps and permits the c times (n plus one) to the k formulation (constants and exponents explicitly quantified, the plus one protecting the length-zero input), and this module fixes that permitted form as the campaign's convention; making it a named predicate means the class definitions of the complexity layer state the bound once, identically, and any later convention change is a single-point edit that fails loudly everywhere it is used.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: natural-number-valued functions only.
-- CEP:COST: constant per membership check.
-- CEP:EVIDENCE: the closure theorems of this module.
-- CEP:SECURITY: no untrusted input.
def cmpPolyBound (f : Nat → Nat) : Prop :=
  ∃ c k : Nat, ∀ n : Nat, f n ≤ c * (n + 1) ^ k

-- CEP:WHAT: The power monotonicity helper: for a base of at least one, a larger exponent gives a larger power.
-- CEP:WHY: The addition closure law folds two exponents into their maximum, and the successor closure law bounds the added unit by any power of the base; the helper is the structural induction on the exponent, proved once here over the (n plus one) base that every later use shares.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: one at most b, as every use of the (n plus one) base satisfies.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorems cmpPolyBoundAdd and cmpPolyBoundSucc.
-- CEP:SECURITY: no untrusted input.
theorem cmpPowMono (b k1 k2 : Nat) (hb : 1 ≤ b) (h : k1 ≤ k2) : b ^ k1 ≤ b ^ k2 := by
  induction k2 generalizing k1 with
  | zero =>
      have hk1 : k1 = 0 := Nat.le_zero.mp h
      rw [hk1]
      exact Nat.le_refl _
  | succ k2 ih =>
      rcases Nat.lt_or_ge k1 (k2 + 1) with hlt | hge
      · have hle : k1 ≤ k2 := Nat.lt_succ_iff.mp hlt
        have hstep : b ^ k2 ≤ b ^ (k2 + 1) := by
          rw [Nat.pow_succ]
          calc b ^ k2 = b ^ k2 * 1 := (Nat.mul_one _).symm
            _ ≤ b ^ k2 * b := Nat.mul_le_mul_left _ hb
        exact Nat.le_trans (ih k1 hle) hstep
      · have hk1 : k1 = k2 + 1 := Nat.le_antisymm h hge
        rw [hk1]
        exact Nat.le_refl _

/- Section 2: the base bounds and the domination law. -/

-- CEP:WHAT: Every constant function is polynomially bounded.
-- CEP:WHY: Constant running times (fixed machines over empty input regions) appear as the degenerate members of the time classes; the witness constants are the value itself with exponent zero.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPolyBoundConst (v : Nat) : cmpPolyBound (fun _ : Nat => v) := by
  refine ⟨v, 0, ?_⟩
  intro n
  rw [Nat.pow_zero, Nat.mul_one]
  exact Nat.le_refl v

-- CEP:WHAT: The identity function is polynomially bounded.
-- CEP:WHY: The linear bound is the base case of every running-time analysis, and plan.md section 3.1's c times (n plus one) to the k form covers it with c equal one and k equal one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPolyBoundId : cmpPolyBound (fun n : Nat => n) := by
  refine ⟨1, 1, fun n => ?_⟩
  show n ≤ 1 * (n + 1) ^ 1
  rw [Nat.one_mul, Nat.pow_one]
  exact Nat.le_succ n

-- CEP:WHAT: Pointwise domination: a function below a polynomially bounded function is polynomially bounded.
-- CEP:WHY: This is the explicit domination lemma of plan.md section 7.2: any concrete running-time analysis that bounds its count by an already-qualified polynomial inherits the qualification with no repeated constant search, and a weakened or strengthened bound never silently changes the class membership.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the pointwise order holds for every n.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPolyBoundMono (f g : Nat → Nat) (hf : cmpPolyBound f)
    (h : ∀ n, g n ≤ f n) : cmpPolyBound g := by
  obtain ⟨c, k, hbound⟩ := hf
  exact ⟨c, k, fun n => Nat.le_trans (h n) (hbound n)⟩

/- Section 3: the closure laws. -/

-- CEP:WHAT: Closure under pointwise addition: the sum of two polynomially bounded functions is polynomially bounded.
-- CEP:WHY: Sequential compositions of bounded computations add their bounds (the verifier characterization of plan.md section 3.3 and the reduction composition of section 4.1 both consume this law); the witness takes the summed constant and the maximum exponent.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpPowMono of this module for folding the two exponents into the maximum.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPolyBoundAdd (f g : Nat → Nat) (hf : cmpPolyBound f) (hg : cmpPolyBound g) :
    cmpPolyBound (fun n => f n + g n) := by
  obtain ⟨c1, k1, h1⟩ := hf
  obtain ⟨c2, k2, h2⟩ := hg
  refine ⟨c1 + c2, max k1 k2, fun n => ?_⟩
  show f n + g n ≤ (c1 + c2) * (n + 1) ^ max k1 k2
  have hp1 : (n + 1) ^ k1 ≤ (n + 1) ^ max k1 k2 :=
    cmpPowMono (n + 1) k1 (max k1 k2) (by omega) (Nat.le_max_left k1 k2)
  have hp2 : (n + 1) ^ k2 ≤ (n + 1) ^ max k1 k2 :=
    cmpPowMono (n + 1) k2 (max k1 k2) (by omega) (Nat.le_max_right k1 k2)
  have hleft := Nat.le_trans (h1 n) (Nat.mul_le_mul_left c1 hp1)
  have hright := Nat.le_trans (h2 n) (Nat.mul_le_mul_left c2 hp2)
  have hsum : f n + g n ≤ c1 * (n + 1) ^ max k1 k2 + c2 * (n + 1) ^ max k1 k2 :=
    Nat.add_le_add hleft hright
  rw [Nat.add_mul]
  exact hsum

-- CEP:WHAT: The quadruple product rearrangement law: the product of two grouped products regroups the inner factors pairwise.
-- CEP:WHY: The multiplication closure proof needs exactly this regrouping (the two witness constants pair with each other and the two power factors pair with each other); isolating the law over abstract names keeps the main proof one application and the law auditable on its own.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: the commutativity and left-commutativity laws of natural multiplication in Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: theorem cmpPolyBoundMul.
-- CEP:SECURITY: no untrusted input.
theorem cmpNatMulQuad (a b c d : Nat) : a * b * (c * d) = a * c * (b * d) := by
  simp [Nat.mul_comm, Nat.mul_left_comm]

-- CEP:WHAT: Closure under pointwise multiplication: the product of two polynomially bounded functions is polynomially bounded.
-- CEP:WHY: Branch-sequencing and multi-pass constructions multiply their bounds, and the (n plus one) convention keeps the product closed with the summed exponent; the proof rearranges the two witnesses into one multiplied constant and one summed exponent.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Nat.pow_add and the associativity and commutativity laws of natural multiplication in Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPolyBoundMul (f g : Nat → Nat) (hf : cmpPolyBound f) (hg : cmpPolyBound g) :
    cmpPolyBound (fun n => f n * g n) := by
  obtain ⟨c1, k1, h1⟩ := hf
  obtain ⟨c2, k2, h2⟩ := hg
  refine ⟨c1 * c2, k1 + k2, fun n => ?_⟩
  have hboth := Nat.mul_le_mul (h1 n) (h2 n)
  calc f n * g n ≤ c1 * (n + 1) ^ k1 * (c2 * (n + 1) ^ k2) := hboth
    _ = c1 * c2 * ((n + 1) ^ k1 * (n + 1) ^ k2) :=
        cmpNatMulQuad c1 ((n + 1) ^ k1) c2 ((n + 1) ^ k2)
    _ = c1 * c2 * (n + 1) ^ (k1 + k2) := by rw [Nat.pow_add]

-- CEP:WHAT: Closure under pointwise successor: one plus a polynomially bounded function is polynomially bounded.
-- CEP:WHY: Bookkeeping steps that add one bounded transition (the encoding separators of the pair encodings, the extra verification pass) must not silently break a polynomial bound; the witness constant absorbs the one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: one at most (n plus one) to the k for every k, which the successor witness uses with the original exponent.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPolyBoundSucc (f : Nat → Nat) (hf : cmpPolyBound f) :
    cmpPolyBound (fun n => f n + 1) := by
  obtain ⟨c, k, h⟩ := hf
  refine ⟨c + 1, k, fun n => ?_⟩
  show f n + 1 ≤ (c + 1) * (n + 1) ^ k
  have hp : 1 ≤ (n + 1) ^ k := by
    rcases Nat.eq_zero_or_pos k with hk0 | hkpos
    · rw [hk0, Nat.pow_zero]
      exact Nat.le_refl 1
    · exact cmpPowMono (n + 1) 0 k (by omega) (Nat.zero_le k)
  have h1 : (n + 1) ^ k ≤ (c + 1) * (n + 1) ^ k := by
    calc (n + 1) ^ k = 1 * (n + 1) ^ k := (Nat.one_mul _).symm
      _ ≤ (c + 1) * (n + 1) ^ k := Nat.mul_le_mul (by omega) (Nat.le_refl _)
  have h2 : f n ≤ c * (n + 1) ^ k := h n
  have h3 : c * (n + 1) ^ k + 1 ≤ c * (n + 1) ^ k + (n + 1) ^ k :=
    Nat.add_le_add_left hp (c * (n + 1) ^ k)
  have h4 : c * (n + 1) ^ k + (n + 1) ^ k = (c + 1) * (n + 1) ^ k := by
    rw [Nat.add_mul, Nat.one_mul]
  omega

-- CEP:WHAT: Closure under the pointwise maximum: the pointwise maximum of two polynomially bounded functions is polynomially bounded.
-- CEP:WHY: Worst-case analyses take the maximum of bounded phases (the verifier's two passes, a reduction's map and check); the law keeps the maximum inside the class, derived from the addition closure through the pointwise bound of a maximum by the sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpPolyBoundAdd and cmpPolyBoundMono of this module.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPolyBoundMax (f g : Nat → Nat) (hf : cmpPolyBound f) (hg : cmpPolyBound g) :
    cmpPolyBound (fun n => max (f n) (g n)) := by
  have hsplit : ∀ n, max (f n) (g n) ≤ f n + g n := fun n => by
    rcases Nat.le_total (f n) (g n) with hle | hle
    · rw [Nat.max_eq_right hle]
      omega
    · rw [Nat.max_eq_left hle]
      omega
  exact cmpPolyBoundMono (fun n => f n + g n) (fun n => max (f n) (g n))
    (cmpPolyBoundAdd f g hf hg) hsplit

-- CEP:WHAT: Every fixed power of (n plus one) is polynomially bounded.
-- CEP:WHY: The exponentiation bounds appear when an analysis squares or cubes the input-size bound (the tableau constructions of the later Cook-Levin wave); the unit constant witnesses the bound by equality.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpPolyBoundPow (k : Nat) : cmpPolyBound (fun n : Nat => (n + 1) ^ k) := by
  refine ⟨1, k, fun n => ?_⟩
  show (n + 1) ^ k ≤ 1 * (n + 1) ^ k
  rw [Nat.one_mul]
  exact Nat.le_refl _
