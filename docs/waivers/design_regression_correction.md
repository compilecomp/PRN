# CEP:FILE: docs/waivers/design_regression_correction.md
# CEP:WHAT: The correction record for the design.md section 17 regression arithmetic: the documented values 0.42 and 37/70 are inconsistent with the design's own four-term expansion, and both implementations use the corrected values 113/250 and 74/113.
# CEP:WHY: The documentation standard (doc standard.md section 9) requires technical statements to be verifiable and incorrect information to be corrected; the FV rules forbid presenting unverified claims as established facts; this record documents the correction so reviewers can audit it.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a document.
# CEP:ASSUMES: The design.md CPT values are authoritative; only the claimed marginal and conditional arithmetic is corrected.
# CEP:COST: offline document.
# CEP:EVIDENCE: The design's own expansion 0.4*0.8*0.9 + 0.4*0.2*0.1 + 0.6*0.2*0.9 + 0.6*0.8*0.1 = 0.452; Lean theorems regression_MarginalC, regression_JointAOneCOne, and regression_ConditionalAOneGivenCOne (formal/PrnCore/Regression.lean, closed by kernel-backed exact rational evaluation); JAX tests test_marginal_c_one and test_joint_a_one_c_one_and_conditional.
# CEP:SECURITY: no untrusted input.

# Design Regression Correction Record

## What was corrected

design.md section 17 ("Initial test problem") specifies the chain `A -> B -> C` with
`P(A=1) = 0.4`, `P(B=1|A=1) = 0.8`, `P(B=1|A=0) = 0.2`, `P(C=1|B=1) = 0.9`,
`P(C=1|B=0) = 0.1`, and claims:

- `P(C=1) = 0.42`
- `P(A=1|C=1) = 37/70`

The design's own four-term expansion for the marginal is:

```
0.4(0.8)(0.9) + 0.4(0.2)(0.1) + 0.6(0.2)(0.9) + 0.6(0.8)(0.1)
= 0.288 + 0.008 + 0.108 + 0.048
= 0.452
= 113/250
```

which contradicts the claimed `0.42`. Consequently:

```
P(A=1, C=1) = 0.4(0.8(0.9) + 0.2(0.1)) = 0.296 = 37/125
P(A=1|C=1)  = 0.296 / 0.452 = 296/452 = 74/113
```

which contradicts the claimed `37/70` (37/70 is approximately 0.5286; the correct
conditional is approximately 0.6549).

## How the correction is enforced

- The Lean formalization proves the corrected values as theorems in
  `formal/PrnCore/Regression.lean`: `regression_MarginalC` (113/250),
  `regression_JointAOneCOne` (37/125), and
  `regression_ConditionalAOneGivenCOne` (74/113), each closed by exact
  rational evaluation through the Lean compiler.
- The JAX implementation asserts the same values in
  `tests/test_regression_abc.py` and `experiments/exp01_regression_chain.py`.
- The independent NumPy reference in `prn_core/evaluation/benchmarks.py`
  agrees by construction (it enumerates the same CPTs).

## Consistency rule

The CPT values of the design are authoritative and are used verbatim; only the
two derived claims (0.42 and 37/70) are corrected to the values their own
expansion produces. Any future edit that changes a CPT must recompute these
three numbers on both sides of the correspondence.

## Revision history

| Version | Description |
| --- | --- |
| 1.0 | Initial correction record for the v0.1 wave. |
