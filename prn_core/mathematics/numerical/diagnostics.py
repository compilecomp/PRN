# CEP:FILE: prn_core/mathematics/numerical/diagnostics.py
# CEP:WHAT: The shared typed result machinery of the numerical engine: the MathResult record of design.md section 39, the ConvergenceStatus and PrecisionAction enums, residual and relative-error helpers, a bracketed-root conditioning estimate, and the deterministic precision-escalation decision function of design.md section 15.1.
# CEP:WHY: design.md section 39 requires strongly typed result records in which a numerical error estimate is distinguished from a rigorous interval bound and a proof certificate is distinguished from a derivation trace; design.md section 15.1 requires the precision decision to follow diagnostic evidence and states that increasing precision does not fix ill-conditioning; design.md sections 33 and 34 require the controller-facing diagnostics (residuals, error estimates, conditioning) and that every stopping decision records its reason.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: precision_action raises ValueError on a non-positive requested tolerance; relative_error raises ZeroDivisionError on a zero exact value; bracket_conditioning returns positive infinity when the residual magnitude guard is zero; residual returns 0.0 when the interval contains zero.
# CEP:ASSUMES: intervals passed to the helpers are well formed; the exact side of relative_error is a Fraction.
# CEP:COST: constant per helper call.
# CEP:EVIDENCE: tests/test_numerical.py.
# CEP:SECURITY: no untrusted input.

"""Typed numerical results and diagnostics for the PRN numerical engine.

Precision escalation (design.md 15.1) is a decision, not an reflex: this module
documents explicitly that increasing precision does NOT fix ill-conditioning.
Precision increases only attack round-off-scale error; sensitivity-scale error
needs a wider rigorous enclosure (or exact arithmetic), which is exactly the
KEEP / ESCALATE_TO_EXACT / WIDEN_INTERVAL / STOP_INSUFFICIENT split below.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction

from .intervals import Interval

# Minimum iterations before an error estimate is trusted enough to spend precision.
K_ESCALATION_MIN_ITERATIONS: int = 2

# Relative error scale below which the error looks like round-off (exact arithmetic removes it).
K_EXACT_ESCALATION_RATIO: float = 1e-3


class ConvergenceStatus(Enum):
    """Solver outcome classes of design.md section 34; the reason is recorded separately."""

    CONVERGED = "converged"
    BUDGET_EXHAUSTED = "budget_exhausted"
    INVALID_BRACKET = "invalid_bracket"


class PrecisionAction(Enum):
    """Next-precision actions of the design.md section 15.1 escalation decision."""

    KEEP = "keep"
    ESCALATE_TO_EXACT = "escalate_to_exact"
    WIDEN_INTERVAL = "widen_interval"
    STOP_INSUFFICIENT = "stop_insufficient"


@dataclass(frozen=True)
class MathResult:
    """The design.md section 39 typed record of one numerical computation.

    numerical_error carries the error ESTIMATE side (possibly None when
    unknown); rigorous interval bounds travel in diagnostics and the
    proof_certificate, because design.md section 39 requires a numerical error
    estimate to be distinguished from a rigorous interval bound, and a proof
    certificate to be distinguished from a derivation trace. proof_certificate
    is None exactly when no rigorous certificate was produced.
    """

    value: object
    status: object
    assumptions: object
    derivation_trace: object
    numerical_error: object
    proof_certificate: object = None
    diagnostics: dict = field(default_factory=dict)


# CEP:WHAT: Residual of an interval: its distance from zero, or 0.0 when the interval contains zero.
# CEP:WHY: design.md section 33 lists the residual r_t among the controller diagnostics; for an enclosure of a function value the residual is how far the enclosure sits from zero.
# CEP:STATUS: complete
# CEP:FAILURE: none; a containing interval returns exactly 0.0.
# CEP:ASSUMES: the interval is well formed.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_numerical.py::test_residual_distance_from_zero.
# CEP:SECURITY: no untrusted input.
def residual(interval):
    if interval.contains(0.0):
        return 0.0
    if interval.lo > 0.0:
        return interval.lo
    return -interval.hi


# CEP:WHAT: Relative error of a float approximation against an exact Fraction reference, computed on the exact side.
# CEP:WHY: design.md section 15.1 lists exact arithmetic as a supported precision level and design.md section 47 requires exact reference comparisons; the exact side must stay in Fraction arithmetic so the reference is not contaminated by float rounding.
# CEP:STATUS: complete
# CEP:FAILURE: ZeroDivisionError when the exact value is zero (relative error is undefined).
# CEP:ASSUMES: exact is a nonzero Fraction and approx is a finite float.
# CEP:COST: one Fraction conversion, one subtraction, one division.
# CEP:EVIDENCE: tests/test_numerical.py::test_relative_error_uses_exact_fraction_side.
# CEP:SECURITY: no untrusted input.
def relative_error(exact, approx):
    if exact == 0:
        raise ZeroDivisionError("exact value is zero; relative error is undefined")
    return float(abs(Fraction(approx) - exact) / abs(exact))


# CEP:WHAT: Conditioning estimate of a bracketed root: the bracket width divided by the larger endpoint magnitude of the residual interval, with infinity when the denominator is zero.
# CEP:WHY: design.md section 15 requires conditioning estimates where available; the declared formula is width of the root interval over max of the absolute residual endpoints, guarded against a zero denominator so a zero residual reports worst conditioning instead of dividing silently.
# CEP:STATUS: complete
# CEP:FAILURE: returns math.inf when the residual magnitude is zero.
# CEP:ASSUMES: both intervals are well formed and non-empty; the estimate is an estimate (a large value flags sensitivity, not a certificate).
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_numerical.py::test_bracket_conditioning_guarded_against_zero.
# CEP:SECURITY: no untrusted input.
def bracket_conditioning(root_interval, residual_interval):
    magnitude = max(abs(residual_interval.lo), abs(residual_interval.hi))
    if magnitude <= 0.0:
        return math.inf
    return root_interval.width() / magnitude


# CEP:ID: CS-067
# CEP:WHAT: Deterministic precision-escalation decision of design.md 15.1 from the current estimate, its error estimate, the requested tolerance, the iterations already used, and the remaining budget, evaluated as a fixed ordered decision table.
# CEP:WHY: design.md section 15.1 requires the numerical engine to increase precision only when diagnostic evidence indicates insufficiency, and states that increasing precision does not fix ill-conditioning; the ordered table is: first a non-positive tolerance raises ValueError; second, an error at or below the tolerance returns KEEP; third, no remaining budget returns STOP_INSUFFICIENT; fourth, fewer than K_ESCALATION_MIN_ITERATIONS iterations returns WIDEN_INTERVAL because the error estimate is not yet backed by enough evidence to spend precision; fifth, an error at or below K_EXACT_ESCALATION_RATIO times the estimate magnitude returns ESCALATE_TO_EXACT because round-off-scale error is exactly what exact arithmetic removes; otherwise the error is sensitivity-scale and WIDEN_INTERVAL is returned because precision increases do not fix ill-conditioning.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when the requested tolerance is not positive (no silent treatment of an invalid request).
# CEP:ASSUMES: error_estimate and tolerance are nonnegative finite floats; iterations_used and budget_left are integers.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_numerical.py::test_precision_action_decision_table.
# CEP:SECURITY: no untrusted input.
def precision_action(current_estimate, error_estimate, requested_tolerance, iterations_used, budget_left):
    if requested_tolerance <= 0.0:
        raise ValueError("requested tolerance must be positive")
    if error_estimate <= requested_tolerance:
        return PrecisionAction.KEEP
    if budget_left <= 0:
        return PrecisionAction.STOP_INSUFFICIENT
    if iterations_used < K_ESCALATION_MIN_ITERATIONS:
        return PrecisionAction.WIDEN_INTERVAL
    if error_estimate <= K_EXACT_ESCALATION_RATIO * abs(current_estimate):
        return PrecisionAction.ESCALATE_TO_EXACT
    return PrecisionAction.WIDEN_INTERVAL
