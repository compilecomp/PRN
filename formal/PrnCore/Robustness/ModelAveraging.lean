/- CEP:FILE: formal/PrnCore/Robustness/ModelAveraging.lean
CEP:WHAT: The model-averaging layer of PRN-Robustness (design.md 66.3 and 66.5): the weighted posterior list with its total weight and the BMA mixture mass; the mixture normalization theorem (weights nonnegative summing to one give a normalized mixture); the finite model-set posterior (evidence times prior model weight over the normalizing sum) and its normalization; the total-variation distance over a finite support as the summed absolute mass differences halved; and the component bound: the TV distance from the BMA mixture to any one component posterior is at most the total weight of the other components.
CEP:WHY: design.md section 66.5 names these as the formal targets of the robustness subsystem on finite discrete models: BMA mixture normalization, model posterior normalization, and the mixture-to-component TV bound. They are proved here over exact rational arithmetic so prn_core/robustness/bma.py is the numerical counterpart of kernel-checked facts, the same relationship exact.py has to the partition theorems.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: none; every declaration below is a definition or a complete proof with zero sorry.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); PrnCore.Probability.Distribution and PrnCore.Bayesian.Prior supply the frozen rational, list, and distribution helpers. All weighted posteriors share one declared domain; positive normalizers are explicit hypotheses wherever division occurs, mirroring the positive-evidence convention of the Bayesian layer.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Robustness/ModelAveraging.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-REFINEMENT: the model is finite-discrete with rational fidelity: finite model lists, finite shared domains, and exact rational weights, evidences, and masses; the JAX counterpart kernels live in prn_core/robustness/bma.py (model_posterior, bma_mixture, and the bayesian_model_averaging report checked against the mixture-to-component TV bound), so the theorems here certify the exact rational facts that file regresses against on float grids rather than verifying the float code itself; the correspondence is documented per definition in the CEP comments and docs/functions/CS (CS-299 and CS-300).
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Probability.Distribution
import PrnCore.Bayesian.Prior

/- Section 1: rational and list helpers of the robustness layer. -/

-- CEP:WHAT: Adding a nonnegative addend keeps a value below the sum of both.
-- CEP:WHY: The pointwise TV bound and several positivity steps chain x ≤ x + y through this single lemma.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratLeAddSelf (x y : Rat) (hy : 0 ≤ y) : x ≤ x + y := by
  have h1 : x + 0 ≤ x + y := Rat.add_le_add_left.mpr hy
  rw [Rat.add_zero] at h1
  exact h1

-- CEP:WHAT: Doubling a rational is the self-sum.
-- CEP:WHY: The mixture-to-component TV bound halves a summed inequality; multiplying both sides by two turns the halved goal into the doubled one through this equation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratDouble (r : Rat) : (2 : Rat) * r = r + r := by
  have h2 : (2 : Rat) = (1 : Rat) + (1 : Rat) := by norm_cast
  rw [h2, Rat.add_mul, Rat.one_mul]

-- CEP:WHAT: A sum bounded by the doubled bound halves: s ≤ w + w gives s / 2 ≤ w.
-- CEP:WHY: The TV distance is the summed absolute differences halved; this lemma performs the halving step of every TV bound in the robustness layer.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratHalfLeOfDouble (s w : Rat) (hs : s ≤ w + w) : s / 2 ≤ w := by
  have h2 : (2 : Rat) ≠ 0 := by decide
  refine Rat.le_of_mul_le_mul_left (c := (2 : Rat)) ?_ (by decide)
  rw [Rat.mul_comm (2 : Rat) (s / 2), Rat.div_mul_cancel h2, ratDouble w]
  exact hs

-- CEP:WHAT: Subtracting equal heads from two sums leaves the tail difference: a + b - (a + c) = b - c.
-- CEP:WHY: The mixture cell identity cancels the shared weighted component mass against the component's own mass expanded by the unit total weight.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAddSubAddCancel (a b c : Rat) : a + b - (a + c) = b - c := by
  rw [Rat.sub_eq_add_neg, Rat.neg_add]
  calc a + b + (-a + -c) = a + (b + (-a + -c)) := (Rat.add_assoc a b (-a + -c))
    _ = a + ((-a + -c) + b) := by rw [Rat.add_comm b (-a + -c)]
    _ = (a + (-a + -c)) + b := by rw [← Rat.add_assoc a (-a + -c) b]
    _ = ((a + -a) + -c) + b := by rw [← Rat.add_assoc a (-a) (-c)]
    _ = (0 + -c) + b := by rw [Rat.add_neg_cancel a]
    _ = -c + b := by rw [Rat.zero_add]
    _ = b + -c := (Rat.add_comm (-c) b)
    _ = b - c := (Rat.sub_eq_add_neg b c).symm

-- CEP:WHAT: A subtrahend below the minuend's bound keeps the difference nonpositive.
-- CEP:WHY: The absolute-difference bound splits on the sign of the difference; this is the sign fact for the descending branch.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSubNonposOfLe (a b : Rat) (h : a ≤ b) : a - b ≤ 0 := by
  have h1 : a + (-b) ≤ b + (-b) := Rat.add_le_add_right.mpr h
  rw [← Rat.sub_eq_add_neg, ← Rat.sub_eq_add_neg, Rat.sub_self] at h1
  exact h1

-- CEP:WHAT: The absolute difference of two nonnegative rationals is at most their sum.
-- CEP:WHY: Both masses of a TV cell are nonnegative; this bound turns the per-cell absolute difference into the additive bound that sums to the mixture-to-component weight bound.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Both operands are nonnegative, stated as explicit hypotheses.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratAbsSubLe (a b : Rat) (ha : 0 ≤ a) (hb : 0 ≤ b) : Rat.abs (a - b) ≤ a + b := by
  rcases (show a ≤ b ∨ b ≤ a from Rat.le_total) with hle | hle
  · rw [Rat.abs_of_nonpos (ratSubNonposOfLe a b hle), Rat.neg_sub,
      Rat.sub_right_le_iff_le_add, Rat.add_comm a b]
    exact Rat.le_trans (ratLeAddSelf b a ha) (ratLeAddSelf (b + a) a ha)
  · rw [Rat.abs_of_nonneg ((Rat.le_iff_sub_nonneg b a).mp hle), Rat.sub_right_le_iff_le_add]
    exact Rat.le_trans (ratLeAddSelf a b hb) (ratLeAddSelf (a + b) b hb)

-- CEP:WHAT: A finite map of zeros sums to zero.
-- CEP:WHY: The empty mixture has zero mass everywhere; the base case of the mixture sum lemma reduces to this.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem zeroSumGen {α : Type} (l : List α) : (l.map (fun _ => (0 : Rat))).sum = 0 := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil]
  | cons head tail ih => rw [List.map_cons, List.sum_cons, ih, Rat.zero_add]

-- CEP:WHAT: Summing a pointwise sum gives the sum of the two component sums.
-- CEP:WHY: The mixture sum lemma distributes the cons cell's weight term and the tail mixture over the domain; this is the distribution step.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumDistribGen {α : Type} (l : List α) (p q : α → Rat) :
    (l.map (fun x => p x + q x)).sum = (l.map p).sum + (l.map q).sum := by
  induction l with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, List.map_nil, List.sum_nil,
      Rat.add_zero]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, List.map_cons, List.sum_cons,
      ih]
    exact ratAddInterchange (p head) (q head) (tail.map p).sum (tail.map q).sum

-- CEP:WHAT: A constant left factor folds out of a map sum.
-- CEP:WHY: The cons cell of the mixture sum lemma multiplies the component weight onto the component's own mass sum; this folds the weight out.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem sumMulLeft {α : Type} (l : List α) (f : α → Rat) (c : Rat) :
    (l.map (fun x => c * f x)).sum = c * (l.map f).sum := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.mul_zero]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ← Rat.mul_add]

-- CEP:WHAT: Pointwise order on summands gives the order of the map sums.
-- CEP:WHY: Summing the per-cell TV bound over the shared domain goes through the sum of the bounding cells; this is that monotonicity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem ratSumLe {α : Type} (l : List α) (f g : α → Rat) (h : ∀ x ∈ l, f x ≤ g x) :
    (l.map f).sum ≤ (l.map g).sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    exact Rat.le_trans (Rat.add_le_add_right.mpr (h head List.mem_cons_self))
      (Rat.add_le_add_left.mpr (ih (fun x hx => h x (List.mem_cons_of_mem _ hx))))

/- Section 2: Bayesian model averaging over weighted posteriors. -/

-- CEP:WHAT: A weighted posterior: a normalized posterior distribution together with a nonnegative model weight.
-- CEP:WHY: The BMA mixture of design.md 66.3 is the weight-times-mass sum over such components; carrying the weight's nonnegativity in the structure keeps every downstream sum nonnegative by construction.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed component cannot be constructed.
-- CEP:ASSUMES: The posterior is a well-formed FiniteDistribution, carried by its own fields.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; the mixture theorems below.
-- CEP:SECURITY: no untrusted input.
structure WeightedPosterior (α : Type) where
  posterior : FiniteDistribution α
  weight : Prob
  weightNonneg : 0 ≤ weight

-- CEP:WHAT: The total weight of a weighted posterior list.
-- CEP:WHY: The mixture normalization hypothesis is that this sum is one; the component TV bound is stated against the total weight of the other components.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def totalWeight {α : Type} (ms : List (WeightedPosterior α)) : Prob :=
  (ms.map (fun m => m.weight)).sum

-- CEP:WHAT: The BMA mixture mass at one point: the weight-times-mass sum over the components.
-- CEP:WHY: This is the sum p(x) = Σ_m w_m p_m(x) of design.md 66.3, the mixture whose normalization is the module's first target.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The component list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; bmaNormalized below.
-- CEP:SECURITY: no untrusted input.
def bmaMass {α : Type} (ms : List (WeightedPosterior α)) (x : α) : Prob :=
  (ms.map (fun m => m.weight * m.posterior.mass x)).sum

-- CEP:WHAT: The cons equation of the total weight.
-- CEP:WHY: The mixture sum lemma and the component TV bound both unfold one component at the head.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem totalWeightCons {α : Type} (m : WeightedPosterior α) (rest : List (WeightedPosterior α)) :
    totalWeight (m :: rest) = m.weight + totalWeight rest := by
  unfold totalWeight
  rw [List.map_cons, List.sum_cons]

-- CEP:WHAT: The total weight is nonnegative.
-- CEP:WHY: The mixture's nonnegative masses and the component bound's multiplications both consume the nonnegativity of the summed weights.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The weights are nonnegative, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem totalWeightNonneg {α : Type} (ms : List (WeightedPosterior α)) : 0 ≤ totalWeight ms := by
  unfold totalWeight
  exact nonnegSumMap ms (fun m => m.weight) (fun m _ => m.weightNonneg)

-- CEP:WHAT: The empty mixture has zero mass.
-- CEP:WHY: Base case of the mixture sum lemma.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem bmaNil {α : Type} (x : α) : bmaMass [] x = 0 := by
  unfold bmaMass
  rw [List.map_nil, List.sum_nil]

-- CEP:WHAT: The cons equation of the mixture mass: the head component's weighted mass plus the tail mixture.
-- CEP:WHY: The mixture sum lemma and the component TV bound both unfold one component at the head.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem bmaCons {α : Type} (m : WeightedPosterior α) (rest : List (WeightedPosterior α))
    (x : α) : bmaMass (m :: rest) x = m.weight * m.posterior.mass x + bmaMass rest x := by
  unfold bmaMass
  rw [List.map_cons, List.sum_cons]

-- CEP:WHAT: The mixture mass is nonnegative.
-- CEP:WHY: The mixture is a probability mass function; this is the nonnegativity obligation of the FiniteDistribution instance of the mixture.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Component weights and masses are nonnegative, carried by the structures.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem bmaMassNonneg {α : Type} (ms : List (WeightedPosterior α)) (x : α) : 0 ≤ bmaMass ms x := by
  unfold bmaMass
  exact nonnegSumMap ms (fun m => m.weight * m.posterior.mass x)
    (fun m _ => Rat.mul_nonneg m.weightNonneg (m.posterior.nonneg x))

-- CEP:WHAT: The domain sum of the mixture equals the total weight when every component lives on the declared domain.
-- CEP:WHY: The mixture normalizes exactly when the weights sum to one; this lemma is the induction (the empty mixture sums to zero, and each head contributes its weight times its own normalized mass sum) that makes normalization a one-line corollary.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Every component's domain equals the declared shared domain; the domain is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem bmaMassDomainSum {α : Type} (dom : List α) (ms : List (WeightedPosterior α))
    (hdom : ∀ m ∈ ms, m.posterior.domain = dom) :
    (dom.map (bmaMass ms)).sum = totalWeight ms := by
  induction ms with
  | nil =>
    rw [ratSumCongr dom (bmaMass []) (fun _ => (0 : Rat)) (fun x _ => bmaNil x), zeroSumGen]
    unfold totalWeight
    rw [List.map_nil, List.sum_nil]
  | cons m rest ih =>
    have hrest : ∀ r ∈ rest, r.posterior.domain = dom :=
      fun r hr => hdom r (List.mem_cons_of_mem _ hr)
    have hmass : (dom.map (fun x => m.posterior.mass x)).sum = 1 := by
      rw [← hdom m List.mem_cons_self]
      exact m.posterior.normalized
    have hcongr : ∀ x ∈ dom, bmaMass (m :: rest) x
        = m.weight * m.posterior.mass x + bmaMass rest x :=
      fun x _ => bmaCons m rest x
    rw [ratSumCongr dom (bmaMass (m :: rest))
      (fun x => m.weight * m.posterior.mass x + bmaMass rest x) hcongr,
      sumDistribGen dom (fun x => m.weight * m.posterior.mass x) (bmaMass rest),
      sumMulLeft dom (fun x => m.posterior.mass x) m.weight, hmass, Rat.mul_one,
      ih hrest, totalWeightCons]

-- CEP:WHAT: The BMA mixture distribution over the shared domain.
-- CEP:WHY: Bundles the mixture mass with its nonnegativity and normalization proofs into a FiniteDistribution instance; the construction is the module's first formal target in executable form.
-- CEP:STATUS: complete
-- CEP:FAILURE: The construction requires the weights to sum to one and every component to live on the declared domain, both stated as explicit hypotheses.
-- CEP:ASSUMES: Nonnegative weights and normalized components, carried by the structures.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; bmaNormalized below.
-- CEP:SECURITY: no untrusted input.
def bmaDistribution {α : Type} (dom : List α) (ms : List (WeightedPosterior α))
    (hdom : ∀ m ∈ ms, m.posterior.domain = dom) (hunit : totalWeight ms = 1) :
    FiniteDistribution α where
  domain := dom
  mass := bmaMass ms
  nonneg := by
    intro x
    exact bmaMassNonneg ms x
  normalized := by
    rw [bmaMassDomainSum dom ms hdom, hunit]

-- CEP:WHAT: THE BMA mixture normalization theorem: the mixture of normalized posteriors with nonnegative weights summing to one is normalized over the shared domain.
-- CEP:WHY: design.md 66.5 first target; the mixture mass sums to the total weight by bmaMassDomainSum and the total weight is one by hypothesis.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Every component's domain equals the declared domain; the weights sum to one.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem bmaNormalized {α : Type} (dom : List α) (ms : List (WeightedPosterior α))
    (hdom : ∀ m ∈ ms, m.posterior.domain = dom) (hunit : totalWeight ms = 1) :
    (dom.map (bmaMass ms)).sum = 1 := by
  rw [bmaMassDomainSum dom ms hdom, hunit]

/- Section 3: the model posterior over a finite model set. -/

-- CEP:WHAT: An ensemble model: a nonnegative evidence p(D|M) and a nonnegative prior model weight p(M).
-- CEP:WHY: The model posterior of design.md 66.3 is the normalized product over the finite model set; carrying both nonnegativities in the structure keeps the posterior mass nonnegative by construction.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed model cannot be constructed.
-- CEP:ASSUMES: The model list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; the normalization theorem below.
-- CEP:SECURITY: no untrusted input.
structure EnsembleModel where
  evidence : Prob
  modelPrior : Prob
  evidenceNonneg : 0 ≤ evidence
  modelPriorNonneg : 0 ≤ modelPrior

-- CEP:WHAT: The unnormalized model posterior: evidence times prior model weight.
-- CEP:WHY: The Bayes numerator p(D|M) p(M) of the model posterior; the normalizing sum is its total over the model list.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def modelNumerator (m : EnsembleModel) : Prob := m.evidence * m.modelPrior

-- CEP:WHAT: The model-set normalizer: the sum of the model numerators over the finite model list.
-- CEP:WHY: The denominator of the model posterior; its positivity is the conditioning precondition of the normalization theorem.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The model list is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def modelNormalizer (ms : List EnsembleModel) : Prob := (ms.map modelNumerator).sum

-- CEP:WHAT: The model posterior mass of one model: the numerator divided by the normalizer.
-- CEP:WHY: The p(M|D) of design.md 66.3; the weights of the BMA mixture are exactly these masses.
-- CEP:STATUS: complete
-- CEP:FAILURE: Division requires a nonzero normalizer; every consumer carries its positivity as an explicit hypothesis.
-- CEP:ASSUMES: The normalizer is positive wherever the quotient is used.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
def modelPosteriorMass (ms : List EnsembleModel) (m : EnsembleModel) : Prob :=
  modelNumerator m / modelNormalizer ms

-- CEP:WHAT: The model posterior distribution over the finite model list.
-- CEP:WHY: Bundles the model posterior masses with their nonnegativity and normalization proofs into a FiniteDistribution instance over the model set; this is the module's second formal target in executable form.
-- CEP:STATUS: complete
-- CEP:FAILURE: The construction requires a positive normalizer, stated as an explicit hypothesis.
-- CEP:ASSUMES: Nonnegative evidences and prior weights, carried by the structure.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; modelPosteriorNormalized below.
-- CEP:SECURITY: no untrusted input.
def modelPosteriorDistribution (ms : List EnsembleModel) (hpos : 0 < modelNormalizer ms) :
    FiniteDistribution EnsembleModel where
  domain := ms
  mass := fun m => modelPosteriorMass ms m
  nonneg := by
    intro m
    exact ratDivNonnegPrior (modelNumerator m) (modelNormalizer ms)
      (Rat.mul_nonneg m.evidenceNonneg m.modelPriorNonneg) hpos
  normalized := by
    show (ms.map (fun m => modelNumerator m / modelNormalizer ms)).sum = 1
    rw [sumMapDivPrior ms modelNumerator (modelNormalizer ms) (ratNeZeroOfPosPrior _ hpos)]
    show modelNormalizer ms / modelNormalizer ms = 1
    rw [ratDivSelfPrior (modelNormalizer ms) (ratNeZeroOfPosPrior (modelNormalizer ms) hpos)]

-- CEP:WHAT: THE model posterior normalization theorem: the masses p(M|D) = p(D|M) p(M) / Σ p(D|M') p(M') sum to one over the finite model set.
-- CEP:WHY: design.md 66.5 second target; the numerator sum over the model list divided by the normalizer is the normalizer itself, and a positive rational divides itself to one.
-- CEP:STATUS: complete
-- CEP:FAILURE: Requires a positive normalizer, stated as an explicit hypothesis.
-- CEP:ASSUMES: The model list is finite; the normalizer is positive.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem modelPosteriorNormalized (ms : List EnsembleModel) (hpos : 0 < modelNormalizer ms) :
    (ms.map (fun m => modelNumerator m / modelNormalizer ms)).sum = 1 :=
  (modelPosteriorDistribution ms hpos).normalized

/- Section 4: total-variation distance and the component bound. -/

-- CEP:WHAT: The total-variation distance between two mass functions over a finite support: the summed absolute differences, halved.
-- CEP:WHY: design.md 66.5 states the mixture-to-component bound as a TV distance; the finite-support form of TV is exactly the sum of absolute mass differences over the support divided by two, the convention of prn_core/evaluation/metrics.py's total_variation kernel.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The support list is finite; both mass functions are defined on it.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; the component bound below.
-- CEP:SECURITY: no untrusted input.
def tvDistance {α : Type} (dom : List α) (p q : α → Rat) : Rat :=
  (dom.map (fun x => Rat.abs (p x - q x))).sum
    / 2

-- CEP:WHAT: The mixture cell identity: with the unit total weight split between the head component and the rest, the mixture minus the head mass equals the rest mixture minus the rest weight times the head mass.
-- CEP:WHY: The per-cell bound on the mixture-to-component difference reduces to an absolute difference of two nonnegative cells through this identity.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The head weight plus the rest weight is one, stated as an explicit hypothesis.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem bmaCellIdentity (p w wr R : Rat) (h : w + wr = 1) :
    (w * p + R) - p = R - wr * p := by
  calc (w * p + R) - p = (w * p + R) - p * 1 := by rw [Rat.mul_one]
    _ = (w * p + R) - p * (w + wr) := by rw [← h]
    _ = (w * p + R) - (p * w + p * wr) := by rw [Rat.mul_add]
    _ = (w * p + R) - (w * p + wr * p) := by rw [Rat.mul_comm p w, Rat.mul_comm p wr]
    _ = R - wr * p := ratAddSubAddCancel (w * p) R (wr * p)

-- CEP:WHAT: THE mixture-to-component TV bound: the TV distance from the BMA mixture to the head component posterior is at most the total weight of the other components.
-- CEP:WHY: design.md 66.5 third target; per cell the mixture-minus-component difference equals the rest mixture minus the rest weight on the component mass, whose absolute value is at most the two nonnegative cells' sum; summed over the shared domain the bound is the rest weight doubled, and the halving lemma delivers the TV form.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The head and every other component live on the declared domain; the total weight is one; the domain is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
-- CEP:SECURITY: no untrusted input.
theorem bmaTvToComponent {α : Type} (dom : List α) (m : WeightedPosterior α)
    (rest : List (WeightedPosterior α)) (hdomM : m.posterior.domain = dom)
    (hdomR : ∀ r ∈ rest, r.posterior.domain = dom)
    (hunit : totalWeight (m :: rest) = 1) :
    tvDistance dom (bmaMass (m :: rest)) (fun x => m.posterior.mass x) ≤ totalWeight rest := by
  have hunitCons : m.weight + totalWeight rest = 1 := by
    rw [← totalWeightCons m rest, hunit]
  have hmass : (dom.map (fun x => m.posterior.mass x)).sum = 1 := by
    rw [← hdomM]
    exact m.posterior.normalized
  have hpt : ∀ x ∈ dom, Rat.abs (bmaMass (m :: rest) x - m.posterior.mass x)
      ≤ bmaMass rest x + totalWeight rest * m.posterior.mass x := by
    intro x _
    rw [bmaCons m rest x,
      bmaCellIdentity (m.posterior.mass x) m.weight (totalWeight rest) (bmaMass rest x) hunitCons]
    exact ratAbsSubLe (bmaMass rest x) (totalWeight rest * m.posterior.mass x)
      (bmaMassNonneg rest x) (Rat.mul_nonneg (totalWeightNonneg rest) (m.posterior.nonneg x))
  have hsum : (dom.map (fun x => Rat.abs (bmaMass (m :: rest) x - m.posterior.mass x))).sum
      ≤ totalWeight rest + totalWeight rest := by
    have hle : (dom.map (fun x => Rat.abs (bmaMass (m :: rest) x - m.posterior.mass x))).sum
        ≤ (dom.map (fun x => bmaMass rest x + totalWeight rest * m.posterior.mass x)).sum :=
      ratSumLe dom (fun x => Rat.abs (bmaMass (m :: rest) x - m.posterior.mass x))
        (fun x => bmaMass rest x + totalWeight rest * m.posterior.mass x) hpt
    rw [sumDistribGen dom (fun x => bmaMass rest x)
      (fun x => totalWeight rest * m.posterior.mass x),
      sumMulLeft dom (fun x => m.posterior.mass x) (totalWeight rest),
      bmaMassDomainSum dom rest hdomR, hmass, Rat.mul_one] at hle
    exact hle
  unfold tvDistance
  exact ratHalfLeOfDouble _ _ hsum
