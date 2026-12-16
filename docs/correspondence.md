# CEP:FILE: docs/correspondence.md
# CEP:WHAT: The Lean-to-JAX correspondence document of design.md section 16: the definition-by-definition mapping between the formalization and the implementation, the shared regression values, and the documented deviations.
# CEP:WHY: design.md section 16 requires an explicit correspondence table and a five-step per-operation discipline (define in Lean, implement in JAX, property-test, compare against an independent reference, record approximations); this document is that record.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a document.
# CEP:ASSUMES: The Lean tree builds with lake build and the JAX tree passes pytest in CI.
# CEP:COST: offline document.
# CEP:EVIDENCE: CI runs both sides and the regression values agree (tests/test_regression_abc.py and formal/PrnCore/Regression.lean).
# CEP:SECURITY: no untrusted input.

# Lean-to-JAX Correspondence (design.md section 16)

## Purpose

This document records how every operation of the PRN v0.1 discrete core exists twice: as a Lean 4 definition with proved theorems (formal/PrnCore), and as a JAX kernel (prn_core). The design's five-step discipline is followed per operation: the mathematical specification is fixed in Lean, the JAX kernel implements it, pytest checks the numerical properties, the benchmark suite compares against an independent NumPy reference, and approximations (float32 arithmetic) are recorded here.

## Definition table

| Lean declaration | JAX counterpart | Notes |
| --- | --- | --- |
| `Prob` (abbrev of Rat) | `jnp.float32` weights | Lean computes with exact rationals; JAX computes with float32. The regression values are exact rationals in Lean and float32 approximations in JAX, compared by tolerance. |
| `valuesN` / `assignments` (Foundations.lean) | `enumerate_assignments` (prn_core/inference/exact.py) | Row-major enumeration of positional domains in both. Lean `assignmentsCount` theorem equals the row count. |
| `FiniteDistribution` (Basic.lean) | normalized marginal arrays (prn_core/distributions/categorical.py) | The Lean structure carries nonneg and normalization proofs; the JAX side asserts them in tests. |
| `Factor`, `FactorGraph` (Basic.lean) | `FactorSpec`, `DiscreteFactorGraph` (prn_core/graph/graph.py) | Lean factors are function tables; JAX factors are arrays with one axis per scope variable. |
| `restrict` (Basic.lean) | the per-factor gather in `assignment_weights` | Positional scope restriction in both. |
| `jointWeight`, `partitionZ`, `gibbsMass` (Basic.lean) | `assignment_weights`, `partition_function`, normalized marginals (prn_core/inference/exact.py) | Lean theorem 11.2 (`gibbsIsDistribution` in Energy/Partition.lean) corresponds to the normalization invariant tests. |
| `exactMarginal` (Energy/Partition.lean) | `exact_marginal` (prn_core/inference/exact.py) | Indicator sum in Lean; masked sum plus flat-index scatter-add in JAX. Theorem `marginalSumTotal` is the sum-to-partition test. |
| `graphEdges_iff` (Graph/FactorGraph.lean) | `validate_graph` (prn_core/graph/validation.py) | Level 1 edge/scope correspondence: Lean proves the iff; JAX enforces it in the airlock. |
| `condMass`, `condDist` (Probability/Distribution.lean) | `exact_conditional` (prn_core/inference/exact.py) | Conditioning with positive evidence mass as the shared hypothesis. |
| `bayesRule`, `bayesRuleParam` (Probability, Bayesian modules) | conditional queries | Bayes' rule proved in Lean; applied through the facade in JAX. |
| `chainHeadMarginal` (Inference/SumProduct.lean) | `chain_forward_messages` + `chain_marginals` (prn_core/inference/message_passing.py) | Sum-product on chains: Lean proves the head marginal factorization; JAX runs the two-pass schedule. |
| `headMarginalScaleInvariant` (Inference/BeliefPropagation.lean) | `message_scaling_invariance` and the partition-scaling test | Message normalization invariance under positive scaling: proved in Lean, numerically tested in JAX. |
| `klNonneg` (Probability/KL.lean) | `kl_divergence` (prn_core/evaluation/metrics.py) | KL nonnegativity under the abstract LogSpec interface; the JAX metric is its numerical regression. |
| `posteriorValid`, `posteriorPredictiveNormalized` (Bayesian/Prior, Posterior.lean) | mean-field Gaussian sampling and averaging (prn_core/bayesian/posteriors.py) | Discrete parameter posteriors in Lean; mean-field Gaussian neural-parameter posteriors in JAX per design.md section 4. |
| `regression_MarginalC`, `regression_JointAOneCOne`, `regression_ConditionalAOneGivenCOne` (Regression.lean) | tests/test_regression_abc.py and experiments/exp01_regression_chain.py | The shared regression anchor; see the correction record below. |

## Shared regression anchor

The design.md section 17 network (A to B to C with the stated CPTs) is the cross-language anchor. Both sides evaluate:

- `P(C=1) = 113/250` (Lean `regression_MarginalC`; JAX `test_marginal_c_one`)
- `P(A=1, C=1) = 37/125` (Lean `regression_JointAOneCOne`; JAX asserts it through the conditional product)
- `P(A=1 | C=1) = 74/113` (Lean `regression_ConditionalAOneGivenCOne`; JAX `test_joint_a_one_c_one_and_conditional`)

## Documented deviations (with waiver records)

1. **Regression values corrected.** design.md states `P(C=1) = 0.42` and `P(A=1|C=1) = 37/70`, but its own four-term expansion sums to `0.452 = 113/250`, giving `74/113` for the conditional. Both implementations prove and test the corrected values. Waiver record: `docs/waivers/design_regression_correction.md`.
2. **Mathlib absent from the Lean tree.** The formalization uses Lean 4 core only with the pinned toolchain (disk constraints of the build environment; Mathlib olean cache needs more storage than available). All probability theory for the finite discrete core is developed from first principles in PrnCore with zero unproven obligations. Waiver record: `.cep/waivers/CEP-902.yaml`.
3. **Module root names.** The Lean root is `PrnCore` and the Python package is `prn_core` (not `PRN`/`prn` as in the design layout) because `PRN` is a reserved device name on some operating systems and the Lean module system rejects it. Waiver record: `.cep/waivers/CEP-903.yaml`.
4. **Float32 arithmetic.** JAX computes in float32; Lean computes in exact rationals. The regression and benchmark comparisons use tolerances declared as named constants; the Lean side is the exact reference.
5. **Sum-product scope.** The Lean sum-product theorem covers chain-shaped graphs (the design's initial test class); the JAX message-passing kernels cover chains. General tree schedules remain the next milestone per design.md 11.1's own note on the proof effort.

## Revision history

| Version | Description |
| --- | --- |
| 1.0 | Initial publication with the v0.1 correspondence table. |
