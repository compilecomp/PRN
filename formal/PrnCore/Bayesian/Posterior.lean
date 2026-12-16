/- CEP:FILE: formal/PrnCore/Bayesian/Posterior.lean
CEP:WHAT: The discrete Bayesian posterior: posterior mass (likelihood times prior mass), evidence mass, the posterior distribution over parameters (Bayes' rule), and the posterior predictive distribution over next observations together with its normalization theorem.
CEP:WHY: design.md section 11 requires the posterior P(theta|y) = P(y|theta)P(theta)/P(y) as a well-formed distribution and the predictive P(y'|y) normalizing over the observation domain; both are proved here in the exact discrete setting.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: none; every obligation below is discharged with zero sorry.
CEP:ASSUMES: Lean 4 core only; PrnCore.Bayesian.Prior (which imports the frozen PrnCore.Basic); positive evidence (0 < P(y)) is an explicit hypothesis wherever division by the evidence occurs.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Bayesian/Posterior.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; native_decide is banned in this file and not used.
-/

import PrnCore.Bayesian.Prior

/- Section 1: the posterior mass and the evidence. -/

-- CEP:WHAT: posteriorMass y theta = likelihood y theta * prior.mass theta and evidenceMass y = sum over the prior support of posteriorMass y.
-- CEP:WHY: The unnormalized posterior and the marginal evidence P(y); their quotient is Bayes' rule and their ratio sums to one.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The prior support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def posteriorMass (m : PriorModel) (y : Nat) (θ : Nat) : Prob :=
  m.likelihood y θ * m.prior.mass θ

-- CEP:WHAT: The evidence mass of an observation: the sum of posterior numerators over the prior support.
-- CEP:WHY: The normalizer of Bayes' rule; its positivity is the conditioning precondition of design.md Level 2.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: The prior support is finite.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def evidenceMass (m : PriorModel) (y : Nat) : Prob :=
  (m.prior.domain.map (posteriorMass m y)).sum

-- CEP:WHAT: The proportionality of the posterior to likelihood times prior (the unnormalized Bayes numerator).
-- CEP:WHY: States Bayes' rule up to the evidence normalizer; definitional, but recorded as the interface fact of the discrete Bayes layer.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: none.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem posteriorProportional (m : PriorModel) (y : Nat) (θ : Nat) :
    posteriorMass m y θ = m.likelihood y θ * m.prior.mass θ := rfl

-- CEP:WHAT: Bayes' rule: posterior mass divided by evidence equals likelihood times prior mass divided by evidence.
-- CEP:WHY: The explicit conditioning identity P(theta|y) = P(y|theta)P(theta)/P(y) in the discrete core.
-- CEP:STATUS: complete
-- CEP:FAILURE: Definitional equality; no proof content beyond delta reduction.
-- CEP:ASSUMES: Positive evidence (stated for interface uniformity, unused definitionally).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem bayesRuleParam (m : PriorModel) (y : Nat) (θ : Nat) (_hpos : 0 < evidenceMass m y) :
    posteriorMass m y θ / evidenceMass m y
      = m.likelihood y θ * m.prior.mass θ / evidenceMass m y := rfl

/- Section 2: the posterior distribution over parameters. -/

-- CEP:WHAT: THE posterior distribution (Bayes' rule) over the prior support with mass posteriorMass y theta / evidenceMass y, given positive evidence.
-- CEP:WHY: Proves the posterior is a well-formed FiniteDistribution: non-negativity by quotient non-negativity of a non-negative numerator by a positive denominator, and normalization because the mass sum is evidence/evidence = 1 by sumMapDivPrior and ratDivSelfPrior.
-- CEP:STATUS: complete
-- CEP:FAILURE: The construction requires 0 < evidenceMass m y; the positivity hypothesis is explicit.
-- CEP:ASSUMES: Positive evidence; non-negative likelihoods and prior masses (proof-carrying fields of the model).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def posteriorValid (m : PriorModel) (y : Nat) (hpos : 0 < evidenceMass m y) :
    FiniteDistribution Nat where
  domain := m.prior.domain
  mass := fun θ => posteriorMass m y θ / evidenceMass m y
  nonneg := fun θ => ratDivNonnegPrior (posteriorMass m y θ) (evidenceMass m y)
    (Rat.mul_nonneg (m.likelihoodNonneg y θ) (m.prior.nonneg θ)) hpos
  normalized := by
    show (m.prior.domain.map (fun θ =>
      posteriorMass m y θ / evidenceMass m y)).sum = 1
    rw [sumMapDivPrior m.prior.domain (posteriorMass m y) (evidenceMass m y)
      (ratNeZeroOfPosPrior _ hpos)]
    show evidenceMass m y / evidenceMass m y = 1
    rw [ratDivSelfPrior (evidenceMass m y) (ratNeZeroOfPosPrior (evidenceMass m y) hpos)]

/- Section 3: the posterior predictive and its normalization. -/

-- CEP:WHAT: The posterior predictive over the observation domain: P(y'|y) = sum_theta likelihood y' theta * (posteriorMass y theta / evidenceMass y).
-- CEP:WHY: The one-step-ahead predictive of the Bayesian model (design 11.3); its domain is the shared observation domain and its normalization is the theorem below.
-- CEP:STATUS: complete
-- CEP:FAILURE: The construction requires 0 < evidenceMass m y.
-- CEP:ASSUMES: Positive evidence; row normalization of the likelihood over the observation domain.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
def posteriorPredictive (m : PriorModel) (y : Nat) (hpos : 0 < evidenceMass m y) :
    FiniteDistribution Nat where
  domain := m.yDomain
  mass := fun y' =>
    (m.prior.domain.map (fun θ =>
      m.likelihood y' θ * (posteriorMass m y θ / evidenceMass m y))).sum
  nonneg := fun y' => nonnegSumMap m.prior.domain
    (fun θ => m.likelihood y' θ * (posteriorMass m y θ / evidenceMass m y))
    (fun θ _ => Rat.mul_nonneg (m.likelihoodNonneg y' θ)
      (ratDivNonnegPrior (posteriorMass m y θ) (evidenceMass m y)
        (Rat.mul_nonneg (m.likelihoodNonneg y θ) (m.prior.nonneg θ)) hpos))
  normalized := by
    show (m.yDomain.map (fun y' =>
      (m.prior.domain.map (fun θ =>
        m.likelihood y' θ * (posteriorMass m y θ / evidenceMass m y))).sum)).sum = 1
    have hswap : (m.yDomain.map (fun y' =>
      (m.prior.domain.map (fun θ =>
        m.likelihood y' θ * (posteriorMass m y θ / evidenceMass m y))).sum)).sum
        = (m.prior.domain.map (fun θ =>
            (m.yDomain.map (fun y' =>
              m.likelihood y' θ * (posteriorMass m y θ / evidenceMass m y))).sum)).sum :=
      sumSwap m.yDomain m.prior.domain
        (fun y' θ => m.likelihood y' θ * (posteriorMass m y θ / evidenceMass m y))
    rw [hswap]
    have hinner : ∀ θ ∈ m.prior.domain,
        (m.yDomain.map (fun y' =>
          m.likelihood y' θ * (posteriorMass m y θ / evidenceMass m y))).sum
          = posteriorMass m y θ / evidenceMass m y := by
      intro θ hθ
      have hrow := sumMulRightConst m.yDomain (fun y' => m.likelihood y' θ)
        (posteriorMass m y θ / evidenceMass m y)
      rw [hrow, m.likelihoodRows θ hθ, Rat.one_mul]
    rw [sumMapCongrMem m.prior.domain
      (fun θ => (m.yDomain.map (fun y' =>
        m.likelihood y' θ * (posteriorMass m y θ / evidenceMass m y))).sum)
      (fun θ => posteriorMass m y θ / evidenceMass m y) hinner]
    rw [sumMapDivPrior m.prior.domain (posteriorMass m y) (evidenceMass m y)
      (ratNeZeroOfPosPrior _ hpos)]
    show evidenceMass m y / evidenceMass m y = 1
    rw [ratDivSelfPrior (evidenceMass m y) (ratNeZeroOfPosPrior (evidenceMass m y) hpos)]

-- CEP:WHAT: THE posterior predictive normalization theorem: sum over the observation domain of P(y'|y) equals 1.
-- CEP:WHY: The posterior predictive must be a distribution (design 11.3, the Bayesian side of the exact-marginalization guarantee); the content is proved inside the normalized field above by the double-sum swap, row normalization, and evidence division.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Positive evidence; likelihood row normalization and prior normalization (proof-carrying fields).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem posteriorPredictiveNormalized (m : PriorModel) (y : Nat) (hpos : 0 < evidenceMass m y) :
    ((posteriorPredictive m y hpos).domain.map (posteriorPredictive m y hpos).mass).sum = 1 :=
  (posteriorPredictive m y hpos).normalized

-- CEP:WHAT: The posterior distribution's normalization restated over its own accessors.
-- CEP:WHY: Exposes the Bayes-rule normalization as a standalone theorem matching the FiniteDistribution interface.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: Positive evidence.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake build in CI.
theorem posteriorValidNormalized (m : PriorModel) (y : Nat) (hpos : 0 < evidenceMass m y) :
    ((posteriorValid m y hpos).domain.map (posteriorValid m y hpos).mass).sum = 1 :=
  (posteriorValid m y hpos).normalized
