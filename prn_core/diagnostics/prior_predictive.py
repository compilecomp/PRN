# CEP:FILE: prn_core/diagnostics/prior_predictive.py
# CEP:WHAT: Prior predictive diagnostics of design.md section 65.2 on finite grids: the sampling-free prior predictive masses by grid enumeration of the joint (the array counterpart of the Lean priorPredictiveDist), the prior predictive well-formedness check (normalization and non-negativity in one value), the one-sided tail mass of an observed statistic under the prior predictive, and the plausibility diagnostic against a declared threshold.
# CEP:WHY: design.md section 65.2 requires prior predictive checking (whether the model's assumptions are capable of producing plausible observations) and section 65.6 requires every diagnostic to return status, value, tolerance or reference, and interpretation; grid enumeration keeps every value exact and deterministic, and the normalization diagnostic is the numerical regression against the Lean priorPredictiveDistNormalized theorem.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: the well-formedness check folds negative mass into its value so a row with negative entries cannot pass as normalized; the plausibility diagnostic is one-sided by declaration (statistics at least as large as the observed one), so an extreme-low observation is not this check's failure mode.
# CEP:ASSUMES: prior_probabilities is a (parameter support,) array of prior masses and likelihood_matrix is a (observation domain, parameter support) array whose every column sums to one over the observation domain (the row-normalization field of the Lean PriorModel); both are non-negative.
# CEP:COST: linear in the grid size per call; no sampling anywhere.
# CEP:EVIDENCE: tests/test_diagnostics.py.
# CEP:SECURITY: no untrusted input.

"""Prior predictive diagnostics: grid enumeration and plausibility (design.md 65.2)."""

import jax.numpy as jnp

from prn_core.diagnostics.results import DiagnosticResult
from prn_core.diagnostics.results import K_STATUS_FAIL
from prn_core.diagnostics.results import K_STATUS_PASS

# Last-axis index of the reduction over the parameter support.
K_LAST_AXIS: int = -1

# Exact unit total the prior predictive masses must reach.
K_UNIT_TOTAL: float = 1.0

# Zero mass floor of the tail-mass and well-formedness computations.
K_ZERO_MASS: float = 0.0


# CEP:WHAT: The prior predictive masses over the observation domain by grid enumeration: the sum over the parameter support of the likelihood column times the prior mass.
# CEP:WHY: design.md section 65.2 needs the marginal observation distribution before any plausibility statement; this is the array counterpart of the Lean priorPredictive definition, computed as one broadcast product and one sum with no sampling.
# CEP:STATUS: complete
# CEP:FAILURE: none; the masses of an ill-formed input are returned as computed, and the well-formedness check below reports them.
# CEP:ASSUMES: aligned prior and likelihood shapes with non-negative entries.
# CEP:COST: one broadcast product and one reduction, linear in the grid size.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_prior_predictive_grid_matches_hand_masses.
# CEP:SECURITY: no untrusted input.
def prior_predictive_grid(prior_probabilities, likelihood_matrix):
    weighted = likelihood_matrix * prior_probabilities[jnp.newaxis, :]
    return jnp.sum(weighted, axis=K_LAST_AXIS)


# CEP:ID: CS-287
# CEP:WHAT: The prior predictive well-formedness diagnostic: the value is the absolute deviation of the total mass from one plus the magnitude of any negative mass, and the status is pass exactly when that value is within the declared tolerance.
# CEP:WHY: design.md section 65.6 requires a status, a value, a tolerance, and an interpretation for every diagnostic, and the Lean priorPredictiveDistNormalized theorem certifies that a well-formed grid sums to exactly one; folding the negative-mass magnitude into the value keeps a grid with negative entries from silently passing as normalized, which a total-only check would miss.
# CEP:STATUS: complete
# CEP:FAILURE: a grid whose total deviates from one, or with any negative mass, fails; the value carries both deviations so the caller sees how much.
# CEP:ASSUMES: the same shape contract as prior_predictive_grid.
# CEP:COST: one grid pass plus one minimum.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_prior_predictive_check_pass_and_fail.
# CEP:SECURITY: no untrusted input.
def prior_predictive_check(prior_probabilities, likelihood_matrix, tolerance):
    masses = prior_predictive_grid(prior_probabilities, likelihood_matrix)
    total = float(jnp.sum(masses))
    negative = float(jnp.maximum(-jnp.min(masses), K_ZERO_MASS))
    value = abs(total - K_UNIT_TOTAL) + negative
    if value <= tolerance:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=value,
            reference=tolerance,
            interpretation="prior predictive is normalized with non-negative mass",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=value,
        reference=tolerance,
        interpretation="prior predictive is not a well-formed distribution",
    )


# CEP:WHAT: The one-sided tail mass of an observed statistic under a predictive over an ordered support: the total predictive mass of support values at least as large as the observed one.
# CEP:WHY: Both the prior predictive plausibility check and the conflict module need the mass of statistics at least as extreme as an observation; one shared kernel keeps the extremeness convention (the observed value is included) uniform.
# CEP:STATUS: complete
# CEP:FAILURE: an observed value above every support value yields the exact zero tail, which is the honest extreme case, not an error.
# CEP:ASSUMES: the support and the predictive probabilities are aligned and non-negative.
# CEP:COST: one elementwise comparison and one masked sum.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_prior_predictive_plausibility_extreme_statistic.
# CEP:SECURITY: no untrusted input.
def statistic_tail_mass(support_values, predictive_probabilities, observed_value):
    extreme = support_values >= observed_value
    masked = jnp.where(extreme, predictive_probabilities, K_ZERO_MASS)
    return float(jnp.sum(masked))


# CEP:ID: CS-288
# CEP:WHAT: The prior predictive plausibility diagnostic of an observed statistic: the value is the one-sided tail mass of statistics at least as large as the observed one under the prior predictive, and the status is pass exactly when that tail mass reaches the declared threshold.
# CEP:WHY: design.md section 65.2 requires checking whether the model's assumptions are capable of producing plausible observations; a tail mass below the declared threshold means the prior predictive can barely produce a statistic as extreme as the observed one, which is the prior side of the model criticism loop and is reported as a failure with the same prominence as a pass.
# CEP:STATUS: complete
# CEP:FAILURE: a tail mass below the threshold fails; the check is one-sided by declaration, so an observation extreme in the low direction is not this diagnostic's failure mode.
# CEP:ASSUMES: the same shape contract as prior_predictive_grid, and an ordered numeric support aligned with the predictive probabilities.
# CEP:COST: one tail-mass kernel call.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_prior_predictive_plausibility_extreme_statistic.
# CEP:SECURITY: no untrusted input.
def prior_predictive_plausibility(support_values, predictive_probabilities, observed_value, threshold):
    tail = statistic_tail_mass(support_values, predictive_probabilities, observed_value)
    if tail >= threshold:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=tail,
            reference=threshold,
            interpretation="prior predictive tail mass reaches the plausibility threshold",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=tail,
        reference=threshold,
        interpretation="prior predictive can barely produce a statistic this extreme",
    )
