# CEP:FILE: prn_core/certificates/bounds.py
# CEP:WHAT: Computable assurance bounds between grid distributions of design.md section 70.4: the certified total-variation bound from the L1 cell error sum (at most half of it, under equal normalization, Lean-backed by totalVariationLeHalfL1), the certified per-cell-error bound in its Linf instantiation (Lean-backed by totalVariationBoundCellError), the certified KL bound from per-cell mass ratios (formal status unsupported: no Lean theorem yet), the composition of two certified total-variation bounds into the sum bound (Lean-backed by certifiedCompositionSum), and the measured-estimate constructors that turn repeated evaluations into value-and-variance records carrying the bias against a declared reference value, the convergence diagnostic of the repeated evaluations, and the declared confidence.
# CEP:WHY: design.md section 70.2 requires every approximate result to attempt a bound, bias, and variance information with convergence diagnostics and the confidence level where applicable, and design.md section 70.4 requires the cell-error to distance bounds and the composition of certified bounds to be computable; each constructor here either returns a certified bound whose conditions and Lean theorem reference are recorded, or the unguaranteed record when its stated conditions fail, never a silent weaker claim.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: when the equal-normalization or positivity conditions of a certified bound fail on the inputs, the constructor returns the unguaranteed status with the failing condition recorded rather than a bound; every certified record also records the measured normalization deviation (the reference total, the approximation total, and the declared slack) as a condition and is sound up to half that slack, so the normalization margin is declared on the record instead of silently baked in; compose_certified raises ValueError when the two bounds are not both total-variation bounds; measured constructors return the explicit empty-input zero when no evaluations exist.
# CEP:ASSUMES: reference and approximation vectors are aligned same-grid jnp arrays of masses; the normalization check uses the declared float slack; measured variances are population variances (denominator equal to the evaluation count) and the measured convergence is the absolute standard error of the mean (the square root of the population variance divided by the evaluation count).
# CEP:COST: linear in the grid for the distance constructors, constant for composition and measurement aggregation.
# CEP:EVIDENCE: tests/test_certificates.py (hand values for the equality case, composition, measured variance, the normalization-deviation condition, and the refusal paths).
# CEP:SECURITY: no untrusted input.

"""Computable certified and measured assurance bounds over grids (design.md section 70.4)."""

import jax.numpy as jnp

from prn_core.certificates.records import CertifiedBound
from prn_core.certificates.records import K_FORMAL_PROVEN_COMPOSITION
from prn_core.certificates.records import K_FORMAL_PROVEN_TV_CELL_ERROR
from prn_core.certificates.records import K_FORMAL_PROVEN_TV_HALF_L1
from prn_core.certificates.records import K_FORMAL_UNSUPPORTED
from prn_core.certificates.records import K_METRIC_KL
from prn_core.certificates.records import K_METRIC_TV
from prn_core.certificates.records import MeasuredEstimate
from prn_core.certificates.records import Unguaranteed
from prn_core.certificates.records import certified_status
from prn_core.certificates.records import measured_status
from prn_core.certificates.records import unguaranteed_status
from prn_core.evaluation.metrics import total_variation

# Half factor of the L1-to-TV bound (the Lean theorem's divisor one plus one).
K_TV_HALF_FACTOR: float = 0.5

# Slack of the equal-normalization check of the certified bounds.
K_NORMALIZATION_SLACK: float = 1e-6

# Condition text of the equal-normalization hypothesis.
K_CONDITION_EQUAL_NORMALIZATION: str = (
    "the two mass vectors are equally normalized over the shared grid"
)

# Condition text of the per-cell-error hypothesis.
K_CONDITION_CELL_ERROR: str = "every cell error is at most the cell bound"

# Condition text of the composition middle agreement.
K_CONDITION_MIDDLE: str = (
    "the approximation of the first bound is the reference of the second"
)

# Condition text of the composition support agreement.
K_CONDITION_SUPPORT: str = "both bounds are stated over one support list"

# Condition text of the measured repetition count.
K_CONDITION_REPETITIONS: str = "the value and variance aggregate the declared number of repeated evaluations"

# Condition text of the measured distance family.
K_CONDITION_TV_DISTANCE: str = "the evaluated distances are total variation over the shared grid"

# Shared wording of the normalization soundness margin recorded on every certified
# record of this module (the deviation condition built per call appends the measured
# totals ahead of it).
K_CONDITION_SLACK_MARGIN: str = (
    "the recorded bound is sound up to half the accepted normalization slack"
)


# CEP:WHAT: The measured normalization-deviation condition of a certified record: the reference total, the approximation total, and the declared slack the equal-normalization check accepted them under, with the soundness margin stated.
# CEP:WHY: design.md section 70.2 requires the conditions required for the guarantee to be recorded; the certified constructors accept totals within the declared slack of one and of each other, so the true distance can exceed the recorded bound by half the slack, and that measured deviation and its margin belong on the record as an explicit condition instead of silently bounding the claim.
# CEP:STATUS: complete
# CEP:FAILURE: none; a condition-string builder.
# CEP:ASSUMES: aligned same-length mass vectors whose totals the equal-normalization check accepted.
# CEP:COST: two reductions.
# CEP:EVIDENCE: tests/test_certificates.py::test_certified_tv_bound_equality_case.
# CEP:SECURITY: no untrusted input.
def _normalization_deviation_condition(reference, approximation):
    reference_total = float(jnp.sum(reference))
    approximation_total = float(jnp.sum(approximation))
    return (
        f"the measured normalization deviation is reference total {reference_total} and "
        f"approximation total {approximation_total} under the declared slack "
        f"{K_NORMALIZATION_SLACK}, and {K_CONDITION_SLACK_MARGIN}"
    )


# CEP:WHAT: The unguaranteed status helper: one refusal record with the given reason strings, wrapped as the unguaranteed situation.
# CEP:WHY: Every refusal path in this module (a failed normalization or positivity condition) returns the same honest record shape instead of inventing a partial bound.
# CEP:STATUS: complete
# CEP:FAILURE: the refusal is the failure path; it is explicit.
# CEP:ASSUMES: the reasons state which condition failed.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_certificates.py::test_unnormalized_inputs_are_refused.
# CEP:SECURITY: no untrusted input.
def refused_status(reasons):
    return unguaranteed_status(Unguaranteed(conditions=tuple(reasons)))


# CEP:WHAT: The equal-normalization check of the two mass vectors against the declared slack.
# CEP:WHY: The Lean totalVariationLeHalfL1 hypothesis is equal mass over the support; the numerical constructor must verify it before claiming the bound, and the unit-total check keeps the distance reading honest.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when either vector's total mass departs from one or from the other by more than the slack.
# CEP:ASSUMES: aligned same-length mass vectors.
# CEP:COST: two reductions.
# CEP:EVIDENCE: tests/test_certificates.py::test_unnormalized_inputs_are_refused.
# CEP:SECURITY: no untrusted input.
def equally_normalized(reference, approximation):
    reference_total = float(jnp.sum(reference))
    approximation_total = float(jnp.sum(approximation))
    if abs(reference_total - approximation_total) > K_NORMALIZATION_SLACK:
        return False
    if abs(reference_total - 1.0) > K_NORMALIZATION_SLACK:
        return False
    return True


# CEP:WHAT: The L1 cell error sum of two grid mass vectors: the sum of the absolute cell differences.
# CEP:WHY: design.md section 70.4 bounds the total variation by half this quantity; the helper is the shared quantity every certified total-variation constructor here is stated over.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: aligned same-length vectors.
# CEP:COST: elementwise absolute difference plus one reduction.
# CEP:EVIDENCE: tests/test_certificates.py::test_certified_tv_bound_equality_case.
# CEP:SECURITY: no untrusted input.
def l1_cell_error_sum(reference, approximation):
    return jnp.sum(jnp.abs(reference - approximation))


# CEP:ID: CS-341
# CEP:WHAT: THE certified total-variation bound between two grid distributions: total variation is at most half the L1 cell error sum, under equal normalization of the two mass vectors, with the measured normalization deviation (the reference total, the approximation total, and the declared slack) recorded as a condition of the returned record.
# CEP:WHY: design.md section 70.4, second target: if every cell error is at most epsilon in the appropriate norm, the induced distance is at most the corresponding function of epsilon; for total variation the function is half the L1 cell error sum, and the Lean totalVariationLeHalfL1 theorem proves it, which is what the formal status field references; the bound is tight under the hypothesis (the proof shows equality), so the recorded value is also the exact distance on normalized inputs, and because the equal-normalization check accepts totals within the declared slack, the record carries the measured deviation and the soundness margin of half that slack as an explicit condition.
# CEP:STATUS: complete
# CEP:FAILURE: unnormalized inputs return the unguaranteed status with the failed condition recorded, never a bound; the recorded bound is sound up to half the declared normalization slack, and that margin is declared through the recorded deviation condition rather than silently absorbed.
# CEP:ASSUMES: aligned same-grid mass vectors; the equal-normalization check uses the declared slack.
# CEP:COST: one check plus three reductions (the cell error sum and the two normalization totals).
# CEP:EVIDENCE: tests/test_certificates.py::test_certified_tv_bound_equality_case and test_unnormalized_inputs_are_refused.
# CEP:SECURITY: no untrusted input.
def certified_tv_bound(reference, approximation):
    if not equally_normalized(reference, approximation):
        return refused_status(
            (K_CONDITION_EQUAL_NORMALIZATION, "the equal-normalization hypothesis of the bound failed on the declared inputs")
        )
    bound = float(K_TV_HALF_FACTOR * l1_cell_error_sum(reference, approximation))
    return certified_status(
        CertifiedBound(
            bound=bound,
            metric=K_METRIC_TV,
            conditions=(
                K_CONDITION_EQUAL_NORMALIZATION,
                _normalization_deviation_condition(reference, approximation),
            ),
            formal_status=K_FORMAL_PROVEN_TV_HALF_L1,
        )
    )


# CEP:ID: CS-342
# CEP:WHAT: The certified Linf-instantiated cell-error bound: the total variation is at most half the cell count times the Linf cell error (the maximum absolute cell difference), with the measured normalization deviation and its slack margin recorded as a condition of the returned record.
# CEP:WHY: design.md section 70.4 states the cell-error bound with a uniform per-cell epsilon; instantiating epsilon with the computed Linf cell error makes it a computable bound between the declared grid distributions, and the Lean totalVariationBoundCellError theorem backs exactly this form, which the formal status references; the bound is stated in the total-variation metric, the Linf instantiation is recorded in the conditions, and the slack-accepted normalization margin is declared through the recorded deviation condition exactly as for the half-L1 bound.
# CEP:STATUS: complete
# CEP:FAILURE: unnormalized inputs return the unguaranteed status with the failed condition recorded; the per-cell condition itself holds by construction because every cell error is at most the Linf cell error; the recorded bound is sound up to half the declared normalization slack, declared through the recorded deviation condition.
# CEP:ASSUMES: aligned same-grid mass vectors; the cell count is the declared grid length.
# CEP:COST: one check, one max reduction, one product, and the two normalization-total reductions.
# CEP:EVIDENCE: tests/test_certificates.py::test_certified_linf_bound_respected.
# CEP:SECURITY: no untrusted input.
def certified_linf_tv_bound(reference, approximation):
    if not equally_normalized(reference, approximation):
        return refused_status(
            (K_CONDITION_EQUAL_NORMALIZATION, "the equal-normalization hypothesis of the bound failed on the declared inputs")
        )
    cell_count = int(reference.shape[0])
    cell_bound = float(jnp.max(jnp.abs(reference - approximation)))
    bound = K_TV_HALF_FACTOR * cell_count * cell_bound
    return certified_status(
        CertifiedBound(
            bound=bound,
            metric=K_METRIC_TV,
            conditions=(
                K_CONDITION_EQUAL_NORMALIZATION,
                _normalization_deviation_condition(reference, approximation),
                K_CONDITION_CELL_ERROR,
                "the cell bound is the Linf cell error (the maximum absolute cell difference)",
            ),
            formal_status=K_FORMAL_PROVEN_TV_CELL_ERROR,
        )
    )


# CEP:ID: CS-343
# CEP:WHAT: The certified KL bound between two grid distributions: if every cell of the approximation is at most one plus delta times the reference cell, the KL divergence of the approximation from the reference is at most the natural logarithm of one plus delta, with the measured normalization deviation and its slack margin recorded as a condition of the returned record.
# CEP:WHY: design.md section 70.4 requires the induced distance to be bounded by the corresponding function of the cell error for the supported norms; for KL that function of the per-cell mass ratio is the logarithm of one plus the ratio excess, a deterministic derivation with no Lean theorem behind it, so the formal status honestly records the design.md section 19 unsupported vocabulary rather than claiming a kernel-checked proof, and the slack-accepted normalization margin is declared through the recorded deviation condition exactly as for the total-variation bounds.
# CEP:STATUS: complete
# CEP:FAILURE: a reference cell with zero mass under positive approximation mass, or unnormalized inputs, return the unguaranteed status with the failed condition recorded; the bound can be infinite in that situation and is never silently clipped; the recorded bound is sound up to half the declared normalization slack, declared through the recorded deviation condition.
# CEP:ASSUMES: aligned same-grid mass vectors; the derivation uses the natural logarithm.
# CEP:COST: one ratio reduction, one logarithm, and the two normalization-total reductions.
# CEP:EVIDENCE: tests/test_certificates.py::test_certified_kl_bound_respected.
# CEP:SECURITY: no untrusted input.
def certified_kl_bound(reference, approximation):
    if not equally_normalized(reference, approximation):
        return refused_status(
            (K_CONDITION_EQUAL_NORMALIZATION, "the equal-normalization hypothesis of the bound failed on the declared inputs")
        )
    reference_floor = float(jnp.min(reference))
    if reference_floor <= 0.0:
        return refused_status(
            ("the reference mass is strictly positive on the shared grid", "a zero reference cell under positive approximation mass has infinite KL")
        )
    ratio_excess = float(jnp.max(approximation / reference - 1.0))
    if ratio_excess < 0.0:
        ratio_excess = 0.0
    bound = float(jnp.log(1.0 + ratio_excess))
    return certified_status(
        CertifiedBound(
            bound=bound,
            metric=K_METRIC_KL,
            conditions=(
                K_CONDITION_EQUAL_NORMALIZATION,
                _normalization_deviation_condition(reference, approximation),
                "every approximation cell is at most one plus the ratio excess times the reference cell",
            ),
            formal_status=K_FORMAL_UNSUPPORTED,
        )
    )


# CEP:ID: CS-344
# CEP:WHAT: THE composition of two certified total-variation bounds into the certified sum bound: the distance from the doubly-approximated quantity is at most the sum of the two bounds.
# CEP:WHY: design.md section 70.4, third target: composing certified bounds preserves certification with the sum bound; the Lean certifiedCompositionSum theorem and its composeCertified record construction back it, which the formal status references; the middle-agreement and support-agreement conditions are recorded because the Python composition cannot observe them, exactly as the Lean construction carries them as hypotheses.
# CEP:STATUS: complete
# CEP:FAILURE: a non-total-variation metric on either input raises ValueError, an explicit failure; the caller-declared middle and support agreements are recorded as conditions, not verified.
# CEP:ASSUMES: both input bounds are certified total-variation bounds whose middle and support agreements the caller guarantees.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_certificates.py::test_composition_adds_bounds.
# CEP:SECURITY: no untrusted input.
def compose_certified(first, second):
    if first.metric != K_METRIC_TV or second.metric != K_METRIC_TV:
        raise ValueError(
            "composition of certified bounds is stated for total-variation bounds only"
        )
    bound = first.bound + second.bound
    conditions = (
        K_CONDITION_SUPPORT,
        K_CONDITION_MIDDLE,
    ) + first.conditions + second.conditions
    return certified_status(
        CertifiedBound(
            bound=bound,
            metric=K_METRIC_TV,
            conditions=conditions,
            formal_status=K_FORMAL_PROVEN_COMPOSITION,
        )
    )


# CEP:ID: CS-345
# CEP:WHAT: The measured estimate from repeated evaluations: the mean of the declared values as the estimate, their population variance as the variance, the bias as the deviation of the mean from the declared reference value when one is provided, the convergence as the absolute standard error of the mean (the square root of the population variance divided by the evaluation count), and the caller-declared confidence when one is declared, with the repetition count recorded in the conditions.
# CEP:WHY: design.md section 70.3 situation two: an error estimate reported from measurements with its variance and the measurement conditions, and design.md section 70.2 requires bias, variance, and convergence information plus the confidence level where applicable; this is the generic constructor every measured consumer builds on, and it populates the optional fields exactly where the data exists (the bias only under a declared reference value, the convergence from the repeated evaluations, the confidence only when declared) and leaves them none elsewhere.
# CEP:STATUS: complete
# CEP:FAILURE: an empty value list returns the explicit empty-input record (value zero, variance zero, no bias, no convergence diagnostic, no confidence) rather than a NaN; the repetition condition is recorded.
# CEP:ASSUMES: the values are aligned repeated evaluations of one quantity; the variance is the population variance and the convergence the absolute standard error of the mean under the same evaluations.
# CEP:COST: linear in the evaluation count.
# CEP:EVIDENCE: tests/test_certificates.py::test_measured_estimate_carries_variance.
# CEP:SECURITY: no untrusted input.
def measured_estimate(values, conditions, reference_value=None, confidence=None):
    values_array = jnp.asarray(values, dtype=jnp.float32)
    if values_array.shape[0] == 0:
        return measured_status(
            MeasuredEstimate(
                value=0.0,
                variance=0.0,
                conditions=tuple(conditions) + (K_CONDITION_REPETITIONS,),
            )
        )
    value = float(jnp.mean(values_array))
    variance = float(jnp.var(values_array))
    evaluation_count = int(values_array.shape[0])
    bias = None if reference_value is None else float(value - reference_value)
    convergence = float(jnp.sqrt(variance / evaluation_count))
    return measured_status(
        MeasuredEstimate(
            value=value,
            variance=variance,
            bias=bias,
            convergence=convergence,
            confidence=confidence,
            conditions=tuple(conditions)
            + (K_CONDITION_REPETITIONS, f"the declared evaluation count is {evaluation_count}"),
        )
    )


# CEP:ID: CS-346
# CEP:WHAT: The measured total-variation estimate between approximation rows and a reference: one total-variation distance per row, aggregated into a measured estimate with its variance, its convergence diagnostic (the standard error of the mean of the per-row distances), and the bias against a declared reference value of the distance plus the declared confidence when either is declared.
# CEP:WHY: design.md section 70.2 requires bias and variance information with convergence diagnostics from measurements; the distance between repeated approximate outputs (for example the empirical posteriors of repeated simulation-based inference runs) and a reference is the primary measured quantity of the approximation-assurance framework, the population variance across the declared rows is its variance record, the standard error of their mean is its convergence record, and the bias is recorded when the caller declares the reference value of the measured distance.
# CEP:STATUS: complete
# CEP:FAILURE: an empty row list returns the explicit empty-input record through the generic constructor; the distance family is recorded in the conditions.
# CEP:ASSUMES: every row and the reference are aligned same-grid mass vectors; the optional reference value and confidence are declared by the caller or left none.
# CEP:COST: one total-variation evaluation per row plus the aggregation.
# CEP:EVIDENCE: tests/test_certificates.py::test_measured_estimate_carries_variance.
# CEP:SECURITY: no untrusted input.
def measured_tv_estimate(approximation_rows, reference, reference_value=None, confidence=None):
    distances = []
    for row in approximation_rows:
        distances.append(float(total_variation(reference, jnp.asarray(row))))
    return measured_estimate(
        distances,
        (K_CONDITION_TV_DISTANCE,),
        reference_value=reference_value,
        confidence=confidence,
    )
