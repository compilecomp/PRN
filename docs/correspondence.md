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
| `bayesRuleEvent`, `bayesRuleParam` (Probability, Bayesian modules) | conditional queries | Bayes' rule proved in Lean; applied through the facade in JAX. |
| `chainHeadMarginal` (Inference/SumProduct.lean) | `chain_forward_messages` + `chain_marginals` (prn_core/inference/message_passing.py) | Sum-product on chains: Lean proves the head marginal factorization; JAX runs the two-pass schedule. |
| `headMarginalScaleInvariant` (Inference/BeliefPropagation.lean) | `message_scaling_invariance` and the partition-scaling test | Message normalization invariance under positive scaling: proved in Lean, numerically tested in JAX. |
| `klNonneg` (Probability/KL.lean) | `kl_divergence` (prn_core/evaluation/metrics.py) | KL nonnegativity under the abstract LogSpec interface; the JAX metric is its numerical regression. |
| `posteriorValid`, `posteriorPredictiveNormalized` (Bayesian/Prior, Posterior.lean) | mean-field Gaussian sampling and averaging (prn_core/bayesian/posteriors.py) | Discrete parameter posteriors in Lean; mean-field Gaussian neural-parameter posteriors in JAX per design.md section 4. |
| `regression_MarginalC`, `regression_JointAOneCOne`, `regression_ConditionalAOneGivenCOne` (Regression.lean) | tests/test_regression_abc.py and experiments/exp01_regression_chain.py | The shared regression anchor; see the correction record below. |

## Definition table: mathematical core (v0.2 wave)

The v0.2 wave adds the design.md v0.3 mathematical core (Parts IV and V, roadmap Phases 2, 4, and 5). The same five-step discipline applies; the shared anchors are the design.md section 60 problems.

| Lean declaration | Python counterpart | Notes |
| --- | --- | --- |
| `Expr` inductive, `eval`, `size` (Mathematics/Expression.lean) | `Literal`/`Var`/`Unary`/`Binary`/`Power`/`FuncCall` AST (prn_core/mathematics/expressions/ast.py) | Lean evaluates over exact Rat with a string-keyed valuation; Python carries types (integer/rational/real) and domain notes on the same fragment plus SQRT/LOG which the Lean fragment does not yet have. |
| `evalLit`...`evalAbs`, `evalOneThirdPlusOneSixth` (Expression.lean) | `evaluate_exact` (prn_core/mathematics/symbolic/algebra.py) | Both sides evaluate the 1/3 + 1/6 = 1/2 anchor exactly: Lean by explicit rational computation (`evalOneThirdPlusOneSixth`), Python through `fractions.Fraction`. |
| `foldAddLit`...`foldPowLit` (Rewrite.lean) | constant folding in `simplify_expression` (symbolic/algebra.py) | Fold-theorems in Lean; the fold rules in the Python normalizer. The Python side additionally folds rationals over the float backend with a declared error diagnostic. |
| `ratDivSimplify`, `divSimplify` (Rewrite.lean) | `_rewrite_polynomial_division` + `rewrite_node` (symbolic/algebra.py) | The design.md section 60 domain-preservation anchor: (x*x - 1)/(x - 1) = x + 1 under x ≠ 1. Lean proves it for any valuation with the hypothesis; Python's rewrite API returns the rewritten node plus the recorded NeZero precondition. |
| `substSound`, `update`, `subst` (Rewrite.lean) | `substitute_variables` (expressions/ast.py) | Substitution soundness: Lean proves eval(subst x t e) v = eval e (update v x (eval t v)); Python substitutes into the immutable AST. |
| `absVarNonnegSound`, `absSquareSound` (Domain.lean) | sqrt(x^2) → abs(x) and the x ≥ 0 assumption-aware simplification (symbolic/algebra.py) | The design.md section 60 sqrt anchor: Lean proves the abs-fragment analogues (abs(x) = x under nonneg; abs(x*x) = x*x unconditionally); Python normalizes sqrt(x^2) → abs(x) and then abs(x) → x under Nonneg(x). The Lean SQRT constructor is a later formalization target (recorded below). |
| `DomainCond`, `holds`, `holdsB`, `divRewriteDomainPreserved` (Domain.lean) | `DomainCondition` algebra, `evaluate_condition`, `collect_domain_requirements` (expressions/domains.py) | Both represent NeZero/Pos/Nonneg/conjunction conditions over the ordered-field fragment; Lean proves decidability (`holdsBiff`) and the division-precondition preservation; Python collects Div→NeZero, Log→Pos, Sqrt→Nonneg. |
| `RatInterval`, `memI`, `addIntervalSound`, `subIntervalSound`, `negIntervalSound`, `mulIntervalSound`, `intervalWidenMem` (Mathematics/Interval.lean) | `Interval` with directed-rounding operations (prn_core/mathematics/numerical/intervals.py) | Interval soundness in Lean over Rat (membership is preserved by the four-corner operations); the Python engine computes float enclosures with nextafter-directed rounding and rigor flags, mirroring the theorems (design.md section 15.2). |
| `prn_core/mathematics/formal/verification.py` `verify_rewrite_rule` | consumption side of `divSimplify` | The Python interface emits the ∀-statement with the precondition and only a kernel acceptance (`lake env lean` exit 0) sets status PROVEN; the design.md section 19 rule "never convert Unknown into Proven" is enforced by the interface, and the Lean theorems are the semantic reference. |
| `bisectStepRight` / `bisectStepLeft` (bracket preservation), `bisectIterWidth` / `bisectWidthBound` (halving width decay), `bisectIterNested` (nested containment), `midPointMem` (midpoint containment) (Mathematics/Numerical.lean) | `bisect_root` (prn_core/mathematics/numerical/) | Bisection certificates proved in Lean over exact Rat: the step theorems keep the sign-change bracket invariant per halving, the width theorems give the exact (b - a) / 2 ^ n decay, and the nestedness theorems keep every iterate inside the starting bracket; the archimedean epsilon step and the float backend stay on the Python side. |
| `leftRiemannLeRightRiemann` (Mathematics/Numerical.lean) | `midpoint_rule` (prn_core/mathematics/numerical/) | The quadrature-order certificate: for a grid lo ≤ m ≤ hi with f nondecreasing at the three grid points, the two-cell left-endpoint Riemann sum is bounded above by the right-endpoint Riemann sum — the left-underestimates / right-overestimates ordering behind the midpoint rule's error bracket. |
| — (no Lean counterpart yet) | `trapezoid_rule`, `golden_section_minimize`, `precision_action` (prn_core/mathematics/numerical/) | The remaining numerical certificates and the precision-escalation decision table have no Lean theorems yet; they are the design.md section 42 targets recorded as later formalization work (roadmap Phase 4 formal side). |
| — (no Lean counterpart yet) | `conjectures.py`, `counterexamples.py`, `invariants.py`, `controller.py`, `budget.py` | Discovery and the deterministic controller are Python-only by design.md section 23 and 33 ("the early controller should be deterministic and inspectable"); their formal targets are the design.md section 21/24 items. |

## Shared regression anchor

The design.md section 17 network (A to B to C with the stated CPTs) is the cross-language anchor. Both sides evaluate:

- `P(C=1) = 113/250` (Lean `regression_MarginalC`; JAX `test_marginal_c_one`)
- `P(A=1, C=1) = 37/125` (Lean `regression_JointAOneCOne`; JAX asserts it through the conditional product)
- `P(A=1 | C=1) = 74/113` (Lean `regression_ConditionalAOneGivenCOne`; JAX `test_joint_a_one_c_one_and_conditional`)

The design.md section 60 mathematical anchors are reproduced on both sides:

- `1/3 + 1/6 = 1/2` exactly (Lean `evalOneThirdPlusOneSixth`; Python exact folding, asserted in tests/test_symbolic.py and experiments/exp02_math_core.py).
- `(x*x - 1)/(x - 1) = x + 1` under `x ≠ 1` (Lean `divSimplify`; Python rewrite with recorded precondition, and the Lean-verified status through the formal interface in the MathBench formal category).

## Documented deviations (with waiver records)

1. **Regression values corrected.** design.md states `P(C=1) = 0.42` and `P(A=1|C=1) = 37/70`, but its own four-term expansion sums to `0.452 = 113/250`, giving `74/113` for the conditional. Both implementations prove and test the corrected values. Waiver record: `docs/waivers/design_regression_correction.md`.
2. **Mathlib absent from the Lean tree.** The formalization uses Lean 4 core only with the pinned toolchain (disk constraints of the build environment; Mathlib olean cache needs more storage than available). All probability theory for the finite discrete core is developed from first principles in PrnCore with zero unproven obligations. Waiver record: `.cep/waivers/CEP-902.yaml`.
3. **Module root names.** The Lean root is `PrnCore` and the Python package is `prn_core` (not `PRN`/`prn` as in the design layout) because `PRN` is a reserved device name on some operating systems and the Lean module system rejects it. Waiver record: `.cep/waivers/CEP-903.yaml`.
4. **Float32 arithmetic.** JAX computes in float32; Lean computes in exact rationals. The regression and benchmark comparisons use tolerances declared as named constants; the Lean side is the exact reference.
5. **Sum-product scope.** The Lean sum-product theorem covers chain-shaped graphs (the design's initial test class); the JAX message-passing kernels cover chains. General tree schedules remain the next milestone per design.md 11.1's own note on the proof effort.
6. **SQRT/LOG absent from the Lean expression fragment.** The Python AST carries SQRT and LOG with Pos/Nonneg domain conditions; the Lean `Expr` covers the ordered-field fragment (lit/var/add/sub/mul/div/pow/neg/abs) and the sqrt anchor is proved through its abs analogues (`absSquareSound`, `absVarNonnegSound`). A SQRT constructor with real-valued semantics is a later formalization target (design.md section 21 "Mathematical expressions" item).
7. **The remaining numerical certificates and the controller are unformalized.** The interval *theorems* exist in Lean (`Interval.lean`), and the bisection and quadrature certificates are now formalized in `PrnCore/Mathematics/Numerical.lean` (bracket preservation, halving width decay, nested containment, and monotone quadrature ordering); the float-directed-rounding engine, the numerical result types, the discovery subsystem, and the deterministic controller have no Lean theorems yet — they are the design.md section 21/42 later targets, not silent claims of correctness.

## Revision history

| Version | Description |
| --- | --- |
| 1.0 | Initial publication with the v0.1 correspondence table. |
| 1.1 | v0.2 wave: mathematical core table (Expression, Rewrite, Domain, Interval), the section 60 anchors on both sides, and deviations 6-7. |
| 1.2 | Numerical-certificate mapping: `bisect_root` and `midpoint_rule` acquire their Lean counterparts in `PrnCore/Mathematics/Numerical.lean`, and the remaining-gaps row keeps `trapezoid_rule`, `golden_section_minimize`, and `precision_action`. |
