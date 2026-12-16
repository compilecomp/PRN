# CEP:FILE: tests/test_math_expressions.py
# CEP:WHAT: Tests of the expression layer: the kind lattice, the Type record, AST immutability, structural equality and hashing, the typing rules, the well-typedness checker, free variables, substitution, unambiguous rendering, size and depth, domain condition collection and exact evaluation, sampling rejection, and the decidable implication fragment.
# CEP:WHY: design.md section 52 (Phase 2: typed expression AST, exact arithmetic, domain tracking, explicit assumptions) and design.md section 60 (domain preservation anchors: log collects Pos, division collects NeZero, sqrt collects Nonneg).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any structural, typing, rendering, or condition disagreement fails.
# CEP:ASSUMES: fixture constants carry every non-trivial numeric literal per the magic-number ban.
# CEP:COST: constant-size expressions; no randomness, fully deterministic.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Expression layer tests for the PRN mathematical core."""

import dataclasses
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
from prn_core.mathematics.expressions.ast import expression_depth
from prn_core.mathematics.expressions.ast import expression_size
from prn_core.mathematics.expressions.ast import free_variables
from prn_core.mathematics.expressions.ast import infer_type
from prn_core.mathematics.expressions.ast import is_well_typed
from prn_core.mathematics.expressions.ast import render_expression
from prn_core.mathematics.expressions.ast import structurally_equal
from prn_core.mathematics.expressions.ast import substitute_variables
from prn_core.mathematics.expressions.domains import AndCondition
from prn_core.mathematics.expressions.domains import DomainViolation
from prn_core.mathematics.expressions.domains import NeZero
from prn_core.mathematics.expressions.domains import Nonneg
from prn_core.mathematics.expressions.domains import NotCondition
from prn_core.mathematics.expressions.domains import OrCondition
from prn_core.mathematics.expressions.domains import Pos
from prn_core.mathematics.expressions.domains import collect_domain_requirements
from prn_core.mathematics.expressions.domains import condition_implies
from prn_core.mathematics.expressions.domains import evaluate_condition
from prn_core.mathematics.expressions.domains import is_rejected_by_sampling
from prn_core.mathematics.expressions.types import ExprKind
from prn_core.mathematics.expressions.types import K_INTEGER_TYPE
from prn_core.mathematics.expressions.types import K_RATIONAL_TYPE
from prn_core.mathematics.expressions.types import K_REAL_TYPE
from prn_core.mathematics.expressions.types import Type
from prn_core.mathematics.expressions.types import join_kinds
from prn_core.mathematics.expressions.types import join_types
from prn_core.mathematics.expressions.types import widens_to

# Fixture fractions (named per the CEP&CC magic-number ban).
K_THIRD: Fraction = Fraction(1, 3)
K_SIXTH: Fraction = Fraction(1, 6)
K_HALF: Fraction = Fraction(1, 2)
K_ONE: Fraction = Fraction(1)
K_NEG_HALF: Fraction = Fraction(-1, 2)
K_SAMPLE_X: Fraction = Fraction(3, 2)
K_SAMPLE_Y: Fraction = Fraction(1, 4)

# Fixture integers of exponents and shapes.
K_POWER_TWO: int = 2
K_POWER_THREE: int = 3
K_EXP_MINUS_ONE: int = -1
K_FLOAT_EXPONENT: float = 1.5
K_PROBE_COUNT_ONE: int = 1

# Fixture nodes.
K_VAR_X: Var = Var(name="x", type=K_RATIONAL_TYPE)
K_VAR_Y: Var = Var(name="y", type=K_RATIONAL_TYPE)
K_VAR_Z: Var = Var(name="z", type=K_RATIONAL_TYPE)
K_LIT_THIRD: Literal = Literal(value=K_THIRD)
K_LIT_SIXTH: Literal = Literal(value=K_SIXTH)
K_LIT_ONE: Literal = Literal(value=K_ONE)
K_LIT_ZERO: Literal = Literal(value=Fraction(0))
K_LIT_TWO: Literal = Literal(value=Fraction(2))
K_LIT_THREE: Literal = Literal(value=Fraction(3))
K_LIT_NEG_HALF: Literal = Literal(value=K_NEG_HALF)

# Fixture expressions.
K_SUM_THIRD_SIXTH: Binary = Binary(op=BinaryOp.ADD, left=K_LIT_THIRD, right=K_LIT_SIXTH)
K_EXPR_LOG_X: FuncCall = FuncCall(name=FuncName.LOG, argument=K_VAR_X)
K_EXPR_SQRT_X: FuncCall = FuncCall(name=FuncName.SQRT, argument=K_VAR_X)
K_EXPR_DIV_XY: Binary = Binary(op=BinaryOp.DIV, left=K_VAR_X, right=K_VAR_Y)
K_EXPR_NEG_X: Unary = Unary(op=UnaryOp.NEG, operand=K_VAR_X)
K_EXPR_ABS_X: Unary = Unary(op=UnaryOp.ABS, operand=K_VAR_X)

# Fixture conditions and valuations.
K_COND_NONNEG_X: Nonneg = Nonneg(subject=K_VAR_X)
K_COND_POS_X: Pos = Pos(subject=K_VAR_X)
K_COND_NEZERO_X: NeZero = NeZero(subject=K_VAR_X)
K_VALUATION_X_HALF: dict = {"x": K_HALF}
K_VALUATION_X_ONE: dict = {"x": K_ONE}
K_VALUATION_X_NEG: dict = {"x": K_NEG_HALF}
K_VALUATION_XY: dict = {"x": K_SAMPLE_X, "y": K_SAMPLE_Y}


# CEP:WHAT: The kind lattice orders INTEGER below RATIONAL below REAL and join widens.
# CEP:WHY: design.md section 13 requires the numeric exactness order that typing rules widen through.
# CEP:STATUS: complete
# CEP:FAILURE: any order disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_kind_lattice_orders_kinds():
    assert join_kinds(ExprKind.INTEGER, ExprKind.RATIONAL) is ExprKind.RATIONAL
    assert join_kinds(ExprKind.RATIONAL, ExprKind.INTEGER) is ExprKind.RATIONAL
    assert join_kinds(ExprKind.REAL, ExprKind.INTEGER) is ExprKind.REAL
    assert widens_to(K_INTEGER_TYPE, K_REAL_TYPE)
    assert not widens_to(K_REAL_TYPE, K_INTEGER_TYPE)


# CEP:WHAT: Type joins widen the kind and keep a domain note only when both sides agree.
# CEP:WHY: design.md section 13 (types preserve domain semantics): conflicting notes are dropped rather than silently merged.
# CEP:STATUS: complete
# CEP:FAILURE: any join disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_join_types_widens_kind_and_drops_conflicting_notes():
    noted = Type(kind=ExprKind.REAL, domain_note="measured")
    same = join_types(noted, Type(kind=ExprKind.REAL, domain_note="measured"))
    conflicting = join_types(noted, K_REAL_TYPE)
    assert same.domain_note == "measured"
    assert conflicting.domain_note == ""
    assert join_types(K_INTEGER_TYPE, K_RATIONAL_TYPE).kind is ExprKind.RATIONAL


# CEP:WHAT: AST nodes are frozen: field assignment raises FrozenInstanceError.
# CEP:WHY: design.md section 13 requires an immutable representation for structural equality and hashing.
# CEP:STATUS: complete
# CEP:FAILURE: a mutable node fails the test.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_nodes_are_frozen():
    with pytest.raises(dataclasses.FrozenInstanceError):
        K_VAR_X.name = "y"


# CEP:WHAT: Structural equality and hashing hold between separately built identical trees.
# CEP:WHY: design.md section 13.2 relies on structural equality for normalization comparisons.
# CEP:STATUS: complete
# CEP:FAILURE: any mismatch fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_structural_equality_and_hash():
    rebuilt = Binary(op=BinaryOp.ADD, left=Literal(value=K_THIRD), right=Literal(value=K_SIXTH))
    assert structurally_equal(rebuilt, K_SUM_THIRD_SIXTH)
    assert rebuilt == K_SUM_THIRD_SIXTH
    assert len({rebuilt, K_SUM_THIRD_SIXTH}) == K_PROBE_COUNT_ONE
    assert hash(rebuilt) == hash(K_SUM_THIRD_SIXTH)


# CEP:WHAT: The typing rules: integer sums stay integer, division widens to rational, sqrt is real, literals split by denominator, negation keeps its operand kind.
# CEP:WHY: design.md section 13 (integer operations stay exact; results widen by the lattice).
# CEP:STATUS: complete
# CEP:FAILURE: any inferred kind disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant-size expressions.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_infer_type_rules():
    int_sum = Binary(op=BinaryOp.ADD, left=K_LIT_TWO, right=K_LIT_THREE)
    int_div = Binary(op=BinaryOp.DIV, left=K_LIT_TWO, right=K_LIT_THREE)
    assert infer_type(int_sum).kind is ExprKind.INTEGER
    assert infer_type(int_div).kind is ExprKind.RATIONAL
    assert infer_type(K_EXPR_SQRT_X).kind is ExprKind.REAL
    assert infer_type(K_EXPR_LOG_X).kind is ExprKind.REAL
    assert infer_type(K_LIT_THIRD).kind is ExprKind.RATIONAL
    assert infer_type(K_LIT_TWO).kind is ExprKind.INTEGER
    assert infer_type(K_EXPR_NEG_X).kind is ExprKind.RATIONAL


# CEP:WHAT: Negative powers widen the inferred kind to at least RATIONAL while non-negative powers follow the base kind.
# CEP:WHY: design.md section 13 (types preserve domain semantics): a negative integer power is a division in disguise, so an integer base with exponent minus one evaluates to rational values and the judgment must not claim INTEGER exactness for them.
# CEP:STATUS: complete
# CEP:FAILURE: any inferred kind disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant-size expressions.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_negative_power_widens_type_to_rational():
    reciprocal = Power(base=K_LIT_TWO, exponent=K_EXP_MINUS_ONE)
    square = Power(base=K_LIT_TWO, exponent=K_POWER_TWO)
    assert infer_type(reciprocal).kind is ExprKind.RATIONAL
    assert infer_type(square).kind is ExprKind.INTEGER


# CEP:WHAT: infer_type raises TypeError for an object outside the six node constructors, and evaluate_condition raises TypeError for an object outside the six condition constructors.
# CEP:WHY: design.md no-silent-assumptions law and the CEP:FAILURE declarations of ast.py and domains.py: the declared failure behavior must be the real behavior, so the foreign-shape raises are verified mechanically.
# CEP:STATUS: complete
# CEP:FAILURE: a missing raise fails the test.
# CEP:ASSUMES: a bare Fraction is not an AST node; a bare string is not a condition.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_foreign_shapes_raise_type_error():
    with pytest.raises(TypeError):
        infer_type(K_THIRD)
    with pytest.raises(TypeError):
        evaluate_condition("bogus", K_VALUATION_XY)


# CEP:WHAT: The lattice join is commutative and associative over the three kinds.
# CEP:WHY: design.md section 13.2 (associative and commutative normalization) is underwritten by a join that behaves as a lattice; the property is checked mechanically rather than assumed from the max implementation.
# CEP:STATUS: complete
# CEP:FAILURE: any join disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_kind_lattice_join_is_associative_and_commutative():
    first, second, third = ExprKind.INTEGER, ExprKind.RATIONAL, ExprKind.REAL
    assert join_kinds(first, second) is join_kinds(second, first)
    assert join_kinds(join_kinds(first, second), third) is join_kinds(first, join_kinds(second, third))


# CEP:WHAT: The well-typedness checker accepts valid trees and rejects foreign field types.
# CEP:WHY: design.md section 13 keeps type information in the representation; the checker rejects bad field types instead of letting them reach evaluation.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant-size expressions.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_is_well_typed_flags_foreign_shapes():
    assert is_well_typed(K_SUM_THIRD_SIXTH)
    assert is_well_typed(K_EXPR_LOG_X)
    assert not is_well_typed(K_THIRD)
    broken_power = Power(base=K_VAR_X, exponent=K_FLOAT_EXPONENT)
    assert not is_well_typed(broken_power)


# CEP:WHAT: Free variables, substitution, size, and depth behave as declared, and substitution is whole-variable replacement.
# CEP:WHY: design.md section 14 (substitution capability); measurement utilities back the termination arguments.
# CEP:STATUS: complete
# CEP:FAILURE: any variable-set, size, or depth disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant-size expressions.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_free_variables_and_substitution():
    quadratic = Binary(op=BinaryOp.ADD, left=Power(base=K_VAR_X, exponent=K_POWER_TWO), right=Binary(op=BinaryOp.MUL, left=K_LIT_TWO, right=K_VAR_X))
    assert free_variables(quadratic) == ("x",)
    replacement = Binary(op=BinaryOp.ADD, left=K_VAR_Y, right=K_LIT_ONE)
    substituted = substitute_variables(quadratic, {"x": replacement})
    assert free_variables(substituted) == ("y",)
    assert expression_size(substituted) > expression_size(quadratic)
    assert expression_depth(Power(base=K_VAR_X, exponent=K_POWER_TWO)) == K_POWER_TWO


# CEP:WHAT: The pretty-printer produces unambiguous precedence-aware strings for the anchor shapes.
# CEP:WHY: design.md section 13 requires an inspectable representation with exactly one conventional parse per string.
# CEP:STATUS: complete
# CEP:FAILURE: any rendering disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant-size expressions.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_render_expression_is_unambiguous():
    rational = Binary(op=BinaryOp.DIV, left=Binary(op=BinaryOp.SUB, left=Power(base=K_VAR_X, exponent=K_POWER_TWO), right=K_LIT_ONE), right=Binary(op=BinaryOp.SUB, left=K_VAR_X, right=K_LIT_ONE))
    assert render_expression(rational) == "(x^2 - 1) / (x - 1)"
    assert render_expression(FuncCall(name=FuncName.SQRT, argument=Power(base=K_VAR_X, exponent=K_POWER_TWO))) == "sqrt(x^2)"
    assert render_expression(K_EXPR_ABS_X) == "abs(x)"
    assert render_expression(Unary(op=UnaryOp.NEG, operand=Power(base=K_VAR_X, exponent=K_POWER_TWO))) == "-x^2"
    assert render_expression(Power(base=K_EXPR_NEG_X, exponent=K_POWER_TWO)) == "(-x)^2"
    assert render_expression(Binary(op=BinaryOp.SUB, left=K_VAR_X, right=Binary(op=BinaryOp.SUB, left=K_VAR_Y, right=K_VAR_Z))) == "x - (y - z)"
    assert render_expression(Binary(op=BinaryOp.ADD, left=Binary(op=BinaryOp.MUL, left=K_LIT_THREE, right=Power(base=K_VAR_X, exponent=K_POWER_TWO)), right=K_LIT_TWO)) == "3 * x^2 + 2"
    assert render_expression(K_SUM_THIRD_SIXTH) == "1/3 + 1/6"


# CEP:WHAT: Domain collection anchors: log collects Pos, division collects NeZero, sqrt collects Nonneg, negative powers collect NeZero of the base, and nesting collects recursively.
# CEP:WHY: design.md section 60: domain preservation for log, division, and sqrt; design.md section 13 for negative exponents.
# CEP:STATUS: complete
# CEP:FAILURE: any collected-condition disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant-size expressions.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_domain_collection_anchors():
    assert collect_domain_requirements(K_EXPR_LOG_X) == (Pos(subject=K_VAR_X),)
    assert collect_domain_requirements(K_EXPR_DIV_XY) == (NeZero(subject=K_VAR_Y),)
    assert collect_domain_requirements(K_EXPR_SQRT_X) == (Nonneg(subject=K_VAR_X),)
    negative_power = Power(base=K_VAR_X, exponent=K_EXP_MINUS_ONE)
    assert collect_domain_requirements(negative_power) == (NeZero(subject=K_VAR_X),)
    nested = Binary(op=BinaryOp.DIV, left=K_EXPR_LOG_X, right=K_VAR_Y)
    assert collect_domain_requirements(nested) == (NeZero(subject=K_VAR_Y), Pos(subject=K_VAR_X))


# CEP:WHAT: Domain collection raises DomainViolation for division by a literal zero.
# CEP:WHY: design.md section 13: integer division by literal zero is invalid outright, not a condition that never holds.
# CEP:STATUS: complete
# CEP:FAILURE: a silent collection result fails the test.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_domain_collection_rejects_literal_zero_division():
    invalid = Binary(op=BinaryOp.DIV, left=K_VAR_X, right=K_LIT_ZERO)
    with pytest.raises(DomainViolation):
        collect_domain_requirements(invalid)


# CEP:ID: CS-082
# CEP:WHAT: Condition evaluation is exact over Fractions for atoms, conjunctions, disjunctions, and negations.
# CEP:WHY: design.md section 13.1: exact arithmetic everywhere, including condition truth.
# CEP:STATUS: complete
# CEP:FAILURE: any truth-value disagreement fails.
# CEP:ASSUMES: valuations cover the free variables.
# CEP:COST: constant-size conditions.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_evaluate_condition_exact():
    difference = Binary(op=BinaryOp.SUB, left=K_VAR_X, right=K_LIT_ONE)
    assert evaluate_condition(K_COND_NONNEG_X, K_VALUATION_X_HALF)
    assert not evaluate_condition(K_COND_NONNEG_X, K_VALUATION_X_NEG)
    assert not evaluate_condition(NeZero(subject=difference), K_VALUATION_X_ONE)
    assert evaluate_condition(NeZero(subject=difference), K_VALUATION_X_HALF)
    conjunction = AndCondition(parts=(K_COND_POS_X, K_COND_NEZERO_X))
    assert evaluate_condition(conjunction, K_VALUATION_X_HALF)
    assert evaluate_condition(NotCondition(part=K_COND_POS_X), K_VALUATION_X_NEG)
    assert not evaluate_condition(OrCondition(parts=(K_COND_POS_X, K_COND_NONNEG_X)), K_VALUATION_X_NEG)
    assert evaluate_condition(OrCondition(parts=(K_COND_POS_X, K_COND_NONNEG_X)), K_VALUATION_X_ONE)


# CEP:WHAT: Sampling rejects an impossible conjunction and refuses to claim anything about satisfiable or undecidable conditions.
# CEP:WHY: design.md no-silent-assumptions law: sampling only rejects, never proves; a False return is not evidence of satisfiability.
# CEP:STATUS: complete
# CEP:FAILURE: any wrong rejection verdict fails.
# CEP:ASSUMES: the fixed exact rational grid.
# CEP:COST: bounded grid evaluation.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_sampling_rejects_impossible_conjunction():
    impossible = AndCondition(parts=(Pos(subject=K_VAR_X), Pos(subject=K_EXPR_NEG_X)))
    assert is_rejected_by_sampling(impossible)
    assert not is_rejected_by_sampling(K_COND_NONNEG_X)
    assert not is_rejected_by_sampling(Pos(subject=K_LIT_ONE))


# CEP:WHAT: The implication fragment: literal-grounded pairs decide exactly, same-subject atoms decide by sign strength, conjunctions decide through any part, and the rest stays undecided.
# CEP:WHY: design.md section 14 (assumption-aware rewriting needs entailment) with an explicit undecided marker outside the fragment.
# CEP:STATUS: complete
# CEP:FAILURE: any decided-value disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant-size conditions.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_condition_implies_decidable_fragment():
    assert condition_implies(Pos(subject=K_LIT_ONE), Nonneg(subject=K_LIT_ONE)) is True
    assert condition_implies(Nonneg(subject=K_LIT_ZERO), Pos(subject=K_LIT_ZERO)) is False
    assert condition_implies(K_COND_NONNEG_X, K_COND_POS_X) is False
    assert condition_implies(K_COND_POS_X, K_COND_NONNEG_X) is True
    assert condition_implies(K_COND_NEZERO_X, K_COND_POS_X) is None
    assert condition_implies(K_COND_NONNEG_X, K_COND_NONNEG_X) is True
    conjunction = AndCondition(parts=(K_COND_POS_X, K_COND_NONNEG_X))
    assert condition_implies(conjunction, K_COND_POS_X) is True


# CEP:WHAT: Same-subject atom implication over a composite subject stays undecided: Nonneg(x squared plus 1) to Pos(x squared plus 1) returns None, not False.
# CEP:WHY: design.md no-silent-assumptions law: the zero witness that refutes Nonneg to Pos is only valid when the subject can attain zero, which the composite x squared plus 1 never does; the undecided marker is returned instead of an unjustified False verdict.
# CEP:STATUS: complete
# CEP:FAILURE: a decided False for the composite subject fails the test.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_composite_subject_implication_stays_undecided():
    subject = Binary(op=BinaryOp.ADD, left=Power(base=K_VAR_X, exponent=K_POWER_TWO), right=K_LIT_ONE)
    assert condition_implies(Nonneg(subject=subject), Pos(subject=subject)) is None
    assert condition_implies(Pos(subject=subject), Nonneg(subject=subject)) is True


# CEP:WHAT: The expression layer exposes its public surface through the package import.
# CEP:WHY: design.md section 37: the package initializer is the documented import path of the layer.
# CEP:STATUS: complete
# CEP:FAILURE: an import error fails the test.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_package_exports_expression_modules():
    from prn_core.mathematics import expressions
    assert expressions.ast.render_expression(K_VAR_X) == "x"
    assert expressions.types.join_kinds(ExprKind.INTEGER, ExprKind.REAL) is ExprKind.REAL
    assert expressions.domains.evaluate_condition(K_COND_POS_X, K_VALUATION_X_ONE)
