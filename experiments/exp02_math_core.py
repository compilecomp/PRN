# CEP:FILE: experiments/exp02_math_core.py
# CEP:WHAT: The design.md section 60 mathematical-core milestone experiment: the four initial mathematical regression problems (exact rational arithmetic, the sqrt(x squared) normalization with its assumption-aware form, the rational rewrite with its recorded pole condition, and the symbolic plus numerical differentiation) run end to end through the mathematics core behind the benchmark adapter.
# CEP:WHY: design.md section 60 defines these four problems as the regression anchors of the mathematical subsystem (the analogue of the section 16 chain for the probabilistic core, exercised by experiments/exp01_regression_chain.py); each problem is printed with its expression, method, result, and conditions, and the process exits non-zero on any mismatch with the design's declared values; the same expression is evaluated through multiple backends where practical per the section 60 mandate.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any problem deviates from the design's declared values; a missing mathematics subsystem raises a RuntimeError from the adapter naming the module.
# CEP:ASSUMES: the prn_core.mathematics core is present and reached only through benchmarks/math_suite_adapter.py; exact Fraction references as declared in section 60.
# CEP:COST: constant-time reference arithmetic per problem.
# CEP:EVIDENCE: the gate run of this file recorded in the task report.
# CEP:SECURITY: no untrusted input; deterministic.

"""Experiment 02: the design.md section 60 mathematical regression problems."""

import sys
from fractions import Fraction

from benchmarks import math_suite_adapter as adapter

# Fixture constants (named per the CEP&CC magic-number ban).
# Exact tolerance of the symbolic checks (Fraction equality is exact).
K_EXACT_TOLERANCE: Fraction = Fraction(0)

# Central-difference step and tolerance of the numerical differentiation check.
K_DIFFERENCE_STEP: float = 1e-4
K_DIFFERENCE_TOLERANCE: float = 1e-3

# The design.md section 60 declared exact values.
K_THIRD: Fraction = Fraction(1, 3)
K_SIXTH: Fraction = Fraction(1, 6)
K_HALF: Fraction = Fraction(1, 2)
K_ONE_FRACTION: Fraction = Fraction(1)
K_TWO_FRACTION: Fraction = Fraction(2)
K_THREE_FRACTION: Fraction = Fraction(3)

# Probe points of the rational and derivative problems (the pole 1 excluded).
K_PROBES: tuple = (Fraction(1, 2), Fraction(2), Fraction(5, 3))

# Probe points of the sqrt normalization problem (positive and negative).
K_SQRT_PROBES: tuple = (Fraction(1, 2), Fraction(2), Fraction(-3, 2))

# Non-negative probe points of the assumption-aware form (design.md section 60:
# x >= 0 implies sqrt(x squared) = x).
K_NONNEG_PROBES: tuple = (Fraction(1, 2), Fraction(2), Fraction(3))

# The printed label of the assumption-aware simplification (the adapter passes
# the core's Nonneg condition object itself).
K_NONNEG_ASSUMPTION: str = "x >= 0"

# The excluded pole point of the rational rewrite.
K_POLE_POINT: Fraction = Fraction(1)

# Count returned by a problem when every check held.
K_PROBLEM_PASS_COUNT: int = 0

# Count returned by a problem when any check failed.
K_PROBLEM_FAIL_COUNT: int = 1


# CEP:ID: CS-123
# CEP:WHAT: Problem 1: the exact rational arithmetic identity 1/3 + 1/6 = 1/2 evaluated symbolically through the math core.
# CEP:WHY: design.md section 60's first regression problem ("Use exact arithmetic") anchors the exact-arithmetic path; the declared expected value is the Fraction 1/2.
# CEP:STATUS: complete
# CEP:FAILURE: returns 1 when the evaluated value deviates from the declared 1/2 by more than the exact tolerance.
# CEP:ASSUMES: the adapter's literal and exact evaluation path.
# CEP:COST: constant.
# CEP:EVIDENCE: the gate run of this file.
# CEP:SECURITY: no untrusted input.
def problem_one_exact_arithmetic():
    expression = adapter.add(
        adapter.literal(K_THIRD), adapter.literal(K_SIXTH)
    )
    value = adapter.exact_value(expression, {})
    deviation = abs(value - K_HALF)
    passed = deviation <= K_EXACT_TOLERANCE
    print("problem 1: exact arithmetic (design.md section 60)")
    print(f"  expression: {adapter.describe(expression)}")
    print("  method: exact symbolic (Fraction arithmetic through the math core)")
    print(f"  result: {value}")
    print("  conditions: none")
    print(f"  expected: {K_HALF}")
    print(f"  status: {'PASS' if passed else 'FAIL'} (deviation {float(deviation)})")
    return K_PROBLEM_PASS_COUNT if passed else K_PROBLEM_FAIL_COUNT


# CEP:ID: CS-124
# CEP:WHAT: Problem 2: the sqrt(x squared) = abs(x) normalization checked at positive and negative Fraction probes, plus the assumption-aware form x >= 0 implies sqrt(x squared) = x checked at non-negative probes.
# CEP:WHY: design.md section 60's second regression problem ("Use assumption-aware simplification"): the normalization must hold without assumptions, and the stronger form must hold under the recorded x >= 0 assumption.
# CEP:STATUS: complete
# CEP:FAILURE: returns 1 when the normalized or the assumption-aware value deviates from abs(probe) or probe respectively.
# CEP:ASSUMES: the adapter's rewrite with and without the assumption argument.
# CEP:COST: linear in the probes.
# CEP:EVIDENCE: the gate run of this file.
# CEP:SECURITY: no untrusted input.
def problem_two_sqrt_normalization():
    expression = adapter.sqrt_term(
        adapter.power(adapter.variable("x"), K_TWO_FRACTION)
    )
    rewritten, conditions = adapter.rewrite(expression)
    normalization_deviations = [
        abs(adapter.exact_value(rewritten, {"x": probe}) - abs(probe))
        for probe in K_SQRT_PROBES
    ]
    normalization_ok = all(
        deviation <= K_EXACT_TOLERANCE
        for deviation in normalization_deviations
    )
    assumption = adapter.nonneg_assumption(adapter.variable("x"))
    assumed, assumed_conditions = adapter.rewrite(expression, (assumption,))
    assumption_deviations = [
        abs(adapter.exact_value(assumed, {"x": probe}) - probe)
        for probe in K_NONNEG_PROBES
    ]
    assumption_ok = all(
        deviation <= K_EXACT_TOLERANCE
        for deviation in assumption_deviations
    )
    passed = normalization_ok and assumption_ok
    print("problem 2: sqrt(x squared) normalization (design.md section 60)")
    print(f"  expression: {adapter.describe(expression)}")
    print("  method: exact symbolic (assumption-aware rewrite)")
    print(f"  normalized form: {adapter.describe(rewritten)}")
    print(f"  normalized conditions: {'; '.join(str(c) for c in conditions)}")
    print(f"  assumption-aware form: {adapter.describe(assumed)}")
    print(
        "  assumption-aware conditions: "
        + K_NONNEG_ASSUMPTION
        + "; "
        + "; ".join(str(c) for c in assumed_conditions)
    )
    print(f"  status: {'PASS' if passed else 'FAIL'} (normalization at {len(K_SQRT_PROBES)} probes, assumption form at {len(K_NONNEG_PROBES)} probes)")
    return K_PROBLEM_PASS_COUNT if passed else K_PROBLEM_FAIL_COUNT


# CEP:ID: CS-125
# CEP:WHAT: Problem 3: the domain-preserving rewrite (x squared minus 1) over (x minus 1) = x + 1 with the x != 1 condition recorded, evaluated at Fraction probe points and at the excluded pole.
# CEP:WHY: design.md section 60's third regression problem ("Test domain preservation ... with the condition x != 1"): the rewritten form must agree with x + 1 at the probes, the original must fail exactly at the pole, and the condition must be recorded with the rewrite.
# CEP:STATUS: complete
# CEP:FAILURE: returns 1 when the rewritten values deviate, the pole does not raise, or the condition text does not mention the excluded point 1.
# CEP:ASSUMES: the adapter's divide, rewrite, and pole detection.
# CEP:COST: linear in the probes.
# CEP:EVIDENCE: the gate run of this file.
# CEP:SECURITY: no untrusted input.
def problem_three_rational_rewrite():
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
    deviations = [
        abs(adapter.exact_value(rewritten, {"x": probe}) - (probe + K_ONE_FRACTION))
        for probe in K_PROBES
    ]
    values_ok = all(deviation <= K_EXACT_TOLERANCE for deviation in deviations)
    pole_raises = adapter.evaluation_raises(quotient, {"x": K_POLE_POINT})
    conditions_text = "; ".join(str(condition) for condition in conditions)
    condition_ok = "1" in conditions_text
    passed = values_ok and pole_raises and condition_ok
    print("problem 3: domain-preserving rewrite (design.md section 60)")
    print(f"  expression: {adapter.describe(quotient)}")
    print("  method: exact symbolic (rewrite with recorded preconditions)")
    print(f"  rewritten form: {adapter.describe(rewritten)}")
    print(f"  conditions: {conditions_text}")
    print(f"  pole check: original at x = 1 raises = {pole_raises}")
    print(f"  status: {'PASS' if passed else 'FAIL'} (values ok {values_ok}, condition ok {condition_ok})")
    return K_PROBLEM_PASS_COUNT if passed else K_PROBLEM_FAIL_COUNT


# CEP:ID: CS-126
# CEP:WHAT: Problem 4: the symbolic derivative d/dx(x cubed plus 2x) = 3x squared plus 2 checked exactly at Fraction probes and numerically against a plain-math central difference.
# CEP:WHY: design.md section 60's fourth regression problem ("Test symbolic differentiation ... Test numerical approximation separately from exact symbolic computation"): the same derivative expression is evaluated through the exact backend and the float backend against two independent references.
# CEP:STATUS: complete
# CEP:FAILURE: returns 1 when the exact or the float deviation exceeds its declared tolerance.
# CEP:ASSUMES: the adapter's differentiation and both evaluation backends.
# CEP:COST: linear in the probes.
# CEP:EVIDENCE: the gate run of this file.
# CEP:SECURITY: no untrusted input.
def problem_four_derivative():
    expression = adapter.add(
        adapter.power(adapter.variable("x"), K_THREE_FRACTION),
        adapter.multiply(
            adapter.literal(K_TWO_FRACTION), adapter.variable("x")
        ),
    )
    derivative = adapter.differentiate(expression, "x")
    exact_deviations = [
        abs(
            adapter.exact_value(derivative, {"x": probe})
            - (K_THREE_FRACTION * probe * probe + K_TWO_FRACTION)
        )
        for probe in K_PROBES
    ]
    exact_ok = all(
        deviation <= K_EXACT_TOLERANCE for deviation in exact_deviations
    )
    reference_values = [
        reference_cubic_value(float(probe)) for probe in K_PROBES
    ]
    float_deviations = [
        abs(
            adapter.float_value(derivative, {"x": probe})
            - reference_central_difference(
                reference_cubic_value, float(probe), K_DIFFERENCE_STEP
            )
        )
        for probe in K_PROBES
    ]
    float_ok = all(
        deviation <= K_DIFFERENCE_TOLERANCE
        for deviation in float_deviations
    )
    passed = exact_ok and float_ok
    print("problem 4: symbolic and numerical differentiation (design.md section 60)")
    print(f"  expression: {adapter.describe(expression)}")
    print("  method: exact symbolic primary, numerical (central difference) secondary")
    print(f"  derivative: {adapter.describe(derivative)}")
    print("  expected: 3x squared plus 2")
    print(f"  status: {'PASS' if passed else 'FAIL'} (exact ok {exact_ok}, numerical ok {float_ok})")
    return K_PROBLEM_PASS_COUNT if passed else K_PROBLEM_FAIL_COUNT


# CEP:WHAT: The plain-Python float function x cubed plus 2x of the numerical reference.
# CEP:WHY: The central-difference reference must be an independent plain-math implementation (design.md section 46.2), not the math core under test.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: float input.
# CEP:COST: constant.
# CEP:EVIDENCE: the problem 4 row of this experiment.
# CEP:SECURITY: no untrusted input.
def reference_cubic_value(x_value):
    return x_value * x_value * x_value + K_TWO_FLOAT * x_value


# Float form of the literal 2 coefficient of the numerical reference.
K_TWO_FLOAT: float = 2.0


# CEP:WHAT: The plain-math central-difference estimate of the derivative of a function at a point.
# CEP:WHY: design.md section 60 requires numerical approximation to be tested separately from the exact symbolic computation; the central difference is the scipy-free secondary reference.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: twice-differentiable function near the point.
# CEP:COST: two function evaluations.
# CEP:EVIDENCE: the problem 4 row of this experiment.
# CEP:SECURITY: no untrusted input.
def reference_central_difference(function, point, step):
    forward = function(point + step)
    backward = function(point - step)
    return (forward - backward) / (step + step)


# CEP:ID: CS-127
# CEP:WHAT: Runs the four section 60 regression problems and returns the total failure count of the experiment.
# CEP:WHY: design.md section 60's milestone requires all four problems to pass end to end in one deterministic run whose artifact is printed (section 49 experiment records).
# CEP:STATUS: complete
# CEP:FAILURE: returns a positive count when any problem failed; the caller exits non-zero.
# CEP:ASSUMES: the mathematics core is present.
# CEP:COST: the sum of the four problem costs.
# CEP:EVIDENCE: the gate run of this file.
# CEP:SECURITY: no untrusted input.
def run_experiment():
    failures = 0
    failures += problem_one_exact_arithmetic()
    failures += problem_two_sqrt_normalization()
    failures += problem_three_rational_rewrite()
    failures += problem_four_derivative()
    print(
        f"experiment 02: {failures} failed problems of "
        f"{K_PROBLEM_COUNT}"
    )
    return failures


# The number of section 60 regression problems in this experiment.
K_PROBLEM_COUNT: int = 4


if __name__ == "__main__":
    failed_count = run_experiment()
    if failed_count > 0:
        print(f"EXPERIMENT 02 FAILED: {failed_count} problem(s) mismatched")
        sys.exit(1)
    print("experiment 02 passed: all design.md section 60 values reproduced")
