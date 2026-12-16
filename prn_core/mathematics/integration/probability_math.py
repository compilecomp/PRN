# CEP:FILE: prn_core/mathematics/integration/probability_math.py
# CEP:WHAT: The mathematics-to-probability bridge of design.md section 27: the exact chain marginal P(C=1), the exact joint P(A=1,C=1), the exact conditional quotient, the exact expectation of a finite distribution, and the exact constraint indicator of design.md section 25, each derived by assembling expression-AST nodes over Fraction literals and evaluating the assembled tree through the exact evaluator.
# CEP:WHY: design.md section 27 (probabilistic mathematical reasoning: deriving conditional distributions, verifying probability normalization, deriving posterior relationships) and design.md section 25 (the exact constraint factor gives valid states weight one and invalid states weight zero, and must not be confused with a soft factor) are implemented on top of the typed expression AST and the exact evaluator rather than ad hoc Fraction arithmetic, honoring the design.md section 13.1 mandate that exact rational arithmetic is the default backend that floating-point arithmetic must never silently replace.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the offending parameter for a non-Fraction input, a probability outside the closed unit interval, a conditional joint that is negative or exceeds its marginal, a values or probabilities argument that is not a list or tuple, mismatched value and probability lengths, a non-Fraction sequence entry, a negative probability, probabilities that do not sum to exactly one, a zero conditioning marginal, and a non-bool constraint condition; no result is ever silently defaulted.
# CEP:ASSUMES: every probability argument is an exact fractions.Fraction, with the unit-interval and event-space order gates enforced by explicit checks; the assembled expressions are closed (variable-free) by construction because only Literal nodes are assembled, so the empty valuation suffices for evaluation and is never mutated.
# CEP:COST: constant-size AST construction plus one exact evaluation for the chain, joint, conditional, and indicator derivations; linear in the number of expectation terms; all arithmetic is exact.
# CEP:EVIDENCE: tests/test_probability_math.py.
# CEP:SECURITY: no untrusted input; deterministic.

"""Exact probability derivations through the typed expression AST.

This module is the bridge of design.md section 27: the marginal, the joint,
and the conditional of the three-variable chain A -> B -> C, the expectation
of a finite exact distribution, and the exact constraint factor of design.md
section 25 are assembled as expression trees whose leaves are Fraction
literals and whose internal nodes are Binary operations, then evaluated by
prn_core.mathematics.symbolic.algebra.evaluate_exact. The derivations are
therefore genuinely mathematical reasoning over the mathematics core, and
every returned value is an exact Fraction (design.md section 13.1).
"""

from fractions import Fraction

import types

from prn_core.mathematics.expressions.ast import Binary
from prn_core.mathematics.expressions.ast import BinaryOp
from prn_core.mathematics.expressions.ast import Literal
from prn_core.mathematics.symbolic.algebra import evaluate_exact

# The exact zero and one of the probability scale.
K_ZERO: Fraction = Fraction(0)
K_ONE: Fraction = Fraction(1)

# The empty valuation under which a closed (variable-free) expression evaluates;
# frozen read-only so no caller can mutate the shared evaluation environment.
K_CLOSED_VALUATION: types.MappingProxyType = types.MappingProxyType({})


# CEP:WHAT: Validates that one probability argument is an exact Fraction in the closed unit interval, naming the offending parameter on failure.
# CEP:WHY: design.md section 13.1 forbids floating-point values silently passing as exact ones, and the failure discipline requires every assumption to be enforced by an explicit check that reports the caller-facing parameter name.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the parameter when the value is not a Fraction or lies outside the closed unit interval.
# CEP:ASSUMES: the caller passes the caller-facing parameter name.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_probability_math.py::test_out_of_range_probabilities_raise and tests/test_probability_math.py::test_non_fraction_inputs_raise.
# CEP:SECURITY: no untrusted input.
def _require_unit_interval_fraction(value, parameter_name):
    if not isinstance(value, Fraction):
        raise ValueError(parameter_name + " must be an exact fractions.Fraction")
    if value < K_ZERO or value > K_ONE:
        raise ValueError(parameter_name + " must lie in the closed unit interval [0, 1]")


# CEP:WHAT: Validates that one exact-arithmetic argument is an exact Fraction, naming the offending parameter on failure.
# CEP:WHY: The conditional quotient and the expectation terms take exact rational masses whose exactness is a design.md section 13.1 assumption, enforced by an explicit type check instead of silent coercion.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the parameter when the value is not a Fraction.
# CEP:ASSUMES: the caller passes the caller-facing parameter name.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_probability_math.py::test_non_fraction_inputs_raise.
# CEP:SECURITY: no untrusted input.
def _require_fraction(value, parameter_name):
    if not isinstance(value, Fraction):
        raise ValueError(parameter_name + " must be an exact fractions.Fraction")


# CEP:ID: CS-140
# CEP:WHAT: Derives the exact chain marginal P(C=1) of the three-variable network A -> B -> C as the four-term expansion over the (A, B) parent assignments, assembled as an expression AST and evaluated through the exact evaluator.
# CEP:WHY: design.md section 27 requires deriving conditional distributions by mathematical reasoning; the marginal is the sum p*b1*c1 + p*(1-b1)*c0 + (1-p)*b0*c1 + (1-p)*(1-b0)*c0 (the expansion of design.md section 59 and of the corrected regression record), built from Literal and Binary nodes with the complements as subtraction nodes and evaluated by evaluate_exact, so the derivation runs through the mathematics core under exact rational arithmetic (design.md section 13.1) and never through in-place Fraction multiplication.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the parameter for any non-Fraction input or any input outside the closed unit interval.
# CEP:ASSUMES: prior_one is P(A=1), cpt_b_given_a1 is P(B=1|A=1), cpt_b_given_a0 is P(B=1|A=0), cpt_c_given_b1 is P(C=1|B=1), and cpt_c_given_b0 is P(C=1|B=0).
# CEP:COST: constant-size AST construction plus one exact evaluation.
# CEP:EVIDENCE: tests/test_probability_math.py::test_regression_chain_marginal_joint_conditional.
# CEP:SECURITY: no untrusted input; deterministic.
def chain_marginal_probability(prior_one, cpt_b_given_a1, cpt_b_given_a0, cpt_c_given_b1, cpt_c_given_b0):
    _require_unit_interval_fraction(prior_one, "prior_one")
    _require_unit_interval_fraction(cpt_b_given_a1, "cpt_b_given_a1")
    _require_unit_interval_fraction(cpt_b_given_a0, "cpt_b_given_a0")
    _require_unit_interval_fraction(cpt_c_given_b1, "cpt_c_given_b1")
    _require_unit_interval_fraction(cpt_c_given_b0, "cpt_c_given_b0")
    prior_node = Literal(value=prior_one)
    b_given_a_one_node = Literal(value=cpt_b_given_a1)
    b_given_a_zero_node = Literal(value=cpt_b_given_a0)
    c_given_b_one_node = Literal(value=cpt_c_given_b1)
    c_given_b_zero_node = Literal(value=cpt_c_given_b0)
    prior_complement_node = Binary(op=BinaryOp.SUB, left=Literal(value=K_ONE), right=prior_node)
    b_given_a_one_complement_node = Binary(op=BinaryOp.SUB, left=Literal(value=K_ONE), right=b_given_a_one_node)
    b_given_a_zero_complement_node = Binary(op=BinaryOp.SUB, left=Literal(value=K_ONE), right=b_given_a_zero_node)
    term_a_one_b_one = Binary(op=BinaryOp.MUL, left=Binary(op=BinaryOp.MUL, left=prior_node, right=b_given_a_one_node), right=c_given_b_one_node)
    term_a_one_b_zero = Binary(op=BinaryOp.MUL, left=Binary(op=BinaryOp.MUL, left=prior_node, right=b_given_a_one_complement_node), right=c_given_b_zero_node)
    term_a_zero_b_one = Binary(op=BinaryOp.MUL, left=Binary(op=BinaryOp.MUL, left=prior_complement_node, right=b_given_a_zero_node), right=c_given_b_one_node)
    term_a_zero_b_zero = Binary(op=BinaryOp.MUL, left=Binary(op=BinaryOp.MUL, left=prior_complement_node, right=b_given_a_zero_complement_node), right=c_given_b_zero_node)
    pair_one = Binary(op=BinaryOp.ADD, left=term_a_one_b_one, right=term_a_one_b_zero)
    pair_two = Binary(op=BinaryOp.ADD, left=term_a_zero_b_one, right=term_a_zero_b_zero)
    marginal_expression = Binary(op=BinaryOp.ADD, left=pair_one, right=pair_two)
    return evaluate_exact(marginal_expression, K_CLOSED_VALUATION)


# CEP:ID: CS-142
# CEP:WHAT: Derives the exact joint P(A=1, C=1) of the chain as p*(b1*c1 + (1-b1)*c0), the weighted sum over the B assignments given A=1, assembled as an expression AST and evaluated through the exact evaluator.
# CEP:WHY: design.md section 27 lists deriving posterior relationships, and this joint is the numerator of the posterior of A given C; conditioning on A=1 means the derivation reads the A=1 branch of the CPT (P(B=0|A=1) is the subtraction node 1-b1), so the full network signature is validated while the A=0 parameter is not read, and the weighted sum is built from Literal and Binary nodes and evaluated by evaluate_exact under exact rational arithmetic (design.md section 13.1).
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the parameter for any non-Fraction input or any input outside the closed unit interval.
# CEP:ASSUMES: the parameters carry the same chain semantics as chain_marginal_probability; cpt_b_given_a0 is validated for network consistency and is not read by the A=1 conditioning branch.
# CEP:COST: constant-size AST construction plus one exact evaluation.
# CEP:EVIDENCE: tests/test_probability_math.py::test_regression_chain_marginal_joint_conditional.
# CEP:SECURITY: no untrusted input; deterministic.
def joint_marginal_probability(prior_one, cpt_b_given_a1, cpt_b_given_a0, cpt_c_given_b1, cpt_c_given_b0):
    _require_unit_interval_fraction(prior_one, "prior_one")
    _require_unit_interval_fraction(cpt_b_given_a1, "cpt_b_given_a1")
    _require_unit_interval_fraction(cpt_b_given_a0, "cpt_b_given_a0")
    _require_unit_interval_fraction(cpt_c_given_b1, "cpt_c_given_b1")
    _require_unit_interval_fraction(cpt_c_given_b0, "cpt_c_given_b0")
    prior_node = Literal(value=prior_one)
    b_given_a_one_node = Literal(value=cpt_b_given_a1)
    b_given_a_one_complement_node = Binary(op=BinaryOp.SUB, left=Literal(value=K_ONE), right=b_given_a_one_node)
    c_given_b_one_node = Literal(value=cpt_c_given_b1)
    c_given_b_zero_node = Literal(value=cpt_c_given_b0)
    weight_b_one = Binary(op=BinaryOp.MUL, left=b_given_a_one_node, right=c_given_b_one_node)
    weight_b_zero = Binary(op=BinaryOp.MUL, left=b_given_a_one_complement_node, right=c_given_b_zero_node)
    inner_sum = Binary(op=BinaryOp.ADD, left=weight_b_one, right=weight_b_zero)
    joint_expression = Binary(op=BinaryOp.MUL, left=prior_node, right=inner_sum)
    return evaluate_exact(joint_expression, K_CLOSED_VALUATION)


# CEP:WHAT: Derives the exact conditional probability joint/marginal as a division node in the expression AST, evaluated through the exact evaluator.
# CEP:WHY: design.md section 27 lists deriving conditional distributions and posterior relationships; the quotient is built as a Binary division of two Literal nodes and evaluated by evaluate_exact, and the zero-marginal case and the out-of-event-space masses are explicit declared failures instead of a silent default, a propagated domain error, or a plausible-looking value outside the unit interval.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the parameter when either input is not a Fraction; raises ValueError when marginal_probability is exactly zero; raises ValueError when joint_probability is negative or exceeds marginal_probability, because a conditional probability is a ratio of event-space masses.
# CEP:ASSUMES: joint_probability and marginal_probability are exact Fraction masses of the same event space with 0 <= joint <= marginal, enforced by explicit type and order checks.
# CEP:COST: constant-size AST construction plus one exact evaluation.
# CEP:EVIDENCE: tests/test_probability_math.py::test_regression_chain_marginal_joint_conditional and the zero-marginal and event-space rejection tests.
# CEP:SECURITY: no untrusted input; deterministic.
def conditional_probability(joint_probability, marginal_probability):
    _require_fraction(joint_probability, "joint_probability")
    _require_fraction(marginal_probability, "marginal_probability")
    if marginal_probability == K_ZERO:
        raise ValueError("marginal_probability is zero, so the conditional probability is undefined")
    if joint_probability < K_ZERO:
        raise ValueError("joint_probability is negative, which is not an event-space mass")
    if joint_probability > marginal_probability:
        raise ValueError(
            "joint_probability exceeds marginal_probability, so the inputs are not"
            " masses of the same event space"
        )
    quotient_expression = Binary(op=BinaryOp.DIV, left=Literal(value=joint_probability), right=Literal(value=marginal_probability))
    return evaluate_exact(quotient_expression, K_CLOSED_VALUATION)


# CEP:ID: CS-141
# CEP:WHAT: Computes the exact expectation of a finite distribution as the weighted sum of the outcomes, assembled term by term as an expression AST and evaluated through the exact evaluator, after a normalization gate that verifies the weights in exact Fraction arithmetic.
# CEP:WHY: design.md section 27 lists verifying probability normalization among the probabilistic mathematical reasoning tasks, so the weights are checked to sum to exactly one by Fraction equality before any computation, and the weighted sum v_i*p_i is built from Literal and Binary nodes and evaluated by evaluate_exact, keeping the expectation exact per design.md section 13.1.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when values or probabilities is not a list or tuple, when the lengths differ, when an entry is not a Fraction, when a probability is negative, or when the probabilities do not sum to exactly one.
# CEP:ASSUMES: values and probabilities are equally long list-or-tuple sequences of exact Fractions with non-negative weights summing to exactly one, each property enforced by an explicit check; the empty sequence is rejected by the normalization gate, so the term list is never empty at assembly time.
# CEP:COST: linear in the number of terms for validation and AST assembly plus one exact evaluation.
# CEP:EVIDENCE: tests/test_probability_math.py::test_fair_die_expectation and the invalid-input tests of the same file.
# CEP:SECURITY: no untrusted input; deterministic.
def expectation_exact(values, probabilities):
    if not isinstance(values, (list, tuple)):
        raise ValueError("values must be a list or tuple of exact fractions.Fraction")
    if not isinstance(probabilities, (list, tuple)):
        raise ValueError("probabilities must be a list or tuple of exact fractions.Fraction")
    if len(values) != len(probabilities):
        raise ValueError("values and probabilities must have the same length")
    for value in values:
        _require_fraction(value, "values entry")
    for probability in probabilities:
        _require_fraction(probability, "probabilities entry")
    for probability in probabilities:
        if probability < K_ZERO:
            raise ValueError("probabilities must be non-negative")
    total = K_ZERO
    for probability in probabilities:
        total = total + probability
    if total != K_ONE:
        raise ValueError("probabilities must sum to exactly one")
    weighted_expressions = []
    for value, probability in zip(values, probabilities):
        weighted_expressions.append(Binary(op=BinaryOp.MUL, left=Literal(value=value), right=Literal(value=probability)))
    sum_expression = weighted_expressions[0]
    for weighted_expression in weighted_expressions[1:]:
        sum_expression = Binary(op=BinaryOp.ADD, left=sum_expression, right=weighted_expression)
    return evaluate_exact(sum_expression, K_CLOSED_VALUATION)


# CEP:WHAT: Returns the exact constraint factor of design.md section 25: weight one when the constraint condition holds and weight zero when it fails.
# CEP:WHY: design.md section 25 fixes the exact (not soft) constraint-factor semantics that give invalid states zero probability, and the two factor kinds must not be confused; this is the exact indicator, deliberately distinct from any soft exponential factor, and the condition type is checked so the factor is only built from a decided boolean.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the condition is not a bool.
# CEP:ASSUMES: the condition is the decided boolean result of a constraint evaluation, enforced by an explicit type check.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_probability_math.py::test_constraint_indicator_semantics.
# CEP:SECURITY: no untrusted input; deterministic.
def constraint_indicator(condition):
    if not isinstance(condition, bool):
        raise ValueError("condition must be a bool for the exact constraint factor")
    if condition:
        return K_ONE
    return K_ZERO
