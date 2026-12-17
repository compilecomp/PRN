# CEP:FILE: prn_core/diagnostics/posterior_predictive.py
# CEP:WHAT: Posterior predictive diagnostics of design.md section 65.2 on finite grids: the sampling-free posterior predictive masses, the posterior expectation of a statistic, the discrepancy functional (the absolute deviation of the observed statistic from its posterior expected value, the array counterpart of the Lean ppcDiscrepancy), the discrepancy diagnostic against a declared tolerance, the posterior predictive p-value of replicate statistics at least as extreme as the observed one, and the Pearson residual analysis of observed counts against posterior expected counts.
# CEP:WHY: design.md section 65.2 requires posterior predictive checking (whether the fitted model can reproduce important properties of the observed data) and residual and discrepancy analysis, and the Lean ppcDiscrepancyNonneg and ppcDiscrepancyEqZeroIff theorems certify the discrepancy functional's non-negativity and exact zero condition; this module is the numerical regression surface for those properties with design.md section 65.6's status, value, reference, and interpretation on every diagnostic.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: the p-value diagnostic is two-sided by declaration (both tails are extreme); zero expected counts in the residual analysis carry an infinite residual when the observed count is positive and an exact zero residual otherwise, reported in the value rather than clipped; an empty count vector (total zero) reports UNSUPPORTED rather than dividing by a zero total.
# CEP:ASSUMES: posterior_probabilities is a (parameter support,) array summing to one over the same parameter support the likelihood matrix is indexed by; likelihood_matrix columns are the likelihood rows; replicate statistic values are aligned with the posterior predictive probabilities; observed counts are aligned with the predictive probabilities and total to a positive count.
# CEP:COST: linear in the grid size per call; no sampling anywhere.
# CEP:EVIDENCE: tests/test_diagnostics.py.
# CEP:SECURITY: no untrusted input.

"""Posterior predictive diagnostics: discrepancies, p-values, residuals."""

import jax.numpy as jnp

from prn_core.diagnostics.results import DiagnosticResult
from prn_core.diagnostics.results import K_STATUS_FAIL
from prn_core.diagnostics.results import K_STATUS_PASS
from prn_core.diagnostics.results import K_STATUS_UNSUPPORTED

# Last-axis index of the reduction over the parameter support.
K_LAST_AXIS: int = -1

# Exact unit total of probability rows.
K_UNIT_TOTAL: float = 1.0

# Zero mass and zero count floors of the masked sums.
K_ZERO_MASS: float = 0.0

# Positive-count guard of the residual expected counts (a strict positive bound).
K_MIN_POSITIVE: float = 1.0


# CEP:WHAT: The posterior predictive masses over the observation domain by grid enumeration: the sum over the parameter support of the likelihood column times the posterior mass.
# CEP:WHY: design.md section 65.2 needs the fitted model's predictive before any replicate statement; this is the array counterpart of the Lean posteriorPredictive definition, computed as one broadcast product and one sum with no sampling.
# CEP:STATUS: complete
# CEP:FAILURE: none; the masses of an ill-formed input are returned as computed.
# CEP:ASSUMES: aligned posterior and likelihood shapes with non-negative entries.
# CEP:COST: one broadcast product and one reduction, linear in the grid size.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_ppc_discrepancy_and_p_value.
# CEP:SECURITY: no untrusted input.
def posterior_predictive_grid(posterior_probabilities, likelihood_matrix):
    weighted = likelihood_matrix * posterior_probabilities[jnp.newaxis, :]
    return jnp.sum(weighted, axis=K_LAST_AXIS)


# CEP:WHAT: The posterior expectation of a statistic over the posterior predictive: the sum of the support values times the posterior predictive masses.
# CEP:WHY: The discrepancy functional compares the observed statistic against exactly this expectation (the Lean statExpect definition's array counterpart).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: aligned support values and predictive probabilities.
# CEP:COST: one product and one reduction.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_ppc_discrepancy_and_p_value.
# CEP:SECURITY: no untrusted input.
def posterior_expected_statistic(support_values, posterior_predictive_probabilities):
    weighted = support_values * posterior_predictive_probabilities
    return float(jnp.sum(weighted))


# CEP:WHAT: The posterior predictive discrepancy functional: the absolute deviation of the observed statistic from its posterior expected value.
# CEP:WHY: The Lean ppcDiscrepancy definition is exactly this absolute deviation, and the theorems ppcDiscrepancyNonneg and ppcDiscrepancyEqZeroIff certify non-negativity and the exact zero condition; this kernel is the numerical counterpart the diagnostic below reports.
# CEP:STATUS: complete
# CEP:FAILURE: none; the value is a distance, always finite for finite grids.
# CEP:ASSUMES: aligned support values and predictive probabilities.
# CEP:COST: one expectation kernel plus one subtraction.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_ppc_discrepancy_and_p_value.
# CEP:SECURITY: no untrusted input.
def posterior_discrepancy(observed_value, support_values, posterior_predictive_probabilities):
    expectation = posterior_expected_statistic(support_values, posterior_predictive_probabilities)
    return abs(observed_value - expectation)


# CEP:ID: CS-290
# CEP:WHAT: The posterior predictive discrepancy diagnostic: the value is the discrepancy of the observed statistic from its posterior expected value and the status is pass exactly when the discrepancy is within the declared tolerance.
# CEP:WHY: design.md section 65.5 requires the discrepancy functional to be non-negative and zero when the observed statistic equals its posterior expectation; reporting the value against the declared tolerance turns that property into a gate a caller can act on, with design.md section 65.6's four mandatory fields.
# CEP:STATUS: complete
# CEP:FAILURE: a discrepancy above the tolerance fails.
# CEP:ASSUMES: aligned support values and posterior predictive probabilities.
# CEP:COST: one discrepancy kernel call.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_ppc_discrepancy_and_p_value.
# CEP:SECURITY: no untrusted input.
def posterior_discrepancy_check(observed_value, support_values, posterior_predictive_probabilities, tolerance):
    discrepancy = posterior_discrepancy(
        observed_value, support_values, posterior_predictive_probabilities
    )
    if discrepancy <= tolerance:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=discrepancy,
            reference=tolerance,
            interpretation="observed statistic matches its posterior expectation within tolerance",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=discrepancy,
        reference=tolerance,
        interpretation="observed statistic deviates from its posterior expectation",
    )


# CEP:ID: CS-289
# CEP:WHAT: The posterior predictive p-value: the value is the posterior predictive mass of replicate statistics at least as large as the observed one, and the status is pass exactly when both tails (the mass and its complement) are at least the declared extremeness threshold.
# CEP:WHY: design.md section 65.2 requires replicate statistics and discrepancy p-values; the classic posterior predictive p-value is the probability that a replicated statistic is at least as extreme as the observed one, and a value in either extreme tail means the fitted model cannot reproduce the observed statistic's magnitude, which is reported as a failure.
# CEP:STATUS: complete
# CEP:FAILURE: a tail mass below the threshold on either side fails; the diagnostic is two-sided by declaration.
# CEP:ASSUMES: replicate values are aligned with the posterior predictive probabilities over the same statistic support.
# CEP:COST: one masked sum.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_ppc_discrepancy_and_p_value.
# CEP:SECURITY: no untrusted input.
def ppc_p_value(observed_value, replicate_values, posterior_predictive_probabilities, threshold):
    extreme = replicate_values >= observed_value
    masked = jnp.where(extreme, posterior_predictive_probabilities, K_ZERO_MASS)
    value = float(jnp.sum(masked))
    extremeness = min(value, K_UNIT_TOTAL - value)
    if extremeness >= threshold:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=value,
            reference=threshold,
            interpretation="replicate statistic tail mass is not extreme under the posterior predictive",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=value,
        reference=threshold,
        interpretation="posterior predictive can barely reproduce the observed statistic",
    )


# CEP:ID: CS-291
# CEP:WHAT: The Pearson residual diagnostic: the value is the largest absolute Pearson residual of the observed counts against the posterior expected counts (the total count times each predictive probability), and the status is pass exactly when that value is within the declared tolerance.
# CEP:WHY: design.md section 65.2 requires residual analysis; the Pearson residual is the standardized cellwise discrepancy between observed and posterior expected counts, and the largest absolute residual localizes which support cells the fitted model reproduces worst, which feeds the closed correction loop's identification step.
# CEP:STATUS: complete
# CEP:FAILURE: a cell with zero expected count and positive observed count carries an infinite residual and fails the diagnostic through the value; a count vector with non-positive total reports UNSUPPORTED (the expected counts are undefined).
# CEP:ASSUMES: observed counts are aligned with the predictive probabilities and total to a positive count.
# CEP:COST: one product, one masked division, one maximum.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_pearson_residuals_hand_value.
# CEP:SECURITY: no untrusted input.
def pearson_residuals(observed_counts, predictive_probabilities, tolerance):
    total = float(jnp.sum(observed_counts))
    if total <= K_ZERO_MASS:
        return DiagnosticResult(
            status=K_STATUS_UNSUPPORTED,
            value=float("nan"),
            reference=tolerance,
            interpretation="residuals are undefined for a count vector of non-positive total",
        )
    expected = total * predictive_probabilities
    positive = expected > K_ZERO_MASS
    guarded = jnp.where(positive, expected, K_MIN_POSITIVE)
    residuals = (observed_counts - expected) / jnp.sqrt(guarded)
    observed_positive = observed_counts > K_ZERO_MASS
    degenerate = jnp.where(observed_positive, float("inf"), K_ZERO_MASS)
    residuals = jnp.where(positive, residuals, degenerate)
    value = float(jnp.max(jnp.abs(residuals)))
    if value <= tolerance:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=value,
            reference=tolerance,
            interpretation="observed counts match the posterior expected counts within tolerance",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=value,
        reference=tolerance,
        interpretation="observed counts deviate from the posterior expected counts",
    )
