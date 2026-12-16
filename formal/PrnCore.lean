/- CEP:FILE: formal/PrnCore.lean
CEP:WHAT: Root module of the PRN Lean formalization, importing the complete discrete probabilistic core (foundation, probability, factor graphs, energy, inference, and Bayesian theorems) and the mathematical core (the typed expression AST, verified rewrite rules, domain conditions, interval arithmetic soundness, and the numerical-methods soundness certificates (bisection bracket preservation, halving width decay, nested containment, and monotone quadrature ordering)).
CEP:WHY: Lake builds the package through this root module; importing every module here is the single build entry point that CI uses to enforce complete, kernel-checked proofs with zero unproven obligations.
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
