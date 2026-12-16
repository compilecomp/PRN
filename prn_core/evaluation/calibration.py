# CEP:FILE: prn_core/evaluation/calibration.py
# CEP:WHAT: Calibration metrics of design.md section 44: expected calibration error over confidence bins, empirical coverage of credible intervals, and the per-bin reliability data those two aggregate, over jax arrays of predicted probabilities and observed outcomes.
# CEP:WHY: design.md section 44 lists ECE, coverage, and reliability as their own evaluation dimension; the metrics are pure functions of prediction and outcome arrays so every suite gate can report calibration per problem without a sampling harness.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a bin count above the support size or above the instance count yields empty bins (zero mass, excluded from the ECE average) rather than an error; coverage with an empty interval list returns zero (an explicit empty input, not a silent default).
# CEP:ASSUMES: predicted_probabilities is (instance, support) with rows summing to one; outcomes are in-range integer indices; interval bounds arrays are aligned pairs.
# CEP:COST: linear in instances and bins; no sampling anywhere.
# CEP:EVIDENCE: tests/test_calibration.py.
# CEP:SECURITY: no untrusted input.

"""Calibration metrics: ECE, coverage, reliability bins (design.md section 44)."""

from typing import NamedTuple

import jax.numpy as jnp

# Lower edge of the first confidence bin (the bins partition (0, 1]).
K_BIN_LOWER_EDGE: float = 0.0


# Last-axis index of the reductions over probability rows.
K_LAST_AXIS: int = -1


class ReliabilityBin(NamedTuple):
    # CEP:WHAT: One reliability bin record: bin edges, instance count, mean confidence, and mean accuracy.
    # CEP:WHY: design.md section 44 lists reliability as a reported calibration diagnostic; the raw per-bin records keep the gate's detail lines auditable instead of a collapsed scalar.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; empty bins carry zero count and the caller excludes them.
    # CEP:ASSUMES: aligned edges and statistics of the same bin.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_calibration.py::test_reliability_bins_match_hand_counts.
    # CEP:SECURITY: no untrusted input.
    lower: float
    upper: float
    count: int
    confidence: float
    accuracy: float


# CEP:ID: CS-189
# CEP:WHAT: Computes the per-bin reliability records: bins partitioning the confidence scale (0, 1] half-open at the lower edge (every confidence lands in exactly one bin), each carrying its instance count, mean top-class confidence, and mean top-class accuracy.
# CEP:WHY: The reliability curve of design.md section 44 is the (confidence, accuracy) pairs per bin; building them once keeps the ECE a plain weighted sum of the same records and the gate detail lines reportable verbatim, and the half-open partition guarantees the counts sum to the instance count so boundary confidences are never double-counted.
# CEP:STATUS: complete
# CEP:FAILURE: bins with no instances carry count zero and zero statistics (excluded by every consumer by the count).
# CEP:ASSUMES: predicted_probabilities is (instance, support) with rows summing to one and outcomes are in-range indices; bin_count is a positive int.
# CEP:COST: linear in instances; constant in bins.
# CEP:EVIDENCE: tests/test_calibration.py::test_reliability_bins_match_hand_counts and the boundary-partition test.
# CEP:SECURITY: no untrusted input.
def reliability_bins(predicted_probabilities, outcomes, bin_count):
    confidence = jnp.max(predicted_probabilities, axis=K_LAST_AXIS)
    accuracy = (
        jnp.argmax(predicted_probabilities, axis=K_LAST_AXIS) == outcomes
    ).astype(jnp.float32)
    edges = jnp.linspace(K_BIN_LOWER_EDGE, 1.0, bin_count + 1)
    bins = []
    for index in range(bin_count):
        lower = float(edges[index])
        upper = float(edges[index + 1])
        in_bin = (confidence > lower) & (confidence <= upper)
        count = int(jnp.sum(in_bin))
        if count == 0:
            bins.append(
                ReliabilityBin(lower, upper, 0, 0.0, 0.0)
            )
            continue
        selected_confidence = confidence[in_bin]
        selected_accuracy = accuracy[in_bin]
        bins.append(
            ReliabilityBin(
                lower=lower,
                upper=upper,
                count=count,
                confidence=float(jnp.mean(selected_confidence)),
                accuracy=float(jnp.mean(selected_accuracy)),
            )
        )
    return bins


# CEP:ID: CS-187
# CEP:WHAT: The expected calibration error: the count-weighted mean over reliability bins of the absolute gap between mean confidence and mean accuracy of the bin.
# CEP:WHY: design.md section 44 lists ECE as the headline calibration scalar; deriving it from the per-bin records keeps the reported scalar and the auditable records exactly consistent.
# CEP:STATUS: complete
# CEP:FAILURE: zero populated bins (no instances at all) returns the explicit empty-input zero rather than NaN.
# CEP:ASSUMES: the same input contract as reliability_bins.
# CEP:COST: one reliability_bins pass plus a weighted mean.
# CEP:EVIDENCE: tests/test_calibration.py::test_ece_zero_for_perfectly_calibrated.
# CEP:SECURITY: no untrusted input.
def expected_calibration_error(predicted_probabilities, outcomes, bin_count):
    bins = reliability_bins(predicted_probabilities, outcomes, bin_count)
    populated = [one_bin for one_bin in bins if one_bin.count > 0]
    if not populated:
        return 0.0
    total = sum(one_bin.count for one_bin in populated)
    weighted = sum(
        one_bin.count
        * abs(one_bin.confidence - one_bin.accuracy)
        for one_bin in populated
    )
    return weighted / total


# CEP:ID: CS-188
# CEP:WHAT: The empirical coverage of aligned credible intervals: the fraction of true values lying inside their interval [lower, upper].
# CEP:WHY: design.md section 44 lists coverage as the calibration diagnostic of interval statements; the empirical fraction over aligned arrays is the direct measure a gate compares against a declared nominal level.
# CEP:STATUS: complete
# CEP:FAILURE: empty interval arrays return the explicit empty-input zero; degenerate lower-above-upper pairs contribute zero coverage (the interval is empty by construction).
# CEP:ASSUMES: lower_bounds, upper_bounds, and true_values are aligned same-length arrays.
# CEP:COST: elementwise comparison and one mean.
# CEP:EVIDENCE: tests/test_calibration.py::test_coverage_half_for_half_inside.
# CEP:SECURITY: no untrusted input.
def empirical_coverage(lower_bounds, upper_bounds, true_values):
    if len(lower_bounds) == 0:
        return 0.0
    inside = (true_values >= lower_bounds) & (true_values <= upper_bounds)
    return float(jnp.mean(inside))
