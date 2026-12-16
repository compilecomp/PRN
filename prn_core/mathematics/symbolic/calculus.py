# CEP:FILE: prn_core/mathematics/symbolic/calculus.py
# CEP:WHAT: Symbolic differentiation for the v0.1 polynomial fragment (literals, variables, sums, differences, products, integer powers, negation, division by a literal) with explicit sum, product, and power rules, plus the derivative-checking utility that compares the symbolic derivative at rational points against a central-difference estimate with declared tolerance and explicit status.
# CEP:WHY: design.md section 14 lists differentiation among the initial symbolic capabilities and design.md section 60 makes d/dx(x^3 + 2x) = 3x^2 + 2 a regression anchor to check both symbolically and numerically.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: UnsupportedDerivative outside the v0.1 fragment (absolute value, sqrt, log, division by a non-literal); DomainViolation for division by a literal zero; MISMATCH status when the numerical estimate leaves the declared tolerance.
# CEP:ASSUMES: the derivative is returned unsimplified; callers normalize through symbolic.algebra.simplify_expression.
# CEP:COST: linear in node count for the derivative; one exact evaluation per probe point for the check.
# CEP:EVIDENCE: tests/test_symbolic.py.
# CEP:SECURITY: no untrusted input.

"""Symbolic differentiation of the v0.1 fragment.

The rules are explicit rewrites: the sum rule, the product rule, and the
power rule with the chain factor. The derivative-checking utility computes
the central-difference estimate with exact rational arithmetic at the
probe points, so the only error it reports is genuine discretization
error, never rounding; the status separates exact matches from numerical
agreement and flags mismatches.
"""

from dataclasses import dataclass
from enum import Enum, auto
from fractions import Fraction

from prn_core.mathematics.expressions.ast import Binary
from prn_core.mathematics.expressions.ast import BinaryOp
from prn_core.mathematics.expressions.ast import Literal
from prn_core.mathematics.expressions.ast import Power
from prn_core.mathematics.expressions.ast import Unary
from prn_core.mathematics.expressions.ast import UnaryOp
from prn_core.mathematics.expressions.ast import Var
from prn_core.mathematics.expressions.domains import DomainViolation
from prn_core.mathematics.symbolic.algebra import evaluate_exact


class UnsupportedDerivative(Exception):
    """Raised for expressions outside the v0.1 differentiable fragment."""


class AgreementStatus(Enum):
    """Outcome of one derivative check: exact match, numerical agreement, or mismatch."""

    EXACT_MATCH = auto()
    NUMERICAL_AGREEMENT = auto()
    MISMATCH = auto()


@dataclass(frozen=True)
class DerivativeCheckResult:
    """One probe point of the derivative check with its exact values and status."""

    point: Fraction
    symbolic_value: Fraction
    numerical_estimate: Fraction
    absolute_error: Fraction
    status: AgreementStatus


# The exact zero and one of the rationals.
K_ZERO: Fraction = Fraction(0)
K_ONE: Fraction = Fraction(1)

# Shared literal nodes for the derivative rules.
K_ZERO_LITERAL: Literal = Literal(value=Fraction(0))
K_ONE_LITERAL: Literal = Literal(value=Fraction(1))

# Central-difference step and absolute tolerance of the derivative check.
K_DERIVATIVE_STEP: Fraction = Fraction(1, 1000)
K_DERIVATIVE_TOLERANCE: Fraction = Fraction(1, 100)


# CEP:ID: CS-062
# CEP:WHAT: Differentiates an expression with respect to one variable by explicit structural rules.
# CEP:WHY: design.md section 14 (differentiation among the initial symbolic capabilities) and the section 60 anchor d/dx(x^3 + 2x) = 3x^2 + 2.
# CEP:STATUS: complete
# CEP:FAILURE: propagates UnsupportedDerivative and DomainViolation from the routed rules.
# CEP:ASSUMES: the expression lies in the v0.1 fragment (polynomials, negation, division by literals); the result is unsimplified.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def differentiate(expression, variable):
    if isinstance(expression, Literal):
        return K_ZERO_LITERAL
    if isinstance(expression, Var):
        return _differentiate_variable(expression, variable)
    if isinstance(expression, Unary):
        return _differentiate_unary(expression, variable)
    if isinstance(expression, Binary):
        return _differentiate_binary(expression, variable)
    if isinstance(expression, Power):
        return _differentiate_power(expression, variable)
    return _differentiate_function(expression, variable)


# CEP:WHAT: The variable rule: one when the names match, else zero.
# CEP:WHY: The base case of the sum, product, and power rules.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def _differentiate_variable(expression, variable):
    if expression.name == variable:
        return K_ONE_LITERAL
    return K_ZERO_LITERAL


# CEP:WHAT: The unary rule: negation differentiates through, absolute value is outside the fragment.
# CEP:WHY: abs is not differentiable at zero, so v0.1 declines it loudly instead of guessing a sign.
# CEP:STATUS: complete
# CEP:FAILURE: raises UnsupportedDerivative for absolute value.
# CEP:ASSUMES: none.
# CEP:COST: linear in operand size.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def _differentiate_unary(expression, variable):
    if expression.op is UnaryOp.NEG:
        return Unary(op=UnaryOp.NEG, operand=differentiate(expression.operand, variable))
    raise UnsupportedDerivative("absolute value is outside the v0.1 differentiable fragment")


# CEP:WHAT: The binary rules: sums and differences pass through, products take the product rule, divisions with literal denominators scale the numerator derivative.
# CEP:WHY: design.md section 14 requires the product rule and the sum rule as explicit rewrites; division by a literal is the v0.1 division fragment.
# CEP:STATUS: complete
# CEP:FAILURE: propagates UnsupportedDerivative for non-literal denominators and DomainViolation for literal-zero denominators.
# CEP:ASSUMES: none.
# CEP:COST: linear in node count.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_product_rule_shape.
# CEP:SECURITY: no untrusted input.
def _differentiate_binary(expression, variable):
    left_derivative = differentiate(expression.left, variable)
    right_derivative = differentiate(expression.right, variable)
    if expression.op is BinaryOp.ADD:
        return Binary(op=BinaryOp.ADD, left=left_derivative, right=right_derivative)
    if expression.op is BinaryOp.SUB:
        return Binary(op=BinaryOp.SUB, left=left_derivative, right=right_derivative)
    if expression.op is BinaryOp.MUL:
        return _product_rule(expression, left_derivative, right_derivative)
    return _quotient_rule(expression, left_derivative, right_derivative)


# CEP:WHAT: The product rule as an explicit rewrite: left derivative times right plus left times right derivative.
# CEP:WHY: design.md section 14 names the product rule among the initial calculus capabilities.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the derivatives of both operands are provided.
# CEP:COST: constant node construction.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_product_rule_shape.
# CEP:SECURITY: no untrusted input.
def _product_rule(expression, left_derivative, right_derivative):
    first = Binary(op=BinaryOp.MUL, left=left_derivative, right=expression.right)
    second = Binary(op=BinaryOp.MUL, left=expression.left, right=right_derivative)
    return Binary(op=BinaryOp.ADD, left=first, right=second)


# CEP:WHAT: The quotient rule for a literal denominator: the derivative of the numerator divided by the unchanged denominator.
# CEP:WHY: The v0.1 fragment restricts division to literal denominators; the general quotient rule stays out of scope and fails loudly.
# CEP:STATUS: complete
# CEP:FAILURE: raises UnsupportedDerivative for a non-literal denominator; raises DomainViolation for a literal-zero denominator.
# CEP:ASSUMES: the denominator derivative is provided and ignored by design.
# CEP:COST: constant node construction.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic.
# CEP:SECURITY: no untrusted input.
def _quotient_rule(expression, left_derivative, right_derivative):
    if not isinstance(expression.right, Literal):
        raise UnsupportedDerivative("division by a non-literal is outside the v0.1 fragment")
    if expression.right.value == K_ZERO:
        raise DomainViolation("derivative of division by a literal zero")
    return Binary(op=BinaryOp.DIV, left=left_derivative, right=expression.right)


# CEP:WHAT: The power rule with the chain factor: k times the base to the k minus one times the derivative of the base, with the degenerate constants for exponents zero and one.
# CEP:WHY: design.md section 60: d/dx of x^k is k times x^(k minus one); the degenerate cases must produce the correct constants (zero and the base derivative) rather than malformed powers, and the reduced exponent stays a Python int so the result tree remains well typed (exponents are ints per the AST contract).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the exponent is an int; integer subtraction only, never Fraction arithmetic that would leak a Fraction exponent into the AST.
# CEP:COST: linear in base size.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_symbolic and tests/test_symbolic.py::test_derivative_well_typedness.
# CEP:SECURITY: no untrusted input.
def _differentiate_power(expression, variable):
    if expression.exponent == K_ZERO:
        return K_ZERO_LITERAL
    if expression.exponent == K_ONE:
        return differentiate(expression.base, variable)
    scaled = Literal(value=Fraction(expression.exponent))
    reduced = Power(base=expression.base, exponent=expression.exponent - 1)
    chain = differentiate(expression.base, variable)
    leading = Binary(op=BinaryOp.MUL, left=scaled, right=reduced)
    return Binary(op=BinaryOp.MUL, left=leading, right=chain)


# CEP:WHAT: The real-function rule: sqrt and log are outside the v0.1 differentiable fragment.
# CEP:WHY: Loud failure beats a guessed derivative; the design.md section 14 fragment grows in later phases.
# CEP:STATUS: complete
# CEP:FAILURE: raises UnsupportedDerivative for sqrt and log.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py.
# CEP:SECURITY: no untrusted input.
def _differentiate_function(expression, variable):
    raise UnsupportedDerivative("sqrt and log are outside the v0.1 differentiable fragment")


# CEP:WHAT: Classifies one absolute error against the tolerance and the values: exact match, numerical agreement, or mismatch.
# CEP:WHY: The derivative check separates exact matches (the estimate equals the symbolic value as exact rationals) from numerical agreement (within the declared tolerance) and flags everything else.
# CEP:STATUS: complete
# CEP:FAILURE: returns MISMATCH for errors beyond the tolerance.
# CEP:ASSUMES: the tolerance is absolute.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_numerical_agreement.
# CEP:SECURITY: no untrusted input.
def _agreement_status(absolute_error, tolerance, numerical_estimate, symbolic_value):
    if numerical_estimate == symbolic_value:
        return AgreementStatus.EXACT_MATCH
    if absolute_error <= tolerance:
        return AgreementStatus.NUMERICAL_AGREEMENT
    return AgreementStatus.MISMATCH


# CEP:WHAT: Checks the symbolic derivative at one rational point against the exact central-difference estimate with the given step and tolerance.
# CEP:WHY: design.md section 60: symbolic and numerical verification are run separately and compared; the estimate uses exact rational arithmetic so discretization error is the only error.
# CEP:STATUS: complete
# CEP:FAILURE: propagates DomainViolation and KeyError from evaluation; a MISMATCH status is reported, not raised.
# CEP:ASSUMES: the point and step are exact Fractions; the step is nonzero.
# CEP:COST: one differentiation plus three exact evaluations.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_numerical_agreement.
# CEP:SECURITY: no untrusted input.
def check_derivative_at_point(expression, variable, point, step, tolerance):
    derivative = differentiate(expression, variable)
    symbolic_value = evaluate_exact(derivative, {variable: point})
    forward_value = evaluate_exact(expression, {variable: point + step})
    backward_value = evaluate_exact(expression, {variable: point - step})
    numerical_estimate = (forward_value - backward_value) / (step + step)
    absolute_error = abs(numerical_estimate - symbolic_value)
    status = _agreement_status(absolute_error, tolerance, numerical_estimate, symbolic_value)
    return DerivativeCheckResult(point=point, symbolic_value=symbolic_value, numerical_estimate=numerical_estimate, absolute_error=absolute_error, status=status)


# CEP:WHAT: Checks the symbolic derivative at every rational probe point with the module step and tolerance, returning one result per point.
# CEP:WHY: Per-point results keep the evidence uncollapsed: every point carries its own status and exact values.
# CEP:STATUS: complete
# CEP:FAILURE: propagates per-point failures; MISMATCH statuses surface in the returned tuple.
# CEP:ASSUMES: the probe points are exact Fractions.
# CEP:COST: one derivative check per probe point.
# CEP:EVIDENCE: tests/test_symbolic.py::test_derivative_numerical_agreement.
# CEP:SECURITY: no untrusted input.
def check_derivative(expression, variable, probe_points):
    results = []
    for point in probe_points:
        results.append(check_derivative_at_point(expression, variable, point, K_DERIVATIVE_STEP, K_DERIVATIVE_TOLERANCE))
    return tuple(results)
