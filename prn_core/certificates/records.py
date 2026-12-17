# CEP:FILE: prn_core/certificates/records.py
# CEP:WHAT: The approximation-assurance record API of design.md sections 70.2 to 70.5: the CertifiedBound record (bound value, distance metric, conditions, a formal status field referencing the backing Lean theorem name where one exists, and the optional bias, convergence, and confidence fields of section 70.2), the MeasuredEstimate record (value, variance, measurement conditions, and the same optional bias, convergence, and confidence fields), the Unguaranteed record, the CertificateStatus tagged wrapper that keeps the three apart at the type level, and the claimed_bound refusal surface that answers with a bound only for the certified situation.
# CEP:WHY: design.md section 70.3 requires the system to distinguish three situations and never present one as another (certified with a formal bound under stated conditions, measured with an estimate and its variance, and none at all), and design.md section 70.5 makes this module the single authority for that vocabulary so every other subsystem consumes it instead of inventing parallel vocabularies; the records are the numerical counterparts of the Lean structures CertifiedBound, MeasuredEstimate, Unguaranteed, and the CertificateStatus inductive of formal/PrnCore/Certificates/ApproximationCertificate.lean. Of the seven fields design.md section 70.2 requires every approximate result to attempt, each record kind carries the applicable ones and declares the non-applicable ones: the bound, the conditions, and the formal certificate are the CertifiedBound's own fields; the bias, the variance, and the convergence diagnostics are the MeasuredEstimate's own fields; the confidence level is optional on both kinds; a certified bound has no bias and no variance by construction (a bound is a proven upper envelope under stated conditions, not a central estimate of an error, so those two fields stay none on it) and its convergence and confidence stay none for the closed-form grid computations of prn_core/certificates/bounds.py, while a measured estimate's confidence needs a probabilistic model of the evaluations and is none unless a caller declares it.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a data record module whose only logic is the tag dispatch of claimed_bound, which answers none for the measured and unguaranteed kinds exactly as the Lean claimedBound theorems state.
# CEP:ASSUMES: kind strings are compared against the three module constants only; the formal status strings carry the design.md section 19 vocabulary with the Lean theorem reference appended where a Lean proof exists.
# CEP:COST: data only; constant access time.
# CEP:EVIDENCE: tests/test_certificates.py and the consumers in prn_core/sbi.
# CEP:SECURITY: no untrusted input.

"""Approximation assurance records: certified, measured, unguaranteed (design.md section 70)."""

from typing import NamedTuple

# Kind of the certified situation: a formal bound established under stated conditions.
K_KIND_CERTIFIED: str = "certified"

# Kind of the measured situation: an estimate reported from measurements with its variance.
K_KIND_MEASURED: str = "measured"

# Kind of the unguaranteed situation: no bound or estimate available.
K_KIND_UNGUARANTEED: str = "unguaranteed"

# Formal status of the total-variation half-L1 bound: proven by the Lean kernel,
# with the theorem reference appended (design.md section 19 proven status).
K_FORMAL_PROVEN_TV_HALF_L1: str = (
    "proven:PrnCore.Certificates.ApproximationCertificate.totalVariationLeHalfL1"
)

# Formal status of the per-cell-error total-variation bound: proven by the Lean kernel.
K_FORMAL_PROVEN_TV_CELL_ERROR: str = (
    "proven:PrnCore.Certificates.ApproximationCertificate.totalVariationBoundCellError"
)

# Formal status of the composition of two certified bounds: proven by the Lean kernel.
K_FORMAL_PROVEN_COMPOSITION: str = (
    "proven:PrnCore.Certificates.ApproximationCertificate.certifiedCompositionSum"
)

# Formal status of a bound with no Lean formalization available (design.md section 19
# unsupported status: the required formalization is unavailable).
K_FORMAL_UNSUPPORTED: str = "unsupported"

# Total variation distance metric name.
K_METRIC_TV: str = "tv"

# Kullback-Leibler divergence metric name.
K_METRIC_KL: str = "kl"


class CertifiedBound(NamedTuple):
    # CEP:WHAT: One certified bound: the bound value, the distance metric it is stated in, the conditions under which it holds, the formal status referencing the backing Lean theorem name where one exists, and the optional bias, convergence, and confidence fields of design.md section 70.2 (none where non-applicable).
    # CEP:WHY: design.md section 70.2 requires every approximate result to attempt a bound with the distance, the bound, and the conditions under which the bound holds all recorded, and design.md section 70.3 situation one requires the bound to be a formal bound under stated conditions; the formal status field carries the design.md section 19 vocabulary with the Lean theorem name appended, mirroring the proof-carrying field of the Lean CertifiedBound structure. Of the seven section 70.2 fields, the bound, the conditions, and the formal certificate are this record's own; the bias and the variance are non-applicable by construction (a proven upper envelope has no central estimate to be biased and no sampling variance), and the convergence and the confidence carry none for the closed-form grid computations of this package and stay available for certified producers that do have them.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record. The bound it carries is only as good as the conditions list and the formal status declare.
    # CEP:ASSUMES: the metric is one of the module metric constants; the formal status is one of the module formal status constants; the optional fields are none exactly where non-applicable, as the module header declares.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_certificates.py and prn_core/certificates/bounds.py constructors.
    # CEP:SECURITY: no untrusted input.
    bound: float
    metric: str
    conditions: tuple
    formal_status: str
    bias: object = None
    convergence: object = None
    confidence: object = None


class MeasuredEstimate(NamedTuple):
    # CEP:WHAT: One measured estimate: the estimated value, its variance, the measurement conditions, and the optional bias, convergence, and confidence fields of design.md section 70.2.
    # CEP:WHY: design.md section 70.3 situation two requires an error estimate reported from measurements with its variance and the measurement conditions, explicitly not a guarantee, and design.md section 70.2 additionally requires bias, convergence, and confidence information: the bias field carries the deviation of the mean from a declared reference value (none when no reference is declared), the convergence field carries the standard error of the mean of the repeated evaluations (none when no evaluations exist), and the confidence field carries the caller-declared confidence level (none unless a probabilistic model backs it and a caller declares it); the record mirrors the Lean MeasuredEstimate structure and carries no proof field anywhere.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record. It is never a guarantee and never claims a bound.
    # CEP:ASSUMES: the variance is the population variance of the repeated evaluations that produced the value, as declared by the caller; the optional fields are none exactly where non-applicable, as the module header declares.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_certificates.py and prn_core/certificates/bounds.py constructors.
    # CEP:SECURITY: no untrusted input.
    value: float
    variance: float
    conditions: tuple
    bias: object = None
    convergence: object = None
    confidence: object = None


class Unguaranteed(NamedTuple):
    # CEP:WHAT: The unguaranteed record: the conditions describing why no bound or estimate is available.
    # CEP:WHY: design.md section 70.3 situation three requires a result with no bound or estimate to be marked unguaranteed so downstream consumers can refuse it; the record mirrors the Lean Unguaranteed structure and is the only honest carrier of that situation.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record that refuses to claim anything.
    # CEP:ASSUMES: the conditions strings state the reason no assurance exists.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_certificates.py::test_unguaranteed_refuses_to_claim.
    # CEP:SECURITY: no untrusted input.
    conditions: tuple


class CertificateStatus(NamedTuple):
    # CEP:WHAT: The tagged wrapper over the three situations: the kind string plus the one payload record the kind names.
    # CEP:WHY: design.md section 70.4 requires the three-way classification as a type-level distinction where a certified record can only be constructed with a proof term; in Python the closest structure is a tagged record whose certified payload must be a fully populated CertifiedBound, mirroring the Lean CertificateStatus inductive and its three constructors.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; the other two payload fields are none for every kind, so no record can present itself as another situation.
    # CEP:ASSUMES: exactly one payload field is populated, the one the kind names.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_certificates.py.
    # CEP:SECURITY: no untrusted input.
    kind: str
    certified: object
    measured: object
    unguaranteed: object


# CEP:WHAT: The certified constructor: one CertifiedBound wrapped as the certified situation.
# CEP:WHY: Mirrors the Lean CertificateStatus.certified constructor; every certified claim in Python goes through here so the payload record is always fully populated.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: the bound record is fully populated by the caller.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_certificates.py::test_certified_tv_bound_equality_case.
# CEP:SECURITY: no untrusted input.
def certified_status(bound):
    return CertificateStatus(
        kind=K_KIND_CERTIFIED, certified=bound, measured=None, unguaranteed=None
    )


# CEP:WHAT: The measured constructor: one MeasuredEstimate wrapped as the measured situation.
# CEP:WHY: Mirrors the Lean CertificateStatus.measured constructor; a measured estimate is never a guarantee and the wrapper keeps it from being consumed as one.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: the estimate record is fully populated by the caller.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_certificates.py::test_measured_estimate_carries_variance.
# CEP:SECURITY: no untrusted input.
def measured_status(estimate):
    return CertificateStatus(
        kind=K_KIND_MEASURED, certified=None, measured=estimate, unguaranteed=None
    )


# CEP:WHAT: The unguaranteed constructor: one Unguaranteed record wrapped as the unguaranteed situation.
# CEP:WHY: Mirrors the Lean CertificateStatus.unguaranteed constructor; the record refuses to claim any bound and downstream consumers refuse it through claimed_bound.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: the record carries the reason strings.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_certificates.py::test_unguaranteed_refuses_to_claim.
# CEP:SECURITY: no untrusted input.
def unguaranteed_status(record):
    return CertificateStatus(
        kind=K_KIND_UNGUARANTEED, certified=None, measured=None, unguaranteed=record
    )


# CEP:ID: CS-339
# CEP:WHAT: The refusal surface of the vocabulary: the claimed bound of a certificate status, answered with the bound value only when the situation is certified and with none for the measured and unguaranteed situations.
# CEP:WHY: design.md section 70.3 requires downstream consumers to be able to refuse unguaranteed results and forbids a measured estimate from ever being consumed as a certified bound; this is the single accessor they query, the numerical counterpart of the Lean claimedBound function with the unguaranteedClaimsNoBound and measuredClaimsNoBound theorems.
# CEP:STATUS: complete
# CEP:FAILURE: none; the none answers are the declared refusal, not a missing value.
# CEP:ASSUMES: the status was built by one of the three module constructors.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_certificates.py::test_unguaranteed_refuses_to_claim and the measured and certified cases of the same file.
# CEP:SECURITY: no untrusted input.
def claimed_bound(status):
    if status.kind == K_KIND_CERTIFIED:
        return status.certified.bound
    if status.kind == K_KIND_MEASURED:
        return None
    return None


# CEP:ID: CS-340
# CEP:WHAT: Wraps any of the three bare records into its certificate status by dispatching on the record type.
# CEP:WHY: Callers frequently hold a bare CertifiedBound, MeasuredEstimate, or Unguaranteed record (for example the assurance field of an SBI result built by a bounds constructor); this is the single promotion function so no caller re-implements the dispatch and the vocabulary stays the module's alone (design.md section 70.5).
# CEP:STATUS: complete
# CEP:FAILURE: a record of any other type raises ValueError, an explicit failure rather than a silent default tag.
# CEP:ASSUMES: the record is one of the three module record types.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_certificates.py.
# CEP:SECURITY: no untrusted input.
def status_from_record(record):
    if isinstance(record, CertifiedBound):
        return certified_status(record)
    if isinstance(record, MeasuredEstimate):
        return measured_status(record)
    if isinstance(record, Unguaranteed):
        return unguaranteed_status(record)
    raise ValueError(f"record is not one of the three assurance records: {type(record)}")
