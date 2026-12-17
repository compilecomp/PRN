/- CEP:FILE: formal/PrnCore.lean
CEP:WHAT: Root module of the PRN Lean formalization, importing the complete discrete probabilistic core (foundation, probability, factor graphs, energy, inference, and Bayesian theorems), the mathematical core (the typed expression AST, verified rewrite rules, domain conditions, interval arithmetic soundness, and the numerical-methods soundness certificates), the Part XVIII capability extensions (predictive-check and SBC calibration theorems, Bayesian model averaging and prior-sensitivity bounds, structural causal models with truncated factorization and identification, expected utility and value of information, the ABC posterior soundness theorems, and the type-level approximation-certificate classification with total-variation and composition bounds), the correction-loop cell-reuse identities of Diagnostics/CorrectionReuse.lean (the multiplicative factor-list weight with its appended-factor and replaced-factor weight identities the third self-improvement cycle's cell reuse leans on), the Part XX self-improvement theorem base (the obligation-status correctness vocabulary, the acceptance decomposition with the no-compensation theorem and rejection witness, the Pareto dominance and valid-improvement classification, the generation dynamics with rejection preservation, bypass-freedom, and capability-domain monotonicity, and the trusted-base provenance irrelevance with refinement and numerical-contract composition), the campaign-goal theorem base of SI/Goal.lean (the goal record with its declared regression limits, the goal-advance predicate and its decidability bridge, irreflexivity, the strict-component decomposition, transitivity under the no-regression campaign, the goal-mode acceptance strengthening, the no-compensation theorem under the goal, the rejection and acceptance witnesses, and the campaign-chain monotonicity), and the P versus NP campaign foundation of the Complexity tree (plan.md Phase 1's foundation and complexity layers: the binary words with the all-words enumeration, the c times (n plus one) to the k polynomial-bound laws, the multi-tape deterministic and nondeterministic machine model with the fueled verdict semantics and the fuel monotonicity law, the deterministic execution micro-laws, the DTIME/NTIME/P/NP classes with the P equals NP problem statement, the Boolean formula and CNF/3-CNF layer, the unambiguous pair encoding with its injectivity and length laws, the nondeterministic acceptance bridge with the deterministic conversion laws, and the P subset NP inclusion with the P differs NP problem statement).
CEP:WHY: Lake builds the package through this root module; importing every module here is the single build entry point that CI uses to enforce complete, kernel-checked proofs with zero unproven obligations across the whole tree, and the Complexity imports add the P versus NP campaign's foundation and complexity layers to that gate exactly as plan.md sections 7 and 15 direct (the campaign formalization lives inside the existing formal project).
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
import PrnCore.Complexity.Word
import PrnCore.Complexity.Poly
import PrnCore.Complexity.Machine
import PrnCore.Complexity.Verdict
import PrnCore.Complexity.Run
import PrnCore.Complexity.Time
import PrnCore.Complexity.SAT
import PrnCore.Complexity.Encoding
import PrnCore.Complexity.NTIME
import PrnCore.Complexity.PEqualsNP
