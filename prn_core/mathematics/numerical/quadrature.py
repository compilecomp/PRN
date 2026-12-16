# CEP:FILE: prn_core/mathematics/numerical/quadrature.py
# CEP:WHAT: Composite midpoint and trapezoid quadrature on [a, b] with a declared sub-interval count: the rule value, a rigorous error bound when the integrand declares a Lipschitz constant (the declared formula widened two ulps upward so the computed value stays an upper bound under its own float evaluation), and a non-rigorous Richardson-extrapolated estimate, all in one typed result that separates bound from estimate.
# CEP:WHY: design.md section 15 places numerical integration among the numerical engine responsibilities and section 54 (Phase 4) puts it in scope; design.md section 39 requires a rigorous bound to be distinguished from an estimate, so the bound exists only on the Lipschitz-declared path and the Richardson extrapolation is labeled estimate-only. The midpoint error bound used here is L times (b minus a) squared over the product of 2 and n; the trapezoid error bound is L times (b minus a) squared over n, both derived from the per-sub-interval Lipschitz residual estimate where a function value deviates from a sampled value by at most L times the distance.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: ValueError on a non-positive sub-interval count, a reversed integration interval, or a negative or NaN declared Lipschitz constant (checked at LipschitzFunction construction); without a Lipschitz-declared integrand the result carries no bound and rigorous False (estimate-only labeling).
# CEP:ASSUMES: the integrand is Riemann integrable on [a, b]; a declared Lipschitz constant actually bounds the integrand slope on [a, b] (caller-declared precondition that makes the bound rigorous); the float rule value faithfully realizes the exact real rule sum.
# CEP:COST: O(n) integrand evaluations per rule; the Richardson estimate re-evaluates the rule on the doubled grid.
# CEP:EVIDENCE: tests/test_numerical.py.
# CEP:SECURITY: no untrusted input.

"""Numerical integration for the PRN numerical engine (design.md 15)."""

import math
from dataclasses import dataclass

from .diagnostics import ConvergenceStatus, MathResult

# Default composite sub-interval count of both rules (declared constant per design.md 33).
K_QUADRATURE_DEFAULT_SUBINTERVALS: int = 8

# Denominator factor of the midpoint Lipschitz error bound L * (b - a)^2 / (2n).
K_MIDPOINT_BOUND_FACTOR: int = 2

# Directed-rounding widening steps applied to a computed Lipschitz bound: the bound
# formula chains up to four nearest-mode operations, so two one-ulp widenings keep
# the declared bound an upper bound under its own float evaluation.
K_BOUND_WIDENING_STEPS: int = 2

# Richardson weight of the fine-grid rule in the extrapolation (4 * fine - coarse).
K_RICHARDSON_FINE_WEIGHT: float = 4.0

# Richardson divisor of the extrapolation (4 * fine - coarse) / 3.
K_RICHARDSON_DIVISOR: float = 3.0

# Grid refinement factor of the Richardson pair (the fine grid has factor times n panels).
K_REFINEMENT_FACTOR: int = 2

# Half coefficient used by the midpoint sample offset and the trapezoid endpoint weights.
K_HALF: float = 0.5


@dataclass(frozen=True)
class LipschitzFunction:
    """An integrand that declares a Lipschitz bound on its slope over the domain of use.

    The declared constant is a caller precondition: the rigorous quadrature
    bound is sound only if the constant really bounds the slope on [a, b], and
    the bound covers the quadrature formula error of the exact real rule sum
    while the float rule value is assumed to be a faithful evaluation of it.
    A negative or NaN constant is rejected at construction because it can
    bound no slope and would attach the rigorous label to a meaningless bound.
    """

    function: object
    lipschitz_constant: float

    # CEP:WHAT: Post-construction validation of the declared Lipschitz constant: it must be a nonnegative ordered real.
    # CEP:WHY: design.md section 39 requires the rigorous side of a typed result to be earned, not asserted; a negative constant can bound no slope, so the caller precondition of the rigorous bound is enforced loudly at construction (CEP&CC Law 3, no comment-only invariants), and the unordered NaN fails the same ordered comparison.
    # CEP:STATUS: complete
    # CEP:FAILURE: ValueError when the declared constant is negative or NaN.
    # CEP:ASSUMES: the constant is a binary64 float.
    # CEP:COST: one comparison.
    # CEP:EVIDENCE: tests/test_numerical.py::test_lipschitz_function_rejects_negative_constant.
    # CEP:SECURITY: no untrusted input.
    def __post_init__(self):
        if not (self.lipschitz_constant >= 0.0):
            raise ValueError(
                "the declared Lipschitz constant must be nonnegative and ordered"
            )

    # CEP:WHAT: Delegates evaluation to the wrapped callable.
    # CEP:WHY: The wrapper must stay callable as the integrand of the composite rules, so the rule loops never need to unwrap the declaration.
    # CEP:STATUS: complete
    # CEP:FAILURE: propagates the wrapped callable failures.
    # CEP:ASSUMES: the wrapped object is callable.
    # CEP:COST: one call indirection.
    # CEP:EVIDENCE: tests/test_numerical.py::test_midpoint_and_trapezoid_on_x_squared_against_exact_fraction.
    # CEP:SECURITY: no untrusted input.
    def __call__(self, x):
        return self.function(x)


@dataclass(frozen=True)
class QuadratureResult:
    """Composite rule outcome: the rule value, the rigorous bound when declared, and the Richardson estimate.

    error_bound is the rigorous bound and is present only when the integrand
    declared a Lipschitz constant; rigorous is True exactly on that path; the
    richardson_estimate is always a non-rigorous estimate label.
    """

    rule_name: str
    value: float
    subintervals: int
    error_bound: object = None
    rigorous: bool = False
    richardson_estimate: object = None

    # CEP:ID: CS-071
    # CEP:WHAT: Builds the design.md section 39 MathResult record of this quadrature: the rule value, the completion status, the Lipschitz or estimate-only assumption, the rule trace, the bound as the numerical error side, and the bound as the proof certificate only when rigorous.
    # CEP:WHY: design.md section 39 requires the typed record to distinguish the rigorous bound (proof_certificate when the Lipschitz precondition holds) from the estimate-only value (proof_certificate None when no Lipschitz constant was declared).
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a record builder.
    # CEP:ASSUMES: the assumption string mirrors the declared or missing Lipschitz precondition.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_numerical.py::test_quadrature_estimate_only_path_is_labeled.
    # CEP:SECURITY: no untrusted input.
    def as_math_result(self):
        if self.rigorous:
            assumptions = ("declared Lipschitz constant bounds the integrand slope on the integration interval",)
        else:
            assumptions = ("no Lipschitz constant declared; the rule value is an estimate without a rigorous bound",)
        diagnostics = {
            "rule": self.rule_name,
            "subintervals": self.subintervals,
            "richardson_estimate": self.richardson_estimate,
        }
        return MathResult(
            value=self.value,
            status=ConvergenceStatus.CONVERGED,
            assumptions=assumptions,
            derivation_trace=("composite {} rule on {} sub-intervals".format(self.rule_name, self.subintervals),),
            numerical_error=self.error_bound,
            proof_certificate=self.error_bound if self.rigorous else None,
            diagnostics=diagnostics,
        )


# CEP:WHAT: Validates the quadrature inputs: a positive sub-interval count and a non-reversed interval.
# CEP:WHY: design.md section 39 forbids plausible values from failed solvers and CEP&CC Law 2 forbids silent input assumptions, so a malformed quadrature request fails loudly before any evaluation.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError on a non-positive sub-interval count or a reversed interval.
# CEP:ASSUMES: low and high are finite floats.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_numerical.py::test_quadrature_reversed_interval_raises.
# CEP:SECURITY: no untrusted input.
def _validate_quadrature_inputs(low, high, subintervals):
    if subintervals <= 0:
        raise ValueError("sub-interval count must be positive")
    if high < low:
        raise ValueError("integration interval is reversed; high must not be below low")


# CEP:WHAT: The declared Lipschitz bound widened two ulps upward so the computed value is an upper bound under its own float evaluation.
# CEP:WHY: design.md section 39 requires the rigorous side of the record to be a bound, not a formula that rounds below itself; the bound expression chains up to four nearest-mode operations, each of which can round the true bound down by up to half an ulp, so K_BOUND_WIDENING_STEPS directed nextafter widenings restore the upper-bound property while keeping the declared formula.
# CEP:STATUS: complete
# CEP:FAILURE: none; monotone widening toward infinity cannot fail for finite bounds.
# CEP:ASSUMES: bound is finite.
# CEP:COST: constant; two nextafter calls.
# CEP:EVIDENCE: tests/test_numerical.py::test_midpoint_and_trapezoid_on_x_squared_against_exact_fraction.
# CEP:SECURITY: no untrusted input.
def _widen_bound_upward(bound):
    widened = bound
    for _ in range(K_BOUND_WIDENING_STEPS):
        widened = math.nextafter(widened, math.inf)
    return widened


# CEP:WHAT: Declared Lipschitz constant of the integrand, or None when the integrand declares none.
# CEP:WHY: The rigorous bound path of design.md section 39 exists only for Lipschitz-declared integrands; the detection must not guess a constant that was never declared.
# CEP:STATUS: complete
# CEP:FAILURE: none; None means estimate-only labeling.
# CEP:ASSUMES: only LipschitzFunction instances declare a constant.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_numerical.py::test_quadrature_estimate_only_path_is_labeled.
# CEP:SECURITY: no untrusted input.
def _declared_lipschitz(integrand):
    if isinstance(integrand, LipschitzFunction):
        return integrand.lipschitz_constant
    return None


# CEP:WHAT: The composite midpoint sum: the integrand at each panel midpoint times the panel width.
# CEP:WHY: The composite midpoint rule of design.md section 15 numerical integration; the midpoint sample is low plus (index plus one half) times the step.
# CEP:STATUS: complete
# CEP:FAILURE: propagates integrand failures.
# CEP:ASSUMES: validated inputs and an integrable integrand.
# CEP:COST: n integrand evaluations.
# CEP:EVIDENCE: tests/test_numerical.py::test_midpoint_and_trapezoid_on_x_squared_against_exact_fraction.
# CEP:SECURITY: no untrusted input.
def _midpoint_value(integrand, low, high, subintervals):
    step = (high - low) / subintervals
    total = 0.0
    for index in range(subintervals):
        midpoint = low + (index + K_HALF) * step
        total += integrand(midpoint) * step
    return total


# CEP:WHAT: The composite trapezoid sum: the endpoint half weights plus the interior samples, all times the step.
# CEP:WHY: The composite trapezoid rule of design.md section 15 numerical integration.
# CEP:STATUS: complete
# CEP:FAILURE: propagates integrand failures.
# CEP:ASSUMES: validated inputs and an integrable integrand.
# CEP:COST: n integrand evaluations (n minus 1 interior plus two endpoints).
# CEP:EVIDENCE: tests/test_numerical.py::test_midpoint_and_trapezoid_on_x_squared_against_exact_fraction.
# CEP:SECURITY: no untrusted input.
def _trapezoid_value(integrand, low, high, subintervals):
    step = (high - low) / subintervals
    total = (integrand(low) + integrand(high)) * K_HALF
    for index in range(1, subintervals):
        total += integrand(low + index * step)
    return total * step


# CEP:ID: CS-072
# CEP:WHAT: Composite midpoint rule result on [low, high] with the declared sub-interval count: the rule value, the rigorous Lipschitz bound L * (b - a)^2 / (2n) when the integrand declares L, and the Richardson estimate (4 * fine - coarse) / 3 labeled estimate-only.
# CEP:WHY: design.md section 15 requires numerical integration with an approximation error estimate where available; the Lipschitz-declared path yields the rigorous bound stated in the file header formula while the plain-callable path stays estimate-only per design.md section 39, and the Richardson extrapolation is labeled a non-rigorous estimate because it cancels an assumed error expansion rather than bounding it.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError from input validation; estimate-only labeling when no Lipschitz constant is declared.
# CEP:ASSUMES: the integrand is integrable; a declared Lipschitz constant bounds the slope on the interval.
# CEP:COST: n plus 2n integrand evaluations (the Richardson pair).
# CEP:EVIDENCE: tests/test_numerical.py::test_midpoint_and_trapezoid_on_x_squared_against_exact_fraction.
# CEP:SECURITY: no untrusted input.
def midpoint_rule(integrand, low, high, subintervals=K_QUADRATURE_DEFAULT_SUBINTERVALS):
    _validate_quadrature_inputs(low, high, subintervals)
    value = _midpoint_value(integrand, low, high, subintervals)
    fine = _midpoint_value(integrand, low, high, subintervals * K_REFINEMENT_FACTOR)
    richardson = (K_RICHARDSON_FINE_WEIGHT * fine - value) / K_RICHARDSON_DIVISOR
    lipschitz = _declared_lipschitz(integrand)
    if lipschitz is None:
        return QuadratureResult(
            rule_name="midpoint", value=value, subintervals=subintervals,
            error_bound=None, rigorous=False, richardson_estimate=richardson,
        )
    width = high - low
    bound = _widen_bound_upward(
        lipschitz * width * width / (K_MIDPOINT_BOUND_FACTOR * subintervals)
    )
    return QuadratureResult(
        rule_name="midpoint", value=value, subintervals=subintervals,
        error_bound=bound, rigorous=True, richardson_estimate=richardson,
    )


# CEP:ID: CS-073
# CEP:WHAT: Composite trapezoid rule result on [low, high] with the declared sub-interval count: the rule value, the rigorous Lipschitz bound L * (b - a)^2 / n when the integrand declares L, and the Richardson estimate (4 * fine - coarse) / 3 labeled estimate-only.
# CEP:WHY: design.md section 15 requires numerical integration with an approximation error estimate where available; the trapezoid Lipschitz bound stated in the file header formula is rigorous on the declared path while the Richardson extrapolation stays a labeled estimate per design.md section 39.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError from input validation; estimate-only labeling when no Lipschitz constant is declared.
# CEP:ASSUMES: the integrand is integrable; a declared Lipschitz constant bounds the slope on the interval.
# CEP:COST: n plus 2n integrand evaluations (the Richardson pair).
# CEP:EVIDENCE: tests/test_numerical.py::test_midpoint_and_trapezoid_on_x_squared_against_exact_fraction.
# CEP:SECURITY: no untrusted input.
def trapezoid_rule(integrand, low, high, subintervals=K_QUADRATURE_DEFAULT_SUBINTERVALS):
    _validate_quadrature_inputs(low, high, subintervals)
    value = _trapezoid_value(integrand, low, high, subintervals)
    fine = _trapezoid_value(integrand, low, high, subintervals * K_REFINEMENT_FACTOR)
    richardson = (K_RICHARDSON_FINE_WEIGHT * fine - value) / K_RICHARDSON_DIVISOR
    lipschitz = _declared_lipschitz(integrand)
    if lipschitz is None:
        return QuadratureResult(
            rule_name="trapezoid", value=value, subintervals=subintervals,
            error_bound=None, rigorous=False, richardson_estimate=richardson,
        )
    width = high - low
    bound = _widen_bound_upward(lipschitz * width * width / subintervals)
    return QuadratureResult(
        rule_name="trapezoid", value=value, subintervals=subintervals,
        error_bound=bound, rigorous=True, richardson_estimate=richardson,
    )
