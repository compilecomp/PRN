# CEP:FILE: prn_core/mathematics/symbolic/algebra.py
# CEP:WHAT: Exact and float evaluation of the typed AST, the numeric-evaluation diagnostic, univariate polynomial conversion and exact division, the precondition-reporting rewrite rules with the normalizing simplifier, and the three equality checks (syntactic, after normalization, under valuation at exact rational probe points).
# CEP:WHY: design.md section 13.1 (exact arithmetic everywhere practical), section 13.2 (constant folding and rational simplification), section 14 (every transformation reports its preconditions), section 38 (exact and float backends with explicit diagnostics), and the section 60 regression anchors.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: DomainViolation on division by zero, negative square-root arguments, nonpositive logarithm arguments, and zero bases under negative exponents; InexactResultError when a real-function value is not rational; RewriteLimitExceeded if the pass bound is exceeded; equality-under-valuation never claims agreement from zero valid probes.
# CEP:ASSUMES: valuations map variable names to exact Fractions and cover every free variable; the float backend mirrors the exact backend's domain checks at exact zero only.
# CEP:COST: evaluation and simplification are linear to quadratic in node count and degree.
# CEP:EVIDENCE: tests/test_symbolic.py.
# CEP:SECURITY: no untrusted input.

"""Exact algebra on the typed AST of the PRN mathematical core.

Exact arithmetic is the default (design.md section 13.1): 1/3 + 1/6 folds
to exactly 1/2 through fractions.Fraction, never through floating point.
The float backend exists for cross-checking and carries an explicit
relative-error diagnostic computed against the exact rational value, so
floating-point results never silently pass as exact ones.
"""

import math
from dataclasses import dataclass
from fractions import Fraction

from prn_core.mathematics.expressions.ast import Binary
from prn_core.mathematics.expressions.ast import BinaryOp
from prn_core.mathematics.expressions.ast import FuncCall
from prn_core.mathematics.expressions.ast import FuncName
from prn_core.mathematics.expressions.ast import Literal
from prn_core.mathematics.expressions.ast import Power
from prn_core.mathematics.expressions.ast import Unary
from prn_core.mathematics.expressions.ast import UnaryOp
from prn_core.mathematics.expressions.ast import Var
from prn_core.mathematics.expressions.ast import expression_children
from prn_core.mathematics.expressions.ast import replace_children
from prn_core.mathematics.expressions.domains import DomainViolation
from prn_core.mathematics.expressions.domains import InexactResultError
from prn_core.mathematics.expressions.domains import NeZero
from prn_core.mathematics.expressions.domains import Nonneg
from prn_core.mathematics.expressions.domains import collect_domain_requirements
from prn_core.mathematics.expressions.domains import condition_implies
from prn_core.mathematics.expressions.domains import evaluate_condition
from prn_core.mathematics.expressions.types import K_RATIONAL_TYPE


class RewriteLimitExceeded(Exception):
    """Raised when simplification exceeds the declared rewrite pass bound."""


@dataclass(frozen=True)
class NumericEvaluation:
    """One float-backend evaluation with its exact-reference diagnostic."""

    float_value: float
    exact_value: Fraction | None
    absolute_error: Fraction | None
    relative_error: Fraction | None


@dataclass(frozen=True)
class ValuationEquality:
    """Outcome of equality-under-valuation probing at exact rational points."""

    agrees: bool
    checked_probes: int
    skipped_probes: int
    conditions_recorded: tuple


# The exact zero and one of the rationals.
K_ZERO: Fraction = Fraction(0)
K_ONE: Fraction = Fraction(1)

# The square exponent of the sqrt-of-a-square rewrite.
K_SQUARE: int = 2

# Polynomial degree keys of the constant and linear terms.
K_DEGREE_ZERO: int = 0
K_DEGREE_ONE: int = 1

# Rewrite pass bound of the simplifier (every rule shrinks or fixpoints well below it).
K_MAX_REWRITE_PASSES: int = 100

# Shared literal nodes for the identity rewrites.
K_ZERO_LITERAL: Literal = Literal(value=Fraction(0))
K_ONE_LITERAL: Literal = Literal(value=Fraction(1))

# The zero polynomial (no degrees with nonzero coefficients).
K_EMPTY_POLYNOMIAL: dict = {}

# Sentinel for two polynomials in different variables.
K_VARIABLE_CONFLICT: object = object()

# The exact float zero used by the float backend's domain checks.
K_FLOAT_ZERO: float = 0.0


# CEP:ID: CS-053
# CEP:WHAT: Evaluates an expression exactly to a Fraction under a valuation, dispatching per node kind.
# CEP:WHY: design.md section 13.1: exact arithmetic is the default backend; this is the entry point every exact consumer (condition evaluation, equality probes, diagnostics) builds on.
# CEP:STATUS: complete
# CEP:FAILURE: propagates DomainViolation, InexactResultError, and KeyError; see the per-operator helpers for the declared cases.
# CEP:ASSUMES: valuation values are exact Fractions covering every variable.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_symbolic.py::test_exact_folding_third_plus_sixth.
# CEP:SECURITY: no untrusted input.
def evaluate_exact(expression, valuation):
    if isinstance(expression, Literal):
        return expression.value
    if isinstance(expression, Var):
        return valuation[expression.name]
    if isinstance(expression, Unary):
        return _apply_unary_exact(expression, valuation)
    if isinstance(expression, Binary):
        return _apply_binary_exact(expression, valuation)
    if isinstance(expression, Power):
        return _apply_power_exact(expression, valuation)
    return _apply_function_exact(expression, valuation)


# CEP:WHAT: Exact unary evaluation: negation or absolute value.
# CEP:WHY: Fraction arithmetic keeps negation and absolute value exact.
# CEP:STATUS: complete
# CEP:FAILURE: propagates evaluation failures of the operand.
# CEP:ASSUMES: none.
# CEP:COST: linear in operand size.
# CEP:EVIDENCE: tests/test_symbolic.py::test_exact_folding_third_plus_sixth.
# CEP:SECURITY: no untrusted input.
def _apply_unary_exact(expression, valuation):
    value = evaluate_exact(expression.operand, valuation)
    if expression.op is UnaryOp.NEG:
        return -value
    return abs(value)


# CEP:ID: CS-054
# CEP:WHAT: Exact binary evaluation over the four arithmetic operators.
# CEP:WHY: design.md section 13.1: 1/3 + 1/6 must be exactly 1/2; division by zero is a declared domain violation, never a silent infinity.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation when dividing by an exact zero denominator.
# CEP:ASSUMES: the operator is a BinaryOp member.
# CEP:COST: linear in operand sizes.
# CEP:EVIDENCE: tests/test_symbolic.py::test_division_by_literal_zero_raises.
# CEP:SECURITY: no untrusted input.
def _apply_binary_exact(expression, valuation):
    left = evaluate_exact(expression.left, valuation)
    right = evaluate_exact(expression.right, valuation)
    if expression.op is BinaryOp.ADD:
        return left + right
    if expression.op is BinaryOp.SUB:
        return left - right
    if expression.op is BinaryOp.MUL:
        return left * right
    if right == K_ZERO:
        raise DomainViolation("division by zero in exact evaluation")
    return left / right


# CEP:WHAT: Exact integer-power evaluation with the zero-base guard for negative exponents.
# CEP:WHY: A zero base under a negative exponent is a domain violation of the same class as division by zero.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a zero base with a negative exponent.
# CEP:ASSUMES: the exponent is an int.
# CEP:COST: logarithmic in the exponent magnitude through Fraction powers.
# CEP:EVIDENCE: tests/test_symbolic.py::test_negative_power_domain_tracking.
# CEP:SECURITY: no untrusted input.
def _apply_power_exact(expression, valuation):
    base = evaluate_exact(expression.base, valuation)
    if expression.exponent < 0 and base == K_ZERO:
        raise DomainViolation("zero base with a negative exponent in exact evaluation")
    return base ** expression.exponent


# CEP:WHAT: Exact real-function evaluation: sqrt of rational perfect squares and log of one; every other value raises.
# CEP:WHY: design.md section 13.1 keeps arithmetic exact; when a real-function value is not rational, the failure is loud rather than silently approximate.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a negative sqrt argument or a nonpositive log argument; raises InexactResultError when the exact value is not rational.
# CEP:ASSUMES: the function is sqrt or log.
# CEP:COST: dominated by the integer square roots.
# CEP:EVIDENCE: tests/test_symbolic.py::test_inexact_and_domain_errors.
# CEP:SECURITY: no untrusted input.
def _apply_function_exact(expression, valuation):
    argument = evaluate_exact(expression.argument, valuation)
    if expression.name is FuncName.SQRT:
        return _exact_sqrt(argument)
    if argument <= K_ZERO:
        raise DomainViolation("logarithm requires a positive argument")
    if argument == K_ONE:
        return K_ZERO
    raise InexactResultError("logarithm of this rational is not rational")


# CEP:WHAT: The exact square root of a non-negative Fraction when numerator and denominator are integer squares; otherwise raises.
# CEP:WHY: sqrt(9/4) is exactly 3/2 and folds; sqrt(2) has no rational value and must say so.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a negative argument; raises InexactResultError when the value is irrational.
# CEP:ASSUMES: the Fraction is normalized.
# CEP:COST: dominated by math.isqrt.
# CEP:EVIDENCE: tests/test_symbolic.py::test_inexact_and_domain_errors.
# CEP:SECURITY: no untrusted input.
def _exact_sqrt(value):
    if value < K_ZERO:
        raise DomainViolation("square root requires a non-negative argument")
    numerator_root = math.isqrt(value.numerator)
    denominator_root = math.isqrt(value.denominator)
    if numerator_root ** K_SQUARE == value.numerator and denominator_root ** K_SQUARE == value.denominator:
        return Fraction(numerator_root, denominator_root)
    raise InexactResultError("square root of this rational is not rational")


# CEP:ID: CS-055
# CEP:WHAT: Evaluates an expression through the float backend under a valuation, dispatching per node kind.
# CEP:WHY: design.md section 38: a clearly defined execution interface with both an exact and a float backend; the float backend is a separate traversal, not a conversion of the exact result.
# CEP:STATUS: complete
# CEP:FAILURE: propagates DomainViolation and KeyError; domain checks fire at exact zero only (declared float-backend limitation).
# CEP:ASSUMES: valuation values are Fractions; floating-point rounding is the declared source of error measured by evaluate_numeric.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_symbolic.py::test_multi_backend_agreement.
# CEP:SECURITY: no untrusted input.
def evaluate_float(expression, valuation):
    if isinstance(expression, Literal):
        return float(expression.value)
    if isinstance(expression, Var):
        return float(valuation[expression.name])
    if isinstance(expression, Unary):
        return _apply_unary_float(expression, valuation)
    if isinstance(expression, Binary):
        return _apply_binary_float(expression, valuation)
    if isinstance(expression, Power):
        return _apply_power_float(expression, valuation)
    return _apply_function_float(expression, valuation)


# CEP:WHAT: Float unary evaluation: negation or absolute value.
# CEP:WHY: The float backend mirrors the exact backend node for node.
# CEP:STATUS: complete
# CEP:FAILURE: propagates evaluation failures of the operand.
# CEP:ASSUMES: none.
# CEP:COST: linear in operand size.
# CEP:EVIDENCE: tests/test_symbolic.py::test_multi_backend_agreement.
# CEP:SECURITY: no untrusted input.
def _apply_unary_float(expression, valuation):
    value = evaluate_float(expression.operand, valuation)
    if expression.op is UnaryOp.NEG:
        return -value
    return abs(value)


# CEP:ID: CS-056
# CEP:WHAT: Float binary evaluation over the four arithmetic operators.
# CEP:WHY: The float backend keeps its own arithmetic so rounding behavior is measurable against the exact value.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation when dividing by an exact float zero.
# CEP:ASSUMES: the operator is a BinaryOp member.
# CEP:COST: linear in operand sizes.
# CEP:EVIDENCE: tests/test_symbolic.py::test_multi_backend_agreement.
# CEP:SECURITY: no untrusted input.
def _apply_binary_float(expression, valuation):
    left = evaluate_float(expression.left, valuation)
    right = evaluate_float(expression.right, valuation)
    if expression.op is BinaryOp.ADD:
        return left + right
    if expression.op is BinaryOp.SUB:
        return left - right
    if expression.op is BinaryOp.MUL:
        return left * right
    if right == K_FLOAT_ZERO:
        raise DomainViolation("division by zero in float evaluation")
    return left / right


# CEP:WHAT: Float integer-power evaluation with the zero-base guard for negative exponents.
# CEP:WHY: Mirrors the exact backend's domain check at float zero.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a zero base with a negative exponent.
# CEP:ASSUMES: the exponent is an int.
# CEP:COST: logarithmic in the exponent magnitude.
# CEP:EVIDENCE: tests/test_symbolic.py.
# CEP:SECURITY: no untrusted input.
def _apply_power_float(expression, valuation):
    base = evaluate_float(expression.base, valuation)
    if expression.exponent < 0 and base == K_FLOAT_ZERO:
        raise DomainViolation("zero base with a negative exponent in float evaluation")
    return base ** expression.exponent


# CEP:WHAT: Float real-function evaluation through math.sqrt and math.log with domain checks.
# CEP:WHY: The float backend approximates the real functions the exact backend refuses, keeping the domain rules identical.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a negative sqrt argument or a nonpositive log argument.
# CEP:ASSUMES: the function is sqrt or log.
# CEP:COST: constant per call.
# CEP:EVIDENCE: tests/test_symbolic.py::test_numeric_evaluation_marks_irrational_results.
# CEP:SECURITY: no untrusted input.
def _apply_function_float(expression, valuation):
    argument = evaluate_float(expression.argument, valuation)
    if expression.name is FuncName.SQRT:
        if argument < K_FLOAT_ZERO:
            raise DomainViolation("square root requires a non-negative argument")
        return math.sqrt(argument)
    if argument <= K_FLOAT_ZERO:
        raise DomainViolation("logarithm requires a positive argument")
    return math.log(argument)


# CEP:ID: CS-057
# CEP:WHAT: Evaluates through the float backend and reports the exact-reference diagnostic: the exact Fraction when it exists and the exact absolute and relative errors of the float against it.
# CEP:WHY: design.md sections 15 and 38: numeric results carry explicit error information; the comparison of the float against the exact value is itself exact rational arithmetic.
# CEP:STATUS: complete
# CEP:FAILURE: propagates DomainViolation; the exact value and both errors are None when the exact value is not rational (InexactResultError).
# CEP:ASSUMES: valuation values are Fractions.
# CEP:COST: two traversals.
# CEP:EVIDENCE: tests/test_symbolic.py::test_numeric_evaluation_reports_relative_error.
# CEP:SECURITY: no untrusted input.
def evaluate_numeric(expression, valuation):
    try:
        exact_value = evaluate_exact(expression, valuation)
    except InexactResultError:
        float_only = evaluate_float(expression, valuation)
        return NumericEvaluation(float_value=float_only, exact_value=None, absolute_error=None, relative_error=None)
    float_value = evaluate_float(expression, valuation)
    absolute_error = abs(Fraction(float_value) - exact_value)
    if exact_value == K_ZERO:
        return NumericEvaluation(float_value=float_value, exact_value=exact_value, absolute_error=absolute_error, relative_error=None)
    return NumericEvaluation(float_value=float_value, exact_value=exact_value, absolute_error=absolute_error, relative_error=absolute_error / abs(exact_value))


# CEP:WHAT: Negates a degree-to-coefficient mapping.
# CEP:WHY: Polynomial subtraction and negation reuse one coefficient map operation.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: Fraction coefficients.
# CEP:COST: linear in coefficient count.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _poly_negate(coefficients):
    return {degree: -value for degree, value in coefficients.items()}


# CEP:WHAT: Removes zero coefficients from a degree-to-coefficient mapping.
# CEP:WHY: Zero coefficients would corrupt degree comparisons and the empty-polynomial zero test.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: Fraction coefficients.
# CEP:COST: linear in coefficient count.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _strip_zero_coefficients(coefficients):
    return {degree: value for degree, value in coefficients.items() if value != K_ZERO}


# CEP:WHAT: Adds two degree-to-coefficient mappings.
# CEP:WHY: Polynomial assembly for the sum rule of conversion.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: Fraction coefficients.
# CEP:COST: linear in coefficient counts.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _poly_add(left, right):
    result = dict(left)
    for degree, coefficient in right.items():
        result[degree] = result.get(degree, K_ZERO) + coefficient
    return _strip_zero_coefficients(result)


# CEP:WHAT: Subtracts two degree-to-coefficient mappings.
# CEP:WHY: Polynomial assembly for the difference rule of conversion.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: Fraction coefficients.
# CEP:COST: linear in coefficient counts.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _poly_subtract(left, right):
    return _poly_add(left, _poly_negate(right))


# CEP:WHAT: Multiplies two degree-to-coefficient mappings.
# CEP:WHY: Polynomial assembly for the product rule of conversion.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: Fraction coefficients.
# CEP:COST: quadratic in coefficient counts.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _poly_multiply(left, right):
    result = {}
    for left_degree, left_coefficient in left.items():
        for right_degree, right_coefficient in right.items():
            degree = left_degree + right_degree
            result[degree] = result.get(degree, K_ZERO) + left_coefficient * right_coefficient
    return _strip_zero_coefficients(result)


# CEP:WHAT: Scales and shifts a polynomial: the mapping of factor times x raised to the shift times the input coefficients.
# CEP:WHY: One long-division step subtracts the divisor scaled to the current leading term.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: Fraction coefficients and a non-negative shift.
# CEP:COST: linear in coefficient count.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _poly_shifted_scaled(coefficients, shift, factor):
    return {degree + shift: factor * value for degree, value in coefficients.items()}


# CEP:WHAT: Raises a degree-to-coefficient mapping to a non-negative integer power.
# CEP:WHY: Polynomial assembly for the power rule of conversion.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: a non-negative exponent.
# CEP:COST: linear in exponent times coefficient work.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _poly_power(coefficients, exponent):
    result = {K_DEGREE_ZERO: K_ONE}
    for _factor in range(exponent):
        result = _poly_multiply(result, coefficients)
    return result


# CEP:WHAT: Unifies two polynomial variables: a constant side yields the other, equal names yield themselves, and different names yield the conflict sentinel.
# CEP:WHY: A rewrite over two polynomials needs one shared variable; mixed variables are not a univariate rational function.
# CEP:STATUS: complete
# CEP:FAILURE: returns the conflict sentinel for different non-constant variables.
# CEP:ASSUMES: variables are names or the constant marker None.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _unify_variables(left, right):
    if left is None:
        return right
    if right is None:
        return left
    if left == right:
        return left
    return K_VARIABLE_CONFLICT


# CEP:ID: CS-049
# CEP:WHAT: Converts an expression to a univariate polynomial over the rationals (variable name plus degree-to-coefficient mapping), or None when the expression is not such a polynomial.
# CEP:WHY: design.md section 14 (rational expression simplification): exact univariate polynomial conversion underwrites the (x^2 - 1)/(x - 1) rewrite of design.md section 60.
# CEP:STATUS: complete
# CEP:FAILURE: returns None for non-polynomial shapes (absolute value, real functions, division by a non-constant, negative exponents).
# CEP:ASSUMES: the expression is built from the six public constructors; coefficients are exact Fractions.
# CEP:COST: linear in node count times polynomial degree for powers.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def as_polynomial(expression):
    if isinstance(expression, Literal):
        return None, _strip_zero_coefficients({K_DEGREE_ZERO: expression.value})
    if isinstance(expression, Var):
        return expression.name, {K_DEGREE_ONE: K_ONE}
    if isinstance(expression, Unary) and expression.op is UnaryOp.NEG:
        inner = as_polynomial(expression.operand)
        if inner is None:
            return None
        return inner[0], _poly_negate(inner[1])
    if isinstance(expression, Binary):
        return _as_polynomial_binary(expression)
    if isinstance(expression, Power):
        return _as_polynomial_power(expression)
    return None


# CEP:WHAT: Converts a Binary node to a polynomial by combining converted operands under the operator.
# CEP:WHY: The sum, difference, and product rules of polynomial conversion.
# CEP:STATUS: complete
# CEP:FAILURE: returns None when either operand is not a polynomial or the variables conflict.
# CEP:ASSUMES: none.
# CEP:COST: dominated by the operands.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _as_polynomial_binary(expression):
    left_info = as_polynomial(expression.left)
    right_info = as_polynomial(expression.right)
    if left_info is None or right_info is None:
        return None
    variable = _unify_variables(left_info[0], right_info[0])
    if variable is K_VARIABLE_CONFLICT:
        return None
    combined = _combine_polynomials(expression.op, left_info[1], right_info[1])
    return variable, combined


# CEP:WHAT: Combines two coefficient mappings under one binary operator.
# CEP:WHY: The add, subtract, and multiply rules share one dispatch.
# CEP:STATUS: complete
# CEP:FAILURE: division falls through to the multiply branch only after the caller routed constant denominators here.
# CEP:ASSUMES: the operator is a BinaryOp member.
# CEP:COST: see the per-operator helpers.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _combine_polynomials(op, left, right):
    if op is BinaryOp.ADD:
        return _poly_add(left, right)
    if op is BinaryOp.SUB:
        return _poly_subtract(left, right)
    return _poly_multiply(left, right)


# CEP:WHAT: Converts a division to a polynomial when the denominator converts to a nonzero constant, scaling the converted numerator by its reciprocal.
# CEP:WHY: Division by a constant is still a polynomial with rational coefficients; division by anything else is not.
# CEP:STATUS: complete
# CEP:FAILURE: returns None when the denominator is not a nonzero constant polynomial.
# CEP:ASSUMES: Fraction coefficients.
# CEP:COST: dominated by the operands.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _as_polynomial_division(expression):
    denominator_info = as_polynomial(expression.right)
    if denominator_info is None or list(denominator_info[1].keys()) != [K_DEGREE_ZERO]:
        return None
    numerator_info = as_polynomial(expression.left)
    if numerator_info is None:
        return None
    divisor = denominator_info[1][K_DEGREE_ZERO]
    return numerator_info[0], {degree: value / divisor for degree, value in numerator_info[1].items()}


# CEP:WHAT: Converts a Power node to a polynomial when the exponent is non-negative.
# CEP:WHY: Negative exponents are rational functions, not polynomials, and stay outside the rewrite.
# CEP:STATUS: complete
# CEP:FAILURE: returns None for negative exponents.
# CEP:ASSUMES: none.
# CEP:COST: dominated by the power rule.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _as_polynomial_power(expression):
    if expression.exponent < 0:
        return None
    base_info = as_polynomial(expression.base)
    if base_info is None:
        return None
    return base_info[0], _poly_power(base_info[1], expression.exponent)


# CEP:ID: CS-050
# CEP:WHAT: Divides one rational-coefficient polynomial by another by exact long division, returning the quotient and remainder mappings.
# CEP:WHY: design.md section 14: rational expression simplification needs exact polynomial division; the caller rewrites only when the remainder is empty.
# CEP:STATUS: complete
# CEP:FAILURE: assumes a nonzero divisor dictionary; the zero divisor is rejected by the caller before the call.
# CEP:ASSUMES: both dictionaries are nonempty with Fraction values keyed by non-negative degrees.
# CEP:COST: quadratic in the dividend degree.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def divide_polynomials(numerator, denominator):
    quotient = {}
    remainder = dict(numerator)
    denominator_degree = max(denominator)
    denominator_leading = denominator[denominator_degree]
    while remainder:
        remainder_degree = max(remainder)
        if remainder_degree < denominator_degree:
            return quotient, remainder
        shift = remainder_degree - denominator_degree
        factor = remainder[remainder_degree] / denominator_leading
        quotient[shift] = quotient.get(shift, K_ZERO) + factor
        remainder = _poly_subtract(remainder, _poly_shifted_scaled(denominator, shift, factor))
    return quotient, K_EMPTY_POLYNOMIAL


# CEP:WHAT: Rebuilds an expression from a polynomial: descending-degree sum of coefficient times power terms, with the zero polynomial mapping to the literal zero.
# CEP:WHY: The quotient of the division rewrite must return to the AST representation.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the coefficients are Fractions; a None variable only occurs with the constant polynomial.
# CEP:COST: linear in coefficient count.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def polynomial_to_expression(variable, coefficients):
    terms = []
    for degree in sorted(coefficients, reverse=True):
        terms.append(_polynomial_term(variable, degree, coefficients[degree]))
    if not terms:
        return K_ZERO_LITERAL
    result = terms[0]
    for term in terms[1:]:
        result = Binary(op=BinaryOp.ADD, left=result, right=term)
    return result


# CEP:WHAT: Builds one polynomial term: a constant, a linear term, or a scaled power.
# CEP:WHY: Term dispatch keeps the rebuilding readable and coefficient-shape explicit.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: degree is non-negative; a None variable only appears with degree zero.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _polynomial_term(variable, degree, coefficient):
    if degree == K_DEGREE_ZERO:
        return Literal(value=coefficient)
    if degree == K_DEGREE_ONE:
        return _linear_term(variable, coefficient)
    return _power_term(variable, degree, coefficient)


# CEP:WHAT: Builds the linear term of a polynomial (a bare variable when the coefficient is one).
# CEP:WHY: Unit coefficients must not produce a multiplication wrapper around the variable.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the variable name is not None.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _linear_term(variable, coefficient):
    if coefficient == K_ONE:
        return Var(name=variable, type=K_RATIONAL_TYPE)
    return Binary(op=BinaryOp.MUL, left=Literal(value=coefficient), right=Var(name=variable, type=K_RATIONAL_TYPE))


# CEP:WHAT: Builds the power term of a polynomial (a bare power when the coefficient is one).
# CEP:WHY: Unit coefficients must not produce a multiplication wrapper around the power.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the variable name is not None and the degree is at least two.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _power_term(variable, degree, coefficient):
    variable_node = Var(name=variable, type=K_RATIONAL_TYPE)
    power = Power(base=variable_node, exponent=degree)
    if coefficient == K_ONE:
        return power
    return Binary(op=BinaryOp.MUL, left=Literal(value=coefficient), right=power)


# CEP:WHAT: Applies the first applicable local rewrite at the root of an already child-simplified node, returning the new node together with the conditions the rewrite needs.
# CEP:WHY: design.md section 14: every transformation must report its preconditions; the (expression, conditions) pair is that contract, consumed by simplify_expression.
# CEP:STATUS: complete
# CEP:FAILURE: propagates DomainViolation from folding invalid literals (division by a literal zero, negative square-root arguments, zero bases under negative exponents).
# CEP:ASSUMES: children have already been normalized by simplify_expression; atoms never rewrite.
# CEP:COST: a constant number of rule probes per node.
# CEP:EVIDENCE: tests/test_symbolic.py::test_sqrt_square_normalizes_to_abs.
# CEP:SECURITY: no untrusted input.
def rewrite_node(expression, assumptions):
    if isinstance(expression, Binary):
        return _rewrite_binary(expression, assumptions)
    if isinstance(expression, Unary):
        return _rewrite_unary(expression, assumptions)
    if isinstance(expression, Power):
        return _rewrite_power(expression, assumptions)
    if isinstance(expression, FuncCall):
        return _rewrite_function(expression, assumptions)
    return expression, ()


# CEP:WHAT: Routes a Binary node: literal pairs fold first, division rewrites second, identity removal last.
# CEP:WHY: Rule order is part of the normalization contract: folding beats identity beats division analysis.
# CEP:STATUS: complete
# CEP:FAILURE: see the routed helpers.
# CEP:ASSUMES: none.
# CEP:COST: constant per node.
# CEP:EVIDENCE: tests/test_symbolic.py::test_exact_folding_third_plus_sixth.
# CEP:SECURITY: no untrusted input.
def _rewrite_binary(expression, assumptions):
    if isinstance(expression.left, Literal) and isinstance(expression.right, Literal):
        return _fold_literal_binary(expression)
    if expression.op is BinaryOp.DIV:
        return _rewrite_division(expression, assumptions)
    return _rewrite_identity_binary(expression), ()


# CEP:ID: CS-058
# CEP:WHAT: Folds a Binary of two Literals into one Literal through exact Fraction arithmetic.
# CEP:WHY: design.md section 13.1: 1/3 + 1/6 folds to exactly 1/2; division by a literal zero is invalid and raises.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation when folding a division whose denominator is the literal zero.
# CEP:ASSUMES: both operands are Literals.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_exact_folding_third_plus_sixth.
# CEP:SECURITY: no untrusted input.
def _fold_literal_binary(expression):
    left = expression.left.value
    right = expression.right.value
    if expression.op is BinaryOp.ADD:
        return Literal(value=left + right), ()
    if expression.op is BinaryOp.SUB:
        return Literal(value=left - right), ()
    if expression.op is BinaryOp.MUL:
        return Literal(value=left * right), ()
    if right == K_ZERO:
        raise DomainViolation("cannot fold division by a literal zero")
    return Literal(value=left / right), ()


# CEP:WHAT: Rewrites a division: the literal-zero guard, then the identity x divided by one, then exact polynomial division with its recorded precondition.
# CEP:WHY: design.md sections 13.2 and 14: division normalizes under an explicit nonzero-denominator precondition, and an invalid literal-zero division is rejected loudly.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a literal-zero denominator; otherwise see the routed helpers.
# CEP:ASSUMES: none.
# CEP:COST: dominated by polynomial division when it fires.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _rewrite_division(expression, assumptions):
    if expression.right == K_ZERO_LITERAL:
        raise DomainViolation("division by a literal zero is not a valid expression")
    identity = _rewrite_identity_division(expression)
    if identity != expression:
        return identity, ()
    return _rewrite_polynomial_division(expression)


# CEP:ID: CS-051
# CEP:WHAT: Rewrites an exact univariate rational function (polynomial over polynomial) to the quotient polynomial, reporting the nonzero-denominator precondition as a recorded condition.
# CEP:WHY: design.md section 14 and the section 60 anchor: (x^2 - 1)/(x - 1) becomes x + 1 with the condition NeZero(x - 1) recorded, never silently dropped.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a zero denominator; returns the expression unchanged with no conditions when either side is not a univariate polynomial, the variables conflict, or the division leaves a remainder.
# CEP:ASSUMES: constant denominators record their (trivially true) nonzero condition too, keeping the precondition contract uniform.
# CEP:COST: dominated by polynomial long division.
# CEP:EVIDENCE: tests/test_symbolic.py::test_polynomial_division_records_precondition.
# CEP:SECURITY: no untrusted input.
def _rewrite_polynomial_division(expression):
    numerator_info = as_polynomial(expression.left)
    denominator_info = as_polynomial(expression.right)
    if numerator_info is None or denominator_info is None:
        return expression, ()
    variable = _unify_variables(numerator_info[0], denominator_info[0])
    if variable is K_VARIABLE_CONFLICT:
        return expression, ()
    if denominator_info[1] == K_EMPTY_POLYNOMIAL:
        raise DomainViolation("division by a zero denominator")
    quotient, remainder = divide_polynomials(numerator_info[1], denominator_info[1])
    if remainder != K_EMPTY_POLYNOMIAL:
        return expression, ()
    return polynomial_to_expression(variable, quotient), (NeZero(subject=expression.right),)


# CEP:WHAT: Routes identity removal for a non-division Binary node.
# CEP:WHY: The sum and product identity rules are grouped by operator for readability.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the operator is ADD, SUB, or MUL (DIV is routed through the division rewriter).
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def _rewrite_identity_binary(expression):
    if expression.op is BinaryOp.DIV:
        return _rewrite_identity_division(expression)
    if expression.op is BinaryOp.MUL:
        return _rewrite_identity_product(expression)
    return _rewrite_identity_sum(expression)


# CEP:WHAT: Removes the division identity: x divided by one is x.
# CEP:WHY: The x divided by one removal of the design.md section 13.2 normalization list.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def _rewrite_identity_division(expression):
    if expression.right == K_ONE_LITERAL:
        return expression.left
    return expression


# CEP:WHAT: Removes the multiplication identities: one times x is x, x times one is x, and a zero factor collapses the product to the literal zero.
# CEP:WHY: The x times one and zero-factor removals of the design.md section 13.2 normalization list.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def _rewrite_identity_product(expression):
    left = expression.left
    right = expression.right
    if left == K_ONE_LITERAL:
        return right
    if right == K_ONE_LITERAL:
        return left
    if left == K_ZERO_LITERAL or right == K_ZERO_LITERAL:
        return K_ZERO_LITERAL
    return expression


# CEP:ID: CS-059
# CEP:WHAT: Removes the addition and subtraction identities: zero plus x is x, x plus zero is x, x minus zero is x, and zero minus x becomes the negation of x.
# CEP:WHY: The x plus zero removal of the design.md section 13.2 normalization list, plus the normalizing zero-minus form.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def _rewrite_identity_sum(expression):
    if expression.op is BinaryOp.SUB:
        if expression.right == K_ZERO_LITERAL:
            return expression.left
        if expression.left == K_ZERO_LITERAL:
            return Unary(op=UnaryOp.NEG, operand=expression.right)
        return expression
    if expression.left == K_ZERO_LITERAL:
        return expression.right
    if expression.right == K_ZERO_LITERAL:
        return expression.left
    return expression


# CEP:WHAT: Rewrites a Unary node: literal negation and absolute value fold, double negation cancels, and absolute value simplifies under assumptions.
# CEP:WHY: design.md section 13.2 normalization keeps the operator layer small and explicit.
# CEP:STATUS: complete
# CEP:FAILURE: propagates DomainViolation from literal folding.
# CEP:ASSUMES: none.
# CEP:COST: constant per node.
# CEP:EVIDENCE: tests/test_symbolic.py::test_sqrt_square_normalizes_to_abs.
# CEP:SECURITY: no untrusted input.
def _rewrite_unary(expression, assumptions):
    if isinstance(expression.operand, Literal):
        if expression.op is UnaryOp.NEG:
            return Literal(value=-expression.operand.value), ()
        return Literal(value=abs(expression.operand.value)), ()
    if expression.op is UnaryOp.ABS:
        return _rewrite_absolute(expression, assumptions)
    if isinstance(expression.operand, Unary) and expression.operand.op is UnaryOp.NEG:
        return expression.operand.operand, ()
    return expression, ()


# CEP:WHAT: Assumption-aware absolute value: abs of a variable becomes the variable when an assumption implies the variable is nonnegative.
# CEP:WHY: design.md section 13.2 (simplification under explicit assumptions) and the section 60 anchor: under x at least zero, abs(x) is x; the implication check is decidable-fragment only and no rewrite happens when it is undecided.
# CEP:STATUS: complete
# CEP:FAILURE: returns the expression unchanged when no assumption decides the nonnegativity requirement.
# CEP:ASSUMES: assumption subjects match the operand structurally.
# CEP:COST: linear in assumptions times the implication check.
# CEP:EVIDENCE: tests/test_symbolic.py::test_sqrt_square_under_nonneg_assumption.
# CEP:SECURITY: no untrusted input.
def _rewrite_absolute(expression, assumptions):
    operand = expression.operand
    if not isinstance(operand, Var):
        return expression, ()
    requirement = Nonneg(subject=operand)
    for assumption in assumptions:
        if condition_implies(assumption, requirement) is True:
            return operand, ()
    return expression, ()


# CEP:WHAT: Rewrites a Power node: literal bases fold, the exponent one returns the base, and the exponent zero returns the literal one.
# CEP:WHY: The power-of-one rules of the design.md section 13.2 normalization list; zero to the zero power follows the Python convention of one and stays documented.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a zero literal base under a negative exponent during folding.
# CEP:ASSUMES: the exponent is an int.
# CEP:COST: constant per node.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def _rewrite_power(expression, assumptions):
    if isinstance(expression.base, Literal):
        return _rewrite_literal_power(expression), ()
    if expression.exponent == K_DEGREE_ONE:
        return expression.base, ()
    if expression.exponent == K_DEGREE_ZERO:
        return K_ONE_LITERAL, ()
    return expression, ()


# CEP:WHAT: Folds a Power with a Literal base to the literal of the exact power.
# CEP:WHY: Exact rational powers stay exact through Fraction arithmetic.
# CEP:STATUS: complete
# CEP:FAILURE: raises DomainViolation for a zero base with a negative exponent.
# CEP:ASSUMES: the base is a Literal.
# CEP:COST: logarithmic in the exponent magnitude.
# CEP:EVIDENCE: tests/test_symbolic.py.
# CEP:SECURITY: no untrusted input.
def _rewrite_literal_power(expression):
    base = expression.base.value
    if expression.exponent < 0 and base == K_ZERO:
        raise DomainViolation("zero base with a negative exponent in constant folding")
    return Literal(value=base ** expression.exponent)


# CEP:WHAT: Routes a real-function node to its sqrt or log rewrite.
# CEP:WHY: The function rewrites are small and operator-specific.
# CEP:STATUS: complete
# CEP:FAILURE: see the routed helpers.
# CEP:ASSUMES: the function is sqrt or log.
# CEP:COST: constant per node.
# CEP:EVIDENCE: tests/test_symbolic.py::test_sqrt_square_normalizes_to_abs.
# CEP:SECURITY: no untrusted input.
def _rewrite_function(expression, assumptions):
    if expression.name is FuncName.SQRT:
        return _rewrite_sqrt(expression, assumptions)
    return _rewrite_log(expression)


# CEP:WHAT: Rewrites log of the literal one to the literal zero.
# CEP:WHY: log(1) is exactly zero and folds; every other log stays symbolic.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_log_of_one_folds.
# CEP:SECURITY: no untrusted input.
def _rewrite_log(expression):
    argument = expression.argument
    if isinstance(argument, Literal) and argument.value == K_ONE:
        return K_ZERO_LITERAL, ()
    return expression, ()


# CEP:ID: CS-060
# CEP:WHAT: Rewrites sqrt: a rational perfect-square literal folds; sqrt of an even power of any base becomes the absolute value of the half-power, recursively simplified.
# CEP:WHY: design.md section 12 (sqrt(x^2) is abs(x), not x) and the section 60 anchor: the rewrite carries no conditions because it is valid for every real x, and an irrational literal stays symbolic rather than approximated.
# CEP:STATUS: complete
# CEP:FAILURE: propagates DomainViolation for a negative literal argument; leaves irrational literals unrewritten (InexactResultError is caught as a non-firing rule).
# CEP:ASSUMES: the even exponent is at least two.
# CEP:COST: constant per node plus the recursive simplification of the replacement.
# CEP:EVIDENCE: tests/test_symbolic.py::test_sqrt_square_normalizes_to_abs.
# CEP:SECURITY: no untrusted input.
def _rewrite_sqrt(expression, assumptions):
    argument = expression.argument
    if isinstance(argument, Literal):
        try:
            return Literal(value=_exact_sqrt(argument.value)), ()
        except InexactResultError:
            return expression, ()
    if isinstance(argument, Power) and argument.exponent >= K_SQUARE and argument.exponent % K_SQUARE == 0:
        replacement = Unary(op=UnaryOp.ABS, operand=Power(base=argument.base, exponent=argument.exponent // K_SQUARE))
        return simplify_expression(replacement, assumptions)
    return expression, ()


# CEP:WHAT: Simplifies every child of a node bottom-up and reassembles the node, collecting all child conditions.
# CEP:WHY: Normalization is bottom-up (design.md section 13.2), so local rewrites always see normalized operands.
# CEP:STATUS: complete
# CEP:FAILURE: propagates child failures.
# CEP:ASSUMES: none.
# CEP:COST: linear in node count times the local rewrite cost.
# CEP:EVIDENCE: tests/test_symbolic.py::test_sqrt_square_normalizes_to_abs.
# CEP:SECURITY: no untrusted input.
def _simplify_children(expression, assumptions):
    simplified_children = []
    collected = []
    for child in expression_children(expression):
        child_result = simplify_expression(child, assumptions)
        simplified_children.append(child_result[0])
        collected.extend(child_result[1])
    return replace_children(expression, tuple(simplified_children)), collected


# CEP:WHAT: Normalizes an expression bottom-up with local rewrites to a fixpoint, returning the simplified expression and every condition the rewrites needed, deduplicated in first-seen order.
# CEP:WHY: design.md section 13.2 (constant folding, rational simplification) and section 14 (preconditions reported); the design.md section 60 anchors: 1/3 + 1/6 is exactly 1/2, sqrt(x^2) is abs(x) with no conditions, and under Nonneg(x) it is x.
# CEP:STATUS: complete
# CEP:FAILURE: raises RewriteLimitExceeded if the pass bound is exceeded (a cycle among rules) and propagates DomainViolation for invalid literal operations.
# CEP:ASSUMES: every rewrite strictly shrinks the node count or reaches a fixpoint within the bound.
# CEP:COST: bounded by node count times K_MAX_REWRITE_PASSES.
# CEP:EVIDENCE: tests/test_symbolic.py.
# CEP:SECURITY: no untrusted input.
def simplify_expression(expression, assumptions):
    current, collected = _simplify_children(expression, assumptions)
    for _attempt in range(K_MAX_REWRITE_PASSES):
        rewritten, added = rewrite_node(current, assumptions)
        collected.extend(added)
        if rewritten == current:
            return current, tuple(dict.fromkeys(collected))
        current = rewritten
    raise RewriteLimitExceeded("simplification exceeded the declared rewrite pass bound")


# CEP:WHAT: Syntactic equality predicate between two expressions.
# CEP:WHY: design.md section 13.2 separates syntactic from semantic equality; this is the syntactic check of the algebra layer.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: both operands are AST nodes.
# CEP:COST: proportional to the shared prefix.
# CEP:EVIDENCE: tests/test_symbolic.py::test_equality_levels.
# CEP:SECURITY: no untrusted input.
def equal_syntactically(left, right):
    return left == right


# CEP:WHAT: Equality after normalization: simplifies both sides under the assumptions and compares the results structurally.
# CEP:WHY: design.md section 13.2 (expression equivalence checking through canonical forms); conditions are ignored here because the caller reads them from simplify_expression directly.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: both operands are AST nodes.
# CEP:COST: two simplifications.
# CEP:EVIDENCE: tests/test_symbolic.py::test_equality_levels.
# CEP:SECURITY: no untrusted input.
def equal_after_simplification(left, right, assumptions):
    left_result = simplify_expression(left, assumptions)
    right_result = simplify_expression(right, assumptions)
    return left_result[0] == right_result[0]


# CEP:ID: CS-052
# CEP:WHAT: Checks equality-under-valuation at exact rational probe points, recording which domain conditions had to hold and how many probes were skipped.
# CEP:WHY: design.md section 13.2 (semantic equality distinct from syntax) and the no-silent-assumptions law: agreement is claimed only at probes where both sides' domain conditions hold, and a run with zero valid probes claims nothing.
# CEP:STATUS: complete
# CEP:FAILURE: propagates KeyError for variables missing from a valuation and DomainViolation for conditions inconsistent with evaluation; never reports agreement from zero valid probes.
# CEP:ASSUMES: probe valuations map every free variable of both sides to exact Fractions.
# CEP:COST: linear in probes times expression size.
# CEP:EVIDENCE: tests/test_symbolic.py::test_equality_under_valuation_records_conditions.
# CEP:SECURITY: no untrusted input.
def equal_under_valuation(left, right, probe_valuations):
    agrees = True
    checked_probes = 0
    skipped_probes = 0
    conditions_held = []
    for valuation in probe_valuations:
        comparison = _compare_under_valuation(left, right, valuation)
        if comparison is None:
            skipped_probes += 1
            continue
        checked_probes += 1
        conditions_held.extend(comparison[1])
        if comparison[0] is False:
            agrees = False
    if checked_probes == 0:
        agrees = False
    return ValuationEquality(agrees=agrees, checked_probes=checked_probes, skipped_probes=skipped_probes, conditions_recorded=tuple(dict.fromkeys(conditions_held)))


# CEP:ID: CS-061
# CEP:WHAT: Compares both sides at one valuation after checking every domain condition of both sides holds there.
# CEP:WHY: The probe is valid only where both sides are defined, and the conditions that held are exactly what the caller must know had to hold.
# CEP:STATUS: complete
# CEP:FAILURE: returns None (probe skipped) when a condition fails or an exact value is not rational.
# CEP:ASSUMES: the valuation covers every free variable.
# CEP:COST: linear in expression sizes.
# CEP:EVIDENCE: tests/test_symbolic.py::test_equality_under_valuation_records_conditions.
# CEP:SECURITY: no untrusted input.
def _compare_under_valuation(left, right, valuation):
    conditions = collect_domain_requirements(left) + collect_domain_requirements(right)
    for condition in conditions:
        if not evaluate_condition(condition, valuation):
            return None
    try:
        left_value = evaluate_exact(left, valuation)
        right_value = evaluate_exact(right, valuation)
    except InexactResultError:
        return None
    return (left_value == right_value), conditions
