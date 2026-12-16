# CEP:FILE: tests/test_symbolic.py
# CEP:WHAT: Tests of the symbolic layer: exact constant folding, the normalizing simplifier with precondition recording, assumption-aware simplification, exact and float evaluation with the relative-error diagnostic, the three equality checks, symbolic differentiation with degenerate power rules, and the derivative check with exact-match and numerical-agreement statuses.
# CEP:WHY: design.md section 60 regression anchors: 1/3 + 1/6 is exactly 1/2; sqrt(x^2) is abs(x) with no conditions and is x under Nonneg(x); (x^2 - 1)/(x - 1) rewrites to x + 1 with NeZero(x - 1) recorded; d/dx(x^3 + 2x) is 3x^2 + 2 both symbolically and numerically.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any exact-value, structural, condition, or status disagreement fails.
# CEP:ASSUMES: fixture constants carry every non-trivial numeric literal per the magic-number ban; tests are deterministic.
# CEP:COST: constant-size expressions and bounded grids.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Symbolic layer tests for the PRN mathematical core."""

from fractions import Fraction

import pytest

from prn_core.mathematics.expressions.ast import Binary
from prn_core.mathematics.expressions.ast import BinaryOp
from prn_core.mathematics.expressions.ast import FuncCall
from prn_core.mathematics.expressions.ast import FuncName
from prn_core.mathematics.expressions.ast import Literal
from prn_core.mathematics.expressions.ast import Power
from prn_core.mathematics.expressions.ast import Unary
from prn_core.mathematics.expressions.ast import UnaryOp
from prn_core.mathematics.expressions.ast import Var
from prn_core.mathematics.expressions.ast import is_well_typed
from prn_core.mathematics.expressions.domains import DomainViolation
from prn_core.mathematics.expressions.domains import InexactResultError
from prn_core.mathematics.expressions.domains import NeZero
from prn_core.mathematics.expressions.domains import Nonneg
from prn_core.mathematics.expressions.domains import Pos
from prn_core.mathematics.expressions.domains import collect_domain_requirements
from prn_core.mathematics.expressions.types import K_RATIONAL_TYPE
from prn_core.mathematics.symbolic.algebra import evaluate_exact
from prn_core.mathematics.symbolic.algebra import evaluate_float
from prn_core.mathematics.symbolic.algebra import evaluate_numeric
from prn_core.mathematics.symbolic.algebra import equal_after_simplification
from prn_core.mathematics.symbolic.algebra import equal_syntactically
from prn_core.mathematics.symbolic.algebra import equal_under_valuation
from prn_core.mathematics.symbolic.algebra import simplify_expression
from prn_core.mathematics.symbolic.calculus import AgreementStatus
from prn_core.mathematics.symbolic.calculus import check_derivative
from prn_core.mathematics.symbolic.calculus import differentiate

# Fixture fractions (named per the CEP&CC magic-number ban).
K_THIRD: Fraction = Fraction(1, 3)
K_SIXTH: Fraction = Fraction(1, 6)
K_HALF: Fraction = Fraction(1, 2)
K_ONE: Fraction = Fraction(1)
K_TWO: Fraction = Fraction(2)
K_THREE: Fraction = Fraction(3)
K_FIVE: Fraction = Fraction(5)
K_FOURTEEN: Fraction = Fraction(14)
K_FLOAT_SQRT_TWO: float = 1.4142135623730951
K_FLOAT_TOLERANCE: float = 1e-12
K_RELATIVE_ERROR_BOUND: Fraction = Fraction(1, 1000000000)

# Fixture integers of exponents and counts.
K_POWER_TWO: int = 2
K_POWER_THREE: int = 3
K_EXP_MINUS_ONE: int = -1
K_PROBE_COUNT_ONE: int = 1
K_PROBE_COUNT_TWO: int = 2

# Fixture nodes.
K_VAR_X: Var = Var(name="x", type=K_RATIONAL_TYPE)
K_VAR_Y: Var = Var(name="y", type=K_RATIONAL_TYPE)
K_LIT_THIRD: Literal = Literal(value=K_THIRD)
K_LIT_SIXTH: Literal = Literal(value=K_SIXTH)
K_LIT_HALF: Literal = Literal(value=K_HALF)
K_LIT_ONE: Literal = Literal(value=K_ONE)
K_LIT_TWO: Literal = Literal(value=K_TWO)
K_LIT_THREE: Literal = Literal(value=K_THREE)
K_LIT_ZERO: Literal = Literal(value=Fraction(0))

# Fixture expressions of the design.md section 60 anchors.
K_SUM_THIRD_SIXTH: Binary = Binary(op=BinaryOp.ADD, left=K_LIT_THIRD, right=K_LIT_SIXTH)
K_EXPR_SQRT_X2: FuncCall = FuncCall(name=FuncName.SQRT, argument=Power(base=K_VAR_X, exponent=K_POWER_TWO))
K_EXPR_X2_MINUS_1: Binary = Binary(op=BinaryOp.SUB, left=Power(base=K_VAR_X, exponent=K_POWER_TWO), right=K_LIT_ONE)
K_EXPR_X_MINUS_1: Binary = Binary(op=BinaryOp.SUB, left=K_VAR_X, right=K_LIT_ONE)
K_EXPR_DIFFERENCE_QUOTIENT: Binary = Binary(op=BinaryOp.DIV, left=K_EXPR_X2_MINUS_1, right=K_EXPR_X_MINUS_1)
K_EXPECTED_SUM: Binary = Binary(op=BinaryOp.ADD, left=K_VAR_X, right=K_LIT_ONE)
K_EXPR_X3_PLUS_2X: Binary = Binary(op=BinaryOp.ADD, left=Power(base=K_VAR_X, exponent=K_POWER_THREE), right=Binary(op=BinaryOp.MUL, left=K_LIT_TWO, right=K_VAR_X))
K_EXPECTED_DERIVATIVE: Binary = Binary(op=BinaryOp.ADD, left=Binary(op=BinaryOp.MUL, left=K_LIT_THREE, right=Power(base=K_VAR_X, exponent=K_POWER_TWO)), right=K_LIT_TWO)
K_EXPR_2X: Binary = Binary(op=BinaryOp.MUL, left=K_LIT_TWO, right=K_VAR_X)
K_EXPR_ABS_X: Unary = Unary(op=UnaryOp.ABS, operand=K_VAR_X)
K_EXPR_SQRT_TWO: FuncCall = FuncCall(name=FuncName.SQRT, argument=K_LIT_TWO)
K_EXPR_SQRT_NEG_ONE: FuncCall = FuncCall(name=FuncName.SQRT, argument=Literal(value=Fraction(-1)))
K_EXPR_LOG_ONE: FuncCall = FuncCall(name=FuncName.LOG, argument=K_LIT_ONE)
K_EXPR_LOG_TWO: FuncCall = FuncCall(name=FuncName.LOG, argument=K_LIT_TWO)

# Fixture conditions, valuations, and probes.
K_COND_NONNEG_X: Nonneg = Nonneg(subject=K_VAR_X)
K_COND_NEZERO_X: NeZero = NeZero(subject=K_VAR_X)
K_COND_NEZERO_X_MINUS_1: NeZero = NeZero(subject=K_EXPR_X_MINUS_1)
K_EMPTY_ASSUMPTIONS: tuple = ()
K_EMPTY_VALUATION: dict = {}
K_VALUATION_X_ONE: dict = {"x": K_ONE}
K_VALUATION_X_TWO: dict = {"x": K_TWO}
K_VALUATION_X_ZERO: dict = {"x": Fraction(0)}
K_DERIVATIVE_PROBES: tuple = (Fraction(0), Fraction(1), Fraction(2))
K_LINEAR_PROBES: tuple = (Fraction(1), Fraction(-1))
K_EXPECTED_DERIVATIVE_VALUES: tuple = (K_TWO, K_FIVE, K_FOURTEEN)
K_PROBE_VALUATIONS: tuple = ({"x": Fraction(0)}, {"x": Fraction(2)}, {"x": Fraction(1)})
K_SWAP_PROBES: tuple = ({"x": K_ONE, "y": K_TWO}, {"x": K_TWO, "y": K_ONE})

# Nesting depth of the literal-chain termination probe of the simplifier bound.
K_CHAIN_DEPTH: int = 12

# Exact total of the literal chain (the starting third plus twelve more thirds).
K_CHAIN_TOTAL: Fraction = Fraction(13, 3)


# CEP:WHAT: The exact folding anchor: 1/3 + 1/6 simplifies to the literal 1/2 with no conditions.
# CEP:WHY: design.md sections 13.1 and 60: exact arithmetic, never floating point.
# CEP:STATUS: complete
# CEP:FAILURE: any non-exact value fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_exact_folding_third_plus_sixth():
    folded, conditions = simplify_expression(K_SUM_THIRD_SIXTH, K_EMPTY_ASSUMPTIONS)
    assert folded == Literal(value=K_HALF)
    assert conditions == ()


# CEP:WHAT: The sqrt anchor: sqrt(x^2) normalizes to abs(x) with no conditions.
# CEP:WHY: design.md section 12 (sqrt(x^2) is abs(x), valid for every real x) and section 60.
# CEP:STATUS: complete
# CEP:FAILURE: any recorded condition or shape disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_sqrt_square_normalizes_to_abs():
    simplified, conditions = simplify_expression(K_EXPR_SQRT_X2, K_EMPTY_ASSUMPTIONS)
    assert simplified == K_EXPR_ABS_X
    assert conditions == ()


# CEP:WHAT: The assumption-aware anchor: under Nonneg(x), sqrt(x^2) simplifies to x.
# CEP:WHY: design.md section 60: x at least zero implies sqrt(x^2) equals x; the assumption must be explicit, never silent.
# CEP:STATUS: complete
# CEP:FAILURE: a silent x without the assumption fails the companion test.
# CEP:ASSUMES: the assumption subject matches the operand structurally.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_sqrt_square_under_nonneg_assumption():
    assumptions = (K_COND_NONNEG_X,)
    simplified, conditions = simplify_expression(K_EXPR_SQRT_X2, assumptions)
    assert simplified == K_VAR_X
    assert conditions == ()


# CEP:WHAT: Direct assumption-aware absolute value: abs(x) simplifies to x under Nonneg(x) only.
# CEP:WHY: design.md section 13.2 (simplification under explicit assumptions).
# CEP:STATUS: complete
# CEP:FAILURE: a rewrite without the assumption fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_abs_simplifies_under_nonneg_assumption():
    simplified_with, conditions_with = simplify_expression(K_EXPR_ABS_X, (K_COND_NONNEG_X,))
    simplified_without, _conditions_without = simplify_expression(K_EXPR_ABS_X, K_EMPTY_ASSUMPTIONS)
    assert simplified_with == K_VAR_X
    assert conditions_with == ()
    assert simplified_without == K_EXPR_ABS_X


# CEP:WHAT: The polynomial division anchor: (x^2 - 1)/(x - 1) rewrites to x + 1 with NeZero(x - 1) recorded.
# CEP:WHY: design.md sections 14 and 60: every transformation reports its precondition; the recorded condition is exactly the nonzero denominator.
# CEP:STATUS: complete
# CEP:FAILURE: a missing or altered condition fails.
# CEP:ASSUMES: none.
# CEP:COST: bounded by polynomial long division.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_polynomial_division_records_precondition():
    simplified, conditions = simplify_expression(K_EXPR_DIFFERENCE_QUOTIENT, K_EMPTY_ASSUMPTIONS)
    assert simplified == K_EXPECTED_SUM
    assert conditions == (K_COND_NEZERO_X_MINUS_1,)


# CEP:WHAT: Zero divided by a variable rewrites to the literal zero with the nonzero-denominator condition recorded.
# CEP:WHY: design.md section 14: even the trivial collapse reports its precondition.
# CEP:STATUS: complete
# CEP:FAILURE: a missing condition fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_zero_division_rewrites_with_condition():
    zero_over_x = Binary(op=BinaryOp.DIV, left=K_LIT_ZERO, right=K_VAR_X)
    simplified, conditions = simplify_expression(zero_over_x, K_EMPTY_ASSUMPTIONS)
    assert simplified == K_LIT_ZERO
    assert conditions == (K_COND_NEZERO_X,)


# CEP:WHAT: The derivative anchor, symbolic half: d/dx(x^3 + 2x) equals 3x^2 + 2 after normalization on both sides.
# CEP:WHY: design.md section 60: symbolic verification through structural equality after normalization.
# CEP:STATUS: complete
# CEP:FAILURE: any structural disagreement after normalization fails.
# CEP:ASSUMES: the derivative is normalized before comparison.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_derivative_symbolic():
    derivative = differentiate(K_EXPR_X3_PLUS_2X, "x")
    simplified, _conditions = simplify_expression(derivative, K_EMPTY_ASSUMPTIONS)
    expected, _expected_conditions = simplify_expression(K_EXPECTED_DERIVATIVE, K_EMPTY_ASSUMPTIONS)
    assert simplified == expected


# CEP:WHAT: The derivative tree and its normalized form are well typed: every Power exponent is a Python int, so the mechanical gate accepts them.
# CEP:WHY: design.md section 13 (the AST contract that exponents are Python ints) and the ast.py CEP:ASSUMES field: differentiation must not leak Fraction exponents into the tree, a leak that dataclass equality would silently forgive (Fraction(2, 1) equals 2) and only the checker catches.
# CEP:STATUS: complete
# CEP:FAILURE: an ill-typed derivative tree fails the test.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_derivative_well_typedness():
    derivative = differentiate(K_EXPR_X3_PLUS_2X, "x")
    simplified, _conditions = simplify_expression(derivative, K_EMPTY_ASSUMPTIONS)
    assert is_well_typed(derivative)
    assert is_well_typed(simplified)


# CEP:WHAT: A deeply nested literal addition chain folds to one exact literal within the declared rewrite pass bound.
# CEP:WHY: the algebra.py comment on K_MAX_REWRITE_PASSES claims every rule shrinks or fixpoints well below the bound; this test is the mechanical backing for that termination comment (CEP&CC Law 3).
# CEP:STATUS: complete
# CEP:FAILURE: a non-literal result, a recorded condition, or a RewriteLimitExceeded failure fails the test.
# CEP:ASSUMES: the chain is built from exact third literals.
# CEP:COST: linear in the chain depth.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_deep_literal_chain_folds_within_pass_bound():
    chain = K_LIT_THIRD
    for _level in range(K_CHAIN_DEPTH):
        chain = Binary(op=BinaryOp.ADD, left=chain, right=K_LIT_THIRD)
    folded, conditions = simplify_expression(chain, K_EMPTY_ASSUMPTIONS)
    assert folded == Literal(value=K_CHAIN_TOTAL)
    assert conditions == ()


# CEP:WHAT: The float backend mirrors the exact backend's declared domain checks: division by a zero float and a negative square-root argument raise DomainViolation.
# CEP:WHY: algebra.py CEP:ASSUMES declares the float backend mirrors the exact backend's domain checks at exact zero; the mirror is verified mechanically instead of being a comment-only invariant (CEP&CC Law 3).
# CEP:STATUS: complete
# CEP:FAILURE: a missing raise fails the test.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_float_backend_mirrors_domain_checks():
    invalid = Binary(op=BinaryOp.DIV, left=K_LIT_ONE, right=K_LIT_ZERO)
    with pytest.raises(DomainViolation):
        evaluate_float(invalid, K_EMPTY_VALUATION)
    with pytest.raises(DomainViolation):
        evaluate_float(K_EXPR_SQRT_NEG_ONE, K_EMPTY_VALUATION)


# CEP:WHAT: The degenerate power rules: exponent zero gives zero, exponent one gives the base derivative, and the product of a literal with x differentiates to the literal.
# CEP:WHY: design.md section 60 requires correct constants for the degenerate cases of the power rule.
# CEP:STATUS: complete
# CEP:FAILURE: any malformed degenerate result fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_derivative_power_degenerate_cases():
    constant_power = Power(base=K_VAR_X, exponent=0)
    linear_power = Power(base=K_VAR_X, exponent=1)
    assert differentiate(constant_power, "x") == K_LIT_ZERO
    assert differentiate(linear_power, "x") == K_LIT_ONE
    simplified, _conditions = simplify_expression(differentiate(K_EXPR_2X, "x"), K_EMPTY_ASSUMPTIONS)
    assert simplified == K_LIT_TWO


# CEP:WHAT: The product rule shape: d/dx of x times y simplifies to y.
# CEP:WHY: design.md section 14 names the product rule among the initial capabilities.
# CEP:STATUS: complete
# CEP:FAILURE: any structural disagreement after normalization fails.
# CEP:ASSUMES: y is independent of x.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_derivative_product_rule_shape():
    product = Binary(op=BinaryOp.MUL, left=K_VAR_X, right=K_VAR_Y)
    simplified, _conditions = simplify_expression(differentiate(product, "x"), K_EMPTY_ASSUMPTIONS)
    assert simplified == K_VAR_Y


# CEP:WHAT: The derivative anchor, numerical half: at declared rational probe points the symbolic values are exact and the central-difference estimates agree within the declared tolerance; a linear expression gives an exact match.
# CEP:WHY: design.md section 60: symbolic and numerical verification run separately and are compared; the status separates exact matches from numerical agreement.
# CEP:STATUS: complete
# CEP:FAILURE: any MISMATCH status or wrong symbolic value fails.
# CEP:ASSUMES: the fixed exact step and tolerance.
# CEP:COST: one derivative check per probe point.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_derivative_numerical_agreement():
    results = check_derivative(K_EXPR_X3_PLUS_2X, "x", K_DERIVATIVE_PROBES)
    symbolic_values = tuple(result.symbolic_value for result in results)
    assert symbolic_values == K_EXPECTED_DERIVATIVE_VALUES
    assert all(result.status in (AgreementStatus.EXACT_MATCH, AgreementStatus.NUMERICAL_AGREEMENT) for result in results)
    assert any(result.status is AgreementStatus.NUMERICAL_AGREEMENT for result in results)
    linear_results = check_derivative(K_EXPR_2X, "x", K_LINEAR_PROBES)
    assert all(result.status is AgreementStatus.EXACT_MATCH for result in linear_results)


# CEP:WHAT: The numeric evaluation diagnostic: the exact value, the float value, and the exact relative error against the rational reference.
# CEP:WHY: design.md sections 15 and 38: numeric results carry explicit error information computed exactly.
# CEP:STATUS: complete
# CEP:FAILURE: any diagnostic field disagreement fails.
# CEP:ASSUMES: the float of 1/3 is the nearest double.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_numeric_evaluation_reports_relative_error():
    evaluation = evaluate_numeric(K_LIT_THIRD, K_EMPTY_VALUATION)
    assert evaluation.exact_value == K_THIRD
    assert evaluation.float_value == float(K_THIRD)
    assert evaluation.absolute_error is not None
    assert evaluation.relative_error < K_RELATIVE_ERROR_BOUND


# CEP:WHAT: The numeric evaluation of an irrational value: the exact reference is None and the float backend still evaluates.
# CEP:WHY: design.md section 13.1: irrational results never silently pass as exact ones.
# CEP:STATUS: complete
# CEP:FAILURE: a claimed exact value fails.
# CEP:ASSUMES: sqrt of two through the float backend.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_numeric_evaluation_marks_irrational_results():
    evaluation = evaluate_numeric(K_EXPR_SQRT_TWO, K_EMPTY_VALUATION)
    assert evaluation.exact_value is None
    assert evaluation.relative_error is None
    assert abs(evaluation.float_value - K_FLOAT_SQRT_TWO) < K_FLOAT_TOLERANCE


# CEP:WHAT: Multi-backend agreement: the exact backend returns 1/2 for 1/3 + 1/6 and the float backend lands within the float tolerance of one half.
# CEP:WHY: design.md section 38: the same expression evaluates through multiple backends with the comparison made explicit.
# CEP:STATUS: complete
# CEP:FAILURE: any backend disagreement beyond tolerance fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_multi_backend_agreement():
    exact = evaluate_exact(K_SUM_THIRD_SIXTH, K_EMPTY_VALUATION)
    float_value = evaluate_float(K_SUM_THIRD_SIXTH, K_EMPTY_VALUATION)
    assert exact == K_HALF
    assert abs(float_value - float(K_HALF)) < K_FLOAT_TOLERANCE


# CEP:WHAT: Division by a literal zero raises DomainViolation in both exact evaluation and simplification.
# CEP:WHY: design.md section 13: integer division by literal zero is invalid input and must fail loudly.
# CEP:STATUS: complete
# CEP:FAILURE: a silent zero or infinity fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_division_by_literal_zero_raises():
    invalid = Binary(op=BinaryOp.DIV, left=K_LIT_ONE, right=K_LIT_ZERO)
    with pytest.raises(DomainViolation):
        evaluate_exact(invalid, K_EMPTY_VALUATION)
    with pytest.raises(DomainViolation):
        simplify_expression(invalid, K_EMPTY_ASSUMPTIONS)


# CEP:WHAT: Real-function failures are loud: sqrt of a non-square rational and log of a non-unit rational raise InexactResultError, and sqrt of a negative literal raises DomainViolation.
# CEP:WHY: design.md section 13.1: floating-point arithmetic must not silently replace exact arithmetic.
# CEP:STATUS: complete
# CEP:FAILURE: a silent approximation fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_inexact_and_domain_errors():
    with pytest.raises(InexactResultError):
        evaluate_exact(K_EXPR_SQRT_TWO, K_EMPTY_VALUATION)
    with pytest.raises(DomainViolation):
        evaluate_exact(K_EXPR_SQRT_NEG_ONE, K_EMPTY_VALUATION)
    with pytest.raises(InexactResultError):
        evaluate_exact(K_EXPR_LOG_TWO, K_EMPTY_VALUATION)


# CEP:WHAT: Evaluating a variable missing from the valuation raises KeyError.
# CEP:WHY: design.md no-silent-assumptions law: missing inputs fail loudly rather than defaulting.
# CEP:STATUS: complete
# CEP:FAILURE: a default value fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_missing_variable_raises():
    with pytest.raises(KeyError):
        evaluate_exact(K_VAR_X, K_EMPTY_VALUATION)


# CEP:WHAT: log of one folds to the literal zero and still collects its positive-argument requirement.
# CEP:WHY: design.md sections 13.1 and 60: exact folding preserves domain tracking.
# CEP:STATUS: complete
# CEP:FAILURE: any folded-value or condition disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_log_of_one_folds_and_domain_collection():
    simplified, conditions = simplify_expression(K_EXPR_LOG_ONE, K_EMPTY_ASSUMPTIONS)
    assert simplified == K_LIT_ZERO
    assert collect_domain_requirements(K_EXPR_LOG_ONE) == (Pos(subject=K_LIT_ONE),)
    assert collect_domain_requirements(K_EXPR_DIFFERENCE_QUOTIENT) == (K_COND_NEZERO_X_MINUS_1,)


# CEP:WHAT: Negative exponents track the nonzero-base domain and raise DomainViolation at a zero valuation.
# CEP:WHY: design.md section 13: the representation preserves domain restrictions of powers.
# CEP:STATUS: complete
# CEP:FAILURE: a silent infinity fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_negative_power_domain_tracking():
    reciprocal = Power(base=K_VAR_X, exponent=K_EXP_MINUS_ONE)
    assert collect_domain_requirements(reciprocal) == (K_COND_NEZERO_X,)
    with pytest.raises(DomainViolation):
        evaluate_exact(reciprocal, K_VALUATION_X_ZERO)


# CEP:WHAT: The three equality levels: x plus y and y plus x are neither syntactically nor normalization equal, but they agree under valuation at two exact probe points.
# CEP:WHY: design.md section 13.2: syntactic equality is distinct from semantic equality.
# CEP:STATUS: complete
# CEP:FAILURE: any level disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_equality_levels():
    sum_xy = Binary(op=BinaryOp.ADD, left=K_VAR_X, right=K_VAR_Y)
    sum_yx = Binary(op=BinaryOp.ADD, left=K_VAR_Y, right=K_VAR_X)
    assert not equal_syntactically(sum_xy, sum_yx)
    assert not equal_after_simplification(sum_xy, sum_yx, K_EMPTY_ASSUMPTIONS)
    outcome = equal_under_valuation(sum_xy, sum_yx, K_SWAP_PROBES)
    assert outcome.agrees
    assert outcome.checked_probes == K_PROBE_COUNT_TWO
    assert outcome.conditions_recorded == ()


# CEP:WHAT: Equality under valuation records the conditions that had to hold and skips probe points where they fail: (x^2 - 1)/(x - 1) equals x + 1 at two valid probes while the x equal to one probe is skipped.
# CEP:WHY: design.md sections 14 and 60: the equality claim carries its preconditions, and the skipped probe count keeps the skip visible.
# CEP:STATUS: complete
# CEP:FAILURE: an unrecorded condition or a hidden skip fails.
# CEP:ASSUMES: the third probe valuation is exactly the forbidden point.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_equality_under_valuation_records_conditions():
    outcome = equal_under_valuation(K_EXPR_DIFFERENCE_QUOTIENT, K_EXPECTED_SUM, K_PROBE_VALUATIONS)
    assert outcome.agrees
    assert outcome.checked_probes == K_PROBE_COUNT_TWO
    assert outcome.skipped_probes == K_PROBE_COUNT_ONE
    assert K_COND_NEZERO_X_MINUS_1 in outcome.conditions_recorded


# CEP:WHAT: Equality under valuation with only invalid probes claims nothing: agrees is False when every probe is skipped.
# CEP:WHY: design.md no-silent-assumptions law: a run with zero valid probes never reports agreement.
# CEP:STATUS: complete
# CEP:FAILURE: an agreement claim from zero valid probes fails.
# CEP:ASSUMES: the valuation is the forbidden point.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_equality_under_valuation_with_no_valid_probes_claims_nothing():
    forbidden_probes = (K_VALUATION_X_ONE,)
    outcome = equal_under_valuation(K_EXPR_DIFFERENCE_QUOTIENT, K_EXPECTED_SUM, forbidden_probes)
    assert not outcome.agrees
    assert outcome.checked_probes == 0
    assert outcome.skipped_probes == K_PROBE_COUNT_ONE


# CEP:WHAT: The exact and float backends agree on a valued expression and the diagnostic carries the exact reference.
# CEP:WHY: design.md section 38: multi-backend evaluation with explicit comparison.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement beyond the bound fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_numeric_evaluation_with_valuation():
    expression = Binary(op=BinaryOp.DIV, left=K_VAR_X, right=K_LIT_THREE)
    evaluation = evaluate_numeric(expression, K_VALUATION_X_ONE)
    assert evaluation.exact_value == K_THIRD
    assert evaluation.relative_error < K_RELATIVE_ERROR_BOUND
