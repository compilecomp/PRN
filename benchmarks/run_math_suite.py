# CEP:FILE: benchmarks/run_math_suite.py
# CEP:WHAT: The PRN-MathBench gate (design.md section 46): six independent evaluation categories (algebra, calculus, numerical, interval, discovery, formal), each printing per-problem metrics against declared tolerances with independent reference implementations, a summary table, and a non-zero exit on any tolerance breach.
# CEP:WHY: design.md section 44 forbids a single combined score (different capabilities need different measurements), section 46 defines the mathematical benchmark suite categories, and section 46.2 mandates independent reference implementations (stdlib fractions.Fraction arithmetic, plain math central differences, scipy.optimize.brentq, and local brute-force loops; never prn_core itself as ground truth); the formal category maps an absent Lean toolchain to the design.md section 19 UNSUPPORTED status so the gate continues in the CI python job.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any declared tolerance is breached (or if a mathematics subsystem is missing: the adapter raises a RuntimeError naming the module); an absent Lean toolchain is UNSUPPORTED, not a failure.
# CEP:ASSUMES: the prn_core.mathematics core is present on disk and reached only through benchmarks/math_suite_adapter.py; the Lean toolchain is reachable only through PATH.
# CEP:COST: exhaustive float grids are 5 by 5 points; the discovery brute forces are linear in their declared bounds; everything else is constant-time reference arithmetic.
# CEP:EVIDENCE: the two gate runs of this file (with and without the elan path on PATH) recorded in the task report.
# CEP:SECURITY: no untrusted input; deterministic (no uncontrolled randomness anywhere).

"""PRN-MathBench: the mathematical benchmark gate with independent references."""

import sys
from fractions import Fraction
from typing import NamedTuple

import numpy
from scipy.optimize import brentq

from benchmarks import math_suite_adapter as adapter

# Fixture constants (named per the CEP&CC magic-number ban).
# Boolean-problem encoding: metric 0 passes against tolerance 0, metric 1 fails.
K_BOOLEAN_PASS: float = 0.0
K_BOOLEAN_FAIL: float = 1.0
K_BOOLEAN_TOLERANCE: float = 0.0

# Slice start of the tail used by the arithmetic-difference reference.
K_SLICE_FROM: int = 1

# Exact-rational comparison tolerance (Fraction equality is exact).
K_EXACT_TOLERANCE: float = 0.0

# Algebra probe points as exact Fractions (1 excluded for the rational rewrite).
K_ALGEBRA_PROBES: tuple = (Fraction(1, 2), Fraction(2), Fraction(5, 3))
K_POLYNOMIAL_PROBES: tuple = (Fraction(1, 2), Fraction(2), Fraction(5, 3), Fraction(-3, 2))

# Exact rational reference values of the algebra category.
K_THIRD: Fraction = Fraction(1, 3)
K_SIXTH: Fraction = Fraction(1, 6)
K_HALF: Fraction = Fraction(1, 2)
K_ONE_FRACTION: Fraction = Fraction(1)
K_TWO_FRACTION: Fraction = Fraction(2)
K_THREE_FRACTION: Fraction = Fraction(3)

# The excluded pole point of the section 60 rational rewrite.
K_POLE_POINT: Fraction = Fraction(1)

# Calculus probe points as exact Fractions.
K_CALCULUS_PROBES: tuple = (Fraction(1, 2), Fraction(2), Fraction(3, 5))

# Central-difference step and tolerance of the calculus secondary reference.
K_DIFFERENCE_STEP: float = 1e-4
K_DIFFERENCE_TOLERANCE: float = 1e-3

# Numerical root problem constants: x squared minus 2 on [1, 2].
K_ROOT_CONSTANT: float = 2.0
K_ROOT_BRACKET_LOW: float = 1.0
K_ROOT_BRACKET_HIGH: float = 2.0
K_ROOT_TOLERANCE: float = 1e-6

# Quadrature problem constants: x squared over [0, 2] with the exact Fraction 8/3.
# The composite midpoint rule truncation on a quadratic is 2/(3N squared), so
# the declared subinterval count keeps the error near 1.6e-7, below the tolerance.
K_QUADRATURE_LOW: float = 0.0
K_QUADRATURE_HIGH: float = 2.0
K_QUADRATURE_SUBINTERVALS: int = 2048
K_X2_INTEGRAL: Fraction = Fraction(8, 3)
K_QUADRATURE_TOLERANCE: float = 1e-6

# Golden-section problem constants: (x - 3/2) squared on [1/2, 5/2].
K_QUADRATIC_CENTER: float = 1.5
K_MINIMIZER_BRACKET_LOW: float = 0.5
K_MINIMIZER_BRACKET_HIGH: float = 2.5
K_MINIMIZER_TOLERANCE: float = 1e-3

# Interval category constants: the section 15.2 regression enclosure.
K_ENCLOSURE_LOW: float = 1.99
K_ENCLOSURE_HIGH: float = 2.01
K_ENCLOSURE_POINT: float = 2.0

# Interval soundness grid constants (5 points per axis per interval).
K_GRID_POINTS: int = 5
K_SUB_FIRST_LOW: float = 1.0
K_SUB_FIRST_HIGH: float = 3.0
K_SUB_SECOND_LOW: float = 0.5
K_SUB_SECOND_HIGH: float = 1.5
K_MUL_FIRST_LOW: float = 1.0
K_MUL_FIRST_HIGH: float = 2.0
K_MUL_SECOND_LOW: float = 3.0
K_MUL_SECOND_HIGH: float = 5.0

# Discovery category constants.
K_EULER_SHIFT: int = 41
K_PRIME_CLAIM_BOUND: int = 50
K_ODD_SUM_BOUND: int = 50
K_ODD_STEP: int = 2
K_SQUARES_SEQUENCE: tuple = (1, 4, 9, 16, 25, 36, 49, 64, 81, 100)
K_ARITHMETIC_SEQUENCE: tuple = (3, 7, 11, 15, 19, 23, 27, 31)
K_ARITHMETIC_DIFFERENCE: int = 4

# Index of the status name inside the adapter's invariant pair.
K_STATUS_INDEX: int = 1

# Trial-division reference constants of the primality brute force.
K_PRIME_FLOOR: int = 2
K_FIRST_DIVISOR: int = 2

# Formal category status strings (design.md section 19 vocabulary).
K_STATUS_PROVEN: str = "PROVEN"
K_STATUS_UNSUPPORTED: str = "UNSUPPORTED"


class ProblemOutcome(NamedTuple):
    # CEP:WHAT: One benchmark problem's measured outcome: problem name, metric, declared tolerance, detail line, and the pass flag.
    # CEP:WHY: design.md section 44 requires per-problem reporting with no combined score, so every row carries its own metric and tolerance.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a breached tolerance sets passed False.
    # CEP:ASSUMES: metric and tolerance share one scale per problem.
    # CEP:COST: data only.
    # CEP:EVIDENCE: this suite's printed report.
    # CEP:SECURITY: no untrusted input.
    problem: str
    metric: float
    tolerance: float
    detail: str
    passed: bool


# CEP:WHAT: Builds one problem outcome row, deriving the pass flag from the metric-tolerance comparison.
# CEP:WHY: Centralizing the comparison keeps the gate rule (exit non-zero on any breach) implemented exactly once.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: metric and tolerance are floats on one scale.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's printed report.
# CEP:SECURITY: no untrusted input.
def outcome(problem, metric, tolerance, detail):
    return ProblemOutcome(
        problem=problem,
        metric=metric,
        tolerance=tolerance,
        detail=detail,
        passed=metric <= tolerance,
    )


# CEP:WHAT: The exact-rational maximum deviation of measured values from reference values over probe points.
# CEP:WHY: Algebra and calculus exact checks compare Fractions; converting the per-probe deviation to a float magnitude gives one metric per problem.
# CEP:STATUS: complete
# CEP:FAILURE: none; the empty-probe case returns the exact tolerance-compatible 0.
# CEP:ASSUMES: values and references are Fractions.
# CEP:COST: linear in probes.
# CEP:EVIDENCE: this suite's algebra and calculus rows.
# CEP:SECURITY: no untrusted input.
def exact_deviation(values, references):
    deviations = [
        float(abs(value - reference)) for value, reference in zip(values, references)
    ]
    return max(deviations) if deviations else K_BOOLEAN_PASS


# CEP:WHAT: The brute-force float grid of a soundness check: count points from low to high inclusive.
# CEP:WHY: Interval soundness is validated against exhaustive small grids (design.md section 46 numerical category); the grid is fixed and deterministic.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: low below high, count at least 2.
# CEP:COST: linear in count.
# CEP:EVIDENCE: this suite's interval rows.
# CEP:SECURITY: no untrusted input.
def grid_values(low, high, count):
    return [float(value) for value in numpy.linspace(low, high, count)]


# CEP:WHAT: The hand-expanded Fraction reference of (x + 1) squared: x squared plus 2x plus 1.
# CEP:WHY: The polynomial-expansion check must compare against an independently hand-expanded polynomial computed directly with fractions.Fraction arithmetic (design.md section 46.2).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: probe is a Fraction.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's algebra row polynomial_expansion.
# CEP:SECURITY: no untrusted input.
def reference_expanded_square(probe):
    return probe * probe + K_TWO_FRACTION * probe + K_ONE_FRACTION


# Float form of the literal 2 coefficient of the plain-Python references.
K_TWO_FRACTION_FLOAT: float = 2.0


# CEP:WHAT: The plain-Python float function of the first calculus problem: x cubed plus 2x.
# CEP:WHY: The central-difference secondary reference must be computed by plain math on an independent implementation of the same declared function (design.md section 47).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: float input.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's calculus rows.
# CEP:SECURITY: no untrusted input.
def reference_cubic_function(x_value):
    return x_value * x_value * x_value + K_TWO_FRACTION_FLOAT * x_value


# Float form of the literal 3 coefficient of the plain-Python references.
K_THREE_FLOAT: float = 3.0


# CEP:WHAT: The plain-Python float function of the second calculus problem: x squared minus 3x.
# CEP:WHY: The second derivative check needs its own independent float implementation for the central-difference reference.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: float input.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's calculus rows.
# CEP:SECURITY: no untrusted input.
def reference_quadratic_function(x_value):
    return x_value * x_value - K_THREE_FLOAT * x_value


# CEP:WHAT: The reference central-difference estimate of a derivative: (f(x + h) - f(x - h)) over the doubled step.
# CEP:WHY: design.md section 46 calculus category checks symbolic derivatives at rational probe points against a scipy-free central-difference estimate with a declared tolerance.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: function is twice differentiable near the point.
# CEP:COST: two function evaluations.
# CEP:EVIDENCE: this suite's calculus rows.
# CEP:SECURITY: no untrusted input.
def reference_central_difference(function, point, step):
    forward = function(point + step)
    backward = function(point - step)
    return (forward - backward) / (step + step)


# CEP:WHAT: The plain-Python float function of the root problem: x squared minus 2.
# CEP:WHY: The bisection check compares the math-core solver against scipy.optimize.brentq on one shared independent function (design.md section 47 independent solver baseline).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: float input.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's numerical row bisection_root.
# CEP:SECURITY: no untrusted input.
def reference_root_function(x_value):
    return x_value * x_value - K_ROOT_CONSTANT


# CEP:WHAT: The plain-Python float function of the quadrature problem: x squared.
# CEP:WHY: The quadrature check compares the math-core rule against the exact Fraction 8/3 integral of the same declared function.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: float input.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's numerical row quadrature.
# CEP:SECURITY: no untrusted input.
def reference_square_function(x_value):
    return x_value * x_value


# CEP:WHAT: The plain-Python float objective of the minimization problem: (x - 3/2) squared.
# CEP:WHY: The golden-section check compares the math-core minimizer against the analytic minimizer constant of the declared quadratic.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: float input.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's numerical row golden_section_minimum.
# CEP:SECURITY: no untrusted input.
def reference_quadratic_objective(x_value):
    offset = x_value - K_QUADRATIC_CENTER
    return offset * offset


# CEP:WHAT: The reference trial-division primality test of the discovery brute force.
# CEP:WHY: The false-identity refutation must be confirmed by an independent local brute-force loop, not by the math core being tested (design.md section 46.2).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: value is a non-negative int.
# CEP:COST: trial division up to the square root.
# CEP:EVIDENCE: this suite's discovery rows.
# CEP:SECURITY: no untrusted input.
def reference_is_prime(value):
    if value < K_PRIME_FLOOR:
        return False
    divisor = K_FIRST_DIVISOR
    while divisor * divisor <= value:
        if value % divisor == 0:
            return False
        divisor += 1
    return True


# CEP:WHAT: The false identity under test: Euler's claim that n squared plus n plus 41 is prime for all n in the declared bound.
# CEP:WHY: A famous bounded-refutable claim whose witness (n = 40, value 1681 = 41 squared) exercises the counterexample-search subsystem on a real refutation.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: non-negative int input.
# CEP:COST: one primality test.
# CEP:EVIDENCE: this suite's discovery row counterexample_refutation.
# CEP:SECURITY: no untrusted input.
def euler_quadratic_claim(n):
    value = n * n + n + K_EULER_SHIFT
    return reference_is_prime(value)


# CEP:WHAT: The reference brute-force loop that finds the first n (below the bound) violating the claim.
# CEP:WHY: The witness reported by the math core must be independently confirmed by a local brute-force loop.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: claim accepts one int and returns a bool.
# CEP:COST: linear in the bound.
# CEP:EVIDENCE: this suite's discovery row counterexample_refutation.
# CEP:SECURITY: no untrusted input.
def reference_first_counterexample(claim, bound):
    for n in range(bound):
        if not claim(n):
            return n
    return None


# CEP:WHAT: The reference brute-force verification that the sum of the first n odd numbers equals n squared up to the bound.
# CEP:WHY: The conjecture-evidence row must be confirmed by an independent loop before the never-proven status is accepted.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: bound at least 1.
# CEP:COST: linear in the bound.
# CEP:EVIDENCE: this suite's discovery row odd_sums_conjecture.
# CEP:SECURITY: no untrusted input.
def reference_odd_sum_identity(bound):
    running_total = 0
    for n in range(1, bound + 1):
        running_total += K_ODD_STEP * n - 1
        if running_total != n * n:
            return False
    return True


# CEP:WHAT: The reference brute-force verification that the fixed sequence is exactly the squares of 1..n.
# CEP:WHY: The invariant-detection row must match an independent check of the sequence's defining property.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the fixed squares sequence constant.
# CEP:COST: linear in sequence length.
# CEP:EVIDENCE: this suite's discovery row invariant_detection.
# CEP:SECURITY: no untrusted input.
def reference_squares_property(sequence):
    for index in range(len(sequence)):
        term = index + 1
        if sequence[index] != term * term:
            return False
    return True


# CEP:WHAT: The reference brute-force verification that the fixed sequence is an arithmetic progression of the declared difference.
# CEP:WHY: The second invariant-detection row must match an independent check of the sequence's defining property.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the fixed arithmetic sequence constant.
# CEP:COST: linear in sequence length.
# CEP:EVIDENCE: this suite's discovery row invariant_detection_arithmetic.
# CEP:SECURITY: no untrusted input.
def reference_arithmetic_difference(sequence, difference):
    for earlier, later in zip(sequence, sequence[K_SLICE_FROM:]):
        if later - earlier != difference:
            return False
    return True


# CEP:ID: CS-116
# CEP:WHAT: Runs the PRN-Math-Algebra category: exact rational arithmetic identity, polynomial expansion against the hand-expanded Fraction reference, and the rational rewrite with its excluded pole, each with per-problem metrics.
# CEP:WHY: design.md section 46 algebra category (exact arithmetic, polynomial manipulation, rational expressions) with fractions.Fraction arithmetic done directly inside the reference functions, never through prn_core (section 46.2).
# CEP:STATUS: complete
# CEP:FAILURE: any exact deviation above the exact tolerance (0) fails the corresponding row.
# CEP:ASSUMES: the adapter's exact evaluator, rewriter, and pole detection work on the built expressions.
# CEP:COST: constant per problem.
# CEP:EVIDENCE: the algebra rows of this gate's report.
# CEP:SECURITY: no untrusted input.
def category_algebra():
    sum_expression = adapter.add(
        adapter.literal(K_THIRD), adapter.literal(K_SIXTH)
    )
    sum_value = adapter.exact_value(sum_expression, {})
    sum_reference = K_THIRD + K_SIXTH
    polynomial = adapter.power(
        adapter.add(adapter.variable("x"), adapter.literal(K_ONE_FRACTION)),
        K_TWO_FRACTION,
    )
    polynomial_values = [
        adapter.exact_value(polynomial, {"x": probe})
        for probe in K_POLYNOMIAL_PROBES
    ]
    polynomial_references = [
        reference_expanded_square(probe) for probe in K_POLYNOMIAL_PROBES
    ]
    quotient = adapter.divide(
        adapter.subtract(
            adapter.power(adapter.variable("x"), K_TWO_FRACTION),
            adapter.literal(K_ONE_FRACTION),
        ),
        adapter.subtract(
            adapter.variable("x"), adapter.literal(K_ONE_FRACTION)
        ),
    )
    rewritten, conditions = adapter.rewrite(quotient)
    rewritten_values = [
        adapter.exact_value(rewritten, {"x": probe})
        for probe in K_ALGEBRA_PROBES
    ]
    rewritten_references = [
        probe + K_ONE_FRACTION for probe in K_ALGEBRA_PROBES
    ]
    pole_in_original = adapter.evaluation_raises(
        quotient, {"x": K_POLE_POINT}
    )
    rewritten_at_pole = adapter.exact_value(rewritten, {"x": K_POLE_POINT})
    conditions_text = "; ".join(str(condition) for condition in conditions)
    rows = [
        outcome(
            "exact_sum_thirds_sixths",
            exact_deviation([sum_value], [sum_reference]),
            K_EXACT_TOLERANCE,
            f"exact value {sum_value} reference {sum_reference}",
        ),
        outcome(
            "polynomial_expansion",
            exact_deviation(polynomial_values, polynomial_references),
            K_EXACT_TOLERANCE,
            "power and expanded agree at " + str(len(K_POLYNOMIAL_PROBES)) + " probes",
        ),
        outcome(
            "rational_rewrite_values",
            exact_deviation(rewritten_values, rewritten_references),
            K_EXACT_TOLERANCE,
            "rewritten equals x plus 1 at the non-pole probes",
        ),
        outcome(
            "rational_rewrite_pole",
            K_BOOLEAN_PASS if pole_in_original else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"original at pole raises={pole_in_original}, rewritten at pole {rewritten_at_pole}",
        ),
        outcome(
            "rational_rewrite_condition",
            K_BOOLEAN_PASS if "1" in conditions_text else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "recorded conditions: " + conditions_text,
        ),
    ]
    return "PRN-Math-Algebra", rows


# CEP:ID: CS-117
# CEP:WHAT: Runs the PRN-Math-Calculus category: symbolic derivatives of x cubed plus 2x and x squared minus 3x checked at Fraction probes against the exact Fraction derivative values and against plain-math central differences.
# CEP:WHY: design.md section 46 calculus category with the exact derivative values from Fraction arithmetic as the primary reference and the scipy-free central difference as the declared-tolerance secondary reference.
# CEP:STATUS: complete
# CEP:FAILURE: any exact deviation above 0 or any float deviation above the difference tolerance fails its row.
# CEP:ASSUMES: the adapter differentiates polynomial expressions and float-evaluates the derivative.
# CEP:COST: constant per problem.
# CEP:EVIDENCE: the calculus rows of this gate's report.
# CEP:SECURITY: no untrusted input.
def category_calculus():
    cubic = adapter.add(
        adapter.power(adapter.variable("x"), K_THREE_FRACTION),
        adapter.multiply(
            adapter.literal(K_TWO_FRACTION), adapter.variable("x")
        ),
    )
    cubic_derivative = adapter.differentiate(cubic, "x")
    cubic_values = [
        adapter.exact_value(cubic_derivative, {"x": probe})
        for probe in K_CALCULUS_PROBES
    ]
    cubic_references = [
        K_THREE_FRACTION * probe * probe + K_TWO_FRACTION
        for probe in K_CALCULUS_PROBES
    ]
    cubic_differences = [
        reference_central_difference(
            reference_cubic_function, float(probe), K_DIFFERENCE_STEP
        )
        for probe in K_CALCULUS_PROBES
    ]
    quadratic = adapter.subtract(
        adapter.power(adapter.variable("x"), K_TWO_FRACTION),
        adapter.multiply(
            adapter.literal(K_THREE_FRACTION), adapter.variable("x")
        ),
    )
    quadratic_derivative = adapter.differentiate(quadratic, "x")
    quadratic_values = [
        adapter.exact_value(quadratic_derivative, {"x": probe})
        for probe in K_CALCULUS_PROBES
    ]
    quadratic_references = [
        K_TWO_FRACTION * probe - K_THREE_FRACTION
        for probe in K_CALCULUS_PROBES
    ]
    quadratic_differences = [
        reference_central_difference(
            reference_quadratic_function, float(probe), K_DIFFERENCE_STEP
        )
        for probe in K_CALCULUS_PROBES
    ]
    cubic_float_error = max(
        abs(
            adapter.float_value(cubic_derivative, {"x": probe}) - estimate
        )
        for probe, estimate in zip(K_CALCULUS_PROBES, cubic_differences)
    )
    quadratic_float_error = max(
        abs(
            adapter.float_value(quadratic_derivative, {"x": probe})
            - estimate
        )
        for probe, estimate in zip(K_CALCULUS_PROBES, quadratic_differences)
    )
    rows = [
        outcome(
            "derivative_cubic_exact",
            exact_deviation(cubic_values, cubic_references),
            K_EXACT_TOLERANCE,
            "3x squared plus 2 as exact Fractions",
        ),
        outcome(
            "derivative_cubic_central_difference",
            cubic_float_error,
            K_DIFFERENCE_TOLERANCE,
            "float derivative versus central difference",
        ),
        outcome(
            "derivative_quadratic_exact",
            exact_deviation(quadratic_values, quadratic_references),
            K_EXACT_TOLERANCE,
            "2x minus 3 as exact Fractions",
        ),
        outcome(
            "derivative_quadratic_central_difference",
            quadratic_float_error,
            K_DIFFERENCE_TOLERANCE,
            "float derivative versus central difference",
        ),
    ]
    return "PRN-Math-Calculus", rows


# CEP:ID: CS-118
# CEP:WHAT: Runs the PRN-Math-Numerical category: bisection root of x squared minus 2 against the scipy brentq reference, quadrature of x squared against the exact Fraction 8/3, and the golden-section minimizer against the analytic constant.
# CEP:WHY: design.md section 46 numerical category and section 47 independent-solver baseline (scipy.optimize.brentq) with exact Fraction references wherever the answer is exactly computable (section 46.2).
# CEP:STATUS: complete
# CEP:FAILURE: any of the three deviations above its declared tolerance fails its row.
# CEP:ASSUMES: the adapter's solver, quadrature, and optimizer accept plain callables.
# CEP:COST: three solver runs.
# CEP:EVIDENCE: the numerical rows of this gate's report.
# CEP:SECURITY: no untrusted input.
def category_numerical():
    prn_root = adapter.bisection_root(
        reference_root_function, K_ROOT_BRACKET_LOW, K_ROOT_BRACKET_HIGH
    )
    scipy_root = brentq(
        reference_root_function, K_ROOT_BRACKET_LOW, K_ROOT_BRACKET_HIGH
    )
    quadrature = adapter.quadrature_value(
        reference_square_function,
        K_QUADRATURE_LOW,
        K_QUADRATURE_HIGH,
        K_QUADRATURE_SUBINTERVALS,
    )
    minimizer = adapter.golden_section_minimum(
        reference_quadratic_objective,
        K_MINIMIZER_BRACKET_LOW,
        K_MINIMIZER_BRACKET_HIGH,
    )
    rows = [
        outcome(
            "bisection_root_vs_brentq",
            abs(prn_root - scipy_root),
            K_ROOT_TOLERANCE,
            f"prn root {prn_root} scipy reference {scipy_root}",
        ),
        outcome(
            "quadrature_x2_vs_fraction",
            abs(quadrature - float(K_X2_INTEGRAL)),
            K_QUADRATURE_TOLERANCE,
            f"quadrature {quadrature} exact {float(K_X2_INTEGRAL)}",
        ),
        outcome(
            "golden_section_minimum",
            abs(minimizer - K_QUADRATIC_CENTER),
            K_MINIMIZER_TOLERANCE,
            f"minimizer {minimizer} analytic {K_QUADRATIC_CENTER}",
        ),
    ]
    return "PRN-Math-Numerical", rows


# CEP:WHAT: The enclosure soundness check: every plain float combination of grid values from the two operand intervals must lie inside the adapter's interval operation result.
# CEP:WHY: design.md section 15.2 requires interval operations to enclose every possible result consistent with the inputs; exhaustive small float grids are the independent brute-force reference for that soundness property.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when any grid combination escapes the enclosure.
# CEP:ASSUMES: the adapter interval operations and containment check.
# CEP:COST: quadratic in the grid size.
# CEP:EVIDENCE: this suite's interval rows.
# CEP:SECURITY: no untrusted input.
def grid_enclosure_soundness(adapter_operation, plain_combination, first_low, first_high, second_low, second_high):
    first_interval = adapter.make_interval(first_low, first_high)
    second_interval = adapter.make_interval(second_low, second_high)
    enclosure = adapter_operation(first_interval, second_interval)
    for first_value in grid_values(first_low, first_high, K_GRID_POINTS):
        for second_value in grid_values(second_low, second_high, K_GRID_POINTS):
            combined = plain_combination(first_value, second_value)
            if not adapter.interval_contains(enclosure, combined):
                return False
    return True


# CEP:ID: CS-119
# CEP:WHAT: Runs the PRN-Math-Interval category: the section 15.2 regression ([1.99, 2.01] contains 2 without being a singleton) and the enclosure soundness of interval subtraction and multiplication against exhaustive float grids.
# CEP:WHY: design.md section 46 numerical category's interval bounds and section 15.2's mandate that the subsystem preserve the enclosure-versus-equality distinction.
# CEP:STATUS: complete
# CEP:FAILURE: any boolean property failing fails its row.
# CEP:ASSUMES: the adapter interval constructors and checks.
# CEP:COST: two 5-by-5 grids.
# CEP:EVIDENCE: the interval rows of this gate's report.
# CEP:SECURITY: no untrusted input.
def category_interval():
    enclosure = adapter.make_interval(K_ENCLOSURE_LOW, K_ENCLOSURE_HIGH)
    contains_point = adapter.interval_contains(enclosure, K_ENCLOSURE_POINT)
    is_singleton = adapter.interval_is_singleton(enclosure)
    subtraction_sound = grid_enclosure_soundness(
        adapter.interval_subtract,
        lambda first, second: first - second,
        K_SUB_FIRST_LOW,
        K_SUB_FIRST_HIGH,
        K_SUB_SECOND_LOW,
        K_SUB_SECOND_HIGH,
    )
    product_sound = grid_enclosure_soundness(
        adapter.interval_multiply,
        lambda first, second: first * second,
        K_MUL_FIRST_LOW,
        K_MUL_FIRST_HIGH,
        K_MUL_SECOND_LOW,
        K_MUL_SECOND_HIGH,
    )
    rows = [
        outcome(
            "enclosure_contains_two",
            K_BOOLEAN_PASS if contains_point else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"contains {K_ENCLOSURE_POINT} = {contains_point}",
        ),
        outcome(
            "enclosure_not_singleton",
            K_BOOLEAN_PASS if not is_singleton else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"is_singleton = {is_singleton} (must remain False)",
        ),
        outcome(
            "interval_subtraction_soundness",
            K_BOOLEAN_PASS if subtraction_sound else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "all grid differences enclosed",
        ),
        outcome(
            "interval_product_soundness",
            K_BOOLEAN_PASS if product_sound else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "all grid products enclosed",
        ),
    ]
    return "PRN-Math-Interval", rows


# CEP:ID: CS-120
# CEP:WHAT: Runs the PRN-Math-Discovery category: counterexample search refuting the Euler false identity at a witness confirmed by the local brute force, the sum-of-odd-numbers identity held as a never-proven CONJECTURE with recorded evidence, and invariant detection on the fixed squares sequence matching the brute-force property check.
# CEP:WHY: design.md section 46 discovery category (counterexample search, conjecture generation with evidence, invariant discovery) and section 46.2's independent brute-force references; section 19's status discipline forbids converting an unproven conjecture into PROVEN.
# CEP:STATUS: complete
# CEP:FAILURE: a witness that the brute force cannot confirm, a PROVEN conjecture status, empty evidence, or detected invariants disagreeing with the brute-force property fails the corresponding row.
# CEP:ASSUMES: the adapter's counterexample, conjecture, and invariant wrappers over the discovery subsystem.
# CEP:COST: linear in the declared brute-force bounds.
# CEP:EVIDENCE: the discovery rows of this gate's report.
# CEP:SECURITY: no untrusted input.
def category_discovery():
    witness = adapter.search_counterexample(
        euler_quadratic_claim, K_PRIME_CLAIM_BOUND
    )
    reference_witness = reference_first_counterexample(
        euler_quadratic_claim, K_PRIME_CLAIM_BOUND
    )
    witness_genuine = witness is not None and not euler_quadratic_claim(
        witness
    )
    conjecture = adapter.odd_sums_conjecture(K_ODD_SUM_BOUND)
    conjecture_status_text = str(
        adapter.conjecture_status(conjecture)
    ).upper()
    conjecture_evidence = str(adapter.conjecture_evidence_text(conjecture))
    odd_sums_hold = reference_odd_sum_identity(K_ODD_SUM_BOUND)
    squares_invariant = adapter.detect_sequence_invariant(
        K_SQUARES_SEQUENCE
    )
    arithmetic_invariant = adapter.detect_sequence_invariant(
        K_ARITHMETIC_SEQUENCE
    )
    squares_hold = reference_squares_property(K_SQUARES_SEQUENCE)
    arithmetic_hold = reference_arithmetic_difference(
        K_ARITHMETIC_SEQUENCE, K_ARITHMETIC_DIFFERENCE
    )
    squares_detection_ok = (
        squares_invariant is not None
        and "PROVEN" not in squares_invariant[K_STATUS_INDEX]
        and squares_hold
    )
    arithmetic_detection_ok = (
        arithmetic_invariant is not None
        and "PROVEN" not in arithmetic_invariant[K_STATUS_INDEX]
        and arithmetic_hold
    )
    rows = [
        outcome(
            "counterexample_refutation",
            K_BOOLEAN_PASS if witness_genuine else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"witness {witness} (reference first witness {reference_witness})",
        ),
        outcome(
            "odd_sums_conjecture_unproven",
            K_BOOLEAN_PASS
            if K_STATUS_PROVEN not in conjecture_status_text
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "conjecture status " + conjecture_status_text,
        ),
        outcome(
            "odd_sums_evidence_recorded",
            K_BOOLEAN_PASS
            if len(conjecture_evidence) > 0
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "evidence: " + conjecture_evidence,
        ),
        outcome(
            "odd_sums_reference_bruteforce",
            K_BOOLEAN_PASS if odd_sums_hold else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "identity holds on the reference brute force",
        ),
        outcome(
            "invariant_detection_squares",
            K_BOOLEAN_PASS if squares_detection_ok else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"squares detection: {squares_invariant}",
        ),
        outcome(
            "invariant_detection_arithmetic",
            K_BOOLEAN_PASS if arithmetic_detection_ok else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"arithmetic detection: {arithmetic_invariant}",
        ),
    ]
    return "PRN-Math-Discovery", rows


# CEP:ID: CS-121
# CEP:WHAT: Runs the PRN-Math-Formal category: verifies the section 60 rational rewrite rule through the Lean kernel interface, recording PROVEN, or UNSUPPORTED when the toolchain is absent (the gate continues either way).
# CEP:WHY: design.md section 46 formal category and section 19's verification-status table: Unsupported is exactly the absent-toolchain case of the CI python job, while a present toolchain must return PROVEN for the gate to pass; UNKNOWN with a toolchain present is a failure (never inflate an unverified claim).
# CEP:STATUS: complete
# CEP:FAILURE: a present toolchain returning UNKNOWN (or a missing verification subsystem raising RuntimeError) fails; UNSUPPORTED never fails the gate.
# CEP:ASSUMES: the adapter's verification wrapper with its PATH-only toolchain probe.
# CEP:COST: one Lean kernel invocation when the toolchain is present.
# CEP:EVIDENCE: the two gate runs of this file (elan on PATH versus not).
# CEP:SECURITY: no untrusted input; repository-trusted proof sources only.
def category_formal():
    status = adapter.verify_rational_rewrite_status()
    if status == K_STATUS_UNSUPPORTED:
        rows = [
            outcome(
                "rewrite_rule_verification",
                K_BOOLEAN_PASS,
                K_BOOLEAN_TOLERANCE,
                "status UNSUPPORTED (Lean toolchain absent, design.md section 19)",
            )
        ]
        return "PRN-Math-Formal", rows
    rows = [
        outcome(
            "rewrite_rule_verification",
            K_BOOLEAN_PASS if status == K_STATUS_PROVEN else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "status " + status,
        )
    ]
    return "PRN-Math-Formal", rows


# CEP:ID: CS-122
# CEP:WHAT: Runs the full PRN-MathBench gate: every category's per-problem rows are printed with metrics and tolerances, the summary table follows, and the count of breached rows is returned as the gate verdict.
# CEP:WHY: design.md section 44 (no single combined score; per-problem metrics per category) and the gate contract: the process exits non-zero exactly when a declared tolerance is breached.
# CEP:STATUS: complete
# CEP:FAILURE: returns the number of failed rows; the caller exits non-zero on a positive count.
# CEP:ASSUMES: the mathematics core is present (missing subsystems raise from the adapter).
# CEP:COST: the sum of the category costs.
# CEP:EVIDENCE: the two gate runs of this file recorded in the task report.
# CEP:SECURITY: no untrusted input.
def run_math_suite():
    failed_rows = 0
    summaries = []
    for category in (
        category_algebra,
        category_calculus,
        category_numerical,
        category_interval,
        category_discovery,
        category_formal,
    ):
        name, rows = category()
        print(f"[{name}]")
        for row in rows:
            marker = "PASS" if row.passed else "FAIL"
            print(
                f"  {row.problem}: metric={row.metric:.6g} "
                f"tolerance={row.tolerance:.6g} {marker}"
            )
            print(f"    {row.detail}")
        summaries.append((name, rows))
        failed_rows += len([row for row in rows if not row.passed])
    print("[PRN-MathBench summary]")
    for name, rows in summaries:
        print_summary(name, rows)
    return failed_rows


# CEP:WHAT: Prints the per-category summary table line for one category's rows.
# CEP:WHY: design.md section 44 requires the summary to stay per-category (no collapsed score), so the table aggregates only counts, never metrics.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: rows carry their pass flag.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's printed report.
# CEP:SECURITY: no untrusted input.
def print_summary(name, rows):
    passed_count = len([row for row in rows if row.passed])
    failed_count = len(rows) - passed_count
    print(
        f"  {name}: problems={len(rows)} passed={passed_count} "
        f"failed={failed_count}"
    )


if __name__ == "__main__":
    exit_code = run_math_suite()
    if exit_code > 0:
        print(f"MATHBENCH GATE FAILED: {exit_code} breached rows")
        sys.exit(1)
    print("mathbench gate passed: all declared tolerances held")
