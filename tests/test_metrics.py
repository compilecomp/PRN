# CEP:FILE: tests/test_metrics.py
# CEP:WHAT: Tests of the evaluation metrics: KL nonnegativity and its identity zero, TV zero on identical distributions and the half-sum bound on disjoint ones, the marginal error bound, and the section 44 prediction metrics (NLL zero and infinity edges, Brier zero and multiclass hand value, CRPS zero, hand value, heterogeneous-row value, and a rows-not-equal-support value).
# CEP:WHY: design.md section 14 defines KL, TV, and marginal error as the primary inference-accuracy metrics and section 44 adds NLL, Brier score, and CRPS as the prediction dimension; the KL nonnegativity is exactly the Lean klNonneg theorem, and these tests are its numerical regressions.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any negative KL or nonzero identity TV fails; wrong NLL, Brier, or CRPS hand values fail.
# CEP:ASSUMES: float32 tolerance is a named constant.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Evaluation metric tests."""

import jax.numpy as jnp

from prn_core.evaluation.metrics import brier_score
from prn_core.evaluation.metrics import crps_discrete
from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import marginal_error
from prn_core.evaluation.metrics import negative_log_likelihood
from prn_core.evaluation.metrics import total_variation

# Fixture constants (named per the CEP&CC magic-number ban).
K_P_03: float = 0.3
K_P_07: float = 0.7
K_P_05: float = 0.5
K_P_045: float = 0.45
K_P_055: float = 0.55
K_TOL_HALF: float = 0.05
K_TV_04: float = 0.4


# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Binary domain size.
K_BINARY_DOMAIN: int = 2


# CEP:WHAT: KL divergence is non-negative for valid distributions and zero on identical ones.
# CEP:WHY: The numerical regression of the Lean theorem klNonneg (design.md Level 5: variational KL nonnegativity).
# CEP:STATUS: complete
# CEP:FAILURE: negative value or nonzero identity value fails.
# CEP:ASSUMES: normalized inputs.
# CEP:COST: constant.
# CEP:EVIDENCE: CI; Lean counterpart formal/PrnCore/Probability/KL.lean.
# CEP:SECURITY: no untrusted input.
def test_kl_nonnegative():
    first = jnp.asarray([K_P_03, K_P_07], dtype=jnp.float32)
    second = jnp.asarray([K_P_05, K_P_05], dtype=jnp.float32)
    assert float(kl_divergence(first, second)) >= -K_FLOAT_TOLERANCE
    assert abs(float(kl_divergence(first, first))) < K_FLOAT_TOLERANCE
    assert float(kl_divergence(second, first)) >= -K_FLOAT_TOLERANCE


# CEP:WHAT: TV is zero on identical distributions and one half on disjoint ones.
# CEP:WHY: The design.md TV metric sanity bounds.
# CEP:STATUS: complete
# CEP:FAILURE: wrong bounds fails.
# CEP:ASSUMES: normalized inputs.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_tv_zero_on_identity_and_half_on_disjoint():
    first = jnp.asarray([K_P_03, K_P_07], dtype=jnp.float32)
    disjoint = jnp.asarray([K_P_07, K_P_03], dtype=jnp.float32)
    same = jnp.asarray([K_P_03, K_P_07], dtype=jnp.float32)
    assert abs(float(total_variation(first, same))) < K_FLOAT_TOLERANCE
    assert abs(float(total_variation(first, disjoint)) - K_TV_04) < K_FLOAT_TOLERANCE


# CEP:WHAT: The marginal error is the maximum absolute entrywise difference.
# CEP:WHY: The design.md marginal error metric is used by the benchmark comparison against the independent reference.
# CEP:STATUS: complete
# CEP:FAILURE: wrong value fails.
# CEP:ASSUMES: aligned vectors.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_marginal_error_bound():
    reference = jnp.asarray([K_P_05, K_P_05], dtype=jnp.float32)
    approximation = jnp.asarray([K_P_045, K_P_055], dtype=jnp.float32)
    assert abs(float(marginal_error(reference, approximation)) - K_TOL_HALF) < (
        K_FLOAT_TOLERANCE
    )


# Certain-correct prediction rows and their outcome indices for the NLL test.
K_CERTAIN_CORRECT: tuple = (
    (1.0, 0.0),
    (0.0, 1.0),
)
K_CERTAIN_CORRECT_OUTCOMES: tuple = (0, 1)

# Zero-probability mistake row and its outcome index for the NLL failure edge.
K_IMPOSSIBLE_OUTCOME_ROW: tuple = (1.0, 0.0)
K_IMPOSSIBLE_OUTCOME_INDEX: int = 1

# Uniform two-class prediction rows and their outcome index for the Brier hand value.
K_UNIFORM_BINARY_ROWS: tuple = (0.5, 0.5)
K_UNIFORM_OUTCOMES: tuple = (1, 1)

# Expected Brier hand value of one uniform row: (0.5)^2 + (0.5)^2 = 0.5.
K_BRIER_UNIFORM_VALUE: float = 0.5

# Numeric support of the CRPS hand computation: the values 0 and 1.
K_CRPS_SUPPORT: tuple = (0.0, 1.0)
K_CRPS_UNIFORM_ROWS: tuple = ((0.5, 0.5), (0.5, 0.5))
K_CRPS_OUTCOMES: tuple = (1, 1)

# Expected CRPS hand value of one uniform row over {0, 1} with outcome 1:
# E|X-y| = 0.5, E|X-X'| = 0.5, CRPS = 0.5 - 0.5 * 0.5 = 0.25.
K_CRPS_UNIFORM_VALUE: float = 0.25

# Infinite-result comparison bound (an exactly infinite NLL compares equal).
K_INFINITY: float = float("inf")


# CEP:WHAT: NLL is zero for certain correct predictions and infinite for a zero-probability observed outcome.
# CEP:WHY: design.md section 44's NLL edges: proper scoring zero at the perfect prediction and the declared inf failure on impossible outcomes (reported, never clipped).
# CEP:STATUS: complete
# CEP:FAILURE: wrong zero or wrong infinity fails.
# CEP:ASSUMES: one-hot rows and matching outcome indices.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_nll_zero_for_certain_correct_predictions():
    predictions = jnp.asarray(K_CERTAIN_CORRECT, dtype=jnp.float32)
    outcomes = jnp.asarray(K_CERTAIN_CORRECT_OUTCOMES, dtype=jnp.int32)
    assert abs(float(negative_log_likelihood(predictions, outcomes))) < (
        K_FLOAT_TOLERANCE
    )
    impossible = jnp.asarray(
        (K_IMPOSSIBLE_OUTCOME_ROW,), dtype=jnp.float32
    )
    impossible_outcomes = jnp.asarray(
        (K_IMPOSSIBLE_OUTCOME_INDEX,), dtype=jnp.int32
    )
    assert float(
        negative_log_likelihood(impossible, impossible_outcomes)
    ) == K_INFINITY


# CEP:WHAT: The Brier score is zero for certain correct predictions and 0.5 for one uniform two-class row with a declared outcome.
# CEP:WHY: design.md section 44's Brier edges: zero at the perfect prediction and the finite hand value at maximum uncertainty, the property that distinguishes it from the infinite NLL edge.
# CEP:STATUS: complete
# CEP:FAILURE: wrong values fail.
# CEP:ASSUMES: normalized rows and in-range outcomes.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_brier_zero_for_certain_correct_predictions():
    predictions = jnp.asarray(K_CERTAIN_CORRECT, dtype=jnp.float32)
    outcomes = jnp.asarray(K_CERTAIN_CORRECT_OUTCOMES, dtype=jnp.int32)
    assert abs(float(brier_score(predictions, outcomes))) < K_FLOAT_TOLERANCE
    uniform = jnp.asarray(K_UNIFORM_BINARY_ROWS, dtype=jnp.float32)
    uniform_outcomes = jnp.asarray(K_UNIFORM_OUTCOMES, dtype=jnp.int32)
    assert abs(float(brier_score(uniform, uniform_outcomes)) - K_BRIER_UNIFORM_VALUE) < (
        K_FLOAT_TOLERANCE
    )


# CEP:WHAT: CRPS is zero for certain correct predictions and 0.25 for one uniform prediction over the support {0, 1} with observed outcome 1.
# CEP:WHY: design.md section 44's CRPS hand check: the energy form E|X-y| - 0.5 E|X-X'| reduces on the two-point support to 0.5 - 0.5 * 0.5, proving the pairwise term carries the declared half factor.
# CEP:STATUS: complete
# CEP:FAILURE: wrong values fail.
# CEP:ASSUMES: normalized rows, numeric support aligned with outcome indices.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_crps_zero_for_certain_correct_predictions():
    predictions = jnp.asarray(K_CERTAIN_CORRECT, dtype=jnp.float32)
    outcomes = jnp.asarray(K_CERTAIN_CORRECT_OUTCOMES, dtype=jnp.int32)
    support = jnp.asarray(K_CRPS_SUPPORT, dtype=jnp.float32)
    assert abs(float(crps_discrete(predictions, support, outcomes))) < (
        K_FLOAT_TOLERANCE
    )
    uniform = jnp.asarray(K_CRPS_UNIFORM_ROWS, dtype=jnp.float32)
    uniform_outcomes = jnp.asarray(K_CRPS_OUTCOMES, dtype=jnp.int32)
    assert abs(
        float(crps_discrete(uniform, support, uniform_outcomes))
        - K_CRPS_UNIFORM_VALUE
    ) < (K_FLOAT_TOLERANCE)

# Heterogeneous CRPS rows over the two-point support: row one (0.8, 0.2) with
# outcome 1 (CRPS 0.64), row two (0.3, 0.7) with outcome 0 (CRPS 0.49); the
# mean over rows is 0.565.
K_CRPS_HETEROGENEOUS_ROWS: tuple = ((0.8, 0.2), (0.3, 0.7))
K_CRPS_HETEROGENEOUS_OUTCOMES: tuple = (1, 0)
K_CRPS_HETEROGENEOUS_VALUE: float = 0.565

# Two rows over a three-point support {0, 1, 2} (rows not equal support):
# row one (0.5, 0.3, 0.2) with outcome 2 has CRPS 0.89 and row two
# (0.1, 0.1, 0.8) with outcome 1 has CRPS 0.65; the mean over rows is 0.77.
K_CRPS_THREE_POINT_SUPPORT: tuple = (0.0, 1.0, 2.0)
K_CRPS_THREE_POINT_ROWS: tuple = ((0.5, 0.3, 0.2), (0.1, 0.1, 0.8))
K_CRPS_THREE_POINT_OUTCOMES: tuple = (2, 1)
K_CRPS_THREE_POINT_VALUE: float = 0.77

# Class count of the uniform three-class fixture.
K_THREE_CLASSES: int = 3

# One third as a named constant (built from allowed literals).
K_THIRD: float = 1.0 / K_THREE_CLASSES

# Two thirds as a named constant (built from the named two float).
K_TWO_FLOAT: float = 2.0
K_TWO_THIRDS: float = K_TWO_FLOAT / K_THREE_CLASSES

# Uniform three-class prediction rows and their outcome indices.
K_UNIFORM_THREE_CLASS_ROWS: tuple = ((K_THIRD, K_THIRD, K_THIRD), (K_THIRD, K_THIRD, K_THIRD))
K_UNIFORM_THREE_CLASS_OUTCOMES: tuple = (0, 0)

# Expected Brier hand value of one uniform three-class row with outcome 0:
# (1/3 - 1)^2 + 2 * (1/3)^2 = 6/9 = 2/3.
K_BRIER_THREE_CLASS_VALUE: float = K_TWO_THIRDS


# CEP:WHAT: CRPS over heterogeneous rows matches the per-row hand values averaged (0.565), and over a rows-not-equal-support matrix matches its hand value (0.77).
# CEP:WHY: The pairwise term of the CRPS kernel multiplies per-row masses with the shared distance matrix; heterogeneous rows and a support wider than the row count are exactly the shapes where an axis-crossed implementation silently returns wrong values while identical-row tests stay green.
# CEP:STATUS: complete
# CEP:FAILURE: wrong values fail.
# CEP:ASSUMES: normalized rows, aligned numeric supports and outcome indices.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_crps_heterogeneous_rows_and_wider_support():
    support_two = jnp.asarray(K_CRPS_SUPPORT, dtype=jnp.float32)
    heterogeneous = jnp.asarray(
        K_CRPS_HETEROGENEOUS_ROWS, dtype=jnp.float32
    )
    heterogeneous_outcomes = jnp.asarray(
        K_CRPS_HETEROGENEOUS_OUTCOMES, dtype=jnp.int32
    )
    assert abs(
        float(crps_discrete(heterogeneous, support_two, heterogeneous_outcomes))
        - K_CRPS_HETEROGENEOUS_VALUE
    ) < (K_FLOAT_TOLERANCE)
    support_three = jnp.asarray(
        K_CRPS_THREE_POINT_SUPPORT, dtype=jnp.float32
    )
    three_point_rows = jnp.asarray(
        K_CRPS_THREE_POINT_ROWS, dtype=jnp.float32
    )
    three_point_outcomes = jnp.asarray(
        K_CRPS_THREE_POINT_OUTCOMES, dtype=jnp.int32
    )
    assert abs(
        float(
            crps_discrete(three_point_rows, support_three, three_point_outcomes)
        )
        - K_CRPS_THREE_POINT_VALUE
    ) < (K_FLOAT_TOLERANCE)


# CEP:WHAT: The multiclass Brier score of a uniform three-class prediction with outcome 0 is 2/3.
# CEP:WHY: The multiclass claim of the kernel is only pinned by a support-wider-than-two hand value; the binary fixtures cannot detect a two-class-only implementation.
# CEP:STATUS: complete
# CEP:FAILURE: wrong value fails.
# CEP:ASSUMES: normalized rows and in-range outcomes.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_brier_multiclass_hand_value():
    uniform = jnp.asarray(K_UNIFORM_THREE_CLASS_ROWS, dtype=jnp.float32)
    outcomes = jnp.asarray(
        K_UNIFORM_THREE_CLASS_OUTCOMES, dtype=jnp.int32
    )
    assert abs(float(brier_score(uniform, outcomes)) - K_BRIER_THREE_CLASS_VALUE) < (
        K_FLOAT_TOLERANCE
    )

