# CEP:FILE: tests/test_numerical.py
# CEP:WHAT: Numerical engine tests: bisection certificates and rigorous residual intervals on x squared minus two with the scipy brentq independent reference, the tiny-magnitude sign-product underflow regression, the budget-exhausted status path, the bounding interval-Newton step (improve and decline), Lipschitz-bounded midpoint and trapezoid quadrature against the exact Fraction value of eight thirds with the estimate-only path and the negative-constant rejection, golden-section minimization of a shifted parabola, and the precision-escalation decision table with residual, relative-error, and conditioning helpers.
# CEP:WHY: design.md section 15 and section 54 (Phase 4) place root finding, numerical integration, optimization, interval arithmetic, and numerical diagnostics in scope; design.md section 34 requires recorded stopping reasons; design.md section 39 requires typed results that separate certificates from estimates; design.md section 15.1 requires the precision decision table; design.md section 47 names conventional numerical solvers as required independent baselines, which scipy brentq provides here.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any numeric disagreement, missing declared raise, or labeling disagreement fails.
# CEP:ASSUMES: scipy is the pinned independent reference solver; exact references use fractions.Fraction.
# CEP:COST: constant-size problems.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Numerical reasoning engine tests for solvers, quadrature, optimization, and diagnostics."""

import math
from fractions import Fraction

import pytest
from scipy.optimize import brentq

from prn_core.mathematics.numerical.diagnostics import ConvergenceStatus
from prn_core.mathematics.numerical.diagnostics import MathResult
from prn_core.mathematics.numerical.diagnostics import PrecisionAction
from prn_core.mathematics.numerical.diagnostics import bracket_conditioning
from prn_core.mathematics.numerical.diagnostics import precision_action
from prn_core.mathematics.numerical.diagnostics import relative_error
from prn_core.mathematics.numerical.diagnostics import residual
from prn_core.mathematics.numerical.intervals import Interval
from prn_core.mathematics.numerical.optimization import golden_section_minimize
from prn_core.mathematics.numerical.quadrature import LipschitzFunction
from prn_core.mathematics.numerical.quadrature import midpoint_rule
from prn_core.mathematics.numerical.quadrature import trapezoid_rule
from prn_core.mathematics.numerical.solvers import InvalidBracketError
from prn_core.mathematics.numerical.solvers import bisect_root
from prn_core.mathematics.numerical.solvers import interval_newton_step
from prn_core.mathematics.numerical.solvers import newton_bounding_step

# The two constants of the x squared minus two regression problem.
K_ONE: float = 1.0
K_TWO: float = 2.0
K_THREE: float = 3.0
K_FOUR: float = 4.0
K_HUNDRED: float = 100.0

# The square root of two, computed once so the reference is a named constant.
K_ROOT_TWO: float = math.sqrt(K_TWO)

# The degenerate interval around two used by the interval extension of x squared minus two.
K_TWO_INTERVAL: Interval = Interval(K_TWO, K_TWO)

# Bisection test tolerance and the agreement tolerance against the independent brentq reference.
K_BISECTION_TEST_TOLERANCE: float = 1e-12
K_BRENTQ_AGREEMENT_TOLERANCE: float = 1e-9

# Integer exponent of the interval power extension.
K_SQUARE_EXPONENT: int = 2

# Quadrature test inputs: panel count, the Lipschitz constant of x squared on [0, 2], and the exact value.
K_QUADRATURE_TEST_SUBINTERVALS: int = 8
K_LIPSCHITZ_X_SQUARED: float = 4.0
K_EIGHT_THIRDS_FRACTION: Fraction = Fraction(8, 3)

# Golden-section test problem: minimizer position, minimum height, bracket high end.
K_PARABOLA_MINIMIZER: float = 1.37
K_PARABOLA_HEIGHT: float = 0.3125
K_PARABOLA_BRACKET_HIGH: float = 4.0

# Declared stopping width of the golden-section test, chosen above the float-resolution flat zone
# of the computed parabola values near the dyadic minimum height (where probe values tie).
K_OPTIMIZATION_TEST_TOLERANCE: float = 1e-6

# Allowed deviation of the recovered minimum value from the declared parabola height.
K_VALUE_TEST_TOLERANCE: float = 1e-9

# Iteration budgets used by the budget-exhaustion status tests.
K_BUDGET_TEST_ITERATIONS: int = 3
K_GOLDEN_BUDGET_TEST_ITERATIONS: int = 2

# Decision-table inputs of the precision-escalation test.
K_TINY_ERROR: float = 1e-9
K_LARGE_ERROR: float = 0.5
K_LOOSE_TOLERANCE: float = 1e-6
K_STRICT_TOLERANCE: float = 1e-12
K_NEGATIVE_TOLERANCE: float = -1e-6
K_ENOUGH_ITERATIONS: int = 5
K_ONE_ITERATION: int = 1
K_SOME_BUDGET: int = 10
K_ZERO_BUDGET: int = 0

# Relative-error test references.
K_APPROX_EIGHT_THIRDS: float = 2.6666666666666665
K_RELATIVE_ERROR_TOLERANCE: float = 1e-15
K_ONE_FRACTION: Fraction = Fraction(1)
K_ZERO_FRACTION: Fraction = Fraction(0)

# Conditioning test references: bracket endpoints, residual magnitude, and the expected ratio.
K_CONDITIONING_ROOT_LOW: float = 1.414
K_CONDITIONING_ROOT_HIGH: float = 1.415
K_CONDITIONING_RESIDUAL: float = 1e-6
K_EXPECTED_CONDITIONING: float = 1000.0

# Tiny-magnitude regression problem: a linear function scaled so endpoint products
# underflow to zero, whose root must stay inside the returned bracket.
K_TINY_SCALE: float = 1e-200
K_TINY_ROOT: float = 1.3

# A negative Lipschitz constant rejected by the LipschitzFunction constructor.
K_NEGATIVE_LIPSCHITZ: float = -4.0


def square_minus_two(x):
    return x * x - K_TWO


def square_of_x(x):
    return x * x


def square_plus_one(x):
    return x * x + K_ONE


def shifted_square_plus_constant(x):
    return (x - K_PARABOLA_MINIMIZER) * (x - K_PARABOLA_MINIMIZER) + K_PARABOLA_HEIGHT


def square_minus_two_interval(interval):
    return interval.pow(K_SQUARE_EXPONENT).sub(K_TWO_INTERVAL)


def derivative_interval(interval):
    return Interval(interval.lo + interval.lo, interval.hi + interval.hi)


def tiny_linear(x):
    return K_TINY_SCALE * (x - K_TINY_ROOT)


# CEP:ID: CS-077
# CEP:WHAT: Bisection on x squared minus two over [1, 2] returns a converged rigorous bracket containing the root within the declared tolerance, a rigorous residual interval containing zero, a certificate-flagged result, and a MathResult record with a non-None proof certificate.
# CEP:WHY: design.md section 15 requires root finding with residuals; design.md section 39 requires the rigorous bracket to be distinguished from estimates via the proof_certificate field; the interval extension supplies the rigorous residual path of design.md section 15.2.
# CEP:STATUS: complete
# CEP:FAILURE: any width, containment, or labeling disagreement fails.
# CEP:ASSUMES: the callable is a faithful float realization of the continuous x squared minus two.
# CEP:COST: dozens of iterations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_bisection_sqrt_two_with_rigorous_residual():
    result = bisect_root(square_minus_two, 1.0, K_TWO, tolerance=K_BISECTION_TEST_TOLERANCE, interval_extension=square_minus_two_interval)
    assert result.status is ConvergenceStatus.CONVERGED
    assert result.stopping_reason != ""
    assert result.iterations > 0
    assert result.root_interval.rigorous is True
    assert result.root_interval.contains(K_ROOT_TWO)
    assert result.root_interval.width() <= K_BISECTION_TEST_TOLERANCE
    assert result.residual_interval.rigorous is True
    assert result.residual_interval.contains(0.0)
    assert result.is_certificate() is True
    record = result.as_math_result()
    assert isinstance(record, MathResult)
    assert record.proof_certificate is not None
    assert record.status is ConvergenceStatus.CONVERGED
    assert record.numerical_error == result.root_interval.width()


# CEP:WHAT: The invalid bracket (same-sign endpoint evaluations) raises the declared InvalidBracketError carrying the INVALID_BRACKET convergence status.
# CEP:WHY: design.md section 34 lists solver failure among the stopping conditions that must be explicit; the CEP&CC Law 6 loud-failure contract forbids silently proceeding on a bracket without a sign change.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise or a wrong status member fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_bisection_invalid_bracket_raises_declared_error():
    with pytest.raises(InvalidBracketError) as caught:
        bisect_root(square_plus_one, 0.0, K_TWO)
    assert caught.value.bracket_status is ConvergenceStatus.INVALID_BRACKET


# CEP:WHAT: The bisection root agrees with the independent scipy brentq reference within the declared agreement tolerance.
# CEP:WHY: design.md section 47 requires independent conventional numerical solvers as comparison baselines; scipy brentq shares no code with this engine and is the pinned independent reference.
# CEP:STATUS: complete
# CEP:FAILURE: disagreement beyond the tolerance fails.
# CEP:ASSUMES: scipy brentq is available as a pinned dependency.
# CEP:COST: two solver runs.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_bisection_agrees_with_independent_brentq_reference():
    reference = brentq(square_minus_two, 1.0, K_TWO)
    result = bisect_root(square_minus_two, 1.0, K_TWO)
    assert abs(result.root_interval.midpoint() - reference) <= K_BRENTQ_AGREEMENT_TOLERANCE


# CEP:WHAT: The tiny-magnitude regression: bisection on a linear function scaled to 1e-200 keeps the true root inside the returned bracket and the certificate honest, because sign decisions compare endpoint signs directly instead of products that underflow to zero.
# CEP:WHY: A product-based sign test silently underflows for endpoint magnitudes below about 1e-154, misroutes the halving onto the half without the root, and returns a converged certificate for a bracket that excludes it, violating design.md section 39 (a failed solver must not return a plausible value without an explicit failure status) and section 15.2 (the certificate must be an enclosure); this regression pins the direct-sign-comparison fix.
# CEP:STATUS: complete
# CEP:FAILURE: any bracket that excludes the true root or any certificate claim on an excluding bracket fails.
# CEP:ASSUMES: the tiny linear callable is continuous and faithfully evaluated.
# CEP:COST: dozens of iterations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_bisection_tiny_magnitude_root_stays_bracketed():
    result = bisect_root(tiny_linear, K_ONE, K_TWO, tolerance=K_BISECTION_TEST_TOLERANCE)
    assert result.status is ConvergenceStatus.CONVERGED
    assert result.root_interval.contains(K_TINY_ROOT) is True
    assert result.residual_interval.contains(0.0) is True
    assert result.is_certificate() is True
    record = result.as_math_result()
    assert record.proof_certificate is not None
    assert record.proof_certificate.contains(K_TINY_ROOT)


# CEP:WHAT: Without an interval extension the residual interval is the estimate-labeled endpoint hull while the root bracket stays a rigorous enclosure.
# CEP:WHY: design.md section 15.2 requires results without rigorous bounds to be labeled estimates; design.md section 39 requires the estimate and the certificate side to coexist in one typed result without confusion.
# CEP:STATUS: complete
# CEP:FAILURE: any labeling disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: one solver run.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_bisection_estimate_only_residual_is_labeled():
    result = bisect_root(square_minus_two, 1.0, K_TWO)
    assert result.residual_interval.rigorous is False
    assert result.residual_interval.contains(0.0)
    assert result.root_interval.rigorous is True


# CEP:ID: CS-078
# CEP:WHAT: Bisection with an exhausted iteration budget returns BUDGET_EXHAUSTED status with the recorded reason, a non-certificate result, and a MathResult record whose proof certificate is None while the numerical error estimate is still reported.
# CEP:WHY: design.md section 34 requires exhausted budgets to be recorded stopping decisions; design.md section 39 forbids a failed solver from returning a plausible-looking value without an explicit failure status, so the record must carry the failure status and no certificate.
# CEP:STATUS: complete
# CEP:FAILURE: any status, reason, or record disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant iterations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_bisection_records_budget_exhausted_status():
    result = bisect_root(square_minus_two, 1.0, K_TWO, tolerance=K_BISECTION_TEST_TOLERANCE, max_iterations=K_BUDGET_TEST_ITERATIONS)
    assert result.status is ConvergenceStatus.BUDGET_EXHAUSTED
    assert result.iterations == K_BUDGET_TEST_ITERATIONS
    assert result.stopping_reason != ""
    assert result.root_interval.width() > K_BISECTION_TEST_TOLERANCE
    assert result.is_certificate() is False
    record = result.as_math_result()
    assert record.proof_certificate is None
    assert record.numerical_error is not None
    assert record.status is ConvergenceStatus.BUDGET_EXHAUSTED
    assert record.diagnostics["iterations"] == K_BUDGET_TEST_ITERATIONS


# CEP:WHAT: The bounding interval-Newton step improves the bisection bracket of x squared minus two: the refined interval is rigorous, strictly narrower, and still contains the root.
# CEP:WHY: design.md section 15.2 interval arithmetic keeps the Newton operator rigorous through the mean value theorem, so the refinement is a certificate-preserving contraction rather than an estimate.
# CEP:STATUS: complete
# CEP:FAILURE: any width, rigor, or containment disagreement fails.
# CEP:ASSUMES: the interval extensions enclose the function and its derivative.
# CEP:COST: one Newton step.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_interval_newton_step_improves_bisection_bracket():
    result = bisect_root(square_minus_two, 1.0, K_TWO, interval_extension=square_minus_two_interval)
    step = interval_newton_step(square_minus_two_interval, derivative_interval, result.root_interval)
    assert step.improved is True
    assert step.refined_interval.rigorous is True
    assert step.refined_interval.width() < result.root_interval.width()
    assert step.refined_interval.contains(K_ROOT_TWO)


# CEP:WHAT: The bounding Newton step declines on a derivative enclosure containing zero: the bracket is returned unchanged with improved False and a recorded reason.
# CEP:WHY: design.md section 34 requires the decline to be recorded rather than hidden; the status stays honest because no convergence is claimed.
# CEP:STATUS: complete
# CEP:FAILURE: any fabricated improvement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_newton_bounding_step_declines_on_zero_derivative_enclosure():
    bracket = Interval(1.0, K_TWO)
    value_enclosure = Interval(-K_ONE, K_ONE)
    derivative_enclosure = Interval(-K_ONE, K_ONE)
    step = newton_bounding_step(value_enclosure, derivative_enclosure, bracket)
    assert step.improved is False
    assert step.refined_interval == bracket
    assert step.reason != ""


# CEP:WHAT: The bounding Newton step declines when the Newton image lies entirely outside the bracket: the bracket is returned unchanged with improved False.
# CEP:WHY: A disjoint image is evidence the operator theorem preconditions do not hold for these enclosures; design.md section 34 requires the decline to be recorded rather than an arbitrary refinement accepted.
# CEP:STATUS: complete
# CEP:FAILURE: any fabricated improvement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_newton_bounding_step_declines_on_disjoint_image():
    bracket = Interval(1.0, K_TWO)
    value_enclosure = Interval(K_HUNDRED, K_HUNDRED)
    derivative_enclosure = Interval(K_TWO, K_TWO)
    step = newton_bounding_step(value_enclosure, derivative_enclosure, bracket)
    assert step.improved is False
    assert step.refined_interval == bracket
    assert step.reason != ""


# CEP:ID: CS-079
# CEP:WHAT: Midpoint and trapezoid rules on x squared over [0, 2] with a Lipschitz-declared integrand: both values lie within their declared rigorous error bounds of the exact Fraction value eight thirds, the rigorous flag is set, and the Richardson estimate is closer than the plain rule value.
# CEP:WHY: design.md section 15 requires numerical integration with approximation error estimates where available; the Lipschitz-declared bound is the rigorous side (design.md section 39) and the Richardson extrapolation is the estimate side of the same typed result.
# CEP:STATUS: complete
# CEP:FAILURE: any bound violation or labeling disagreement fails.
# CEP:ASSUMES: the declared Lipschitz constant four bounds the slope of x squared on [0, 2].
# CEP:COST: two rule evaluations each.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_midpoint_and_trapezoid_on_x_squared_against_exact_fraction():
    integrand = LipschitzFunction(square_of_x, K_LIPSCHITZ_X_SQUARED)
    midpoint = midpoint_rule(integrand, 0.0, K_TWO, subintervals=K_QUADRATURE_TEST_SUBINTERVALS)
    trapezoid = trapezoid_rule(integrand, 0.0, K_TWO, subintervals=K_QUADRATURE_TEST_SUBINTERVALS)
    assert midpoint.rigorous is True
    assert trapezoid.rigorous is True
    assert midpoint.error_bound is not None
    assert trapezoid.error_bound is not None
    assert abs(midpoint.value - K_EIGHT_THIRDS_FRACTION) <= midpoint.error_bound
    assert abs(trapezoid.value - K_EIGHT_THIRDS_FRACTION) <= trapezoid.error_bound
    assert midpoint.subintervals == K_QUADRATURE_TEST_SUBINTERVALS
    assert midpoint.richardson_estimate is not None
    assert abs(midpoint.richardson_estimate - K_EIGHT_THIRDS_FRACTION) < abs(midpoint.value - K_EIGHT_THIRDS_FRACTION)


# CEP:WHAT: The estimate-only quadrature path on a plain callable returns rigorous False, no error bound, a Richardson estimate, and a MathResult record with a None proof certificate and None numerical error.
# CEP:WHY: design.md section 15.2 requires results without rigorous bounds to be labeled estimates rather than certificates; the record must not fabricate a certificate or an error bound that was never derived.
# CEP:STATUS: complete
# CEP:FAILURE: any labeling disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: one rule evaluation.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_quadrature_estimate_only_path_is_labeled():
    result = midpoint_rule(square_of_x, 0.0, K_TWO, subintervals=K_QUADRATURE_TEST_SUBINTERVALS)
    assert result.rigorous is False
    assert result.error_bound is None
    assert result.richardson_estimate is not None
    record = result.as_math_result()
    assert record.proof_certificate is None
    assert record.numerical_error is None


# CEP:WHAT: The LipschitzFunction constructor rejects a negative declared constant with the declared ValueError, so a meaningless constant cannot attach the rigorous label to a negative bound.
# CEP:WHY: design.md section 39 requires the rigorous side of a typed result to be earned; CEP&CC Law 3 forbids the caller precondition from remaining a comment-only invariant, so a negative or NaN constant (which can bound no slope) fails loudly instead of producing rigorous True with a negative bound.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_lipschitz_function_rejects_negative_constant():
    with pytest.raises(ValueError):
        LipschitzFunction(square_of_x, K_NEGATIVE_LIPSCHITZ)
    with pytest.raises(ValueError):
        LipschitzFunction(square_of_x, float("nan"))


# CEP:WHAT: Quadrature input validation raises ValueError on a reversed interval and on a non-positive sub-interval count.
# CEP:WHY: The CEP&CC Law 6 loud-failure contract: malformed quadrature requests must fail before any evaluation instead of silently producing a plausible value.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raises fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_quadrature_reversed_interval_raises():
    with pytest.raises(ValueError):
        midpoint_rule(square_of_x, K_TWO, 0.0, subintervals=K_QUADRATURE_TEST_SUBINTERVALS)
    with pytest.raises(ValueError):
        midpoint_rule(square_of_x, 0.0, K_TWO, subintervals=0)


# CEP:ID: CS-080
# CEP:WHAT: Golden-section search on the shifted parabola (x minus the minimizer) squared plus the height constant recovers the minimizer within the declared tolerance with a recorded stopping reason, a rigorous containing bracket, a value estimate matching the minimum height, and a MathResult record with a non-None proof certificate.
# CEP:WHY: design.md section 15 places optimization in the numerical engine; design.md section 34 requires the stopping reason recorded; design.md section 39 requires the value estimate and the conditional bracket certificate to be distinguished in the typed result; the declared tolerance sits above the float flat zone of the computed parabola near its dyadic minimum, where probe comparisons would tie (the design.md 15.1 conditioning caveat made concrete).
# CEP:STATUS: complete
# CEP:FAILURE: any containment, tolerance, or labeling disagreement fails.
# CEP:ASSUMES: the shifted parabola is unimodal on the bracket and probe comparisons stay faithful above the declared tolerance.
# CEP:COST: dozens of iterations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_golden_section_recovers_parabola_minimizer():
    result = golden_section_minimize(shifted_square_plus_constant, 0.0, K_PARABOLA_BRACKET_HIGH, tolerance=K_OPTIMIZATION_TEST_TOLERANCE)
    assert result.status is ConvergenceStatus.CONVERGED
    assert result.stopping_reason != ""
    assert result.iterations > 0
    assert result.bracket.rigorous is True
    assert result.bracket.contains(K_PARABOLA_MINIMIZER)
    assert result.bracket.width() <= K_OPTIMIZATION_TEST_TOLERANCE
    assert abs(result.value_estimate - K_PARABOLA_HEIGHT) <= K_VALUE_TEST_TOLERANCE
    record = result.as_math_result()
    assert record.proof_certificate is not None
    assert record.status is ConvergenceStatus.CONVERGED


# CEP:WHAT: Golden-section search with an exhausted iteration budget returns BUDGET_EXHAUSTED status with a recorded reason and a bracket still above the declared tolerance.
# CEP:WHY: design.md section 34 requires exhausted budgets to be recorded stopping decisions, not silent returns of a plausible bracket as converged.
# CEP:STATUS: complete
# CEP:FAILURE: any status or reason disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant iterations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_golden_section_records_budget_exhausted_status():
    result = golden_section_minimize(shifted_square_plus_constant, 0.0, K_PARABOLA_BRACKET_HIGH, tolerance=K_OPTIMIZATION_TEST_TOLERANCE, max_iterations=K_GOLDEN_BUDGET_TEST_ITERATIONS)
    assert result.status is ConvergenceStatus.BUDGET_EXHAUSTED
    assert result.stopping_reason != ""
    assert result.bracket.width() > K_OPTIMIZATION_TEST_TOLERANCE


# CEP:WHAT: The precision-escalation decision table: each documented rule is asserted exactly, including the ValueError on a non-positive tolerance.
# CEP:WHY: design.md section 15.1 requires a deterministic precision decision driven by diagnostic evidence and states that increasing precision does not fix ill-conditioning; the table must therefore be exact, not advisory.
# CEP:STATUS: complete
# CEP:FAILURE: any decision disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_precision_action_decision_table():
    assert precision_action(K_ONE, K_TINY_ERROR, K_LOOSE_TOLERANCE, K_ENOUGH_ITERATIONS, K_SOME_BUDGET) is PrecisionAction.KEEP
    assert precision_action(K_ONE, K_LARGE_ERROR, K_LOOSE_TOLERANCE, K_ENOUGH_ITERATIONS, K_ZERO_BUDGET) is PrecisionAction.STOP_INSUFFICIENT
    assert precision_action(K_ONE, K_LARGE_ERROR, K_LOOSE_TOLERANCE, K_ONE_ITERATION, K_SOME_BUDGET) is PrecisionAction.WIDEN_INTERVAL
    assert precision_action(K_ONE, K_TINY_ERROR, K_STRICT_TOLERANCE, K_ENOUGH_ITERATIONS, K_SOME_BUDGET) is PrecisionAction.ESCALATE_TO_EXACT
    assert precision_action(K_ONE, K_LARGE_ERROR, K_STRICT_TOLERANCE, K_ENOUGH_ITERATIONS, K_SOME_BUDGET) is PrecisionAction.WIDEN_INTERVAL
    with pytest.raises(ValueError):
        precision_action(K_ONE, K_TINY_ERROR, K_NEGATIVE_TOLERANCE, K_ENOUGH_ITERATIONS, K_SOME_BUDGET)


# CEP:WHAT: The residual helper: a zero-containing interval has residual zero, a positive interval reports its low endpoint, and a negative interval reports the negated high endpoint.
# CEP:WHY: design.md section 33 lists the residual among the controller diagnostics; the distance-from-zero definition is the numerical counterpart.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_residual_distance_from_zero():
    assert residual(Interval(-K_ONE, K_ONE)) == 0.0
    assert residual(Interval(K_ONE, K_TWO)) == K_ONE
    assert residual(Interval(-K_THREE, -K_ONE)) == K_ONE


# CEP:WHAT: The relative-error helper keeps the exact side in Fraction arithmetic: the approximation of eight thirds has a tiny relative error and an exact match reports zero, while a zero exact value raises.
# CEP:WHY: design.md section 15.1 lists exact arithmetic as a precision level and design.md section 47 requires exact reference comparisons, so the exact side must not be contaminated by float rounding.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_relative_error_uses_exact_fraction_side():
    assert relative_error(K_EIGHT_THIRDS_FRACTION, K_APPROX_EIGHT_THIRDS) < K_RELATIVE_ERROR_TOLERANCE
    assert relative_error(K_ONE_FRACTION, K_ONE) == 0.0
    with pytest.raises(ZeroDivisionError):
        relative_error(K_ZERO_FRACTION, K_ONE)


# CEP:WHAT: The bracketed-root conditioning estimate: the declared width-over-magnitude ratio matches the expected value, and a zero residual magnitude reports positive infinity instead of dividing by zero.
# CEP:WHY: design.md section 15 requires conditioning estimates where available; the zero guard turns the ill-conditioned extreme into an explicit infinity rather than a silent division.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_bracket_conditioning_guarded_against_zero():
    root_bracket = Interval(K_CONDITIONING_ROOT_LOW, K_CONDITIONING_ROOT_HIGH)
    residual_interval = Interval(-K_CONDITIONING_RESIDUAL, K_CONDITIONING_RESIDUAL)
    assert bracket_conditioning(root_bracket, residual_interval) == pytest.approx(K_EXPECTED_CONDITIONING)
    assert bracket_conditioning(root_bracket, Interval(0.0, 0.0)) == math.inf
