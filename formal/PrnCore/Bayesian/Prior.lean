/- CEP:FILE: formal/PrnCore/Bayesian/Prior.lean
CEP:WHAT: The discrete Bayesian prior model (a prior distribution over parameters, an observation domain, and a row-normalized likelihood table), the prior predictive, and the prior predictive normalization theorem.
CEP:WHY: design.md section 11 needs the discrete Bayesian layer: prior, likelihood, and the predictive P(y) = sum_theta P(y|theta) P(theta); its normalization is proved by swapping the double sum and using row normalization.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: none; every obligation below is discharged with zero sorry.
CEP:ASSUMES: Lean 4 core only; PrnCore.Basic (frozen); the likelihood rows are normalized over the observation domain for every parameter in the prior support.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Bayesian/Prior.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Basic

/- Section 1: rational and list helpers shared by the Bayesian layer. -/

-- CEP:WHAT: Positivity of quotients (0 < a, 0 < b gives 0 < a/b), non-negativity of quotients, c/c = 1, sum congruence on a membership domain, division folding out of a map sum, a constant factor folded out of a map sum, and non-negativity of a map sum from pointwise non-negativity.
-- CEP:WHY: Posterior and predictive normalization divide whole sums by positive evidence; quotient positivity/non-negativity and membership-scoped sum congruence are the supporting facts.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Rat order lemmas of Lean core (le_total/lt_of_le_of_ne/mul_le_mul_of_nonneg_right/div_mul_cancel/mul_inv_cancel).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem ratNeZeroOfPosPrior (p : Rat) (hp : 0 < p) : p ≠ 0 := by
  intro hzero
  rw [hzero] at hp
  exact Rat.lt_irrefl hp

theorem ratDivPosPrior (a b : Rat) (ha : 0 < a) (hb : 0 < b) : 0 < a / b := by
  have hmul : a / b * b = a := Rat.div_mul_cancel (ratNeZeroOfPosPrior b hb)
  have hcases : (0 : Rat) ≤ a / b ∨ a / b ≤ 0 := Rat.le_total
  rcases hcases with h | h
  · refine Rat.lt_of_le_of_ne h ?_
    intro hzero
    rw [← hzero, Rat.zero_mul] at hmul
    rw [← hmul] at ha
    exact Rat.lt_irrefl ha
  · have hle : a / b * b ≤ 0 * b := Rat.mul_le_mul_of_nonneg_right h (Rat.le_of_lt hb)
    rw [Rat.zero_mul] at hle
    have hale : a ≤ 0 := by
      rw [← hmul]
      exact hle
    exact absurd (Rat.le_antisymm (Rat.le_of_lt ha) hale).symm (ratNeZeroOfPosPrior a ha)

theorem ratDivNonnegPrior (a c : Rat) (ha : 0 ≤ a) (hc : 0 < c) : 0 ≤ a / c := by
  by_cases h0 : a = 0
  · rw [h0, Rat.div_def, Rat.zero_mul]
    exact Rat.le_refl
  · exact Rat.le_of_lt (ratDivPosPrior a c (Rat.lt_of_le_of_ne ha (Ne.symm h0)) hc)

theorem ratDivSelfPrior (c : Rat) (hc : c ≠ 0) : c / c = 1 := by
  rw [Rat.div_def, Rat.mul_inv_cancel c hc]

theorem sumMapCongrMem {α : Type} (l : List α) (F G : α → Rat) (h : ∀ x ∈ l, F x = G x) :
    (l.map F).sum = (l.map G).sum := by
  induction l with
  | nil => rfl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons,
      ih (fun x hx => h x (List.mem_cons_of_mem _ hx)), h head List.mem_cons_self]

theorem sumMapDivPrior {α : Type} (l : List α) (f : α → Rat) (c : Rat) (hc : c ≠ 0) :
    (l.map (fun x => f x / c)).sum = (l.map f).sum / c := by
  induction l with
  | nil =>
    rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.div_def, Rat.zero_mul]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ← ratAddDiv _ _ _ hc]

theorem sumMulRightConst {α : Type} (l : List α) (g : α → Rat) (c : Rat) :
    (l.map (fun x => g x * c)).sum = (l.map g).sum * c := by
  induction l with
  | nil => rw [List.map_nil, List.sum_nil, List.map_nil, List.sum_nil, Rat.zero_mul]
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons, ih, ← Rat.add_mul]

theorem nonnegSumMap {α : Type} (l : List α) (f : α → Rat) (h : ∀ x ∈ l, 0 ≤ f x) :
    0 ≤ (l.map f).sum := by
  induction l with
  | nil => exact Rat.le_refl
  | cons head tail ih =>
    rw [List.map_cons, List.sum_cons]
    exact Rat.add_nonneg (h head List.mem_cons_self)
      (ih (fun x hx => h x (List.mem_cons_of_mem _ hx)))

/- Section 2: the prior model. -/

-- CEP:WHAT: A discrete Bayesian prior model: a prior distribution over parameters, a shared observation domain, and a likelihood table whose every row (over the observation domain) sums to one, with non-negative entries.
-- CEP:WHY: The Bayesian layer of design.md section 11: prior, likelihood, and evidence are built from this single frozen structure; row normalization is exactly what makes the prior predictive normalize.
-- CEP:STATUS: complete
-- CEP:FAILURE: The structure fields are proof-carrying: an ill-formed model cannot be constructed.
-- CEP:ASSUMES: Parameters and observations are natural numbers in the discrete core; prior.domain enumerates the parameter support.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI; theorems in PrnCore/Bayesian/Posterior.lean.
structure PriorModel where
  prior : FiniteDistribution Nat
  yDomain : List Nat
  likelihood : Nat → Nat → Prob
  likelihoodNonneg : ∀ y θ, 0 ≤ likelihood y θ
  likelihoodRows : ∀ θ ∈ prior.domain, (yDomain.map (fun y => likelihood y θ)).sum = 1

-- CEP:WHAT: The prior of a prior model is a well-formed distribution (non-negative and normalized).
-- CEP:WHY: Restates the proof-carrying fields as a single interface fact for downstream users of the model.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem priorIsDistribution (m : PriorModel) :
    (∀ x, 0 ≤ m.prior.mass x) ∧ (m.prior.domain.map m.prior.mass).sum = 1 :=
  ⟨m.prior.nonneg, m.prior.normalized⟩

/- Section 3: the prior predictive. -/

-- CEP:WHAT: The prior predictive P(y) = sum_theta likelihood y theta * prior.mass theta over the prior support.
-- CEP:WHY: The marginal observation distribution of the Bayesian model (design 11.1); the theorem below proves it normalizes over the observation domain.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The prior domain and observation domain are finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def priorPredictive (m : PriorModel) : Nat → Prob :=
  fun y => (m.prior.domain.map (fun θ => m.likelihood y θ * m.prior.mass θ)).sum

-- CEP:WHAT: THE prior predictive normalization theorem: sum over the observation domain of P(y) equals 1.
-- CEP:WHY: The marginal likelihood must be a distribution (design 11.3 prior side); the proof swaps the double sum with sumSwap, factors the constant prior mass out of every row with sumMulRightConst, applies row normalization, and finishes with prior normalization.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Row normalization (likelihoodRows) and prior normalization; both are proof-carrying fields of the model.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem priorPredictiveNormalized (m : PriorModel) :
    (m.yDomain.map (priorPredictive m)).sum = 1 := by
  show (m.yDomain.map (fun y =>
    (m.prior.domain.map (fun θ => m.likelihood y θ * m.prior.mass θ)).sum)).sum = 1
  have hswap : (m.yDomain.map (fun y =>
    (m.prior.domain.map (fun θ => m.likelihood y θ * m.prior.mass θ)).sum)).sum
      = (m.prior.domain.map (fun θ =>
          (m.yDomain.map (fun y => m.likelihood y θ * m.prior.mass θ)).sum)).sum :=
    sumSwap m.yDomain m.prior.domain (fun y θ => m.likelihood y θ * m.prior.mass θ)
  rw [hswap]
  have hinner : ∀ θ ∈ m.prior.domain,
      (m.yDomain.map (fun y => m.likelihood y θ * m.prior.mass θ)).sum = m.prior.mass θ := by
    intro θ hθ
    have hrow := sumMulRightConst m.yDomain (fun y => m.likelihood y θ) (m.prior.mass θ)
    rw [hrow, m.likelihoodRows θ hθ, Rat.one_mul]
  rw [sumMapCongrMem m.prior.domain
    (fun θ => (m.yDomain.map (fun y => m.likelihood y θ * m.prior.mass θ)).sum)
    (fun θ => m.prior.mass θ) hinner]
  exact m.prior.normalized
