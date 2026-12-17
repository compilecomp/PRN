/- CEP:FILE: formal/PrnCore/SBI/AbcPosterior.lean
CEP:WHAT: The finite-space ABC layer of design.md section 69.4: the ABC model (a Bayesian prior model plus an observation metric), the uniform-kernel ABC posterior mass and its normalizer (the ABC acceptance probability), the normalization theorem for every positive tolerance, the theorem that the acceptance probability equals the prior predictive probability of the tolerance ball, the pointwise exactness theorems (the kernel is the point mass and the ABC posterior equals the true posterior for small enough tolerances), and the existence of such a small tolerance on a finite observation domain.
CEP:WHY: design.md section 69.4 requires the Lean formalization to prove, on finite parameter and observation spaces, that the ABC posterior with a uniform kernel is normalized for every positive tolerance, that it converges to the true posterior as the tolerance tends to zero (stated finitely: for a small enough tolerance the kernel is the point mass and the ABC posterior equals the true posterior), and that the ABC acceptance probability equals the prior predictive probability of the tolerance ball, so rejection sampling's acceptance rate is computable; these are the three guarantees the Python ABC module (prn_core/sbi/abc.py) numerically mirrors.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every division of the normalization and positivity layer is by a positive acceptance probability or evidence mass and carries its positivity as an explicit hypothesis; the two point-mass identity theorems divide by the evidence mass in their statements but carry no positivity precondition because their equations hold unconditionally; conditioning on zero-mass observations is not claimed. No target was dropped or weakened.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.Basic supplies Prob, FiniteDistribution, and ratZeroLtOne; PrnCore.Probability.Distribution supplies the filter and sum-congruence helpers; PrnCore.Bayesian.Prior supplies the PriorModel, the prior predictive, and the rational sum helpers; PrnCore.Bayesian.Posterior supplies the true posterior mass and the evidence mass. Domains are finite lists; masses outside a domain list are unconstrained.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/SBI/AbcPosterior.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/SBI/AbcPosterior.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Probability.Distribution
import PrnCore.Bayesian.Prior
import PrnCore.Bayesian.Posterior

/- Section 1: rational helpers for tolerance arithmetic. -/

-- CEP:WHAT: Strictness transport: a strictly below b and b at most c gives a strictly below c.
-- CEP:WHY: The half-tolerance and acceptance-positivity proofs chain a strict and a non-strict order; Lean core's Rat lemmas carry only the non-strict transitivity, so the strict variant is derived once here.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_iff_le_and_not_ge and Rat.le_trans of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratLtOfLtOfLe (a b c : Rat) (h1 : a < b) (h2 : b ≤ c) : a < c := by
  have hale : a ≤ c := Rat.le_trans (Rat.le_of_lt h1) h2
  refine (Rat.lt_iff_le_and_not_ge (a := a) (b := c)).mpr ⟨hale, ?_⟩
  intro hcge
  have hba : b ≤ a := Rat.le_trans h2 hcge
  have hnge : ¬ b ≤ a := (Rat.lt_iff_le_and_not_ge (a := a) (b := b)).mp h1 |>.2
  exact hnge hba

-- CEP:WHAT: Strictness transport: a at most b and b strictly below c gives a strictly below c.
-- CEP:WHY: Tolerance arguments mix a non-strict minimum with a strict separation; this is the other strictness direction.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat.lt_iff_le_and_not_ge and Rat.le_trans of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratLtOfLeOfLt (a b c : Rat) (h1 : a ≤ b) (h2 : b < c) : a < c := by
  have hale : a ≤ c := Rat.le_trans h1 (Rat.le_of_lt h2)
  refine (Rat.lt_iff_le_and_not_ge (a := a) (b := c)).mpr ⟨hale, ?_⟩
  intro hcge
  have hcb : c ≤ b := Rat.le_trans hcge h1
  have hnge : ¬ c ≤ b := (Rat.lt_iff_le_and_not_ge (a := b) (b := c)).mp h2 |>.2
  exact hnge hcb

-- CEP:WHAT: Zero is less than one plus one on the rationals.
-- CEP:WHY: The half-tolerance lemmas divide by one plus one; its positivity is the divisor precondition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratZeroLtOne from PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratZeroLtOnePlusOne : (0 : Rat) < 1 + 1 := by
  have h1 : (0 : Rat) + 1 < 1 + 1 := Rat.add_lt_add_right.mpr ratZeroLtOne
  rw [Rat.zero_add] at h1
  exact ratLtOfLtOfLe 0 1 (1 + 1) ratZeroLtOne (Rat.le_of_lt h1)

-- CEP:WHAT: One plus one is a non-zero rational.
-- CEP:WHY: Dividing by one plus one requires a non-zero divisor, stated as an explicit hypothesis.
-- CEP:ASSUMES: ratZeroLtOnePlusOne.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratOnePlusOneNeZero : (1 : Rat) + 1 ≠ 0 :=
  ratPosNe (1 + 1) ratZeroLtOnePlusOne

-- CEP:WHAT: Multiplying by one plus one is adding the number to itself.
-- CEP:WHY: The half-tolerance lemmas compare a bound with its double; the doubling identity is this lemma.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratMulOnePlusOne (r : Rat) : r * (1 + 1) = r + r := by
  rw [Rat.mul_add, Rat.mul_one]

-- CEP:WHAT: Half of a positive rational is positive.
-- CEP:WHY: The separating-tolerance existence proof halves a positive uniform bound; the half stays positive.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratZeroLtOnePlusOne.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratHalfPos (r : Rat) (hr : 0 < r) : 0 < r / (1 + 1) := by
  have hcancel : r / (1 + 1) * (1 + 1) = r :=
    Rat.div_mul_cancel (ratOnePlusOneNeZero)
  rcases (show (0 : Rat) ≤ r / (1 + 1) ∨ r / (1 + 1) ≤ 0 from Rat.le_total) with h | h
  · exact Rat.lt_of_le_of_ne h (fun hzero => by
      rw [hzero.symm, Rat.mul_comm (0 : Rat) (1 + 1), Rat.mul_zero] at hcancel
      rw [← hcancel] at hr
      exact Rat.lt_irrefl hr)
  · exfalso
    have hle : r / (1 + 1) * (1 + 1) ≤ 0 * (1 + 1) :=
      Rat.mul_le_mul_of_nonneg_right h (Rat.le_of_lt ratZeroLtOnePlusOne)
    rw [hcancel, Rat.mul_comm (0 : Rat) (1 + 1), Rat.mul_zero] at hle
    have hbad : r = 0 := Rat.le_antisymm hle (Rat.le_of_lt hr)
    rw [hbad] at hr
    exact Rat.lt_irrefl hr

-- CEP:WHAT: Half of a positive rational is strictly below it.
-- CEP:WHY: The separating-tolerance existence proof halves a uniform bound to make it strictly smaller than every distance it must undercut.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratZeroLtOnePlusOne.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratHalfLt (r : Rat) (hr : 0 < r) : r / (1 + 1) < r := by
  have hcancel : r / (1 + 1) * (1 + 1) = r :=
    Rat.div_mul_cancel (ratOnePlusOneNeZero)
  have h3 : (0 : Rat) + r < r + r := Rat.add_lt_add_right.mpr hr
  rw [Rat.zero_add, ← ratMulOnePlusOne] at h3
  have h5 : r / (1 + 1) * (1 + 1) < r * (1 + 1) := by
    rw [hcancel]
    exact h3
  exact (Rat.mul_lt_mul_right (a := r / (1 + 1)) (b := r) (c := 1 + 1)
    ratZeroLtOnePlusOne).mp h5

-- CEP:WHAT: Moving a subtraction: x minus y plus (y minus z) equals x minus z.
-- CEP:WHY: The ball and composition lemmas rearrange double subtractions over rational addition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat addition and subtraction lemmas of Lean core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAddSubSub (x y z : Rat) : x + (y - z) = x + y - z := by
  rw [Rat.sub_eq_add_neg, Rat.sub_eq_add_neg, ← Rat.add_assoc]

-- CEP:WHAT: The telescoping rearrangement: x minus y plus (y minus z) equals x minus z.
-- CEP:WHY: Triangle-style bounds over rational cells reduce to this rearrangement.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratAddSubSub.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSubAddSub (x y z : Rat) : x - y + (y - z) = x - z := by
  rw [ratAddSubSub, Rat.sub_add_cancel]

-- CEP:WHAT: Rotating a triple product: a times b times c equals b times c times a.
-- CEP:WHY: The acceptance-probability proof folds constants out of map sums in both multiplication orders; this rotation rewrites one order into the other.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratMulRotate (a b c : Rat) : a * b * c = b * c * a := by
  rw [Rat.mul_assoc, Rat.mul_comm a (b * c)]

-- CEP:WHAT: Pointwise order on summands gives the order of the map sums.
-- CEP:WHY: The acceptance probability lower bound sums a pointwise inequality over the prior support.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumLeCongr {α : Type} (l : List α) (f g : α → Rat) (h : ∀ x ∈ l, f x ≤ g x) :
    (l.map f).sum ≤ (l.map g).sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    exact Rat.le_trans (Rat.add_le_add_right.mpr (h head List.mem_cons_self))
      (Rat.add_le_add_left.mpr (ih (fun x hx => h x (List.mem_cons_of_mem _ hx))))

-- CEP:WHAT: A weighted map sum dominates the weight-one element: if y0 is in the list and its weight is one, the weight-times-function map sum is at least the function at y0.
-- CEP:WHY: The simulator ball probability dominates the point observation probability because the uniform kernel at the observation itself is one; this lemma performs that domination inside the finite sum.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Weights are non-negative and the function is non-negative everywhere.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumGePoint {α : Type} (l : List α) (f w : α → Rat) (y0 : α) (hy0 : y0 ∈ l)
    (hw0 : w y0 = 1) (hw : ∀ y, 0 ≤ w y) (hf : ∀ y, 0 ≤ f y) :
    f y0 ≤ (l.map (fun y => w y * f y)).sum := by
  induction l with
  | nil => exact absurd hy0 (by simp)
  | cons head tail ih =>
    rcases List.mem_cons.mp hy0 with hhead | htail
    · have hw0' : w head = 1 := by
        rw [← hhead]
        exact hw0
      rw [hhead, List.map_cons, List.sum_cons, hw0', Rat.one_mul]
      have hrest : (0 : Rat) ≤ (tail.map (fun y => w y * f y)).sum :=
        nonnegSumMap tail (fun y => w y * f y)
          (fun y _ => Rat.mul_nonneg (hw y) (hf y))
      calc f head = f head + 0 := (Rat.add_zero (f head)).symm
        _ ≤ f head + (tail.map (fun y => w y * f y)).sum := Rat.add_le_add_left.mpr hrest
    · rw [List.map_cons, List.sum_cons]
      have hterm : (0 : Rat) ≤ w head * f head := Rat.mul_nonneg (hw head) (hf head)
      have hrest : f y0 ≤ (tail.map (fun y => w y * f y)).sum := ih htail
      have h2 : (tail.map (fun y => w y * f y)).sum
          ≤ w head * f head + (tail.map (fun y => w y * f y)).sum := by
        have h3 : (0 : Rat) + (tail.map (fun y => w y * f y)).sum
            ≤ w head * f head + (tail.map (fun y => w y * f y)).sum :=
          Rat.add_le_add_right.mpr hterm
        rw [Rat.zero_add] at h3
        exact h3
      exact Rat.le_trans hrest h2

/- Section 2: the ABC model. -/

-- CEP:WHAT: The ABC model: a Bayesian prior model (prior over parameters, shared observation domain, and the simulator kernel table) plus an observation metric that vanishes on the diagonal and strictly separates distinct observations.
-- CEP:WHY: design.md section 69.1 models a simulator that generates observations from a parameter; in the finite formalization the declared simulator is the row-normalized kernel table of the PriorModel, and the metric supplies the tolerance geometry of the uniform kernel.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed model cannot be constructed.
-- CEP:ASSUMES: Parameters and observations are natural numbers in the discrete core; the prior support and the observation domain are finite lists.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; theorems below.
-- CEP:SECURITY: no untrusted input.
structure AbcModel where
  model : PriorModel
  dist : Nat → Nat → Prob
  distSelf : ∀ x, dist x x = 0
  distSep : ∀ x y, x ≠ y → 0 < dist x y

/- Section 3: the uniform kernel, the ABC posterior mass, and the acceptance probability. -/

-- CEP:WHAT: The uniform-kernel indicator of the tolerance ball: one if the distance from the observation x to y is at most the tolerance epsilon, zero otherwise.
-- CEP:WHY: The uniform kernel of design.md section 69.4 is the indicator of the tolerance ball; the Bool form keeps the kernel and the filtered ball on one representation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The tolerance is a rational; the metric comes from the model.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def abcInBall (m : AbcModel) (ε : Rat) (x y : Nat) : Bool :=
  decide (m.dist x y ≤ ε)

-- CEP:WHAT: The uniform kernel of tolerance epsilon: one inside the tolerance ball, zero outside.
-- CEP:WHY: The ABC posterior of design.md section 69.4 weights the prior by the integral of this kernel against the simulator distribution.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def abcKernel (m : AbcModel) (ε : Rat) (x y : Nat) : Prob :=
  if abcInBall m ε x y then 1 else 0

-- CEP:WHAT: The ball indicator is true inside the ball.
-- CEP:WHY: Pointwise kernel values reduce through the indicator values.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcInBallTrue (m : AbcModel) (ε : Rat) (x y : Nat) (h : m.dist x y ≤ ε) :
    abcInBall m ε x y = true := decide_eq_true h

-- CEP:WHAT: The ball indicator is false outside the ball.
-- CEP:WHY: Pointwise kernel values reduce through the indicator values.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcInBallFalse (m : AbcModel) (ε : Rat) (x y : Nat) (h : ¬ m.dist x y ≤ ε) :
    abcInBall m ε x y = false := decide_eq_false h

-- CEP:WHAT: The kernel is one on a ball point.
-- CEP:WHY: Every kernel manipulation first reduces to the two pointwise values.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcKernelOne (m : AbcModel) (ε : Rat) (x y : Nat) (h : m.dist x y ≤ ε) :
    abcKernel m ε x y = 1 := by
  unfold abcKernel
  rw [abcInBallTrue m ε x y h]
  simp

-- CEP:WHAT: The kernel is zero outside the ball.
-- CEP:WHY: Every kernel manipulation first reduces to the two pointwise values.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcKernelZero (m : AbcModel) (ε : Rat) (x y : Nat) (h : ¬ m.dist x y ≤ ε) :
    abcKernel m ε x y = 0 := by
  unfold abcKernel
  rw [abcInBallFalse m ε x y h]
  simp

-- CEP:WHAT: The kernel is non-negative.
-- CEP:WHY: The kernel weights are probabilities; non-negativity is one of the two pointwise facts the domination lemma needs.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratZeroLtOne from PrnCore.Basic.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcKernelNonneg (m : AbcModel) (ε : Rat) (x y : Nat) : 0 ≤ abcKernel m ε x y := by
  by_cases h : m.dist x y ≤ ε
  · rw [abcKernelOne m ε x y h]
    exact Rat.le_of_lt ratZeroLtOne
  · rw [abcKernelZero m ε x y h]
    exact Rat.le_refl

-- CEP:WHAT: The kernel times any rational is the ball-indicator times the rational.
-- CEP:WHY: Rewriting kernel-weighted sums into indicator form is the bridge between the acceptance probability and the filtered prior predictive ball mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcKernelMul (m : AbcModel) (ε : Rat) (x y : Nat) (r : Rat) :
    abcKernel m ε x y * r = if abcInBall m ε x y then r else 0 := by
  by_cases hb : abcInBall m ε x y = true
  · rw [ite_eq_left hb, abcKernelOne m ε x y (of_decide_eq_true hb), Rat.one_mul]
  · have hdist : ¬ m.dist x y ≤ ε := fun hcon => hb (decide_eq_true hcon)
    rw [ite_eq_right hb, abcKernelZero m ε x y hdist, Rat.zero_mul]

-- CEP:WHAT: The simulator ball probability: the kernel-weighted sum of the simulator kernel over the observation domain, for one parameter.
-- CEP:WHY: This is the probability that a simulated observation lands inside the tolerance ball of the observed one; the ABC posterior numerator is the prior mass times this ball probability.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The observation domain is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def abcBallProb (m : AbcModel) (ε : Rat) (x θ : Nat) : Prob :=
  (m.model.yDomain.map (fun y => abcKernel m ε x y * m.model.likelihood y θ)).sum

-- CEP:WHAT: The unnormalized ABC posterior mass: the prior mass times the simulator ball probability.
-- CEP:WHY: design.md section 69.4 defines the ABC posterior as the prior reweighted by the tolerance-ball probability of the simulated data; this is its numerator.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The prior support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def abcNumerator (m : AbcModel) (ε : Rat) (x θ : Nat) : Prob :=
  m.model.prior.mass θ * abcBallProb m ε x θ

-- CEP:WHAT: The ABC acceptance probability: the prior-weighted sum of the numerators over the prior support.
-- CEP:WHY: The normalizer of the ABC posterior and the acceptance rate of rejection sampling; design.md section 69.4 requires it to equal the prior predictive probability of the tolerance ball.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The prior support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; abcAcceptanceProb_eq_ballMass below.
-- CEP:SECURITY: no untrusted input.
def abcAcceptanceProb (m : AbcModel) (ε : Rat) (x : Nat) : Prob :=
  (m.model.prior.domain.map (fun θ => abcNumerator m ε x θ)).sum

-- CEP:WHAT: The ABC posterior mass of a parameter: the numerator divided by the acceptance probability.
-- CEP:WHY: The pointwise quotient whose normalization and exactness are the design.md section 69.4 targets.
-- CEP:STATUS: complete
-- CEP:FAILURE: Division requires a positive acceptance probability; every theorem below carries that hypothesis explicitly.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def abcPosteriorMass (m : AbcModel) (ε : Rat) (x θ : Nat) : Prob :=
  abcNumerator m ε x θ / abcAcceptanceProb m ε x

/- Section 4: the acceptance probability and the ball mass. -/

-- CEP:WHAT: A filtered map sum equals the indicator-weighted map sum over the full list.
-- CEP:WHY: The prior predictive ball mass is a filtered sum; the acceptance probability is an indicator-weighted sum; this lemma is the bridge between the two representations.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumFilterIndicator {α : Type} (l : List α) (f : α → Rat) (p : α → Bool) :
    ((l.filter p).map f).sum = (l.map (fun y => if p y then f y else 0)).sum := by
  induction l with
  | nil => rfl
  | cons head tail ih =>
    by_cases hp : p head = true
    · rw [filter_cons_true p head tail hp, List.map_cons, List.sum_cons,
        List.map_cons, List.sum_cons, ih, ite_eq_left hp]
    · rw [filter_cons_false p head tail hp, List.map_cons, List.sum_cons, ih,
        ite_eq_right hp, Rat.zero_add]

-- CEP:WHAT: The prior predictive probability of the tolerance ball: the prior predictive masses of the ball observations summed over the filtered observation domain.
-- CEP:WHY: design.md section 69.4 states the ABC acceptance probability equals this quantity; this is its canonical definition.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The observation domain is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; abcAcceptanceProb_eq_ballMass below.
-- CEP:SECURITY: no untrusted input.
def abcBallMass (m : AbcModel) (ε : Rat) (x : Nat) : Prob :=
  (m.model.yDomain.filter (fun y => abcInBall m ε x y)).map (priorPredictive m.model) |>.sum

-- CEP:WHAT: The ABC acceptance probability equals the prior predictive probability of the tolerance ball.
-- CEP:WHY: design.md section 69.4 requires exactly this identity, which makes rejection sampling's acceptance rate computable from the prior predictive alone; the proof folds the prior mass into the simulator sum, swaps the double sum, folds the kernel out of the inner sum, and finishes with the filtered ball mass.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The prior support and the observation domain are finite; the simulator rows are normalized (proof-carrying fields of the model).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcAcceptanceProb_eq_ballMass (m : AbcModel) (ε : Rat) (x : Nat) :
    abcAcceptanceProb m ε x = abcBallMass m ε x := by
  have hnum : ∀ θ ∈ m.model.prior.domain, abcNumerator m ε x θ
      = (m.model.yDomain.map
          (fun y => abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ)).sum := by
    intro θ _
    unfold abcNumerator
    rw [sumMulRightConst m.model.yDomain
      (fun y => abcKernel m ε x y * m.model.likelihood y θ) (m.model.prior.mass θ)]
    exact Rat.mul_comm (m.model.prior.mass θ)
      ((m.model.yDomain.map (fun y => abcKernel m ε x y * m.model.likelihood y θ)).sum)
  have hstep1 : abcAcceptanceProb m ε x
      = (m.model.prior.domain.map (fun θ =>
          (m.model.yDomain.map
            (fun y => abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ)).sum)).sum :=
    ratSumCongr m.model.prior.domain _ _ hnum
  have hswap : (m.model.prior.domain.map (fun θ =>
      (m.model.yDomain.map
        (fun y => abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ)).sum)).sum
      = (m.model.yDomain.map (fun y => (m.model.prior.domain.map
          (fun θ => abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ)).sum)).sum :=
    sumSwap m.model.prior.domain m.model.yDomain
      (fun θ y => abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ)
  have hinner : ∀ y ∈ m.model.yDomain,
      (m.model.prior.domain.map
        (fun θ => abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ)).sum
      = abcKernel m ε x y * priorPredictive m.model y := by
    intro y _
    have hrot : ∀ θ ∈ m.model.prior.domain,
        abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ
          = m.model.likelihood y θ * m.model.prior.mass θ * abcKernel m ε x y := by
      intro θ _
      rw [ratMulRotate]
    have hrot2 : (m.model.prior.domain.map
        (fun θ => abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ)).sum
      = (m.model.prior.domain.map
          (fun θ => m.model.likelihood y θ * m.model.prior.mass θ * abcKernel m ε x y)).sum :=
      ratSumCongr m.model.prior.domain _ _ hrot
    rw [hrot2]
    rw [sumMulRightConst m.model.prior.domain
      (fun θ => m.model.likelihood y θ * m.model.prior.mass θ) (abcKernel m ε x y)]
    exact Rat.mul_comm ((m.model.prior.domain.map
      (fun θ => m.model.likelihood y θ * m.model.prior.mass θ)).sum) (abcKernel m ε x y)
  have hstep3 : (m.model.yDomain.map (fun y =>
      (m.model.prior.domain.map
        (fun θ => abcKernel m ε x y * m.model.likelihood y θ * m.model.prior.mass θ)).sum)).sum
      = (m.model.yDomain.map (fun y => abcKernel m ε x y * priorPredictive m.model y)).sum :=
    ratSumCongr m.model.yDomain _ _ hinner
  have hstep4 : (m.model.yDomain.map (fun y => abcKernel m ε x y * priorPredictive m.model y)).sum
      = ((m.model.yDomain.filter (fun y => abcInBall m ε x y)).map
          (priorPredictive m.model)).sum := by
    have hker : ∀ y ∈ m.model.yDomain, abcKernel m ε x y * priorPredictive m.model y
        = if abcInBall m ε x y then priorPredictive m.model y else 0 :=
      fun y _ => abcKernelMul m ε x y (priorPredictive m.model y)
    rw [ratSumCongr m.model.yDomain _ _ hker, ratSumFilterIndicator]
  rw [hstep1, hswap, hstep3]
  exact hstep4

/- Section 5: normalization of the ABC posterior. -/

-- CEP:WHAT: The simulator ball probability is non-negative.
-- CEP:WHY: The ABC numerator inherits non-negativity from the prior mass and the ball probability; the normalized construction needs both.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The observation domain is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcBallProbNonneg (m : AbcModel) (ε : Rat) (x θ : Nat) : 0 ≤ abcBallProb m ε x θ := by
  unfold abcBallProb
  exact nonnegSumMap m.model.yDomain
    (fun y => abcKernel m ε x y * m.model.likelihood y θ)
    (fun y _ => Rat.mul_nonneg (abcKernelNonneg m ε x y) (m.model.likelihoodNonneg y θ))

-- CEP:WHAT: The simulator ball probability dominates the point observation probability when the observation lies in the domain.
-- CEP:WHY: The tolerance ball always contains the observation itself (the metric vanishes on the diagonal and the tolerance is non-negative), so the kernel there is one and the weighted sum dominates the point term.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-negative tolerance and the observation in the domain, both stated as explicit hypotheses.
-- CEP:ASSUMES: ratSumGePoint.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcBallProb_ge_point (m : AbcModel) (ε : Rat) (x θ : Nat) (hε : 0 ≤ ε)
    (hx : x ∈ m.model.yDomain) :
    m.model.likelihood x θ ≤ abcBallProb m ε x θ := by
  have hself : m.dist x x ≤ ε := by
    rw [m.distSelf x]
    exact hε
  have hkernel : abcKernel m ε x x = 1 := abcKernelOne m ε x x hself
  have hge := ratSumGePoint m.model.yDomain (fun y => m.model.likelihood y θ)
    (abcKernel m ε x) x hx hkernel (fun y => abcKernelNonneg m ε x y)
    (fun y => m.model.likelihoodNonneg y θ)
  exact hge

-- CEP:WHAT: The ABC acceptance probability is positive whenever the tolerance is non-negative, the observation lies in the domain, and the observation has positive prior predictive mass.
-- CEP:WHY: The normalization of the ABC posterior divides by the acceptance probability; this lemma supplies its positivity under the standing evidence-mass precondition, mirroring the positive-evidence hypothesis of the Bayesian layer.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the stated positivity hypotheses; conditioning on zero predictive mass is not claimed.
-- CEP:ASSUMES: The prior support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcAcceptanceProb_pos (m : AbcModel) (ε : Rat) (x : Nat) (hε : 0 ≤ ε)
    (hx : x ∈ m.model.yDomain) (hpos : 0 < priorPredictive m.model x) :
    0 < abcAcceptanceProb m ε x := by
  have hpoint : ∀ θ ∈ m.model.prior.domain,
      m.model.prior.mass θ * m.model.likelihood x θ
      ≤ m.model.prior.mass θ * abcBallProb m ε x θ :=
    fun θ _ => Rat.mul_le_mul_of_nonneg_left
      (abcBallProb_ge_point m ε x θ hε hx) (m.model.prior.nonneg θ)
  have hsum : (m.model.prior.domain.map
      (fun θ => m.model.prior.mass θ * m.model.likelihood x θ)).sum
      ≤ (m.model.prior.domain.map (fun θ => abcNumerator m ε x θ)).sum := by
    unfold abcNumerator
    exact ratSumLeCongr m.model.prior.domain
      (fun θ => m.model.prior.mass θ * m.model.likelihood x θ)
      (fun θ => m.model.prior.mass θ * abcBallProb m ε x θ) hpoint
  have hcomm : (m.model.prior.domain.map
      (fun θ => m.model.prior.mass θ * m.model.likelihood x θ)).sum
      = (m.model.prior.domain.map
          (fun θ => m.model.likelihood x θ * m.model.prior.mass θ)).sum :=
    ratSumCongr m.model.prior.domain _ _
      (fun θ _ => Rat.mul_comm (m.model.prior.mass θ) (m.model.likelihood x θ))
  have hfinal : (m.model.prior.domain.map
      (fun θ => m.model.likelihood x θ * m.model.prior.mass θ)).sum
      ≤ abcAcceptanceProb m ε x := by
    rw [← hcomm]
    exact hsum
  exact ratLtOfLtOfLe 0 (priorPredictive m.model x) (abcAcceptanceProb m ε x) hpos hfinal

-- CEP:WHAT: THE ABC posterior as a FiniteDistribution over the prior support, given a positive acceptance probability.
-- CEP:WHY: design.md section 69.4 requires the ABC posterior to be a normalized distribution for every positive tolerance; the construction carries the non-negativity and normalization proofs.
-- CEP:STATUS: complete
-- CEP:FAILURE: The construction requires a positive acceptance probability; the hypothesis is explicit.
-- CEP:ASSUMES: The prior support is finite; the acceptance probability is positive.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; abcPosteriorNormalized below.
-- CEP:SECURITY: no untrusted input.
def abcPosterior (m : AbcModel) (ε : Rat) (x : Nat)
    (hacc : 0 < abcAcceptanceProb m ε x) : FiniteDistribution Nat where
  domain := m.model.prior.domain
  mass := fun θ => abcPosteriorMass m ε x θ
  nonneg := by
    intro θ
    unfold abcPosteriorMass
    exact ratDivNonnegPrior (abcNumerator m ε x θ) (abcAcceptanceProb m ε x)
      (Rat.mul_nonneg (m.model.prior.nonneg θ) (abcBallProbNonneg m ε x θ)) hacc
  normalized := by
    show (m.model.prior.domain.map (fun θ => abcPosteriorMass m ε x θ)).sum = 1
    unfold abcPosteriorMass
    rw [sumMapDivPrior m.model.prior.domain (abcNumerator m ε x) (abcAcceptanceProb m ε x)
      (ratNeZeroOfPosPrior _ hacc)]
    show abcAcceptanceProb m ε x / abcAcceptanceProb m ε x = 1
    rw [ratDivSelfPrior (abcAcceptanceProb m ε x)
      (ratNeZeroOfPosPrior (abcAcceptanceProb m ε x) hacc)]

-- CEP:WHAT: THE ABC posterior normalization theorem: the ABC posterior masses over the prior support sum to one.
-- CEP:WHY: design.md section 69.4, first target: the ABC posterior with a uniform kernel is a normalized distribution for every positive tolerance (under the standing positive-evidence precondition that supplies the positive acceptance probability).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Positive acceptance probability; the construction abcPosterior carries the proof.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcPosteriorNormalized (m : AbcModel) (ε : Rat) (x : Nat)
    (hacc : 0 < abcAcceptanceProb m ε x) :
    (m.model.prior.domain.map (fun θ => abcPosteriorMass m ε x θ)).sum = 1 :=
  (abcPosterior m ε x hacc).normalized

-- CEP:WHAT: THE ABC posterior is normalized for every positive tolerance: under the standing evidence-mass precondition, every positive epsilon yields a normalized ABC posterior without a separate acceptance-probability hypothesis.
-- CEP:WHY: design.md section 69.4, first target, stated in full: the ABC posterior with a uniform kernel is a normalized distribution for every positive epsilon; the acceptance-probability positivity the normalization needs is derived from the standing precondition by abcAcceptanceProb_pos rather than assumed, so the theorem is closed for every positive epsilon outright.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the observation in the domain and positive prior predictive mass, both stated as explicit hypotheses.
-- CEP:ASSUMES: abcAcceptanceProb_pos and abcPosteriorNormalized.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcPosteriorNormalizedForPositiveTolerance (m : AbcModel) (ε : Rat) (x : Nat)
    (hε : 0 < ε) (hx : x ∈ m.model.yDomain) (hpos : 0 < priorPredictive m.model x) :
    (m.model.prior.domain.map (fun θ => abcPosteriorMass m ε x θ)).sum = 1 :=
  abcPosteriorNormalized m ε x
    (abcAcceptanceProb_pos m ε x (Rat.le_of_lt hε) hx hpos)

/- Section 6: pointwise exactness for small tolerances. -/

-- CEP:WHAT: A list is pairwise distinct when every head differs from every later element.
-- CEP:WHY: The point-mass kernel theorem needs the observation domain to list each observation once, so the indicator sum collapses to the single observed entry.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def pairwiseDistinct : List Nat → Prop
  | [] => True
  | head :: tail => (∀ y ∈ tail, y ≠ head) ∧ pairwiseDistinct tail

-- CEP:WHAT: An indicator map sum over a list with no entry equal to x is zero.
-- CEP:WHY: Collapsing the point-mass indicator sum to the single observed entry first zeroes the other entries.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumIndicatorZero (l : List Nat) (f : Nat → Rat) (x : Nat)
    (hne : ∀ y ∈ l, y ≠ x) :
    (l.map (fun y => if y = x then f y else 0)).sum = 0 := by
  induction l with
  | nil => rfl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons,
      ite_eq_right (hne head List.mem_cons_self),
      ih (fun y hy => hne y (List.mem_cons_of_mem _ hy)), Rat.zero_add]

-- CEP:WHAT: An indicator map sum over a pairwise-distinct list containing x equals the function at x.
-- CEP:WHY: The point-mass kernel turns the simulator sum into a single-entry sum; this lemma evaluates it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is pairwise distinct and contains x.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumIndicatorSelf (l : List Nat) (f : Nat → Rat) (x : Nat)
    (hd : pairwiseDistinct l) (hx : x ∈ l) :
    (l.map (fun y => if y = x then f y else 0)).sum = f x := by
  induction l with
  | nil => exact absurd hx (by simp)
  | cons head tail ih =>
    rcases List.mem_cons.mp hx with hhead | htail
    · have hself : (if head = x then f head else 0) = f head := by
        rw [ite_eq_left hhead.symm]
      have hzero : (tail.map (fun y => if y = x then f y else 0)).sum = 0 :=
        ratSumIndicatorZero tail f x (fun y hy =>
          fun hcon => hd.1 y hy (hcon.trans hhead))
      rw [List.map_cons, List.sum_cons, hself, hzero, hhead, Rat.add_zero]
    · have hheadne : head ≠ x := fun hcon => hd.1 x htail hcon.symm
      rw [List.map_cons, List.sum_cons, ite_eq_right hheadne, Rat.zero_add]
      exact ih hd.2 htail

-- CEP:WHAT: The kernel at the observation itself is one for a non-negative tolerance.
-- CEP:WHY: The metric vanishes on the diagonal, so the observation is always inside its own tolerance ball.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-negative tolerance, stated as an explicit hypothesis.
-- CEP:ASSUMES: The metric vanishes on the diagonal (proof-carrying field of the model).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcKernelSelf (m : AbcModel) (ε : Rat) (x : Nat) (hε : 0 ≤ ε) :
    abcKernel m ε x x = 1 := by
  have hself : m.dist x x ≤ ε := by
    rw [m.distSelf x]
    exact hε
  exact abcKernelOne m ε x x hself

-- CEP:WHAT: The kernel is the point mass on the observation for a tolerance below every other distance in the domain.
-- CEP:WHY: design.md section 69.4, second target, kernel half: for a small enough tolerance the uniform kernel is the point mass on the finite observation domain.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a non-negative tolerance and the separation hypothesis, both stated explicitly.
-- CEP:ASSUMES: The observation domain is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcKernelIsPointMass (m : AbcModel) (ε : Rat) (x : Nat) (hε : 0 ≤ ε)
    (hsep : ∀ y ∈ m.model.yDomain, y ≠ x → ε < m.dist x y) :
    ∀ y ∈ m.model.yDomain, abcKernel m ε x y = if y = x then 1 else 0 := by
  intro y hy
  by_cases hyx : y = x
  · rw [hyx, abcKernelSelf m ε x hε]
    simp
  · have hdist : ¬ m.dist x y ≤ ε :=
      fun hle => Rat.lt_irrefl (ratLtOfLeOfLt (m.dist x y) ε (m.dist x y) hle (hsep y hy hyx))
    rw [abcKernelZero m ε x y hdist, ite_eq_right hyx]

-- CEP:WHAT: The simulator ball probability is the point observation probability for a tolerance below every other distance in a pairwise-distinct domain.
-- CEP:WHY: The point-mass kernel collapses the kernel-weighted simulator sum to the single observed entry; this is the sum-level half of the exactness statement.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires the pairwise-distinct domain, the observation in the domain, and the separation hypothesis, all stated explicitly.
-- CEP:ASSUMES: The observation domain is finite and pairwise distinct.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcBallProbPointMass (m : AbcModel) (ε : Rat) (x θ : Nat) (hε : 0 ≤ ε)
    (hdist : pairwiseDistinct m.model.yDomain) (hx : x ∈ m.model.yDomain)
    (hsep : ∀ y ∈ m.model.yDomain, y ≠ x → ε < m.dist x y) :
    abcBallProb m ε x θ = m.model.likelihood x θ := by
  have hcongr : ∀ y ∈ m.model.yDomain, abcKernel m ε x y * m.model.likelihood y θ
      = if y = x then m.model.likelihood y θ else 0 := by
    intro y hy
    by_cases hyx : y = x
    · rw [hyx, abcKernelSelf m ε x hε, Rat.one_mul]
      simp
    · have hdist : ¬ m.dist x y ≤ ε :=
        fun hle => Rat.lt_irrefl (ratLtOfLeOfLt (m.dist x y) ε (m.dist x y) hle (hsep y hy hyx))
      rw [abcKernelZero m ε x y hdist, ite_eq_right hyx, Rat.zero_mul]
  unfold abcBallProb
  rw [ratSumCongr m.model.yDomain _ _ hcongr]
  exact ratSumIndicatorSelf m.model.yDomain (fun y => m.model.likelihood y θ) x hdist hx

-- CEP:WHAT: The ABC numerator equals the true posterior numerator for a small enough tolerance.
-- CEP:WHY: The kernel half of the exactness statement: prior mass times point likelihood is the Bayes numerator.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The hypotheses of abcBallProbPointMass.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcNumeratorPointMass (m : AbcModel) (ε : Rat) (x θ : Nat) (hε : 0 ≤ ε)
    (hdist : pairwiseDistinct m.model.yDomain) (hx : x ∈ m.model.yDomain)
    (hsep : ∀ y ∈ m.model.yDomain, y ≠ x → ε < m.dist x y) :
    abcNumerator m ε x θ = posteriorMass m.model x θ := by
  unfold abcNumerator
  rw [abcBallProbPointMass m ε x θ hε hdist hx hsep]
  exact Rat.mul_comm (m.model.prior.mass θ) (m.model.likelihood x θ)

-- CEP:WHAT: The ABC acceptance probability equals the true evidence mass for a small enough tolerance.
-- CEP:WHY: The normalizers of the ABC posterior and the true posterior coincide at the point-mass tolerance.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The hypotheses of abcNumeratorPointMass.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcAcceptanceProbPointMass (m : AbcModel) (ε : Rat) (x : Nat) (hε : 0 ≤ ε)
    (hdist : pairwiseDistinct m.model.yDomain) (hx : x ∈ m.model.yDomain)
    (hsep : ∀ y ∈ m.model.yDomain, y ≠ x → ε < m.dist x y) :
    abcAcceptanceProb m ε x = evidenceMass m.model x := by
  unfold abcAcceptanceProb evidenceMass
  exact ratSumCongr m.model.prior.domain _ _
    (fun θ _ => abcNumeratorPointMass m ε x θ hε hdist hx hsep)

-- CEP:WHAT: THE ABC posterior equals the true posterior for a small enough tolerance: the ABC posterior mass at every parameter equals the Bayes posterior mass.
-- CEP:WHY: design.md section 69.4, second target, posterior half: for a small enough tolerance the kernel is the point mass and the ABC posterior equals the true posterior, a finite exactness statement.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; the identity holds unconditionally in the evidence mass and carries no positive-evidence precondition, only the stated point-mass hypotheses.
-- CEP:ASSUMES: The hypotheses of abcNumeratorPointMass.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcPosteriorMassEqPosterior (m : AbcModel) (ε : Rat) (x θ : Nat) (hε : 0 ≤ ε)
    (hdist : pairwiseDistinct m.model.yDomain) (hx : x ∈ m.model.yDomain)
    (hsep : ∀ y ∈ m.model.yDomain, y ≠ x → ε < m.dist x y) :
    abcPosteriorMass m ε x θ = posteriorMass m.model x θ / evidenceMass m.model x := by
  unfold abcPosteriorMass
  rw [abcNumeratorPointMass m ε x θ hε hdist hx hsep,
    abcAcceptanceProbPointMass m ε x hε hdist hx hsep]

/- Section 7: the existence of a small enough tolerance. -/

-- CEP:WHAT: Every finite list of positive distances from x to the other entries admits a positive tolerance below all of them (non-strict version: at most every distance).
-- CEP:WHY: The minimum of finitely many positive rationals is positive; the non-strict bound is the stepping stone to the strict one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite; the distances to distinct entries are positive (metric separation).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem existsSmallToleranceAux (m : AbcModel) (x : Nat) : ∀ (ys : List Nat),
    (∀ y ∈ ys, y ≠ x → 0 < m.dist x y) → ∃ ε, 0 < ε ∧ ∀ y ∈ ys, y ≠ x → ε ≤ m.dist x y := by
  intro ys
  induction ys with
  | nil =>
    intro _
    exact ⟨1, ratZeroLtOne, fun y hy => absurd hy (by simp)⟩
  | cons head tail ih =>
    intro hpos
    rcases ih (fun y hy => hpos y (List.mem_cons_of_mem _ hy)) with ⟨εt, htpos, ht⟩
    by_cases hhead : head = x
    · refine ⟨εt, htpos, ?_⟩
      intro y hy hyx
      rcases List.mem_cons.mp hy with hhead' | htail'
      · exact absurd (by rw [hhead', hhead] : y = x) hyx
      · exact ht y htail' hyx
    · have hdpos : 0 < m.dist x head := hpos head List.mem_cons_self hhead
      rcases (show m.dist x head ≤ εt ∨ εt ≤ m.dist x head from
        Rat.le_total (a := m.dist x head) (b := εt)) with hle | hge
      · refine ⟨m.dist x head, hdpos, ?_⟩
        intro y hy hyx
        rcases List.mem_cons.mp hy with hhead' | htail'
        · rw [hhead']
          exact Rat.le_refl
        · exact Rat.le_trans hle (ht y htail' hyx)
      · refine ⟨εt, htpos, ?_⟩
        intro y hy hyx
        rcases List.mem_cons.mp hy with hhead' | htail'
        · rw [hhead']
          exact hge
        · exact ht y htail' hyx

-- CEP:WHAT: Every finite list of positive distances from x to the other entries admits a positive tolerance strictly below all of them.
-- CEP:WHY: design.md section 69.4, second target, existence half: on a finite observation space a small enough tolerance always exists (half of the positive minimum bound).
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: ratHalfPos and ratHalfLt; the metric separates distinct observations.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem existsSmallTolerance (m : AbcModel) (x : Nat) (ys : List Nat)
    (hpos : ∀ y ∈ ys, y ≠ x → 0 < m.dist x y) :
    ∃ ε, 0 < ε ∧ ∀ y ∈ ys, y ≠ x → ε < m.dist x y := by
  rcases existsSmallToleranceAux m x ys hpos with ⟨mbound, hmbpos, hmle⟩
  refine ⟨mbound / (1 + 1), ratHalfPos mbound hmbpos, ?_⟩
  intro y hy hyx
  exact ratLtOfLtOfLe (mbound / (1 + 1)) mbound (m.dist x y) (ratHalfLt mbound hmbpos) (hmle y hy hyx)

-- CEP:WHAT: A small enough tolerance always exists on a finite observation domain, and for every such tolerance the ABC posterior mass equals the true posterior mass.
-- CEP:WHY: design.md section 69.4, second target as one existential statement: the ABC posterior converges to the true posterior as the tolerance tends to zero, stated finitely as the existence of an exact tolerance window.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a pairwise-distinct observation domain containing the observation, stated explicitly; the identity itself carries no evidence-mass precondition.
-- CEP:ASSUMES: The observation domain is finite and pairwise distinct.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem abcPosteriorExactForSmallTolerance (m : AbcModel) (x θ : Nat)
    (hdist : pairwiseDistinct m.model.yDomain) (hx : x ∈ m.model.yDomain) :
    ∃ ε, 0 < ε ∧ abcPosteriorMass m ε x θ
      = posteriorMass m.model x θ / evidenceMass m.model x := by
  have hsep0 : ∀ y ∈ m.model.yDomain, y ≠ x → 0 < m.dist x y :=
    fun y _ hyx => m.distSep x y (Ne.symm hyx)
  rcases existsSmallTolerance m x m.model.yDomain hsep0 with ⟨ε, hεpos, hsep⟩
  exact ⟨ε, hεpos, abcPosteriorMassEqPosterior m ε x θ (Rat.le_of_lt hεpos)
    hdist hx hsep⟩
