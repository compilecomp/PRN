/- CEP:FILE: formal/PrnCore/Mathematics/Interval.lean
CEP:WHAT: The interval-arithmetic soundness module of the PRN mathematical core over Rat: the RatInterval structure with its membership predicate, endpoint extrema helpers with their four order lemmas, nonpositive multiplication monotonicity for ordered endpoints of any sign, the interval operations addInterval, negInterval, subInterval (defined as negation composed with addition), and mulInterval (the four corner products under min and max), each with a containment soundness theorem, the midpoint membership theorem for ordered intervals, and the monotone-widening membership theorem.
CEP:WHY: design.md section 15.2 requires interval arithmetic whose results enclose every value consistent with the input intervals, and section 21 lists soundness of interval operations as a formalization target; these theorems are that soundness for the four arithmetic operations over exact rationals, with mul proved in full generality (all endpoint signs, four corner products) rather than restricted to non-negative endpoints.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Membership is the two-sided bound predicate, so an interval with lo above hi is empty and its containment theorems hold vacuously; multiplication containment requires no endpoint-ordering hypothesis because the membership hypotheses alone already force the corner bounds. Every proof in this file is complete and kernel-checked; no unproven obligation and no compiler-bridge evaluation appear in it.
CEP:ASSUMES: Lean 4 core only (toolchain pinned as leanprover/lean4:v4.37.0); PrnCore.Basic supplies the exact rational type Rat. The endpoints are exact rationals; no rounding occurs anywhere, so the enclosures are exact certificates rather than estimates.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI.
CEP:SECURITY: no untrusted input.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Mathematics/Interval.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Basic

/- Section 1: intervals and membership (design.md section 15.2). -/

-- CEP:WHAT: A closed rational interval given by its two endpoints.
-- CEP:WHY: design.md section 15.2's interval arithmetic needs a representation of a rigorous bound pair; the structure keeps the endpoints exact rationals so the enclosure is a certificate.
-- CEP:STATUS: complete
-- CEP:FAILURE: An interval whose lo endpoint exceeds its hi endpoint is empty; the membership predicate makes this degeneracy explicit instead of hiding it.
-- CEP:ASSUMES: The endpoints are unordered in the type; ordering is a hypothesis of the theorems that need it (midOfMem).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
structure RatInterval where
  lo : Rat
  hi : Rat

-- CEP:WHAT: The membership predicate of a rational in an interval: the two-sided closed bound.
-- CEP:WHY: design.md section 15.2 requires that the result of an operation enclose every consistent value; membership is the enclosure relation the soundness theorems are stated over.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def memI (x : Rat) (a : RatInterval) : Prop :=
  a.lo ≤ x ∧ x ≤ a.hi

/- Section 2: endpoint extrema helpers. -/

-- CEP:WHAT: The maximum of two rationals by order comparison.
-- CEP:WHY: The multiplication enclosure interval is built from the maximum of the four corner products; a definition-local maximum (rather than a core instance) keeps the order lemmas immediately available.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat comparison is decidable.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def ratMax (a b : Rat) : Rat :=
  if a ≤ b then b else a

-- CEP:WHAT: The minimum of two rationals by order comparison.
-- CEP:WHY: The multiplication enclosure interval is built from the minimum of the four corner products.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat comparison is decidable.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def ratMin (a b : Rat) : Rat :=
  if a ≤ b then a else b

-- CEP:WHAT: The left argument is bounded above by the maximum.
-- CEP:WHY: The corner-product enclosure proofs chain memberships into the fourfold maximum through the four order lemmas of ratMax and ratMin.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMaxLeLeft (a b : Rat) : a ≤ ratMax a b := by
  show a ≤ (if a ≤ b then b else a)
  by_cases h : a ≤ b
  · rw [ite_eq_left h]
    exact h
  · rw [ite_eq_right h]
    exact Rat.le_refl

-- CEP:WHAT: The right argument is bounded above by the maximum.
-- CEP:WHY: The second ratMax order lemma for the corner-product enclosure chains.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMaxLeRight (a b : Rat) : b ≤ ratMax a b := by
  show b ≤ (if a ≤ b then b else a)
  by_cases h : a ≤ b
  · rw [ite_eq_left h]
    exact Rat.le_refl
  · rw [ite_eq_right h]
    exact Rat.le_of_lt (Rat.not_le.mp h)

-- CEP:WHAT: The minimum is bounded above by the left argument.
-- CEP:WHY: The first ratMin order lemma for the corner-product enclosure chains.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMinLeLeft (a b : Rat) : ratMin a b ≤ a := by
  show (if a ≤ b then a else b) ≤ a
  by_cases h : a ≤ b
  · rw [ite_eq_left h]
    exact Rat.le_refl
  · rw [ite_eq_right h]
    exact Rat.le_of_lt (Rat.not_le.mp h)

-- CEP:WHAT: The minimum is bounded above by the right argument.
-- CEP:WHY: The second ratMin order lemma for the corner-product enclosure chains.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMinLeRight (a b : Rat) : ratMin a b ≤ b := by
  show (if a ≤ b then a else b) ≤ b
  by_cases h : a ≤ b
  · rw [ite_eq_left h]
    exact h
  · rw [ite_eq_right h]
    exact Rat.le_refl

/- Section 3: nonpositive multiplication monotonicity. -/

-- CEP:WHAT: Multiplying an order p ≤ q on the left by a nonpositive factor reverses it: r * q ≤ r * p.
-- CEP:WHY: The corner-product enclosure for mixed-sign endpoints needs the sign-reversal case of multiplication monotonicity; core Rat lemmas provide only the non-negative-factor versions, so this is the nonpositive left-factor version derived through negation.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires r ≤ 0, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMulLeMulOfNonposLeft {p q r : Rat} (hp : p ≤ q) (hr : r ≤ 0) : r * q ≤ r * p := by
  have hnr : (0:Rat) ≤ -r := by rw [Rat.le_neg_iff, Rat.neg_zero]; exact hr
  have step : (-r) * p ≤ (-r) * q := Rat.mul_le_mul_of_nonneg_left hp hnr
  rw [Rat.neg_mul, Rat.neg_mul] at step
  exact Rat.neg_le_neg_iff.mp step

-- CEP:WHAT: Multiplying an order p ≤ q on the right by a nonpositive factor reverses it: q * r ≤ p * r.
-- CEP:WHY: The right-factor version of the sign-reversing multiplication monotonicity used by the mixed-sign corner-product enclosure.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires r ≤ 0, stated as an explicit hypothesis.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratMulLeMulOfNonposRight {p q r : Rat} (hp : p ≤ q) (hr : r ≤ 0) : q * r ≤ p * r := by
  have hnr : (0:Rat) ≤ -r := by rw [Rat.le_neg_iff, Rat.neg_zero]; exact hr
  have step : p * (-r) ≤ q * (-r) := Rat.mul_le_mul_of_nonneg_right hp hnr
  rw [Rat.mul_neg, Rat.mul_neg] at step
  exact Rat.neg_le_neg_iff.mp step

/- Section 4: the interval operations and their soundness (design.md section 15.2). -/

-- CEP:WHAT: The endpoint sum interval.
-- CEP:WHY: The addition enclosure of design.md section 15.2: summing the endpoint pairs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; addIntervalSound below.
def addInterval (a b : RatInterval) : RatInterval :=
  ⟨a.lo + b.lo, a.hi + b.hi⟩

-- CEP:WHAT: THE addition containment theorem: the sum of members of two intervals is a member of the endpoint-sum interval.
-- CEP:WHY: design.md section 15.2 requires the result of an operation to enclose every value consistent with the inputs; this is the enclosure for addition, proved by the two order-law chains through the core additivity-of-order lemmas.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem addIntervalSound (x y : Rat) (a b : RatInterval) (hxa : memI x a) (hyb : memI y b) :
    memI (x + y) (addInterval a b) := by
  refine ⟨?_, ?_⟩
  · exact Rat.le_trans ((Rat.add_le_add_right (a := a.lo) (b := x) (c := b.lo)).mpr hxa.1)
      ((Rat.add_le_add_left (a := b.lo) (b := y) (c := x)).mpr hyb.1)
  · exact Rat.le_trans ((Rat.add_le_add_right (a := x) (b := a.hi) (c := y)).mpr hxa.2)
      ((Rat.add_le_add_left (a := y) (b := b.hi) (c := a.hi)).mpr hyb.2)

-- CEP:WHAT: The endpoint-negation interval.
-- CEP:WHY: The negation enclosure of design.md section 15.2: negating and exchanging the endpoints.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; negIntervalSound below.
def negInterval (a : RatInterval) : RatInterval :=
  ⟨-a.hi, -a.lo⟩

-- CEP:WHAT: The negation containment theorem: the negation of a member of an interval is a member of the endpoint-negation interval.
-- CEP:WHY: The enclosure for negation, proved by the order-reversal of Rat negation on both bounds.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem negIntervalSound (x : Rat) (a : RatInterval) (hxa : memI x a) :
    memI (-x) (negInterval a) :=
  ⟨Rat.neg_le_neg hxa.2, Rat.neg_le_neg hxa.1⟩

-- CEP:WHAT: The subtraction interval: addition of the negation interval.
-- CEP:WHY: The subtraction enclosure of design.md section 15.2, composed from the negation and addition enclosures so that its soundness is a composition of the two already-verified operations.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The definition is the composition addInterval a (negInterval b).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; subIntervalSound below.
def subInterval (a b : RatInterval) : RatInterval :=
  addInterval a (negInterval b)

-- CEP:WHAT: The subtraction containment theorem: the difference of members of two intervals is a member of the subtraction interval.
-- CEP:WHY: The enclosure for subtraction, proved by rewriting the difference as a sum with a negation and applying the negation and addition containment theorems.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem subIntervalSound (x y : Rat) (a b : RatInterval) (hxa : memI x a) (hyb : memI y b) :
    memI (x - y) (subInterval a b) := by
  rw [Rat.sub_eq_add_neg]
  exact addIntervalSound x (-y) a (negInterval b) hxa (negIntervalSound y b hyb)

-- CEP:WHAT: The multiplication interval: the minimum and maximum of the four corner products of the endpoint pairs.
-- CEP:WHY: The multiplication enclosure of design.md section 15.2 over exact rationals; the four corner products of the endpoint cross product bound the bilinear product on the box, and their min and max form the enclosure that mulIntervalSound proves below.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: No endpoint-ordering or sign hypothesis is needed: the membership hypotheses of the soundness theorem already force the bounds.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; mulIntervalSound below.
def mulInterval (a b : RatInterval) : RatInterval :=
  ⟨ratMin (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi)),
   ratMax (ratMax (a.lo * b.lo) (a.lo * b.hi)) (ratMax (a.hi * b.lo) (a.hi * b.hi))⟩

-- CEP:WHAT: The upper bound half of multiplication containment: the product of two interval members is bounded above by the maximum of the four corner products.
-- CEP:WHY: design.md section 15.2's enclosure requirement for multiplication, upper half; the proof is the sign case analysis of the bilinear product on the box (the multiplier's sign picks the active endpoint, and each endpoint's sign picks the corner).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Membership supplies both endpoint bounds; no ordering hypothesis is required.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem mulIntervalUpper (x y : Rat) (a b : RatInterval) (hxa : memI x a) (hyb : memI y b) :
    x * y ≤ (mulInterval a b).hi := by
  show x * y ≤ ratMax (ratMax (a.lo * b.lo) (a.lo * b.hi)) (ratMax (a.hi * b.lo) (a.hi * b.hi))
  rcases Rat.le_total (a := (0:Rat)) (b := y) with hyn | hyn
  · rcases Rat.le_total (a := a.hi) (b := (0:Rat)) with hah | hah
    · have s1 : x * y ≤ a.hi * y := Rat.mul_le_mul_of_nonneg_right hxa.2 hyn
      have s2 : a.hi * y ≤ a.hi * b.lo := ratMulLeMulOfNonposLeft hyb.1 hah
      have s3 : a.hi * b.lo ≤ ratMax (a.hi * b.lo) (a.hi * b.hi) := ratMaxLeLeft _ _
      have s4 : ratMax (a.hi * b.lo) (a.hi * b.hi) ≤ ratMax (ratMax (a.lo * b.lo) (a.lo * b.hi))
          (ratMax (a.hi * b.lo) (a.hi * b.hi)) := ratMaxLeRight _ _
      exact Rat.le_trans (Rat.le_trans (Rat.le_trans s1 s2) s3) s4
    · have s1 : x * y ≤ a.hi * y := Rat.mul_le_mul_of_nonneg_right hxa.2 hyn
      have s2 : a.hi * y ≤ a.hi * b.hi := Rat.mul_le_mul_of_nonneg_left hyb.2 hah
      have s3 : a.hi * b.hi ≤ ratMax (a.hi * b.lo) (a.hi * b.hi) := ratMaxLeRight _ _
      have s4 : ratMax (a.hi * b.lo) (a.hi * b.hi) ≤ ratMax (ratMax (a.lo * b.lo) (a.lo * b.hi))
          (ratMax (a.hi * b.lo) (a.hi * b.hi)) := ratMaxLeRight _ _
      exact Rat.le_trans (Rat.le_trans (Rat.le_trans s1 s2) s3) s4
  · rcases Rat.le_total (a := a.lo) (b := (0:Rat)) with hal | hal
    · have s1 : x * y ≤ a.lo * y := ratMulLeMulOfNonposRight hxa.1 hyn
      have s2 : a.lo * y ≤ a.lo * b.lo := ratMulLeMulOfNonposLeft hyb.1 hal
      have s3 : a.lo * b.lo ≤ ratMax (a.lo * b.lo) (a.lo * b.hi) := ratMaxLeLeft _ _
      have s4 : ratMax (a.lo * b.lo) (a.lo * b.hi) ≤ ratMax (ratMax (a.lo * b.lo) (a.lo * b.hi))
          (ratMax (a.hi * b.lo) (a.hi * b.hi)) := ratMaxLeLeft _ _
      exact Rat.le_trans (Rat.le_trans (Rat.le_trans s1 s2) s3) s4
    · have s1 : x * y ≤ a.lo * y := ratMulLeMulOfNonposRight hxa.1 hyn
      have s2 : a.lo * y ≤ a.lo * b.hi := Rat.mul_le_mul_of_nonneg_left hyb.2 hal
      have s3 : a.lo * b.hi ≤ ratMax (a.lo * b.lo) (a.lo * b.hi) := ratMaxLeRight _ _
      have s4 : ratMax (a.lo * b.lo) (a.lo * b.hi) ≤ ratMax (ratMax (a.lo * b.lo) (a.lo * b.hi))
          (ratMax (a.hi * b.lo) (a.hi * b.hi)) := ratMaxLeLeft _ _
      exact Rat.le_trans (Rat.le_trans (Rat.le_trans s1 s2) s3) s4

-- CEP:WHAT: The lower bound half of multiplication containment: the minimum of the four corner products is bounded above by the product of two interval members.
-- CEP:WHY: design.md section 15.2's enclosure requirement for multiplication, lower half, by the symmetric sign case analysis.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Membership supplies both endpoint bounds; no ordering hypothesis is required.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem mulIntervalLower (x y : Rat) (a b : RatInterval) (hxa : memI x a) (hyb : memI y b) :
    (mulInterval a b).lo ≤ x * y := by
  show ratMin (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi)) ≤ x * y
  rcases Rat.le_total (a := (0:Rat)) (b := y) with hyn | hyn
  · rcases Rat.le_total (a := a.lo) (b := (0:Rat)) with hal | hal
    · have s0a : ratMin (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi))
            ≤ ratMin (a.lo * b.lo) (a.lo * b.hi) :=
          ratMinLeLeft (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi))
      have s0b : ratMin (a.lo * b.lo) (a.lo * b.hi) ≤ a.lo * b.hi :=
          ratMinLeRight (a.lo * b.lo) (a.lo * b.hi)
      have s1 : a.lo * b.hi ≤ a.lo * y := ratMulLeMulOfNonposLeft hyb.2 hal
      have s2 : a.lo * y ≤ x * y := Rat.mul_le_mul_of_nonneg_right hxa.1 hyn
      exact Rat.le_trans (Rat.le_trans (Rat.le_trans s0a s0b) s1) s2
    · have s0a : ratMin (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi))
            ≤ ratMin (a.lo * b.lo) (a.lo * b.hi) :=
          ratMinLeLeft (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi))
      have s0b : ratMin (a.lo * b.lo) (a.lo * b.hi) ≤ a.lo * b.lo :=
          ratMinLeLeft (a.lo * b.lo) (a.lo * b.hi)
      have s1 : a.lo * b.lo ≤ a.lo * y := Rat.mul_le_mul_of_nonneg_left hyb.1 hal
      have s2 : a.lo * y ≤ x * y := Rat.mul_le_mul_of_nonneg_right hxa.1 hyn
      exact Rat.le_trans (Rat.le_trans (Rat.le_trans s0a s0b) s1) s2
  · rcases Rat.le_total (a := a.hi) (b := (0:Rat)) with hah | hah
    · have s0a : ratMin (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi))
            ≤ ratMin (a.hi * b.lo) (a.hi * b.hi) :=
          ratMinLeRight (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi))
      have s0b : ratMin (a.hi * b.lo) (a.hi * b.hi) ≤ a.hi * b.hi :=
          ratMinLeRight (a.hi * b.lo) (a.hi * b.hi)
      have s1 : a.hi * b.hi ≤ a.hi * y := ratMulLeMulOfNonposLeft hyb.2 hah
      have s2 : a.hi * y ≤ x * y := ratMulLeMulOfNonposRight hxa.2 hyn
      exact Rat.le_trans (Rat.le_trans (Rat.le_trans s0a s0b) s1) s2
    · have s0a : ratMin (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi))
            ≤ ratMin (a.hi * b.lo) (a.hi * b.hi) :=
          ratMinLeRight (ratMin (a.lo * b.lo) (a.lo * b.hi)) (ratMin (a.hi * b.lo) (a.hi * b.hi))
      have s0b : ratMin (a.hi * b.lo) (a.hi * b.hi) ≤ a.hi * b.lo :=
          ratMinLeLeft (a.hi * b.lo) (a.hi * b.hi)
      have s1 : a.hi * b.lo ≤ a.hi * y := Rat.mul_le_mul_of_nonneg_left hyb.1 hah
      have s2 : a.hi * y ≤ x * y := ratMulLeMulOfNonposRight hxa.2 hyn
      exact Rat.le_trans (Rat.le_trans (Rat.le_trans s0a s0b) s1) s2

-- CEP:WHAT: THE multiplication containment theorem: the product of members of two intervals is a member of the four-corner interval, in full sign generality.
-- CEP:WHY: design.md section 15.2's enclosure requirement for multiplication, composed from the lower and upper halves; the theorem makes no endpoint-ordering or non-negativity restriction, so the enclosure is a certificate for every sign pattern.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Nothing beyond the two membership hypotheses is assumed; no endpoint ordering or sign condition is required (the membership bounds alone force the four-corner enclosure).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem mulIntervalSound (x y : Rat) (a b : RatInterval) (hxa : memI x a) (hyb : memI y b) :
    memI (x * y) (mulInterval a b) :=
  ⟨mulIntervalLower x y a b hxa hyb, mulIntervalUpper x y a b hxa hyb⟩

/- Section 5: midpoint membership and monotone widening. -/

-- CEP:WHAT: Doubling a rational is the self-sum.
-- CEP:WHY: The midpoint membership proof multiplies both sides of the bound by the nonzero factor two and cancels; this is the doubling equation it needs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratTwoMul (r : Rat) : (2:Rat) * r = r + r := by
  have h2 : (2:Rat) = (1:Rat) + (1:Rat) := by norm_cast
  rw [h2, Rat.add_mul, Rat.one_mul]

-- CEP:WHAT: The midpoint of an interval.
-- CEP:WHY: The midpoint-style witness of design.md's interval reasoning: the average of the endpoints.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The divisor two is nonzero.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; midOfMem below.
def midOf (a : RatInterval) : Rat :=
  (a.lo + a.hi) / 2

-- CEP:WHAT: An ordered interval contains its midpoint.
-- CEP:WHY: design.md section 15.2 requires intervals to carry their consistent values; the midpoint witness certifies non-emptiness of every ordered interval (lo ≤ hi).
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires lo ≤ hi, stated as an explicit hypothesis; an unordered interval is empty and contains nothing.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem midOfMem (a : RatInterval) (h : a.lo ≤ a.hi) : memI (midOf a) a := by
  have h2 : (2:Rat) ≠ 0 := by decide
  have hm : midOf a * 2 = a.lo + a.hi := Rat.div_mul_cancel h2
  refine ⟨?_, ?_⟩
  · refine Rat.le_of_mul_le_mul_left (c := (2:Rat)) ?_ (by decide)
    rw [ratTwoMul, Rat.mul_comm (2:Rat) (midOf a), hm]
    exact (Rat.add_le_add_left (a := a.lo) (b := a.hi) (c := a.lo)).mpr h
  · refine Rat.le_of_mul_le_mul_right (c := (2:Rat)) ?_ (by decide)
    rw [hm, Rat.mul_comm a.hi (2:Rat), ratTwoMul]
    exact (Rat.add_le_add_right (a := a.lo) (b := a.hi) (c := a.hi)).mpr h

-- CEP:WHAT: Monotone widening preserves membership: a member of an interval remains a member of any interval whose lower endpoint drops and whose upper endpoint rises.
-- CEP:WHY: design.md section 15.2's enclosure reasoning is monotone in the endpoints: widening an interval can only add values, never lose them; this is the transitivity statement of that monotonicity.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the two widening inequalities, stated as explicit hypotheses.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem intervalWidenMem {x : Rat} {a : RatInterval} (hxa : memI x a) {lo hi : Rat}
    (hlo : lo ≤ a.lo) (hhi : a.hi ≤ hi) : memI x ⟨lo, hi⟩ :=
  ⟨Rat.le_trans hlo hxa.1, Rat.le_trans hxa.2 hhi⟩
