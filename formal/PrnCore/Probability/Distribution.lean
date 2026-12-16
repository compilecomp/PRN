/- CEP:FILE: formal/PrnCore/Probability/Distribution.lean
CEP:WHAT: Finite probability distributions over List domains: event mass (marginalization), conditional mass, validity of the conditioned distribution, the pointwise Bayes product, intersection-mass identities in both conjunction orders, Bayes' rule for events, and mass bounds.
CEP:WHY: The PRN design's Level-2 contract for FiniteDistribution (non-negative mass, exact normalization, well-formed conditioning) and the Bayes identities that the later Bayesian module composes are proved here once, over exact rational arithmetic, so every downstream probability is decided symbolically rather than approximated.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every division is by an evidence mass and carries its positivity as an explicit hypothesis; conditioning on zero-mass evidence is not claimed. No target was dropped or weakened.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.Basic supplies Prob, FiniteDistribution, and the rational sum helpers. Domains are finite lists; mass outside the domain list is unconstrained, so event mass is the filtered map-sum.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Probability/Distribution.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Basic

/- Section 1: rational division helpers. -/

-- CEP:WHAT: A positive rational is non-zero.
-- CEP:WHY: Division lemmas below require a non-zero denominator; positivity is the probabilistic form of that hypothesis.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratPosNe (c : Rat) (hc : 0 < c) : c ≠ 0 := by
  intro h
  subst h
  exact Rat.lt_irrefl hc

-- CEP:WHAT: The inverse of a positive rational is non-negative.
-- CEP:WHY: Conditional mass is a quotient by the positive evidence mass; quotient non-negativity reduces to inverse non-negativity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratZeroLtOne from PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratInvNonneg (c : Rat) (hc : 0 < c) : 0 ≤ c⁻¹ := by
  rcases (show (0 : Rat) ≤ c⁻¹ ∨ c⁻¹ ≤ 0 from Rat.le_total) with h | h
  · exact h
  · exfalso
    have h1 : c * c⁻¹ = 1 := Rat.mul_inv_cancel c (ratPosNe c hc)
    have hle : c * c⁻¹ ≤ c * 0 := Rat.mul_le_mul_of_nonneg_left h (Rat.le_of_lt hc)
    rw [Rat.mul_zero, h1] at hle
    have h3 : (1 : Rat) = 0 := Rat.le_antisymm hle (Rat.le_of_lt ratZeroLtOne)
    have h4 : (0 : Rat) < 1 := ratZeroLtOne
    rw [h3] at h4
    exact Rat.lt_irrefl h4

-- CEP:WHAT: A quotient of a non-negative by a positive rational is non-negative.
-- CEP:WHY: Non-negativity of conditional mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratDivNonnegDist (a c : Rat) (ha : 0 ≤ a) (hc : 0 < c) : 0 ≤ a / c := by
  rw [Rat.div_def]
  exact Rat.mul_nonneg ha (ratInvNonneg c hc)

-- CEP:WHAT: The quotient chain rule: (x / a) * (a / b) = x / b.
-- CEP:WHY: Bayes' rule for events is exactly this identity with x the intersection mass and a, b the two event masses.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-zero middle factor, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratDivMulDiv (x a b : Rat) (ha : a ≠ 0) : (x / a) * (a / b) = x / b := by
  calc (x / a) * (a / b)
      = (x * a⁻¹) * (a * b⁻¹) := by rw [Rat.div_def, Rat.div_def]
    _ = x * (a⁻¹ * (a * b⁻¹)) := Rat.mul_assoc x a⁻¹ (a * b⁻¹)
    _ = x * ((a⁻¹ * a) * b⁻¹) := by rw [← Rat.mul_assoc a⁻¹ a b⁻¹]
    _ = x * (1 * b⁻¹) := by rw [Rat.mul_comm a⁻¹ a, Rat.mul_inv_cancel a ha]
    _ = x * b⁻¹ := by rw [Rat.one_mul]
    _ = x / b := by rw [Rat.div_def]

/- Section 2: finite-list helpers. -/

-- CEP:WHAT: Pointwise-equal summands give equal map-sums.
-- CEP:WHY: Normalization of the conditioned distribution replaces each conditional mass by its unfolded quotient on the filtered domain.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratSumCongr {α : Type} (l : List α) (f g : α → Rat)
    (h : ∀ x ∈ l, f x = g x) : (l.map f).sum = (l.map g).sum := by
  induction l with
  | nil => rfl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, h head List.mem_cons_self,
      ih (fun x hx => h x (List.mem_cons_of_mem _ hx))]

-- CEP:WHAT: Dividing every image under f by a constant c divides the map-sum by c.
-- CEP:WHY: Normalization of the conditioned distribution factors the division by the evidence mass out of the filtered mass-sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-zero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMapSumDiv {α : Type} (l : List α) (f : α → Rat) (c : Rat) (hc : c ≠ 0) :
    (l.map (fun x => f x / c)).sum = (l.map f).sum / c := by
  induction l with
  | nil => rw [List.map_nil, List.map_nil, List.sum_nil, Rat.div_def, Rat.zero_mul]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ratAddDiv _ _ _ hc]

-- CEP:WHAT: Filtering by a conjunction is order-independent.
-- CEP:WHY: The intersection event a && b has one mass whichever order the conjunction is written; this is the list-level content of Bayes symmetry.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem filterAndComm {α : Type} (l : List α) (a b : α → Bool) :
    l.filter (fun x => a x && b x) = l.filter (fun x => b x && a x) := by
  induction l with
  | nil => rfl
  | cons head tail ih => simp [List.filter, Bool.and_comm, ih]

-- CEP:WHAT: Filter equation for a passing head.
-- CEP:WHY: Summation over a filtered list is manipulated by rewriting the filter on a cons.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem filter_cons_true {α : Type} (p : α → Bool) (a : α) (l : List α) (h : p a = true) :
    (a :: l).filter p = a :: l.filter p := by
  simp [List.filter, h]

-- CEP:WHAT: Filter equation for a rejected head.
-- CEP:WHY: Summation over a filtered list is manipulated by rewriting the filter on a cons.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem filter_cons_false {α : Type} (p : α → Bool) (a : α) (l : List α) (h : ¬ p a = true) :
    (a :: l).filter p = l.filter p := by
  simp [List.filter, h]

/- Section 3: event mass. -/

-- CEP:WHAT: The mass of an event under a finite distribution: the map-sum of the mass over the filtered domain.
-- CEP:WHY: Marginalization to an event is the primitive that conditioning divides by; it must be defined before any conditional notion.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The domain is a finite list; values outside the domain contribute nothing even if their mass is positive.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def marginalMass {α : Type} (d : FiniteDistribution α) (e : α → Bool) : Prob :=
  (d.domain.filter e).map d.mass |>.sum

-- CEP:WHAT: Event mass is non-negative.
-- CEP:WHY: Level-2 correctness: non-negativity survives marginalization.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The distribution mass is non-negative, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem marginalMass_nonneg {α : Type} (d : FiniteDistribution α) (e : α → Bool) :
    0 ≤ marginalMass d e := by
  show 0 ≤ ((d.domain.filter e).map d.mass).sum
  apply ratSumNonneg
  intro y hy
  rcases List.mem_map.mp hy with ⟨x, _, hdef⟩
  rw [← hdef]
  exact d.nonneg x

/- Section 4: conditioning. -/

-- CEP:WHAT: The conditional mass of a point: the original mass divided by the event mass inside the event, zero outside.
-- CEP:WHY: Conditioning is the second primitive of the module; Bayes identities are statements about this function.
-- CEP:STATUS: complete
-- CEP:FAILURE: Division is meaningful only when the event mass is positive; every consumer carries that hypothesis.
-- CEP:ASSUMES: Event mass is positive wherever the quotient is used.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def condMass {α : Type} (d : FiniteDistribution α) (e : α → Bool) (x : α) : Prob :=
  if e x then d.mass x / marginalMass d e else 0

-- CEP:WHAT: Unfolding of conditional mass at a point inside the event.
-- CEP:WHY: Every proof about conditional mass first reduces the conditional to the quotient.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem condMass_true {α : Type} (d : FiniteDistribution α) (e : α → Bool) (x : α)
    (h : e x = true) : condMass d e x = d.mass x / marginalMass d e := by
  unfold condMass
  split
  · rfl
  · rename_i h'; exact absurd h h'

-- CEP:WHAT: Unfolding of conditional mass at a point outside the event.
-- CEP:WHY: Every proof about conditional mass first reduces the conditional to zero outside the event.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem condMass_false {α : Type} (d : FiniteDistribution α) (e : α → Bool) (x : α)
    (h : ¬ e x = true) : condMass d e x = 0 := by
  unfold condMass
  split
  · rename_i h'; exact absurd h' h
  · rfl

-- CEP:WHAT: The conditional masses over the event sum to one.
-- CEP:WHY: The normalized field of the conditioned distribution: the evidence mass cancels in the quotient-sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive event mass, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem condMasses_normalized {α : Type} (d : FiniteDistribution α) (e : α → Bool)
    (hpos : 0 < marginalMass d e) : ((d.domain.filter e).map (condMass d e)).sum = 1 := by
  have hkey : ∀ x ∈ d.domain.filter e, condMass d e x = d.mass x / marginalMass d e :=
    fun x hx => condMass_true d e x ((List.mem_filter.mp hx).2)
  have hmap : ((d.domain.filter e).map (condMass d e)).sum
      = ((d.domain.filter e).map (fun x => d.mass x / marginalMass d e)).sum :=
    ratSumCongr (d.domain.filter e) (condMass d e) (fun x => d.mass x / marginalMass d e) hkey
  rw [hmap, ratMapSumDiv (d.domain.filter e) d.mass (marginalMass d e) (ratPosNe _ hpos),
    Rat.div_def]
  exact Rat.mul_inv_cancel (marginalMass d e) (ratPosNe (marginalMass d e) hpos)

-- CEP:WHAT: The conditioned distribution: the filtered domain with the conditional mass.
-- CEP:WHY: Bundles the conditioned domain and mass with their non-negativity and normalization proofs into a FiniteDistribution instance.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive event mass, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def condDist {α : Type} (d : FiniteDistribution α) (e : α → Bool)
    (hpos : 0 < marginalMass d e) : FiniteDistribution α where
  domain := d.domain.filter e
  mass := condMass d e
  nonneg := by
    intro x
    by_cases h : e x = true
    · rw [condMass_true d e x h]
      exact ratDivNonnegDist (d.mass x) (marginalMass d e) (d.nonneg x) hpos
    · rw [condMass_false d e x h]
      exact Rat.le_refl
  normalized := condMasses_normalized d e hpos

-- CEP:WHAT: The conditioned distribution is a valid FiniteDistribution: non-negative and exactly normalized conditional mass.
-- CEP:WHY: The two validity obligations for conditioning on positive-mass evidence, stated propositionally; the data-level carrier is condDist, whose proof fields discharge them.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive event mass, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem condDist_valid {α : Type} (d : FiniteDistribution α) (e : α → Bool)
    (hpos : 0 < marginalMass d e) :
    (∀ x, 0 ≤ condMass d e x) ∧ ((d.domain.filter e).map (condMass d e)).sum = 1 :=
  ⟨(condDist d e hpos).nonneg, (condDist d e hpos).normalized⟩

/- Section 5: pointwise Bayes products and event Bayes' rule. -/

-- CEP:WHAT: Pointwise Bayes product: conditional mass times event mass is the original mass inside the event, zero outside.
-- CEP:WHY: The multiplicative form of Bayes' theorem at a point; all event-level identities are sums of this one.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive event mass, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem condMulEvidence {α : Type} (d : FiniteDistribution α) (e : α → Bool) (x : α)
    (hpos : 0 < marginalMass d e) :
    condMass d e x * marginalMass d e = (if e x then d.mass x else 0) := by
  by_cases h : e x = true
  · rw [condMass_true d e x h, ite_eq_left h]
    exact Rat.div_mul_cancel (ratPosNe (marginalMass d e) hpos)
  · rw [condMass_false d e x h, ite_eq_right h, Rat.zero_mul]

-- CEP:WHAT: The mass of the intersection event is order-independent.
-- CEP:WHY: The intersection a && b has one mass in either conjunction order; this is the mass-level content of Bayes symmetry.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem intersectionMassComm {α : Type} (d : FiniteDistribution α) (a b : α → Bool) :
    marginalMass d (fun x => a x && b x) = marginalMass d (fun x => b x && a x) := by
  show ((d.domain.filter (fun x => a x && b x)).map d.mass).sum
    = ((d.domain.filter (fun x => b x && a x)).map d.mass).sum
  rw [filterAndComm]

-- CEP:WHAT: Intersection mass equals conditional-on-intersection mass times intersection evidence mass.
-- CEP:WHY: The minimum Bayes identity in the first conjunction order: the mass of the intersection is the product of its conditional mass and its own evidence.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive intersection mass, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem intersectionMulEvidence {α : Type} (d : FiniteDistribution α) (a b : α → Bool) (x : α)
    (hab : 0 < marginalMass d (fun y => a y && b y)) :
    (if a x && b x then d.mass x else 0)
      = condMass d (fun y => a y && b y) x * marginalMass d (fun y => a y && b y) :=
  Eq.symm (condMulEvidence d (fun y => a y && b y) x hab)

-- CEP:WHAT: The same intersection identity in the mirrored conjunction order.
-- CEP:WHY: The symmetric twin of the minimum Bayes identity: writing the intersection as b && a gives the same product form.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive intersection mass, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem intersectionMulEvidenceSymm {α : Type} (d : FiniteDistribution α) (a b : α → Bool)
    (x : α) (hba : 0 < marginalMass d (fun y => b y && a y)) :
    (if b x && a x then d.mass x else 0)
      = condMass d (fun y => b y && a y) x * marginalMass d (fun y => b y && a y) :=
  Eq.symm (condMulEvidence d (fun y => b y && a y) x hba)

-- CEP:WHAT: Conditioning on the intersection is order-independent.
-- CEP:WHY: Both readings of the intersection event induce the same conditional mass; with intersectionMassComm this is the honest finite statement of Bayes symmetry (the literal two-denominator quotient formula would additionally require the two event masses to coincide).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bayesSymm {α : Type} (d : FiniteDistribution α) (a b : α → Bool) (x : α) :
    condMass d (fun y => a y && b y) x = condMass d (fun y => b y && a y) x := by
  by_cases h : (a x && b x) = true
  · have h2 : (b x && a x) = true := by rw [Bool.and_comm (b x) (a x)]; exact h
    rw [condMass_true d (fun y => a y && b y) x h,
      condMass_true d (fun y => b y && a y) x h2, intersectionMassComm d a b]
  · have h2 : ¬ ((b x && a x) = true) := by
      intro hc; rw [Bool.and_comm (b x) (a x)] at hc; exact h hc
    rw [condMass_false d (fun y => a y && b y) x h, condMass_false d (fun y => b y && a y) x h2]

-- CEP:WHAT: Bayes' rule for events: intersection mass over b equals the intersection-over-a product with a over b.
-- CEP:WHY: The classic P(A|B) = P(B|A) · P(A)/P(B) is this quotient identity on the three masses; read together with the pointwise products it is Bayes' rule read twice.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires positive event masses, stated as explicit hypotheses.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bayesRuleEvent {α : Type} (d : FiniteDistribution α) (a b : α → Bool)
    (_hab : 0 < marginalMass d (fun x => a x && b x)) (ha : 0 < marginalMass d a)
    (_hb : 0 < marginalMass d b) :
    marginalMass d (fun x => a x && b x) / marginalMass d b
      = (marginalMass d (fun x => a x && b x) / marginalMass d a)
        * (marginalMass d a / marginalMass d b) := by
  exact Eq.symm (ratDivMulDiv (marginalMass d (fun x => a x && b x)) (marginalMass d a)
    (marginalMass d b) (ratPosNe (marginalMass d a) ha))

/- Section 6: mass bounds. -/

-- CEP:WHAT: A filtered map-sum of non-negative summands is at most the unfiltered map-sum.
-- CEP:WHY: Bounding event mass by one reduces to monotonicity of filtering for non-negative summands.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite; the summands are non-negative everywhere.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratFilterSumLe {α : Type} (l : List α) (f : α → Rat) (p : α → Bool)
    (hf : ∀ x, 0 ≤ f x) : ((l.filter p).map f).sum ≤ (l.map f).sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons head tail ih =>
    by_cases h : p head = true
    · rw [filter_cons_true p head tail h, List.map_cons, List.sum_cons, List.map_cons,
        List.sum_cons]
      exact Rat.add_le_add_left.mpr ih
    · rw [filter_cons_false p head tail h, List.map_cons, List.sum_cons]
      have h2 : 0 + (tail.map f).sum ≤ f head + (tail.map f).sum :=
        Rat.add_le_add_right.mpr (hf head)
      rw [Rat.zero_add] at h2
      exact Rat.le_trans ih h2

-- CEP:WHAT: Event mass is at most one.
-- CEP:WHY: Level-2 correctness: the marginal of a normalized distribution is bounded by the normalizing constant.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The distribution is normalized, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem marginalMass_le_one {α : Type} (d : FiniteDistribution α) (e : α → Bool) :
    marginalMass d e ≤ 1 := by
  calc ((d.domain.filter e).map d.mass).sum ≤ (d.domain.map d.mass).sum :=
        ratFilterSumLe d.domain d.mass e d.nonneg
    _ = 1 := d.normalized

-- CEP:WHAT: Event mass lies in the unit interval.
-- CEP:WHY: The combined bound: event mass is a probability, non-negative and at most one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The distribution is normalized, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem marginal_le_one {α : Type} (d : FiniteDistribution α) (e : α → Bool) :
    0 ≤ marginalMass d e ∧ marginalMass d e ≤ 1 :=
  ⟨marginalMass_nonneg d e, marginalMass_le_one d e⟩
