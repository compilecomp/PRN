/- CEP:FILE: formal/PrnCore.lean
CEP:WHAT: Root module of the PRN Lean formalization, importing the complete discrete probabilistic core (foundation, probability, factor graphs, energy, inference, and Bayesian theorems), the mathematical core (the typed expression AST, verified rewrite rules, domain conditions, interval arithmetic soundness, and the numerical-methods soundness certificates), the Part XVIII capability extensions (predictive-check and SBC calibration theorems, Bayesian model averaging and prior-sensitivity bounds, structural causal models with truncated factorization and identification, expected utility and value of information, the ABC posterior soundness theorems, and the type-level approximation-certificate classification with total-variation and composition bounds), the correction-loop cell-reuse identities of Diagnostics/CorrectionReuse.lean (the multiplicative factor-list weight with its appended-factor and replaced-factor weight identities the third self-improvement cycle's cell reuse leans on), the Part XX self-improvement theorem base (the obligation-status correctness vocabulary, the acceptance decomposition with the no-compensation theorem and rejection witness, the Pareto dominance and valid-improvement classification, the generation dynamics with rejection preservation, bypass-freedom, and capability-domain monotonicity, and the trusted-base provenance irrelevance with refinement and numerical-contract composition), and the campaign-goal theorem base of SI/Goal.lean (the goal record with its declared regression limits, the goal-advance predicate and its decidability bridge, irreflexivity, the strict-component decomposition, transitivity under the no-regression campaign, the goal-mode acceptance strengthening, the no-compensation theorem under the goal, the rejection and acceptance witnesses, and the campaign-chain monotonicity). The P versus NP campaign's Complexity tree (the ten modules this root imported in revision 091cb51) moved byte-identical to the campaign Lean repository by the campaign owner's wave 2 relocation directive of 2026-12-18, and is no longer part of this build; this repository keeps the campaign's record, training, and weights, and the campaign's formal development builds and gates in the campaign Lean repository.
CEP:WHY: Lake builds the package through this root module; importing every module here is the single build entry point that CI uses to enforce complete, kernel-checked proofs with zero unproven obligations across this tree, and the campaign's Complexity tree is removed from this build by the campaign owner's wave 2 relocation directive of 2026-12-18 (plan.md revision 1.1, section 15: the formal development is a deliverable of the campaign Lean repository; this repository keeps the campaign's record, training, and weights), so this gate covers exactly the modules that remain here and the campaign Lean repository's CI holds the same gate over the moved tree.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: A failed import is a build failure; there is no silent partial import.
CEP:ASSUMES: Lean 4 core only; toolchain pinned in lean-toolchain.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake build in CI (formal/).
CEP:SECURITY: no untrusted input.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore.lean
CEP:FV-SORRY-COUNT: 0
-/

import PrnCore.Basic
import PrnCore.Probability.Distribution
import PrnCore.Probability.KL
import PrnCore.Graph.Scope
import PrnCore.Graph.FactorGraph
import PrnCore.Energy.Energy
import PrnCore.Energy.Partition
import PrnCore.Inference.SumProduct
import PrnCore.Inference.BeliefPropagation
import PrnCore.Bayesian.Prior
import PrnCore.Bayesian.Posterior
import PrnCore.Regression
import PrnCore.Mathematics.Expression
import PrnCore.Mathematics.Rewrite
import PrnCore.Mathematics.Domain
import PrnCore.Mathematics.Interval
import PrnCore.Mathematics.Numerical
import PrnCore.Diagnostics.PredictiveChecks
import PrnCore.Diagnostics.SBC
import PrnCore.Diagnostics.CorrectionReuse
import PrnCore.Robustness.ModelAveraging
import PrnCore.Robustness.Sensitivity
import PrnCore.Causal.SCM
import PrnCore.Causal.Identification
import PrnCore.Decision.ExpectedUtility
import PrnCore.Decision.ValueOfInformation
import PrnCore.SBI.AbcPosterior
import PrnCore.Certificates.ApproximationCertificate
import PrnCore.SI.Basic
import PrnCore.SI.Obligation
import PrnCore.SI.Acceptance
import PrnCore.SI.Improvement
import PrnCore.SI.Generation
import PrnCore.SI.TrustedBase
import PrnCore.SI.Goal
