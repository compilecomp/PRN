# CEP:FILE: prn_core/mathematics/numerical/solvers.py
# CEP:WHAT: Root finding with certificates: bisection over a sign-changing bracket with a typed result carrying the rigorous enclosing interval, the residual interval from interval arithmetic, iterations, a convergence status, and the recorded stopping reason; plus a bounding interval-Newton refinement step that either shrinks the enclosure rigorously or declines with a recorded reason.
# CEP:WHY: design.md section 15 places root finding among the numerical engine responsibilities and section 54 (Phase 4) puts it in scope; design.md section 34 requires every stopping decision to record its reason; design.md section 39 requires typed results that distinguish a rigorous enclosure certificate from an estimate, which the residual interval and the rigor flag implement per design.md 15.2.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: InvalidBracketError (a ValueError subclass carrying ConvergenceStatus.INVALID_BRACKET in bracket_status) is raised for same-sign endpoint evaluations, reversed endpoints, non-finite endpoint evaluations, or a non-finite midpoint evaluation; the Newton step declines (returns the input bracket unchanged with a recorded reason) when the derivative enclosure contains zero, when its image misses the bracket, or when the image does not shrink the bracket.
# CEP:ASSUMES: the callable is a faithful float realization of a continuous function on the bracket (the intermediate value theorem underwrites the bracket certificate); an interval extension, when supplied, returns a rigorous enclosure of the same function over its argument interval.
# CEP:COST: one callable evaluation per bisection iteration plus two endpoint evaluations; the residual costs one interval-extension call or none (endpoint hull); the Newton step costs constant interval arithmetic.
# CEP:EVIDENCE: tests/test_numerical.py.
# CEP:SECURITY: no untrusted input.

"""Root finding with certificates for the PRN numerical engine (design.md 15)."""

import math
from dataclasses import dataclass

from .diagnostics import ConvergenceStatus, MathResult
from .intervals import EMPTY_INTERVAL, Interval

# Default bisection stopping width (brackets tighter than this are converged).
K_BISECTION_DEFAULT_TOLERANCE: float = 1e-12

# Default bisection iteration budget (design.md 33 bounded-loop discipline).
K_BISECTION_DEFAULT_ITERATIONS: int = 64

# Midpoint coefficient of the bisection sweep.
K_HALF: float = 0.5


class InvalidBracketError(ValueError):
    """A bisection bracket without a usable sign change; the status member is INVALID_BRACKET."""

    bracket_status = ConvergenceStatus.INVALID_BRACKET


@dataclass(frozen=True)
class RootResult:
    """The bisection outcome: bracket certificate, residual, iterations, status, reason.

    root_interval.rigorous marks whether the bracket is a rigorous enclosure
    (a certificate input) rather than an estimate; residual_interval is f over
    the bracket in interval arithmetic (rigorous when an interval extension
    was supplied, estimate otherwise).
    """

    root_interval: Interval
    residual_interval: Interval
    iterations: int
    status: ConvergenceStatus
    stopping_reason: str

    # CEP:WHAT: Whether this result is a certificate: a rigorous enclosure that converged.
    # CEP:WHY: design.md section 39 requires certificate status to be explicit rather than implied by a plausible value.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a computed boolean.
    # CEP:ASSUMES: none.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_numerical.py::test_bisection_sqrt_two_with_rigorous_residual.
    # CEP:SECURITY: no untrusted input.
    def is_certificate(self):
        return self.root_interval.rigorous and self.status is ConvergenceStatus.CONVERGED

    # CEP:ID: CS-068
    # CEP:WHAT: Builds the design.md section 39 MathResult record of this bisection: midpoint value estimate, status, assumptions, derivation trace, width as the numerical error estimate, the rigorous bracket as the proof certificate when certified, and a diagnostics dict.
    # CEP:WHY: design.md section 39 requires every subsystem to expose typed results in which the numerical error estimate (the bracket width here) is distinguished from the rigorous interval bound (the certified bracket in proof_certificate) and from the derivation trace.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a record builder.
    # CEP:ASSUMES: the recorded assumptions mirror the solver preconditions (faithful continuous callable, enclosing extension).
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_numerical.py::test_bisection_sqrt_two_with_rigorous_residual.
    # CEP:SECURITY: no untrusted input.
    def as_math_result(self):
        assumptions = (
            "callable is a faithful float realization of a continuous function on the bracket",
            "an interval extension, when supplied, encloses the same function",
        )
        diagnostics = {
            "iterations": self.iterations,
            "residual_interval": self.residual_interval,
            "bracket_width": self.root_interval.width(),
        }
        return MathResult(
            value=self.root_interval.midpoint(),
            status=self.status,
            assumptions=assumptions,
            derivation_trace=(
                "bisection with {} halvings".format(self.iterations),
                self.stopping_reason,
            ),
            numerical_error=self.root_interval.width(),
            proof_certificate=self.root_interval if self.is_certificate() else None,
            diagnostics=diagnostics,
        )


@dataclass(frozen=True)
class NewtonStepResult:
    """One bounding Newton step: refined interval (or the input bracket on decline), the Newton image, the improvement flag, and the recorded reason.

    A declined step never fabricates a convergence claim: improved is False and
    refined_interval is the input bracket with the reason recorded (design.md 34).
    """

    refined_interval: Interval
    newton_image: Interval
    improved: bool
    reason: str


# CEP:ID: CS-069
# CEP:WHAT: Bisection root finding on a callable over a sign-changing bracket [low, high]: halving until the bracket width is within the declared tolerance or the iteration budget is exhausted, returning the rigorous bracket, the residual interval from interval arithmetic, iterations, status, and the recorded stopping reason.
# CEP:WHY: design.md section 15 places root finding in the numerical engine; design.md section 34 requires every stopping decision to record its reason (converged by width, exact zero sample, exhausted budget, or float-resolution stall); design.md section 39 requires the rigorous bracket to be distinguished from the estimate-labeled residual when no interval extension is supplied; the intermediate value theorem under the continuity assumption makes the bracket a certificate; sign decisions compare the endpoint signs directly instead of their products, because a product of tiny endpoint values can underflow to zero and misroute the halving onto the half without the root, which would fabricate a converged certificate.
# CEP:STATUS: complete
# CEP:FAILURE: InvalidBracketError for reversed endpoints, non-finite endpoint evaluations, or same-sign endpoint evaluations; BUDGET_EXHAUSTED status when the budget ends or the bracket cannot subdivide further at float resolution with width above tolerance.
# CEP:ASSUMES: the callable is a faithful float realization of a continuous function on the bracket; interval_extension, when supplied, maps intervals to enclosures of the same function.
# CEP:COST: one callable evaluation per iteration plus two endpoint evaluations.
# CEP:EVIDENCE: tests/test_numerical.py::test_bisection_sqrt_two_with_rigorous_residual, test_bisection_agrees_with_independent_brentq_reference, and test_bisection_tiny_magnitude_root_stays_bracketed.
# CEP:SECURITY: no untrusted input.
def bisect_root(function, low, high, tolerance=K_BISECTION_DEFAULT_TOLERANCE, max_iterations=K_BISECTION_DEFAULT_ITERATIONS, interval_extension=None):
    low_value = function(low)
    high_value = function(high)
    if not (math.isfinite(low_value) and math.isfinite(high_value)):
        raise InvalidBracketError("bracket endpoint evaluations are not finite")
    if low > high:
        raise InvalidBracketError("bracket endpoints are reversed; low must not exceed high")
    if (low_value > 0.0 and high_value > 0.0) or (low_value < 0.0 and high_value < 0.0):
        raise InvalidBracketError("bracket endpoints share one sign; no sign change is bracketed")
    if low_value == 0.0:
        lo = hi = float(low)
        flo = fhi = 0.0
    elif high_value == 0.0:
        lo = hi = float(high)
        flo = fhi = 0.0
    else:
        lo = float(low)
        hi = float(high)
        flo = low_value
        fhi = high_value
    iterations = 0
    while (hi - lo) > tolerance and iterations < max_iterations:
        midpoint = lo + (hi - lo) * K_HALF
        if not (lo < midpoint < hi):
            break
        iterations += 1
        midpoint_value = function(midpoint)
        if not math.isfinite(midpoint_value):
            raise InvalidBracketError("bracket midpoint evaluation is not finite")
        if midpoint_value == 0.0:
            lo = hi = midpoint
            flo = fhi = midpoint_value
            break
        if (midpoint_value < 0.0) == (flo < 0.0):
            lo = midpoint
            flo = midpoint_value
        else:
            hi = midpoint
            fhi = midpoint_value
    width = hi - lo
    exact_zero = flo == 0.0 or fhi == 0.0
    if exact_zero or width <= tolerance:
        status = ConvergenceStatus.CONVERGED
        if exact_zero:
            stopping_reason = "function value exactly zero at a sampled bracket point"
        else:
            stopping_reason = "bracket width within the declared tolerance"
    elif iterations >= max_iterations:
        status = ConvergenceStatus.BUDGET_EXHAUSTED
        stopping_reason = "iteration budget exhausted with the bracket width above the declared tolerance"
    else:
        status = ConvergenceStatus.BUDGET_EXHAUSTED
        stopping_reason = "bracket cannot be subdivided further at float resolution"
    root_interval = Interval(lo, hi, rigorous=True)
    residual_interval = _residual_interval(interval_extension, lo, hi, flo, fhi)
    return RootResult(root_interval, residual_interval, iterations, status, stopping_reason)


# CEP:WHAT: Residual interval of f over the final bracket: the interval extension applied to the bracket when supplied (rigorous), otherwise the hull of the two endpoint value images (estimate-only label).
# CEP:WHY: design.md section 39 requires an estimate to be labeled as an estimate; without an interval extension of f there is no rigorous range enclosure over the bracket, so the endpoint hull is labeled non-rigorous by construction through non-rigorous operand intervals.
# CEP:STATUS: complete
# CEP:FAILURE: none; the labeling is the contract.
# CEP:ASSUMES: the extension encloses f; endpoint values are finite.
# CEP:COST: one extension call or one hull.
# CEP:EVIDENCE: tests/test_numerical.py::test_bisection_sqrt_two_with_rigorous_residual.
# CEP:SECURITY: no untrusted input.
def _residual_interval(interval_extension, lo, hi, flo, fhi):
    if interval_extension is not None:
        return interval_extension(Interval(lo, hi, rigorous=True))
    low_side = Interval(flo, flo, rigorous=False)
    high_side = Interval(fhi, fhi, rigorous=False)
    return low_side.hull(high_side)


# CEP:ID: CS-070
# CEP:WHAT: One bounding interval-Newton step: midpoint minus the value enclosure divided by the derivative enclosure, intersected with the bracket; the step either returns the strictly smaller intersection as a rigorous refinement or declines with a recorded reason.
# CEP:WHY: The mean value theorem makes the Newton operator m minus F(m) over F'(X) contain any root of f lying in X whenever the derivative enclosure excludes zero, so intersecting the image with the bracket preserves the enclosure rigorously through design.md 15.2 interval arithmetic; design.md 34 requires the decline (zero-containing derivative, disjoint image, non-shrinking image) to be recorded rather than hidden, so the status stays honest.
# CEP:STATUS: complete
# CEP:FAILURE: declines with improved False and the input bracket unchanged when the derivative enclosure contains zero, when the image misses the bracket, or when the image does not shrink the bracket; never fabricates a convergence claim.
# CEP:ASSUMES: value_enclosure encloses f at the bracket midpoint, derivative_enclosure encloses f' over the bracket, and the bracket contains the root (the operator theorem precondition).
# CEP:COST: constant interval arithmetic (sub, div, intersection).
# CEP:EVIDENCE: tests/test_numerical.py::test_interval_newton_step_improves_bisection_bracket and test_newton_bounding_step_declines_on_zero_derivative_enclosure.
# CEP:SECURITY: no untrusted input.
def newton_bounding_step(value_enclosure, derivative_enclosure, bracket):
    if derivative_enclosure.contains(0.0):
        return NewtonStepResult(
            bracket, bracket, False, "derivative enclosure contains zero; newton step declined"
        )
    midpoint = bracket.midpoint()
    midpoint_interval = Interval(midpoint, midpoint, rigorous=bracket.rigorous)
    quotient = value_enclosure.div(derivative_enclosure)
    newton_image = midpoint_interval.sub(quotient)
    refined = newton_image.intersection(bracket)
    if refined is EMPTY_INTERVAL:
        return NewtonStepResult(
            bracket, newton_image, False, "newton image does not intersect the bracket; step declined"
        )
    if refined.width() >= bracket.width():
        return NewtonStepResult(
            bracket, newton_image, False, "newton image did not shrink the bracket; step declined"
        )
    return NewtonStepResult(
        refined, newton_image, True, "newton image intersected and shrank the bracket"
    )


# CEP:WHAT: Convenience wrapper: evaluates the function extension at the degenerate midpoint interval and the derivative extension over the whole bracket, then applies newton_bounding_step.
# CEP:WHY: The interval Newton operator of design.md 15.2 needs both enclosures; the wrapper is the honest composition point where the caller supplies interval extensions rather than point callables.
# CEP:STATUS: complete
# CEP:FAILURE: declines exactly as newton_bounding_step does.
# CEP:ASSUMES: both extensions map intervals to enclosures of the same functions.
# CEP:COST: one function-extension call, one derivative-extension call, one step.
# CEP:EVIDENCE: tests/test_numerical.py::test_interval_newton_step_improves_bisection_bracket.
# CEP:SECURITY: no untrusted input.
def interval_newton_step(function_extension, derivative_extension, bracket):
    midpoint = bracket.midpoint()
    midpoint_interval = Interval(midpoint, midpoint, rigorous=bracket.rigorous)
    value_enclosure = function_extension(midpoint_interval)
    derivative_enclosure = derivative_extension(bracket)
    return newton_bounding_step(value_enclosure, derivative_enclosure, bracket)
