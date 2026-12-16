# CEP:FILE: tests/test_calibration.py
# CEP:WHAT: Tests of the calibration metrics: ECE zero on perfectly calibrated certain-correct predictions, the hand-computed ECE of a fixed miscalibrated family, the reliability bin records of the same family, a two-populated-bin ECE hand value with a boundary-confidence fixture proving the bins partition the instances exactly once, the empirical coverage half-inside value, and the empty-input zero.
# CEP:WHY: design.md section 44 lists ECE, coverage, and reliability as the calibration dimension's metrics; the hand values pin the binning arithmetic and the weighted-mean aggregation so the suite gates can rely on them as ground truth.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: wrong ECE, coverage, or bin records fail.
# CEP:ASSUMES: float32 tolerance is a named constant; the fixture families are constant tuples.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Calibration metric tests."""

import jax.numpy as jnp

from prn_core.evaluation.calibration import empirical_coverage
from prn_core.evaluation.calibration import expected_calibration_error
from prn_core.evaluation.calibration import reliability_bins

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Bin count of the two-bin fixtures (the half-open (0, 0.5] and (0.5, 1] partition).
K_TWO_BINS: int = 2

# Second bin index of the two-bin partition (the populated bin of the fixtures).
K_TOP_BIN_INDEX: int = 1

# First bin index of the two-bin partition (the empty bin of the fixtures).
K_BOTTOM_BIN_INDEX: int = 0

# Certain-correct predictions and outcomes: confidence one, accuracy one.
K_CERTAIN_CORRECT_ROWS: tuple = ((1.0, 0.0), (0.0, 1.0))
K_CERTAIN_CORRECT_OUTCOMES: tuple = (0, 1)

# Miscalibrated fixture rows with outcomes: confidences 0.8, 0.75, 0.7, 0.65
# and the top class correct three of four times (outcomes 0, 0, 0, 1).
K_MISALIBRATED_ROWS: tuple = ((0.8, 0.2), (0.75, 0.25), (0.7, 0.3), (0.65, 0.35))
K_MISALIBRATED_OUTCOMES: tuple = (0, 0, 0, 1)

# Hand-computed aggregate confidence of the miscalibrated fixture rows.
K_MISALIBRATED_CONFIDENCE: float = 0.725

# Hand-computed aggregate accuracy of the miscalibrated fixture rows.
K_MISALIBRATED_ACCURACY: float = 0.75

# Expected ECE: the single populated bin's |0.725 - 0.75| gap.
K_MISALIBRATED_ECE: float = 0.025

# Instance count of the miscalibrated fixture.
K_MISALIBRATED_COUNT: int = 4

# Coverage fixture: two intervals with one true value inside and one outside.
K_COVERAGE_LOWER: tuple = (0.0, 5.0)
K_COVERAGE_UPPER: tuple = (1.0, 6.0)
K_COVERAGE_TRUTH: tuple = (0.5, 7.0)

# Expected coverage of the half-inside fixture.
K_COVERAGE_HALF: float = 0.5

# Empty-interval coverage input (the explicit empty case).
K_COVERAGE_EMPTY: tuple = ()


# CEP:WHAT: ECE is zero for certain-correct predictions and the hand value for the miscalibrated fixture.
# CEP:WHY: design.md section 44's ECE edges: the perfectly calibrated degenerate family and the hand-computed weighted gap of the fixed miscalibrated family.
# CEP:STATUS: complete
# CEP:FAILURE: wrong values fail.
# CEP:ASSUMES: two-class rows with declared outcomes.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_ece_zero_for_perfectly_calibrated():
    perfect = jnp.asarray(K_CERTAIN_CORRECT_ROWS, dtype=jnp.float32)
    perfect_outcomes = jnp.asarray(K_CERTAIN_CORRECT_OUTCOMES, dtype=jnp.int32)
    assert (
        abs(
            float(
                expected_calibration_error(perfect, perfect_outcomes, K_TWO_BINS)
            )
        )
        < K_FLOAT_TOLERANCE
    )
    miscalibrated = jnp.asarray(K_MISALIBRATED_ROWS, dtype=jnp.float32)
    miscalibrated_outcomes = jnp.asarray(
        K_MISALIBRATED_OUTCOMES, dtype=jnp.int32
    )
    assert (
        abs(
            float(
                expected_calibration_error(
                    miscalibrated, miscalibrated_outcomes, K_TWO_BINS
                )
            )
            - K_MISALIBRATED_ECE
        )
        < K_FLOAT_TOLERANCE
    )


# CEP:WHAT: The reliability bin records of the miscalibrated fixture: the bottom bin is empty and the top bin carries count 4, confidence 0.725, and accuracy 0.75.
# CEP:WHY: design.md section 44 lists reliability as a reported calibration diagnostic; the hand-checked records pin the binning edges and the per-bin statistics.
# CEP:STATUS: complete
# CEP:FAILURE: wrong bin records fail.
# CEP:ASSUMES: the fixed two-bin partition.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_reliability_bins_match_hand_counts():
    miscalibrated = jnp.asarray(K_MISALIBRATED_ROWS, dtype=jnp.float32)
    miscalibrated_outcomes = jnp.asarray(
        K_MISALIBRATED_OUTCOMES, dtype=jnp.int32
    )
    bins = reliability_bins(miscalibrated, miscalibrated_outcomes, K_TWO_BINS)
    bottom = bins[K_BOTTOM_BIN_INDEX]
    top = bins[K_TOP_BIN_INDEX]
    assert bottom.count == 0
    assert top.count == K_MISALIBRATED_COUNT
    assert abs(top.confidence - K_MISALIBRATED_CONFIDENCE) < K_FLOAT_TOLERANCE
    assert abs(top.accuracy - K_MISALIBRATED_ACCURACY) < K_FLOAT_TOLERANCE


# CEP:WHAT: Empirical coverage is one half for the half-inside interval fixture and zero for the empty interval list.
# CEP:WHY: design.md section 44's coverage diagnostic edges: the inclusive-bound half case and the explicit empty-input contract.
# CEP:STATUS: complete
# CEP:FAILURE: wrong values fail.
# CEP:ASSUMES: aligned bound and truth arrays.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_coverage_half_for_half_inside():
    lower = jnp.asarray(K_COVERAGE_LOWER, dtype=jnp.float32)
    upper = jnp.asarray(K_COVERAGE_UPPER, dtype=jnp.float32)
    truth = jnp.asarray(K_COVERAGE_TRUTH, dtype=jnp.float32)
    assert abs(empirical_coverage(lower, upper, truth) - K_COVERAGE_HALF) < (
        K_FLOAT_TOLERANCE
    )
    empty = jnp.asarray(K_COVERAGE_EMPTY, dtype=jnp.float32)
    assert empirical_coverage(empty, empty, empty) == 0.0

# Two-populated-bin ECE fixture of three-class rows over the two-bin
# partition: the boundary row (0.5, 0.3, 0.2) has confidence exactly 0.5 and
# lands in the BOTTOM bin (the half-open (0, 0.5] bin owns its upper edge)
# exactly once, never in both bins.
K_TWOBIN_ROWS: tuple = ((0.5, 0.3, 0.2), (0.4, 0.35, 0.25), (0.45, 0.33, 0.22), (0.9, 0.05, 0.05), (0.6, 0.25, 0.15))
K_TWOBIN_OUTCOMES: tuple = (0, 0, 1, 0, 2)

# Hand-computed two-bin records: bottom bin (0, 0.5] count 3 (confidences
# 0.5, 0.4, 0.45), confidence 0.45, accuracy 2/3; top bin (0.5, 1] count 2
# (confidences 0.9, 0.6), confidence 0.75, accuracy 1/2.
K_TWOBIN_BOTTOM_CONFIDENCE: float = 0.45
K_TWOBIN_BOTTOM_ACCURACY: float = 2.0 / 3.0
K_TWOBIN_TOP_CONFIDENCE: float = 0.75
K_TWOBIN_TOP_ACCURACY: float = 0.5

# Hand-computed two-bin ECE: (3*|0.45 - 2/3| + 2*|0.75 - 0.5|)/5 =
# (0.65 + 0.5)/5 = 0.23.
K_TWOBIN_ECE: float = 0.23

# Bin population counts of the fixture: three in the bottom bin, two in the top.
K_TWOBIN_BOTTOM_COUNT: int = 3
K_TWOBIN_TOP_COUNT: int = 2

# Total instance count of the two-bin fixture (the partition must count it once).
K_TWOBIN_COUNT: int = 5


# CEP:WHAT: The reliability bins partition the instances exactly once, including confidences on an interior bin edge, and the two-populated-bin ECE matches its hand value.
# CEP:WHY: An interior bin edge belonging to two bins at once would double-count boundary confidences and silently distort every ECE built on the records; the fixture places one confidence exactly on the 0.5 edge and asserts the total count equals the instance count plus the hand two-bin weighted ECE.
# CEP:STATUS: complete
# CEP:FAILURE: a total count different from the instance count, or a wrong two-bin ECE, fails.
# CEP:ASSUMES: the half-open (l, u] bin convention of the kernel.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_bins_partition_and_two_bin_ece_hand_value():
    rows = jnp.asarray(K_TWOBIN_ROWS, dtype=jnp.float32)
    outcomes = jnp.asarray(K_TWOBIN_OUTCOMES, dtype=jnp.int32)
    bins = reliability_bins(rows, outcomes, K_TWO_BINS)
    total = sum(one_bin.count for one_bin in bins)
    assert total == K_TWOBIN_COUNT
    top = bins[K_TOP_BIN_INDEX]
    bottom = bins[K_BOTTOM_BIN_INDEX]
    assert top.count == K_TWOBIN_TOP_COUNT
    assert bottom.count == K_TWOBIN_BOTTOM_COUNT
    assert abs(top.confidence - K_TWOBIN_TOP_CONFIDENCE) < K_FLOAT_TOLERANCE
    assert abs(top.accuracy - K_TWOBIN_TOP_ACCURACY) < K_FLOAT_TOLERANCE
    assert abs(
        bottom.confidence - K_TWOBIN_BOTTOM_CONFIDENCE
    ) < K_FLOAT_TOLERANCE
    assert abs(bottom.accuracy - K_TWOBIN_BOTTOM_ACCURACY) < (
        K_FLOAT_TOLERANCE
    )
    assert abs(
        float(expected_calibration_error(rows, outcomes, K_TWO_BINS))
        - K_TWOBIN_ECE
    ) < K_FLOAT_TOLERANCE

