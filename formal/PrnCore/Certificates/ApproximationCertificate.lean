/- CEP:FILE: formal/PrnCore/Certificates/ApproximationCertificate.lean
CEP:WHAT: The approximation-assurance layer of design.md section 70: the three-way classification as a type-level distinction (the CertifiedBound record, constructible only with a proof term that the total variation over its support is at most its bound; the MeasuredEstimate record with value, variance, and measurement conditions; the Unguaranteed record; and the CertificateStatus inductive that keeps the three apart), the computable grid-distance theorems (total variation at most half the L1 cell error sum under equal normalization, the per-cell error bound form, and the triangle inequality), and the composition of two certified bounds into the sum bound as a certified record.
CEP:WHY: design.md section 70.4 requires the Lean formalization to cover, on finite discrete distributions, the three-way classification as a type-level distinction where a certified record can only be constructed with a proof term, the total-variation bound from cell errors (at most half the L1 cell error sum), and the composition of certified bounds preserving certification with the sum bound; these are the formal backing of the Python certificate subsystem (prn_core/certificates) that every other subsystem consumes per design.md section 70.5.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: The TV bound and the per-cell bound require equal normalization of the two mass lists, stated as an explicit hypothesis; nothing is claimed for unnormalized masses. No target was dropped or weakened.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.Probability.Distribution (which re-exports PrnCore.Basic and its rational helpers). Support lists are finite lists of natural numbers; masses outside the support list are unconstrained.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Certificates/ApproximationCertificate.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Certificates/ApproximationCertificate.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Probability.Distribution

/- Section 1: rational helpers. -/

-- CEP:WHAT: The positive part of a rational: the number itself if non-negative, zero otherwise.
-- CEP:WHY: The total variation between two grid distributions is the sum of positive parts of the cell differences; this is its pointwise building block.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def ratMax0 (r : Rat) : Rat :=
  if 0 ≤ r then r else 0

-- CEP:WHAT: The positive part of a non-negative rational is the rational itself.
-- CEP:WHY: Pointwise reduction of the positive part on the non-negative branch.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMax0Self (r : Rat) (h : 0 ≤ r) : ratMax0 r = r := by
  unfold ratMax0
  split
  · rfl
  · rename_i h'; exact absurd h h'

-- CEP:WHAT: The positive part of a negative rational is zero.
-- CEP:WHY: Pointwise reduction of the positive part on the negative branch.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMax0Zero (r : Rat) (h : ¬ 0 ≤ r) : ratMax0 r = 0 := by
  unfold ratMax0
  split
  · rename_i h'; exact absurd h' h
  · rfl

-- CEP:WHAT: The positive part of a non-positive rational is zero (including the zero edge).
-- CEP:WHY: The triangle and cell-error bounds reduce positive parts of non-positive differences to zero; the zero edge needs the nonnegativity antisymmetry.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.nonneg_antisymm and Rat.le_antisymm of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMax0Nonpos (r : Rat) (h : r ≤ 0) : ratMax0 r = 0 := by
  by_cases hr : 0 ≤ r
  · have hzero : r = 0 := Rat.le_antisymm (a := r) (b := 0) h hr
    subst hzero
    exact certMax0Self 0 Rat.le_refl
  · exact certMax0Zero r hr

-- CEP:WHAT: The positive part is non-negative.
-- CEP:WHY: The sum of positive parts inherits non-negativity; the triangle proof closes its degenerate case with it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratZeroLtOne from PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMax0Nonneg (r : Rat) : 0 ≤ ratMax0 r := by
  unfold ratMax0
  split
  · rename_i h; exact h
  · exact Rat.le_refl

-- CEP:WHAT: The positive part is monotone.
-- CEP:WHY: The triangle inequality transports order through the positive parts of the cell differences.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMax0Mono (a b : Rat) (h : a ≤ b) : ratMax0 a ≤ ratMax0 b := by
  by_cases ha : 0 ≤ a
  · by_cases hb : 0 ≤ b
    · rw [certMax0Self a ha, certMax0Self b hb]
      exact h
    · exact absurd (Rat.le_trans ha h) hb
  · by_cases hb : 0 ≤ b
    · rw [certMax0Zero a ha, certMax0Self b hb]
      exact hb
    · rw [certMax0Zero a ha, certMax0Zero b hb]
      exact Rat.le_refl

-- CEP:WHAT: Adding a non-negative to the right is above the addend.
-- CEP:WHY: The triangle cases finish by placing one positive part below the two-term sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certLeAddNonneg (x y : Rat) (hy : 0 ≤ y) : x ≤ x + y := by
  have h3 : x + 0 ≤ x + y :=
    (Rat.add_le_add_left (a := 0) (b := y) (c := x)).mpr hy
  rw [Rat.add_zero] at h3
  exact h3

-- CEP:WHAT: Adding a non-negative to the left is above the addend.
-- CEP:WHY: The mirrored triangle case finishes with the left summand.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certLeAddNonnegLeft (x y : Rat) (hx : 0 ≤ x) : y ≤ x + y := by
  have h3 : 0 + y ≤ x + y :=
    (Rat.add_le_add_right (a := 0) (b := x) (c := y)).mpr hx
  rw [Rat.zero_add] at h3
  exact h3

-- CEP:WHAT: Pointwise order on summands gives the order of the map sums.
-- CEP:WHY: The cell-error bound and triangle proofs sum pointwise inequalities over the finite support.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certSumLeCongr (l : List Nat) (f g : Nat → Rat) (h : ∀ i ∈ l, f i ≤ g i) :
    (l.map f).sum ≤ (l.map g).sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    exact Rat.le_trans (Rat.add_le_add_right.mpr (h head List.mem_cons_self))
      (Rat.add_le_add_left.mpr (ih (fun x hx => h x (List.mem_cons_of_mem _ hx))))

-- CEP:WHAT: Two pointwise order hypotheses add: a at most b and c at most d gives a + c at most b + d.
-- CEP:WHY: The composition theorem adds the two certified bounds; this is the addition law it needs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certAddLeAdd {a b c d : Rat} (h1 : a ≤ b) (h2 : c ≤ d) : a + c ≤ b + d :=
  Rat.le_trans (Rat.add_le_add_right.mpr h1) (Rat.add_le_add_left.mpr h2)

-- CEP:WHAT: The telescoping rearrangement: x minus y plus (y minus z) equals x minus z.
-- CEP:WHY: The triangle inequality on positive parts rearranges the double difference.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat addition and subtraction lemmas of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certSubZero (a : Rat) : a - 0 = a := by
  rw [Rat.sub_eq_add_neg, Rat.neg_zero, Rat.add_zero]

-- CEP:WHAT: Subtracting from zero negates: 0 minus a is minus a.
-- CEP:WHY: The mirrored pointwise lemma rewrites zero minus a into negation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certZeroSub (a : Rat) : 0 - a = -a := by
  rw [Rat.sub_eq_add_neg, Rat.zero_add]

-- CEP:WHAT: The telescoping rearrangement: x minus y plus (y minus z) equals x minus z.
-- CEP:WHY: The triangle inequality on positive parts rearranges the double difference.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certAddSubSub (x y z : Rat) : x + (y - z) = x + y - z := by
  rw [Rat.sub_eq_add_neg, Rat.sub_eq_add_neg, ← Rat.add_assoc]

-- CEP:WHAT: The telescoping rearrangement: x minus y plus (y minus z) equals x minus z.
-- CEP:WHY: The triangle inequality on positive parts rearranges the double difference.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: certAddSubSub.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certSubAddSub (x y z : Rat) : x - y + (y - z) = x - z := by
  rw [certAddSubSub, Rat.sub_add_cancel]

-- CEP:WHAT: Strictness transport: a strictly below b and b at most c gives a strictly below c.
-- CEP:WHY: The half-bound positivity chains a strict and a non-strict order; Lean core's Rat lemmas carry only the non-strict transitivity, so the strict variant is derived once here.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_iff_le_and_not_ge and Rat.le_trans of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratLtOfLtOfLe' (a b c : Rat) (h1 : a < b) (h2 : b ≤ c) : a < c := by
  have hale : a ≤ c := Rat.le_trans (Rat.le_of_lt h1) h2
  refine (Rat.lt_iff_le_and_not_ge (a := a) (b := c)).mpr ⟨hale, ?_⟩
  intro hcge
  have hba : b ≤ a := Rat.le_trans h2 hcge
  have hnge : ¬ b ≤ a := (Rat.lt_iff_le_and_not_ge (a := a) (b := b)).mp h1 |>.2
  exact hnge hba

-- CEP:WHAT: Strictness transport: a at most b and b strictly below c gives a strictly below c.
-- CEP:WHY: The mirrored strictness direction used by the half-bound lemmas.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_iff_le_and_not_ge and Rat.le_trans of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratLtOfLeOfLt' (a b c : Rat) (h1 : a ≤ b) (h2 : b < c) : a < c := by
  have hale : a ≤ c := Rat.le_trans h1 (Rat.le_of_lt h2)
  refine (Rat.lt_iff_le_and_not_ge (a := a) (b := c)).mpr ⟨hale, ?_⟩
  intro hcge
  have hcb : c ≤ b := Rat.le_trans hcge h1
  have hnge : ¬ c ≤ b := (Rat.lt_iff_le_and_not_ge (a := b) (b := c)).mp h2 |>.2
  exact hnge hcb

-- CEP:WHAT: Zero is less than one plus one on the rationals.
-- CEP:WHY: The half bounds are stated as division by one plus one; its positivity is the divisor precondition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratZeroLtOne from PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certZeroLtOnePlusOne : (0 : Rat) < 1 + 1 := by
  have h1 : (0 : Rat) + 1 < 1 + 1 := Rat.add_lt_add_right.mpr ratZeroLtOne
  rw [Rat.zero_add] at h1
  exact ratLtOfLtOfLe' 0 1 (1 + 1) ratZeroLtOne (Rat.le_of_lt h1)

-- CEP:WHAT: One plus one is a non-zero rational.
-- CEP:WHY: Every half-bound division and cancellation carries the non-zero divisor as an explicit proof; this is that proof for one plus one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratPosNe from PrnCore.Probability.Distribution and certZeroLtOnePlusOne.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certOnePlusOneNeZero : (1 : Rat) + 1 ≠ 0 :=
  ratPosNe (1 + 1) certZeroLtOnePlusOne

/- Section 2: grid distances between mass functions. -/

-- CEP:WHAT: The L1 cell error sum: the sum of the absolute cell differences of two mass functions over the finite support list.
-- CEP:WHY: design.md section 70.4 bounds the total variation by half this quantity; this is its definition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def l1CellErrorSum (l : List Nat) (p q : Nat → Rat) : Rat :=
  (l.map (fun i => Rat.abs (p i - q i))).sum

-- CEP:WHAT: The total variation between two mass functions over a finite support list: the sum of the positive parts of the cell differences.
-- CEP:WHY: The excess-mass definition of total variation on a finite grid; the theorem below proves it is at most half the L1 cell error sum under equal normalization.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def totalVariation (l : List Nat) (p q : Nat → Rat) : Rat :=
  (l.map (fun i => ratMax0 (p i - q i))).sum

-- CEP:WHAT: The mirrored total variation: the positive parts of the reversed cell differences.
-- CEP:WHY: Under equal normalization the two one-sided total variations coincide; their sum is the L1 cell error sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def totalVariationNeg (l : List Nat) (p q : Nat → Rat) : Rat :=
  (l.map (fun i => ratMax0 (-(p i - q i)))).sum

-- CEP:WHAT: The positive parts of the two signed cell differences sum to the absolute cell difference.
-- CEP:WHY: Summing this pointwise identity over the support turns the one-sided total variations into the L1 cell error sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.nonneg_antisymm, Rat.abs_of_nonneg, and Rat.abs_of_nonpos of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMax0AddAbs (r : Rat) : ratMax0 r + ratMax0 (-r) = Rat.abs r := by
  by_cases h : 0 ≤ r
  · by_cases hzero : r = 0
    · subst hzero
      rw [certMax0Self 0 Rat.le_refl, Rat.neg_zero, certMax0Self 0 Rat.le_refl,
        Rat.abs_zero, Rat.add_zero]
    · have hnn : ¬ 0 ≤ -r := fun hcon => hzero (Rat.nonneg_antisymm h hcon)
      rw [certMax0Self r h, certMax0Zero (-r) hnn, Rat.abs_of_nonneg h, Rat.add_zero]
  · have hn : 0 ≤ -r := by
      rcases Rat.nonneg_total r with h' | h'
      · exact absurd h' h
      · exact h'
    have hrle : r ≤ 0 := by
      rcases (show r ≤ 0 ∨ 0 ≤ r from Rat.le_total) with hle | hge
      · exact hle
      · exact absurd hge h
    rw [certMax0Zero r h, certMax0Self (-r) hn, Rat.abs_of_nonpos hrle, Rat.zero_add]

-- CEP:WHAT: The difference of the positive parts of the two signed cell differences is the cell difference itself.
-- CEP:WHY: Under equal normalization the sum of cell differences is zero, so the two one-sided total variations coincide.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.nonneg_antisymm of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMax0Sub (r : Rat) : ratMax0 r - ratMax0 (-r) = r := by
  by_cases h : 0 ≤ r
  · by_cases hzero : r = 0
    · subst hzero
      rw [certMax0Self 0 Rat.le_refl, Rat.neg_zero, certMax0Self 0 Rat.le_refl,
        certSubZero 0]
    · have hnn : ¬ 0 ≤ -r := fun hcon => hzero (Rat.nonneg_antisymm h hcon)
      rw [certMax0Self r h, certMax0Zero (-r) hnn, certSubZero r]
  · have hn : 0 ≤ -r := by
      rcases Rat.nonneg_total r with h' | h'
      · exact absurd h' h
      · exact h'
    rw [certMax0Zero r h, certMax0Self (-r) hn, certZeroSub (-r), Rat.neg_neg]

-- CEP:WHAT: The pointwise triangle inequality of the positive part: max0(a minus c) is at most max0(a minus b) plus max0(b minus c).
-- CEP:WHY: The total variation triangle inequality is this pointwise inequality summed over the support.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMax0Triangle (a b c : Rat) :
    ratMax0 (a - c) ≤ ratMax0 (a - b) + ratMax0 (b - c) := by
  have hsub : a - c = (a - b) + (b - c) := (certSubAddSub a b c).symm
  rcases (show (a - b) ≤ 0 ∨ 0 ≤ (a - b) from Rat.le_total) with hab | hab
  · rcases (show (b - c) ≤ 0 ∨ 0 ≤ (b - c) from Rat.le_total) with hbc | hbc
    · have hsumle : a - c ≤ 0 := by
        rw [hsub]
        have hstep : (a - b) + (b - c) ≤ 0 + 0 :=
          certAddLeAdd hab hbc
        rw [Rat.add_zero] at hstep
        exact hstep
      rw [certMax0Nonpos (a - c) hsumle]
      exact Rat.add_nonneg (certMax0Nonneg (a - b)) (certMax0Nonneg (b - c))
    · have hacle : a - c ≤ b - c := by
        rw [hsub]
        have hstep : (a - b) + (b - c) ≤ 0 + (b - c) :=
          (Rat.add_le_add_right (a := a - b) (b := 0) (c := b - c)).mpr hab
        rw [Rat.zero_add] at hstep
        exact hstep
      exact Rat.le_trans (certMax0Mono (a - c) (b - c) hacle)
        (certLeAddNonnegLeft (ratMax0 (a - b)) (ratMax0 (b - c)) (certMax0Nonneg (a - b)))
  · rcases (show (b - c) ≤ 0 ∨ 0 ≤ (b - c) from Rat.le_total) with hbc | hbc
    · have hacle : a - c ≤ a - b := by
        rw [hsub]
        have hstep : (a - b) + (b - c) ≤ (a - b) + 0 :=
          (Rat.add_le_add_left (a := b - c) (b := 0) (c := a - b)).mpr hbc
        rw [Rat.add_zero] at hstep
        exact hstep
      exact Rat.le_trans (certMax0Mono (a - c) (a - b) hacle)
        (certLeAddNonneg (ratMax0 (a - b)) (ratMax0 (b - c)) (certMax0Nonneg (b - c)))
    · have hac : 0 ≤ a - c := by
        rw [hsub]
        exact Rat.add_nonneg hab hbc
      rw [certMax0Self (a - c) hac, certMax0Self (a - b) hab,
        certMax0Self (b - c) hbc, hsub]
      exact Rat.le_refl

-- CEP:WHAT: THE total variation triangle inequality over a finite support: TV(p1, p3) is at most TV(p1, p2) plus TV(p2, p3).
-- CEP:WHY: Composing two certified bounds gives the sum bound (design.md section 70.4); the triangle inequality is the distance-level content of that composition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem totalVariationTriangle (l : List Nat) (p1 p2 p3 : Nat → Rat) :
    totalVariation l p1 p3 ≤ totalVariation l p1 p2 + totalVariation l p2 p3 := by
  have hpt : ∀ i ∈ l, ratMax0 (p1 i - p3 i)
      ≤ ratMax0 (p1 i - p2 i) + ratMax0 (p2 i - p3 i) :=
    fun i _ => certMax0Triangle (p1 i) (p2 i) (p3 i)
  have hsplit : (l.map (fun i => ratMax0 (p1 i - p2 i) + ratMax0 (p2 i - p3 i))).sum
      = (l.map (fun i => ratMax0 (p1 i - p2 i))).sum
        + (l.map (fun i => ratMax0 (p2 i - p3 i))).sum :=
    sumDistrib l (fun i => ratMax0 (p1 i - p2 i)) (fun i => ratMax0 (p2 i - p3 i))
  show (l.map (fun i => ratMax0 (p1 i - p3 i))).sum
      ≤ (l.map (fun i => ratMax0 (p1 i - p2 i))).sum
        + (l.map (fun i => ratMax0 (p2 i - p3 i))).sum
  rw [← hsplit]
  exact certSumLeCongr l _ _ hpt

-- CEP:WHAT: Multiplying by one plus one is adding the number to itself.
-- CEP:WHY: The half-bound identity doubles the one-sided total variation to match the L1 cell error sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certMulOnePlusOne (r : Rat) : r * (1 + 1) = r + r := by
  rw [Rat.mul_add, Rat.mul_one]

-- CEP:WHAT: Negating every summand negates the map sum.
-- CEP:WHY: The subtraction form of the cell-difference sum splits into a map sum of negated summands; this lemma rewrites it back.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certSumNeg (l : List Nat) (g : Nat → Rat) :
    (l.map (fun i => -g i)).sum = -(l.map g).sum := by
  induction l with
  | nil => rfl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ← Rat.neg_add]

-- CEP:WHAT: THE total variation half-L1 bound: under equal normalization of the two mass lists, the total variation is at most half the L1 cell error sum.
-- CEP:WHY: design.md section 70.4, second target: if every cell error is at most epsilon in the appropriate norm, the induced distance is at most the corresponding function of epsilon; for total variation the function is half the L1 cell error sum, and the equality of the two one-sided sums makes the bound exact.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires equal normalization of the two mass lists, stated as an explicit hypothesis.
-- CEP:ASSUMES: The support list is finite; both mass lists sum to the same total over it.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem totalVariationLeHalfL1 (l : List Nat) (p q : Nat → Rat)
    (hmass : (l.map p).sum = (l.map q).sum) :
    totalVariation l p q ≤ l1CellErrorSum l p q / (1 + 1) := by
  have hsumdiff : (l.map (fun i => p i - q i)).sum = 0 := by
    have hmap : (l.map (fun i => p i - q i)).sum
        = (l.map (fun i => p i + -(q i))).sum :=
      ratSumCongr l _ _ (fun i _ => Rat.sub_eq_add_neg (p i) (q i))
    have hsub : (l.map (fun i => p i - q i)).sum
        = (l.map p).sum - (l.map q).sum := by
      rw [hmap, sumDistrib l p (fun i => -(q i)), certSumNeg l q,
        Rat.sub_eq_add_neg ((l.map p).sum) ((l.map q).sum)]
    rw [hsub, hmass, Rat.sub_self]
  have hpoint : (l.map (fun i => ratMax0 (p i - q i) - ratMax0 (-(p i - q i)))).sum
      = (l.map (fun i => p i - q i)).sum :=
    ratSumCongr l _ _ (fun i _ => certMax0Sub (p i - q i))
  have hsplit : (l.map (fun i => ratMax0 (p i - q i) - ratMax0 (-(p i - q i)))).sum
      = totalVariation l p q - totalVariationNeg l p q := by
    have hmap : (l.map (fun i => ratMax0 (p i - q i) - ratMax0 (-(p i - q i)))).sum
        = (l.map (fun i => ratMax0 (p i - q i) + -(ratMax0 (-(p i - q i))))).sum :=
      ratSumCongr l _ _ (fun i _ => Rat.sub_eq_add_neg _ _)
    have hdist : (l.map (fun i => ratMax0 (p i - q i) + -(ratMax0 (-(p i - q i))))).sum
        = (l.map (fun i => ratMax0 (p i - q i))).sum
          + (l.map (fun i => -(ratMax0 (-(p i - q i))))).sum :=
      sumDistrib l (fun i => ratMax0 (p i - q i))
        (fun i => -(ratMax0 (-(p i - q i))))
    have hneg : (l.map (fun i => -(ratMax0 (-(p i - q i))))).sum
        = -((l.map (fun i => ratMax0 (-(p i - q i)))).sum) :=
      certSumNeg l (fun i => ratMax0 (-(p i - q i)))
    show (l.map (fun i => ratMax0 (p i - q i) - ratMax0 (-(p i - q i)))).sum
        = (l.map (fun i => ratMax0 (p i - q i))).sum
          - (l.map (fun i => ratMax0 (-(p i - q i)))).sum
    rw [hmap, hdist, hneg,
      Rat.sub_eq_add_neg ((l.map (fun i => ratMax0 (p i - q i))).sum)
        ((l.map (fun i => ratMax0 (-(p i - q i)))).sum)]
  have heq : totalVariation l p q - totalVariationNeg l p q = 0 := by
    rw [← hsplit, hpoint, hsumdiff]
  have hTVeq : totalVariationNeg l p q = totalVariation l p q := by
    have hc : totalVariation l p q - totalVariationNeg l p q + totalVariationNeg l p q
        = totalVariation l p q := Rat.sub_add_cancel
    rw [heq, Rat.zero_add] at hc
    exact hc
  have hL1 : l1CellErrorSum l p q = totalVariation l p q + totalVariationNeg l p q := by
    have hadd : (l.map (fun i => ratMax0 (p i - q i) + ratMax0 (-(p i - q i)))).sum
        = (l.map (fun i => ratMax0 (p i - q i))).sum
          + (l.map (fun i => ratMax0 (-(p i - q i)))).sum :=
      sumDistrib l (fun i => ratMax0 (p i - q i)) (fun i => ratMax0 (-(p i - q i)))
    show (l.map (fun i => Rat.abs (p i - q i))).sum
        = (l.map (fun i => ratMax0 (p i - q i))).sum
          + (l.map (fun i => ratMax0 (-(p i - q i)))).sum
    rw [ratSumCongr l (fun i => Rat.abs (p i - q i))
      (fun i => ratMax0 (p i - q i) + ratMax0 (-(p i - q i)))
      (fun i _ => (certMax0AddAbs (p i - q i)).symm)]
    exact hadd
  rw [hTVeq, ← certMulOnePlusOne (totalVariation l p q)] at hL1
  have hdiv : l1CellErrorSum l p q / (1 + 1) = totalVariation l p q := by
    rw [hL1, Rat.mul_div_cancel (certOnePlusOneNeZero)]
  rw [hdiv]
  exact Rat.le_refl

-- CEP:WHAT: Division by one plus one is monotone.
-- CEP:WHY: The per-cell error bound compares the half L1 bound of the true cell errors with the half sum of the error bounds.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: certZeroLtOnePlusOne and certOnePlusOneNeZero.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certDivMono (a b : Rat) (h : a ≤ b) : a / (1 + 1) ≤ b / (1 + 1) := by
  have hmul : a * (1 + 1)⁻¹ ≤ b * (1 + 1)⁻¹ :=
    Rat.mul_le_mul_of_nonneg_right h (ratInvNonneg (1 + 1) certZeroLtOnePlusOne)
  rw [Rat.div_def, Rat.div_def]
  exact hmul

-- CEP:WHAT: THE per-cell total variation bound: if every cell error is at most epsilon and the two mass lists are equally normalized, the total variation is at most half the sum of the per-cell error bounds.
-- CEP:WHY: design.md section 70.4: if every cell error is at most epsilon in the appropriate norm, the induced distance is at most the corresponding function of epsilon; for total variation the function is half the L1 cell error sum, here instantiated with the uniform per-cell bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires equal normalization of the two mass lists, stated as an explicit hypothesis.
-- CEP:ASSUMES: The support list is finite; the cell errors are at most epsilon on it.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem totalVariationBoundCellError (l : List Nat) (p q : Nat → Rat) (ε : Rat)
    (hcells : ∀ i ∈ l, Rat.abs (p i - q i) ≤ ε)
    (hmass : (l.map p).sum = (l.map q).sum) :
    totalVariation l p q ≤ ((l.map (fun _ => ε)).sum) / (1 + 1) := by
  have hL1le : l1CellErrorSum l p q ≤ (l.map (fun _ => ε)).sum :=
    certSumLeCongr l (fun i => Rat.abs (p i - q i)) (fun _ => ε) hcells
  exact Rat.le_trans (totalVariationLeHalfL1 l p q hmass) (certDivMono _ _ hL1le)

/- Section 3: the three-way classification as a type-level distinction. -/

-- CEP:WHAT: The certified record: a support list, a reference mass function, an approximation, a bound, the conditions under which the guarantee holds, and a proof term that the total variation over the support is at most the bound.
-- CEP:WHY: design.md section 70.3, situation one: a formal bound is established under stated conditions; the proof field makes the record constructible only with a proof term, so nothing can claim certification without a kernel-checked bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: a certified record cannot be constructed without a proof of the bound it claims.
-- CEP:ASSUMES: The support list is finite; the proof field's statement is the machine-checked guarantee.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
structure CertifiedBound where
  support : List Nat
  reference : Nat → Rat
  approximation : Nat → Rat
  bound : Rat
  conditions : List String
  proof : totalVariation support reference approximation ≤ bound

-- CEP:WHAT: The measured record: a value, its variance, and the measurement conditions.
-- CEP:WHY: design.md section 70.3, situation two: an error estimate reported from measurements with its variance and conditions; it is not a guarantee and carries no proof field.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
structure MeasuredEstimate where
  value : Rat
  variance : Rat
  conditions : List String

-- CEP:WHAT: The unguaranteed record: only the conditions describing why no bound or estimate is available.
-- CEP:WHY: design.md section 70.3, situation three: no bound or estimate is available; the record marks the result as unguaranteed so downstream consumers can refuse it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
structure Unguaranteed where
  conditions : List String

-- CEP:WHAT: The certificate status: the inductive that keeps the three situations apart at the type level.
-- CEP:WHY: design.md section 70.4: the three-way classification is a type-level distinction; a certified status can only be built from a CertifiedBound, which requires a proof term.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
inductive CertificateStatus where
  | certified : CertifiedBound → CertificateStatus
  | measured : MeasuredEstimate → CertificateStatus
  | unguaranteed : Unguaranteed → CertificateStatus

-- CEP:WHAT: The bound a certificate status claims: some bound for the certified status, none for the measured and unguaranteed statuses.
-- CEP:WHY: design.md section 70.5: the certificate subsystem is the single authority for the vocabulary; the claimed-bound accessor is the refusal surface downstream consumers query, and only the certified status answers with a bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def claimedBound : CertificateStatus → Option Rat
  | CertificateStatus.certified c => some c.bound
  | CertificateStatus.measured _ => none
  | CertificateStatus.unguaranteed _ => none

-- CEP:WHAT: A certified record's bound holds: the total variation over its support is at most its bound.
-- CEP:WHY: Restates the proof-carrying field as the interface fact every consumer of a certified record obtains without reconstructing it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The proof field of the record.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certifiedBoundHolds (c : CertifiedBound) :
    totalVariation c.support c.reference c.approximation ≤ c.bound := c.proof

-- CEP:WHAT: The unguaranteed status claims no bound.
-- CEP:WHY: design.md section 70.3, situation three: an unguaranteed result must never present a bound; the accessor returns none for it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem unguaranteedClaimsNoBound (u : Unguaranteed) :
    claimedBound (CertificateStatus.unguaranteed u) = none := rfl

-- CEP:WHAT: The measured status claims no bound.
-- CEP:WHY: design.md section 70.3, situation two: a measured estimate is not a guarantee; the accessor returns none for it, so it can never be consumed as a certified bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem measuredClaimsNoBound (m : MeasuredEstimate) :
    claimedBound (CertificateStatus.measured m) = none := rfl

/- Section 4: composition of certified bounds. -/

-- CEP:WHAT: THE composition theorem: if the two certified bounds share one support list, the approximation of the first bound is the reference of the second, and the total variation between the first reference and the second approximation is at most the sum of the two bounds.
-- CEP:WHY: design.md section 70.4, third target: composing certified bounds preserves certification with the sum bound; the triangle inequality transports both proof fields into one, and the shared-support hypothesis is what lets the second record's proof term apply on the first record's support.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the support agreement and the middle agreement, both stated as explicit hypotheses.
-- CEP:ASSUMES: The proof fields of both records.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem certifiedCompositionSum (c1 c2 : CertifiedBound)
    (hsup : c2.support = c1.support)
    (hmid : c1.approximation = c2.reference) :
    totalVariation c1.support c1.reference c2.approximation ≤ c1.bound + c2.bound := by
  have htri : totalVariation c1.support c1.reference c2.approximation
      ≤ totalVariation c1.support c1.reference c1.approximation
        + totalVariation c1.support c1.approximation c2.approximation :=
    totalVariationTriangle c1.support c1.reference c1.approximation c2.approximation
  have hmid2 : totalVariation c1.support c1.approximation c2.approximation
      = totalVariation c1.support c2.reference c2.approximation := by rw [hmid]
  have h2proof : totalVariation c1.support c2.reference c2.approximation ≤ c2.bound := by
    rw [← hsup]
    exact c2.proof
  rw [hmid2] at htri
  exact Rat.le_trans htri (certAddLeAdd c1.proof h2proof)

-- CEP:WHAT: The composed certified record: two certified bounds sharing one support list and agreeing on the middle compose into a certified bound whose value is the sum of the two bounds.
-- CEP:WHY: design.md section 70.4: composing certified bounds preserves certification; the composed record carries the composition theorem as its proof term and merges the conditions of both inputs. The support and middle agreements are not appended to the conditions field: they are carried as the explicit hypotheses hsup and hmid of the construction, exactly as the composition theorem states them, so everything the composed proof used stays declared without duplicating it into the conditions.
-- CEP:STATUS: complete
-- CEP:FAILURE: The construction requires the support-agreement and middle-agreement hypotheses; they are explicit.
-- CEP:ASSUMES: The proof fields of both input records.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def composeCertified (c1 c2 : CertifiedBound) (hsup : c2.support = c1.support)
    (hmid : c1.approximation = c2.reference) :
    CertifiedBound where
  support := c1.support
  reference := c1.reference
  approximation := c2.approximation
  bound := c1.bound + c2.bound
  conditions := c1.conditions ++ c2.conditions
  proof := certifiedCompositionSum c1 c2 hsup hmid
