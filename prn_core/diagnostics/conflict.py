# CEP:FILE: prn_core/diagnostics/conflict.py
# CEP:WHAT: Prior-data conflict and out-of-distribution detection of design.md section 65.2 on finite grids: the predictive expectation over an ordered support, the two-sided extremeness tail mass of an observed statistic (the predictive mass of support values at least as far from the predictive expectation as the observed one), the prior-data conflict diagnostic against a declared threshold, the point masses of observed values under the predictive, and the density-threshold OOD diagnostic.
# CEP:WHY: design.md section 65.2 requires prior-data conflict detection and out-of-distribution detection; the conflict check is the prior predictive tail probability statement (data in a region the prior predictive considers negligible conflicts with the prior), and the OOD check is the prior predictive density threshold statement (observed points whose predictive density falls below a declared threshold are flagged), both computed by grid enumeration with design.md section 65.6's status, value, reference, and interpretation.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a tail mass below the conflict threshold fails (conflict detected); a minimum observed density below the OOD threshold fails (flagged); a predictive with negative entries reports UNSUPPORTED in both diagnostics (masses of a negative measure are not probabilities); an observed value outside the support carries zero density and is flagged as out of distribution rather than erroring.
# CEP:ASSUMES: support_values is an ordered numeric array aligned with the predictive probabilities; the predictive probabilities are non-negative and sum to one.
# CEP:COST: linear in the support size per call; no sampling anywhere.
# CEP:EVIDENCE: tests/test_diagnostics.py.
# CEP:SECURITY: no untrusted input.

"""Prior-data conflict and OOD detection (design.md 65.2)."""

import jax.numpy as jnp

from prn_core.diagnostics.results import DiagnosticResult
from prn_core.diagnostics.results import K_STATUS_FAIL
from prn_core.diagnostics.results import K_STATUS_PASS
from prn_core.diagnostics.results import K_STATUS_UNSUPPORTED

# Zero mass floor of the masked sums and point masses.
K_ZERO_MASS: float = 0.0


# CEP:WHAT: The predictive expectation over an ordered support: the sum of the support values times the predictive probabilities.
# CEP:WHY: The conflict check measures extremeness as the distance from the predictive's own center of mass, so the expectation is the shared center of both diagnostics of this module.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: aligned support and probabilities.
# CEP:COST: one product and one reduction.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_conflict_flags_extreme_observation.
# CEP:SECURITY: no untrusted input.
def predictive_expectation(support_values, predictive_probabilities):
    weighted = support_values * predictive_probabilities
    return float(jnp.sum(weighted))


# CEP:WHAT: The two-sided extremeness tail mass: the predictive mass of support values whose distance from the predictive expectation is at least the observed value's distance.
# CEP:WHY: The conflict statement is about the observed statistic being in a region the prior predictive considers negligible; extremeness measured from the predictive's own center covers both directions with one deterministic grid enumeration.
# CEP:STATUS: complete
# CEP:FAILURE: none; an observed value at the expectation yields the full mass at that distance.
# CEP:ASSUMES: aligned support and probabilities.
# CEP:COST: one expectation kernel, one masked sum.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_conflict_flags_extreme_observation.
# CEP:SECURITY: no untrusted input.
def extremeness_tail_mass(support_values, predictive_probabilities, observed_value):
    center = predictive_expectation(support_values, predictive_probabilities)
    observed_distance = abs(observed_value - center)
    distances = jnp.abs(support_values - center)
    extreme = distances >= observed_distance
    masked = jnp.where(extreme, predictive_probabilities, K_ZERO_MASS)
    return float(jnp.sum(masked))


# CEP:ID: CS-296
# CEP:WHAT: The prior-data conflict diagnostic: the value is the two-sided extremeness tail mass of the observed statistic under the predictive, and the status is fail exactly when that mass is below the declared threshold (the prior predictive can barely produce data that far from its center).
# CEP:WHY: design.md section 65.2 requires prior-data conflict detection; a negligible extremeness mass means the prior and the observed data are in conflict, which is the prior-side entry point of the closed correction loop and is reported with the same prominence as a pass.
# CEP:STATUS: complete
# CEP:FAILURE: a tail mass below the threshold fails; a predictive with negative entries reports UNSUPPORTED.
# CEP:ASSUMES: an ordered support aligned with non-negative predictive probabilities.
# CEP:COST: one extremeness kernel call.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_conflict_flags_extreme_observation.
# CEP:SECURITY: no untrusted input.
def prior_data_conflict(observed_value, support_values, predictive_probabilities, threshold):
    if jnp.any(predictive_probabilities < K_ZERO_MASS):
        return DiagnosticResult(
            status=K_STATUS_UNSUPPORTED,
            value=float("nan"),
            reference=threshold,
            interpretation="predictive carries negative mass; conflict is undefined",
        )
    tail = extremeness_tail_mass(support_values, predictive_probabilities, observed_value)
    if tail >= threshold:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=tail,
            reference=threshold,
            interpretation="prior predictive tail mass reaches the conflict threshold",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=tail,
        reference=threshold,
        interpretation="prior predictive assigns negligible mass this far from its center",
    )


# CEP:WHAT: The point masses of observed values under a predictive over an enumerated support: the predictive probability of each observed value, zero for values outside the support.
# CEP:WHY: The OOD density-threshold check reads the predictive density at the observed points; gathering the point masses by grid enumeration keeps the out-of-support case an explicit zero density rather than an error.
# CEP:STATUS: complete
# CEP:FAILURE: none; out-of-support values carry exact zero mass.
# CEP:ASSUMES: aligned support and probabilities.
# CEP:COST: one comparison and one masked gather per observed value.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_ood_flags_low_density_observation.
# CEP:SECURITY: no untrusted input.
def observed_point_masses(observed_values, support_values, predictive_probabilities):
    masses = []
    for observed in observed_values:
        matched = support_values == observed
        masked = jnp.where(matched, predictive_probabilities, K_ZERO_MASS)
        masses.append(float(jnp.sum(masked)))
    return masses


# CEP:ID: CS-297
# CEP:WHAT: The out-of-distribution diagnostic: the value is the smallest predictive point mass over the observed values, and the status is fail exactly when that minimum density is below the declared threshold (at least one observed point is out of distribution).
# CEP:WHY: design.md section 65.2 requires out-of-distribution detection; the prior predictive density threshold is the declared decision rule, and an observed value outside the support entirely carries zero density and is flagged the same way, so the flag can never silently miss the most extreme case.
# CEP:STATUS: complete
# CEP:FAILURE: a minimum density below the threshold fails; a predictive with negative entries reports UNSUPPORTED.
# CEP:ASSUMES: observed values and the support are numeric; the support is aligned with non-negative predictive probabilities.
# CEP:COST: one point-mass kernel call and one minimum.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_ood_flags_low_density_observation.
# CEP:SECURITY: no untrusted input.
def ood_detection(observed_values, support_values, predictive_probabilities, threshold):
    if jnp.any(predictive_probabilities < K_ZERO_MASS):
        return DiagnosticResult(
            status=K_STATUS_UNSUPPORTED,
            value=float("nan"),
            reference=threshold,
            interpretation="predictive carries negative mass; densities are undefined",
        )
    point_masses = observed_point_masses(
        observed_values, support_values, predictive_probabilities
    )
    minimum_density = min(point_masses)
    if minimum_density >= threshold:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=minimum_density,
            reference=threshold,
            interpretation="observed densities stay above the OOD threshold",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=minimum_density,
        reference=threshold,
        interpretation="an observed value sits below the predictive density threshold",
    )
