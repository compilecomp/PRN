# CEP:FILE: tests/test_certificates.py
# CEP:WHAT: Tests of the approximation-assurance subsystem: the certified total-variation bound with its equality case (the bound equals the exact total variation of the fixture) and its measured normalization-deviation condition with the declared slack, the Linf-instantiated and KL bounds with the same slack condition, the composition of two certified bounds adding them, the measured estimate carrying its hand-computed variance with its bias against a declared reference value, its convergence standard error, and its declared confidence, the optional-field defaults of the bare records, and the unguaranteed refusal (no claimed bound for the unguaranteed and measured kinds, refusal of unnormalized inputs, and the record-type promotion and its explicit rejection).
# CEP:WHY: design.md section 70.3 requires the three situations to be distinguished and never presented as another, and design.md section 70.4 requires the cell-error, composition, and refusal guarantees; the hand values pin the half-L1 arithmetic, the composition sum, the measured variance, and the measured convergence standard error so the suite can rely on them as ground truth.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any bound, status, condition, optional-field, refusal, or measured-field assertion failing.
# CEP:ASSUMES: the three-cell fixture family; float32 tolerance is a named constant.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Certificate tests: certified bounds, composition, measured, refusal."""

import math

import jax.numpy as jnp
import pytest

from prn_core.certificates.bounds import certified_kl_bound
from prn_core.certificates.bounds import certified_linf_tv_bound
from prn_core.certificates.bounds import certified_tv_bound
from prn_core.certificates.bounds import compose_certified
from prn_core.certificates.bounds import measured_estimate
from prn_core.certificates.bounds import measured_tv_estimate
from prn_core.certificates.records import CertifiedBound
from prn_core.certificates.records import MeasuredEstimate
from prn_core.certificates.records import Unguaranteed
from prn_core.certificates.records import claimed_bound
from prn_core.certificates.records import measured_status
from prn_core.certificates.records import status_from_record
from prn_core.certificates.records import unguaranteed_status
from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import total_variation

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Reference mass vector of the fixture family.
K_REFERENCE: tuple = (0.5, 0.3, 0.2)

# Approximation mass vector of the fixture family (cell errors 0.1, 0, 0.1).
K_APPROXIMATION: tuple = (0.4, 0.3, 0.3)

# Hand-computed exact total variation of the fixture (half the L1 cell error sum).
K_TV_BOUND: float = 0.1

# Hand-computed Linf-instantiated bound (half the cell count times the Linf cell error).
K_LINF_BOUND: float = 0.15

# Hand-computed KL bound (the logarithm of one plus the maximum mass ratio excess 0.5).
K_KL_BOUND: float = math.log(1.5)

# Hand-computed composed bound (the sum of the two certified fixture bounds).
K_COMPOSED_BOUND: float = 0.25

# Unnormalized approximation of the refusal fixture (total mass 0.9).
K_UNNORMALIZED: tuple = (0.4, 0.3, 0.2)

# Measured fixture rows: total variations 0.2 and 0.25 against the reference.
K_MEASURED_ROWS: tuple = ((0.5, 0.5, 0.0), (0.25, 0.5, 0.25))

# Hand-computed measured estimate (the mean of 0.2 and 0.25).
K_MEASURED_VALUE: float = 0.225

# Hand-computed measured population variance (the variance of 0.2 and 0.25).
K_MEASURED_VARIANCE: float = 0.000625

# Repeated evaluation values of the generic measured constructor (the same distances).
K_MEASURED_VALUES: tuple = (0.2, 0.25)

# Declared reference value of the generic measured fixture (the true distance the
# evaluations estimate).
K_MEASURED_REFERENCE: float = 0.2

# Hand-computed bias of the generic measured fixture (the mean minus the declared
# reference value).
K_MEASURED_BIAS: float = 0.025

# Hand-computed convergence of the generic measured fixture (the square root of the
# population variance divided by the evaluation count).
K_MEASURED_CONVERGENCE: float = math.sqrt(K_MEASURED_VARIANCE / len(K_MEASURED_VALUES))

# Declared confidence level of the generic measured fixture (recorded verbatim).
K_MEASURED_CONFIDENCE: float = 0.95


# CEP:WHAT: The shared fixture arrays of the module (the reference and approximation mass vectors).
# CEP:WHY: One constructor keeps the fixture single-sourced for every test.
# CEP:STATUS: complete
# CEP:FAILURE: none; a fixed fixture.
# CEP:ASSUMES: the declared constants.
# CEP:COST: constant.
# CEP:EVIDENCE: this module's tests.
# CEP:SECURITY: no untrusted input.
def fixture_arrays():
    reference = jnp.asarray(K_REFERENCE, dtype=jnp.float32)
    approximation = jnp.asarray(K_APPROXIMATION, dtype=jnp.float32)
    return reference, approximation


# CEP:WHAT: The certified total-variation bound holds with the equality case: the recorded bound equals the exact total variation of the fixture, the kind is certified, the formal status references the backing Lean theorem, the claimed bound accessor answers with the value, the measured normalization deviation and the declared slack are recorded as conditions, and the optional bias, convergence, and confidence fields are none exactly as the record kind declares.
# CEP:WHY: design.md section 70.4, second target: under equal normalization the total variation is at most half the L1 cell error sum, and the Lean proof shows equality, so the fixture's bound is exactly the independent total-variation kernel's value; the formal status must reference the Lean theorem name so the claim is auditable, and design.md section 70.2's optional fields must be none on a certified bound because a proven upper envelope has no bias or variance by construction.
# CEP:STATUS: complete
# CEP:FAILURE: any bound, kind, metric, condition, formal status, claimed value, optional field, or deviation-condition assertion departing from the fixture.
# CEP:ASSUMES: the equally normalized fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_certified_tv_bound_equality_case():
    reference, approximation = fixture_arrays()
    status = certified_tv_bound(reference, approximation)
    assert status.kind == "certified"
    assert status.certified.metric == "tv"
    assert abs(status.certified.bound - K_TV_BOUND) < K_FLOAT_TOLERANCE
    exact = float(total_variation(reference, approximation))
    assert abs(status.certified.bound - exact) < K_FLOAT_TOLERANCE
    assert exact <= status.certified.bound + K_FLOAT_TOLERANCE
    assert status.certified.formal_status == (
        "proven:PrnCore.Certificates.ApproximationCertificate.totalVariationLeHalfL1"
    )
    assert claimed_bound(status) == status.certified.bound
    assert status.certified.conditions[0] == (
        "the two mass vectors are equally normalized over the shared grid"
    )
    joined = " ".join(status.certified.conditions)
    assert "reference total" in joined
    assert "approximation total" in joined
    assert "1e-06" in joined
    assert "sound up to half the accepted normalization slack" in joined
    assert status.certified.bias is None
    assert status.certified.convergence is None
    assert status.certified.confidence is None


# CEP:WHAT: The Linf-instantiated cell-error bound: the recorded bound is half the cell count times the Linf cell error, it dominates the exact total variation, the formal status references the per-cell Lean theorem, and the recorded conditions declare the normalization slack margin.
# CEP:WHY: design.md section 70.4 states the cell-error bound with a uniform per-cell epsilon; instantiating epsilon with the Linf cell error gives the computable fixture value, the bound must still dominate the exact distance, and the slack-accepted normalization margin must be declared on the record exactly as for the half-L1 bound.
# CEP:STATUS: complete
# CEP:FAILURE: a bound off the hand value, below the exact total variation, a missing slack condition, or populated optional fields on a certified bound.
# CEP:ASSUMES: the equally normalized fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_certified_linf_bound_respected():
    reference, approximation = fixture_arrays()
    status = certified_linf_tv_bound(reference, approximation)
    assert status.kind == "certified"
    assert abs(status.certified.bound - K_LINF_BOUND) < K_FLOAT_TOLERANCE
    exact = float(total_variation(reference, approximation))
    assert exact <= status.certified.bound + K_FLOAT_TOLERANCE
    assert status.certified.formal_status == (
        "proven:PrnCore.Certificates.ApproximationCertificate.totalVariationBoundCellError"
    )
    joined = " ".join(status.certified.conditions)
    assert "Linf" in joined
    assert "sound up to half the accepted normalization slack" in joined
    assert status.certified.bias is None
    assert status.certified.convergence is None
    assert status.certified.confidence is None


# CEP:WHAT: The certified KL bound: the recorded bound is the logarithm of one plus the maximum mass ratio excess, it dominates the actual KL divergence, the formal status records the honest unsupported vocabulary because no Lean theorem backs it, and the recorded conditions declare the normalization slack margin.
# CEP:WHY: design.md section 70.4 requires the induced distance to be bounded by the corresponding function of the cell error for the supported norms; for KL the function of the per-cell mass ratio is the logarithm, a bound without a Lean formalization must record the design.md section 19 unsupported status rather than claiming a kernel-checked proof, and the slack-accepted normalization margin must be declared on the record exactly as for the total-variation bounds.
# CEP:STATUS: complete
# CEP:FAILURE: a bound off the hand value, a bound below the actual KL divergence, a formal status claiming a proof that does not exist, a missing slack condition, or populated optional fields on a certified bound.
# CEP:ASSUMES: the strictly positive reference fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_certified_kl_bound_respected():
    reference, approximation = fixture_arrays()
    status = certified_kl_bound(reference, approximation)
    assert status.kind == "certified"
    assert abs(status.certified.bound - K_KL_BOUND) < K_FLOAT_TOLERANCE
    actual = float(kl_divergence(approximation, reference))
    assert actual <= status.certified.bound + K_FLOAT_TOLERANCE
    assert status.certified.formal_status == "unsupported"
    joined = " ".join(status.certified.conditions)
    assert "sound up to half the accepted normalization slack" in joined
    assert status.certified.bias is None
    assert status.certified.convergence is None
    assert status.certified.confidence is None


# CEP:WHAT: Composing two certified bounds adds them: the composed record carries the sum bound, the certified kind, the composition Lean theorem in the formal status, and the middle-agreement and support-agreement conditions, while composing with a non-total-variation bound raises ValueError.
# CEP:WHY: design.md section 70.4, third target: composing certified bounds preserves certification with the sum bound (the Lean certifiedCompositionSum theorem and its composeCertified record); the Python composition cannot observe the middle and support agreements, so they are recorded as conditions exactly as the Lean construction carries them as hypotheses, and a metric the theorem does not cover is an explicit input error.
# CEP:STATUS: complete
# CEP:FAILURE: a composed bound off the hand sum, a missing condition, a wrong kind, or a missing ValueError on the metric mismatch.
# CEP:ASSUMES: the two certified fixture bounds (the exact half-L1 bound and the Linf-instantiated cell-error bound).
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_composition_adds_bounds():
    reference, approximation = fixture_arrays()
    first = certified_tv_bound(reference, approximation)
    second = certified_linf_tv_bound(reference, approximation)
    composed = compose_certified(first.certified, second.certified)
    assert composed.kind == "certified"
    assert abs(composed.certified.bound - K_COMPOSED_BOUND) < K_FLOAT_TOLERANCE
    assert composed.certified.metric == "tv"
    assert composed.certified.formal_status == (
        "proven:PrnCore.Certificates.ApproximationCertificate.certifiedCompositionSum"
    )
    joined = " ".join(composed.certified.conditions)
    assert "the approximation of the first bound is the reference of the second" in joined
    assert claimed_bound(composed) == composed.certified.bound
    kl_bound = certified_kl_bound(reference, approximation)
    with pytest.raises(ValueError):
        compose_certified(kl_bound.certified, first.certified)


# CEP:WHAT: The measured estimate carries its variance and its optional fields: the hand-computed mean and population variance of the repeated total-variation evaluations, the convergence standard error of the same evaluations, the bias and confidence only under the declared reference value and level, and no claimed bound for the measured kind.
# CEP:WHY: design.md section 70.3 situation two: an error estimate reported from measurements with its variance and the measurement conditions, explicitly not a guarantee, and design.md section 70.2 requires bias, convergence, and confidence information populated exactly where the data exists; the claimed bound accessor must answer none for it.
# CEP:STATUS: complete
# CEP:FAILURE: a value, variance, bias, convergence, or confidence off the hand values, a claimed bound, a missing repetition condition, or populated optional fields without the corresponding declaration.
# CEP:ASSUMES: the two measured fixture rows against the shared reference.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_measured_estimate_carries_variance():
    reference = jnp.asarray(K_REFERENCE, dtype=jnp.float32)
    rows = [jnp.asarray(row, dtype=jnp.float32) for row in K_MEASURED_ROWS]
    status = measured_tv_estimate(rows, reference)
    assert status.kind == "measured"
    assert abs(status.measured.value - K_MEASURED_VALUE) < K_FLOAT_TOLERANCE
    assert abs(status.measured.variance - K_MEASURED_VARIANCE) < K_FLOAT_TOLERANCE
    assert status.measured.bias is None
    assert abs(status.measured.convergence - K_MEASURED_CONVERGENCE) < (
        K_FLOAT_TOLERANCE
    )
    assert status.measured.confidence is None
    assert claimed_bound(status) is None
    joined = " ".join(status.measured.conditions)
    assert "the declared evaluation count is 2" in joined
    generic = measured_estimate(
        K_MEASURED_VALUES,
        ("cond",),
        reference_value=K_MEASURED_REFERENCE,
        confidence=K_MEASURED_CONFIDENCE,
    )
    assert abs(generic.measured.value - K_MEASURED_VALUE) < K_FLOAT_TOLERANCE
    assert abs(generic.measured.variance - K_MEASURED_VARIANCE) < K_FLOAT_TOLERANCE
    assert abs(generic.measured.bias - K_MEASURED_BIAS) < K_FLOAT_TOLERANCE
    assert abs(generic.measured.convergence - K_MEASURED_CONVERGENCE) < (
        K_FLOAT_TOLERANCE
    )
    assert generic.measured.confidence == K_MEASURED_CONFIDENCE
    undeclared = measured_estimate(K_MEASURED_VALUES, ("cond",))
    assert undeclared.measured.bias is None
    assert undeclared.measured.confidence is None


# CEP:WHAT: The unguaranteed situation refuses to claim: the bare record claims no bound, unnormalized inputs are refused with the failed condition recorded, every record type is promoted to its own kind, and a foreign record raises ValueError.
# CEP:WHY: design.md section 70.3 situation three: a result with no bound or estimate must be marked unguaranteed so downstream consumers can refuse it; the claimed bound accessor is the refusal surface (none for the unguaranteed and measured kinds), and the promotion must never silently relabel a foreign record.
# CEP:STATUS: complete
# CEP:FAILURE: a claimed bound from the unguaranteed or measured kinds, a certified claim from unnormalized inputs, a wrong promoted kind, or a missing ValueError on the foreign record.
# CEP:ASSUMES: the fixture constants.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_unguaranteed_refuses_to_claim():
    reason = "no reference posterior was declared, so no bound is attempted"
    record = Unguaranteed(conditions=(reason,))
    status = unguaranteed_status(record)
    assert status.kind == "unguaranteed"
    assert claimed_bound(status) is None
    reference = jnp.asarray(K_REFERENCE, dtype=jnp.float32)
    unnormalized = jnp.asarray(K_UNNORMALIZED, dtype=jnp.float32)
    refused = certified_tv_bound(reference, unnormalized)
    assert refused.kind == "unguaranteed"
    assert claimed_bound(refused) is None
    assert "failed" in " ".join(refused.unguaranteed.conditions)
    bound_record = CertifiedBound(
        bound=K_TV_BOUND, metric="tv", conditions=("cond",), formal_status="unsupported"
    )
    estimate_record = MeasuredEstimate(
        value=K_MEASURED_VALUE, variance=K_MEASURED_VARIANCE, conditions=("cond",)
    )
    assert bound_record.bias is None
    assert bound_record.convergence is None
    assert bound_record.confidence is None
    assert estimate_record.bias is None
    assert estimate_record.convergence is None
    assert estimate_record.confidence is None
    assert status_from_record(bound_record).kind == "certified"
    assert status_from_record(estimate_record).kind == "measured"
    assert status_from_record(record).kind == "unguaranteed"
    with pytest.raises(ValueError):
        status_from_record((K_TV_BOUND,))
    assert claimed_bound(measured_status(estimate_record)) is None
