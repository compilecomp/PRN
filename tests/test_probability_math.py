# CEP:FILE: tests/test_probability_math.py
# CEP:WHAT: Tests of the mathematics-to-probability bridge: the corrected regression chain values (marginal 113/250, joint 37/125, conditional 74/113), an independent asymmetric second network, a degenerate certainty network, the fair-die expectation, the exact constraint indicator, and every invalid-input failure path.
# CEP:WHY: design.md section 27 (probabilistic mathematical reasoning) and design.md section 25 (exact constraint-factor semantics) are the bridge's mandate, the corrected regression values are fixed by docs/waivers/design_regression_correction.md and formal/PrnCore/Regression.lean, and design.md section 13.1 requires exact rational arithmetic, so the references are hand-computed Fractions compared for exact equality and re-derived independently with plain Fraction arithmetic inside the tests.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement between the module output and a hand-computed reference, or any missing ValueError on an invalid input, fails.
# CEP:ASSUMES: fixture constants carry every non-trivial numeric literal per the magic-number ban; every reference is computed by hand, never by calling the module under test.
# CEP:COST: constant-size networks; no randomness, fully deterministic.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Probability-math bridge tests for the PRN mathematics core."""

from fractions import Fraction

import pytest

from prn_core.mathematics.integration.probability_math import chain_marginal_probability
from prn_core.mathematics.integration.probability_math import conditional_probability
from prn_core.mathematics.integration.probability_math import constraint_indicator
from prn_core.mathematics.integration.probability_math import expectation_exact
from prn_core.mathematics.integration.probability_math import joint_marginal_probability

# The exact zero and one of the probability scale.
K_ZERO: Fraction = Fraction(0)
K_ONE: Fraction = Fraction(1)

# The corrected regression CPT fractions (docs/waivers/design_regression_correction.md).
K_P_A_ONE: Fraction = Fraction(2, 5)
K_P_B_ONE_GIVEN_A_ONE: Fraction = Fraction(4, 5)
K_P_B_ONE_GIVEN_A_ZERO: Fraction = Fraction(1, 5)
K_P_C_ONE_GIVEN_B_ONE: Fraction = Fraction(9, 10)
K_P_C_ONE_GIVEN_B_ZERO: Fraction = Fraction(1, 10)

# The corrected regression answers, hand-computed from the four-term expansion.
K_MARGINAL_C_ONE: Fraction = Fraction(113, 250)
K_JOINT_A_ONE_C_ONE: Fraction = Fraction(37, 125)
K_CONDITIONAL_A_ONE_GIVEN_C_ONE: Fraction = Fraction(74, 113)

# The asymmetric second network, where one minus b1 differs from b0.
K_ALT_P_A_ONE: Fraction = Fraction(1, 2)
K_ALT_B_ONE_GIVEN_A_ONE: Fraction = Fraction(1, 2)
K_ALT_B_ONE_GIVEN_A_ZERO: Fraction = Fraction(1, 3)
K_ALT_C_ONE_GIVEN_B_ONE: Fraction = Fraction(1, 4)
K_ALT_C_ONE_GIVEN_B_ZERO: Fraction = Fraction(1, 5)

# The hand-computed answers of the asymmetric second network.
K_ALT_MARGINAL_C_ONE: Fraction = Fraction(53, 240)
K_ALT_JOINT_A_ONE_C_ONE: Fraction = Fraction(9, 80)
K_ALT_CONDITIONAL_A_ONE_GIVEN_C_ONE: Fraction = Fraction(27, 53)

# The uniform weight of one fair-die face.
K_DIE_WEIGHT: Fraction = Fraction(1, 6)

# The fair-die faces and their uniform weights.
K_DIE_VALUES: tuple = (Fraction(1), Fraction(2), Fraction(3), Fraction(4), Fraction(5), Fraction(6))
K_DIE_PROBABILITIES: tuple = (K_DIE_WEIGHT, K_DIE_WEIGHT, K_DIE_WEIGHT, K_DIE_WEIGHT, K_DIE_WEIGHT, K_DIE_WEIGHT)

# The hand-computed fair-die expectation.
K_DIE_EXPECTATION: Fraction = Fraction(7, 2)

# Invalid-input fixtures: a negative mass, a mass above one, a float, and short fractions.
K_NEGATIVE_HALF: Fraction = Fraction(-1, 2)
K_THREE_HALVES: Fraction = Fraction(3, 2)
K_HALF: Fraction = Fraction(1, 2)
K_THIRD: Fraction = Fraction(1, 3)
K_FLOAT_INPUT: float = 0.4

# The negative unit joint of the negative-joint rejection probe.
K_NEGATIVE_ONE: Fraction = Fraction(-1)

# The marginal of two of the negative-joint rejection probe.
K_TWO: Fraction = Fraction(2)


# CEP:ID: CS-171
# CEP:WHAT: The corrected regression chain: the module's marginal, joint, and conditional equal the hand-computed corrected values, which are also re-derived here with plain Fraction arithmetic.
# CEP:WHY: design.md section 27 makes the chain derivation a probabilistic mathematical reasoning task, and the corrected values 113/250, 37/125, and 74/113 are fixed by docs/waivers/design_regression_correction.md and formal/PrnCore/Regression.lean, so the module must reproduce them exactly.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement between the module output, the hand constants, or the independent Fraction recomputation fails.
# CEP:ASSUMES: the fixture constants are the corrected regression CPT values.
# CEP:COST: three module calls plus one independent recomputation.
# CEP:EVIDENCE: this file; the Lean counterpart is formal/PrnCore/Regression.lean.
# CEP:SECURITY: no untrusted input.
def test_regression_chain_marginal_joint_conditional():
    marginal = chain_marginal_probability(K_P_A_ONE, K_P_B_ONE_GIVEN_A_ONE, K_P_B_ONE_GIVEN_A_ZERO, K_P_C_ONE_GIVEN_B_ONE, K_P_C_ONE_GIVEN_B_ZERO)
    joint = joint_marginal_probability(K_P_A_ONE, K_P_B_ONE_GIVEN_A_ONE, K_P_B_ONE_GIVEN_A_ZERO, K_P_C_ONE_GIVEN_B_ONE, K_P_C_ONE_GIVEN_B_ZERO)
    conditional = conditional_probability(joint, marginal)
    assert marginal == K_MARGINAL_C_ONE
    assert joint == K_JOINT_A_ONE_C_ONE
    assert conditional == K_CONDITIONAL_A_ONE_GIVEN_C_ONE
    independent_marginal = (
        K_P_A_ONE * K_P_B_ONE_GIVEN_A_ONE * K_P_C_ONE_GIVEN_B_ONE
        + K_P_A_ONE * (K_ONE - K_P_B_ONE_GIVEN_A_ONE) * K_P_C_ONE_GIVEN_B_ZERO
        + (K_ONE - K_P_A_ONE) * K_P_B_ONE_GIVEN_A_ZERO * K_P_C_ONE_GIVEN_B_ONE
        + (K_ONE - K_P_A_ONE) * (K_ONE - K_P_B_ONE_GIVEN_A_ZERO) * K_P_C_ONE_GIVEN_B_ZERO
    )
    independent_joint = K_P_A_ONE * (K_P_B_ONE_GIVEN_A_ONE * K_P_C_ONE_GIVEN_B_ONE + (K_ONE - K_P_B_ONE_GIVEN_A_ONE) * K_P_C_ONE_GIVEN_B_ZERO)
    assert independent_marginal == K_MARGINAL_C_ONE
    assert independent_joint == K_JOINT_A_ONE_C_ONE
    assert independent_joint / independent_marginal == K_CONDITIONAL_A_ONE_GIVEN_C_ONE


# CEP:ID: CS-170
# CEP:WHAT: An asymmetric network where one minus b1 differs from b0: the module's three quantities equal the hand-computed references and the independent Fraction recomputation.
# CEP:WHY: The regression network alone cannot distinguish a derivation that confuses P(B=0|A=1) with P(B=1|A=0) because the two coincide there; this network breaks the coincidence, so the true law-of-total-probability expansion is the only way to pass.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement between the module output, the hand constants, or the independent recomputation fails.
# CEP:ASSUMES: the asymmetric fixture constants are valid CPT entries.
# CEP:COST: three module calls plus one independent recomputation.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_asymmetric_chain_hand_reference():
    marginal = chain_marginal_probability(K_ALT_P_A_ONE, K_ALT_B_ONE_GIVEN_A_ONE, K_ALT_B_ONE_GIVEN_A_ZERO, K_ALT_C_ONE_GIVEN_B_ONE, K_ALT_C_ONE_GIVEN_B_ZERO)
    joint = joint_marginal_probability(K_ALT_P_A_ONE, K_ALT_B_ONE_GIVEN_A_ONE, K_ALT_B_ONE_GIVEN_A_ZERO, K_ALT_C_ONE_GIVEN_B_ONE, K_ALT_C_ONE_GIVEN_B_ZERO)
    conditional = conditional_probability(joint, marginal)
    assert marginal == K_ALT_MARGINAL_C_ONE
    assert joint == K_ALT_JOINT_A_ONE_C_ONE
    assert conditional == K_ALT_CONDITIONAL_A_ONE_GIVEN_C_ONE
    independent_marginal = (
        K_ALT_P_A_ONE * K_ALT_B_ONE_GIVEN_A_ONE * K_ALT_C_ONE_GIVEN_B_ONE
        + K_ALT_P_A_ONE * (K_ONE - K_ALT_B_ONE_GIVEN_A_ONE) * K_ALT_C_ONE_GIVEN_B_ZERO
        + (K_ONE - K_ALT_P_A_ONE) * K_ALT_B_ONE_GIVEN_A_ZERO * K_ALT_C_ONE_GIVEN_B_ONE
        + (K_ONE - K_ALT_P_A_ONE) * (K_ONE - K_ALT_B_ONE_GIVEN_A_ZERO) * K_ALT_C_ONE_GIVEN_B_ZERO
    )
    independent_joint = K_ALT_P_A_ONE * (K_ALT_B_ONE_GIVEN_A_ONE * K_ALT_C_ONE_GIVEN_B_ONE + (K_ONE - K_ALT_B_ONE_GIVEN_A_ONE) * K_ALT_C_ONE_GIVEN_B_ZERO)
    assert independent_marginal == K_ALT_MARGINAL_C_ONE
    assert independent_joint == K_ALT_JOINT_A_ONE_C_ONE
    assert independent_joint / independent_marginal == K_ALT_CONDITIONAL_A_ONE_GIVEN_C_ONE


# CEP:WHAT: A degenerate all-certain network: the marginal, joint, and conditional are exactly one.
# CEP:WHY: The boundary probabilities zero and one exercise the subtraction and division nodes at the extremes of the closed unit interval, and certainty must propagate to certainty exactly.
# CEP:STATUS: complete
# CEP:FAILURE: any value other than one fails.
# CEP:ASSUMES: zero and one are valid CPT entries.
# CEP:COST: three module calls.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_degenerate_certainty_network():
    marginal = chain_marginal_probability(K_ONE, K_ONE, K_ZERO, K_ONE, K_ZERO)
    joint = joint_marginal_probability(K_ONE, K_ONE, K_ZERO, K_ONE, K_ZERO)
    conditional = conditional_probability(joint, marginal)
    assert marginal == K_ONE
    assert joint == K_ONE
    assert conditional == K_ONE


# CEP:WHAT: The fair-die expectation over faces one through six with uniform weights equals exactly seven halves.
# CEP:WHY: design.md section 27 lists expectation derivations among the probabilistic mathematical reasoning tasks, and the exact answer seven halves must come out of the evaluator-built weighted sum, cross-checked by an independent plain-Fraction sum.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement with the hand constant or the independent recomputation fails.
# CEP:ASSUMES: the die weights are normalized, which the module gate also verifies.
# CEP:COST: one module call plus one independent recomputation.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_fair_die_expectation():
    die_expectation = expectation_exact(K_DIE_VALUES, K_DIE_PROBABILITIES)
    assert die_expectation == K_DIE_EXPECTATION
    independent_total = K_ZERO
    for value, probability in zip(K_DIE_VALUES, K_DIE_PROBABILITIES):
        independent_total = independent_total + value * probability
    assert independent_total == K_DIE_EXPECTATION


# CEP:WHAT: The exact constraint indicator returns one for a holding constraint and zero for a failing one, and rejects non-bool conditions.
# CEP:WHY: design.md section 25 fixes the exact (not soft) constraint-factor semantics: invalid states carry weight zero and valid states weight one, and the two factor kinds must not be confused; a non-bool condition is an invalid input.
# CEP:STATUS: complete
# CEP:FAILURE: any value other than the exact zero or one fails, or a missing ValueError on a non-bool condition.
# CEP:ASSUMES: the decided boolean is the constraint outcome.
# CEP:COST: two module calls plus one invalid call.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_constraint_indicator_semantics():
    assert constraint_indicator(True) == K_ONE
    assert constraint_indicator(False) == K_ZERO
    with pytest.raises(ValueError, match="bool"):
        constraint_indicator(K_FLOAT_INPUT)


# CEP:WHAT: Out-of-range probabilities (negative or above one) raise ValueError naming the offending parameter.
# CEP:WHY: The failure discipline requires invalid input to be rejected with a specific message instead of silently producing a value.
# CEP:STATUS: complete
# CEP:FAILURE: a missing ValueError, or a message without the parameter name, fails.
# CEP:ASSUMES: the other arguments are valid CPT entries.
# CEP:COST: three invalid module calls.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_out_of_range_probabilities_raise():
    with pytest.raises(ValueError, match="prior_one"):
        chain_marginal_probability(K_NEGATIVE_HALF, K_P_B_ONE_GIVEN_A_ONE, K_P_B_ONE_GIVEN_A_ZERO, K_P_C_ONE_GIVEN_B_ONE, K_P_C_ONE_GIVEN_B_ZERO)
    with pytest.raises(ValueError, match="cpt_b_given_a1"):
        chain_marginal_probability(K_P_A_ONE, K_THREE_HALVES, K_P_B_ONE_GIVEN_A_ZERO, K_P_C_ONE_GIVEN_B_ONE, K_P_C_ONE_GIVEN_B_ZERO)
    with pytest.raises(ValueError, match="cpt_c_given_b0"):
        joint_marginal_probability(K_P_A_ONE, K_P_B_ONE_GIVEN_A_ONE, K_P_B_ONE_GIVEN_A_ZERO, K_P_C_ONE_GIVEN_B_ONE, K_THREE_HALVES)


# CEP:WHAT: Conditioning on a zero marginal raises ValueError.
# CEP:WHY: The conditional joint/marginal is undefined at a zero denominator, and the module declares this as an explicit zero-division failure rather than propagating a domain error or silently defaulting.
# CEP:STATUS: complete
# CEP:FAILURE: a missing ValueError, or a message that does not report the zero, fails.
# CEP:ASSUMES: the joint is a valid Fraction mass.
# CEP:COST: one invalid module call.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_zero_marginal_conditional_raises():
    with pytest.raises(ValueError, match="zero"):
        conditional_probability(K_JOINT_A_ONE_C_ONE, K_ZERO)


# CEP:WHAT: The conditional quotient rejects non-event-space inputs: a joint above its marginal and a negative joint raise ValueError, while a valid half joint over a unit marginal returns the half itself as the positive control.
# CEP:WHY: design.md section 27 requires the conditional to be a ratio of same-event-space masses, so a joint that exceeds its marginal or a negative joint is not a probability mass and must be rejected explicitly rather than yielding a value outside the unit interval; the positive control pins the happy path next to the rejections.
# CEP:STATUS: complete
# CEP:FAILURE: a missing raise, a message without the exceeds or negative fragment, or a wrong positive-control value fails.
# CEP:ASSUMES: the zero-marginal rejection is already covered by test_zero_marginal_conditional_raises.
# CEP:COST: two invalid module calls plus one valid one.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_conditional_probability_rejects_non_event_space_inputs():
    with pytest.raises(ValueError, match="exceeds"):
        conditional_probability(K_THREE_HALVES, K_ONE)
    with pytest.raises(ValueError, match="negative"):
        conditional_probability(K_NEGATIVE_ONE, K_TWO)
    assert conditional_probability(K_HALF, K_ONE) == K_HALF


# CEP:WHAT: Mismatched value and probability lengths raise ValueError.
# CEP:WHY: A weighted sum over different-indexed sequences is meaningless, so the length mismatch is rejected explicitly instead of truncating.
# CEP:STATUS: complete
# CEP:FAILURE: a missing ValueError, or a message that does not report the length rule, fails.
# CEP:ASSUMES: both sequences contain valid Fractions.
# CEP:COST: one invalid module call.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_mismatched_lengths_raise():
    with pytest.raises(ValueError, match="same length"):
        expectation_exact([K_ONE], [K_HALF, K_HALF])


# CEP:WHAT: A negative probability entry raises ValueError even when the weights sum to one.
# CEP:WHY: A negative mass is never a probability, and the sign gate must fire independently of the normalization gate (the fixture weights sum to exactly one).
# CEP:STATUS: complete
# CEP:FAILURE: a missing ValueError, or a message that does not report non-negativity, fails.
# CEP:ASSUMES: the fixture weights sum to one so only the sign gate can fire.
# CEP:COST: one invalid module call.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_negative_probability_raises():
    with pytest.raises(ValueError, match="non-negative"):
        expectation_exact([K_ONE, K_ONE], [K_NEGATIVE_HALF, K_THREE_HALVES])


# CEP:WHAT: Probabilities that do not sum to exactly one raise ValueError.
# CEP:WHY: design.md section 27 lists verifying probability normalization; the fixture weights are non-negative and sum to five sixths, so only the exact normalization gate can fire.
# CEP:STATUS: complete
# CEP:FAILURE: a missing ValueError, or a message that does not report the exact-one rule, fails.
# CEP:ASSUMES: the fixture weights sum to five sixths.
# CEP:COST: one invalid module call.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_non_normalized_probabilities_raise():
    with pytest.raises(ValueError, match="exactly one"):
        expectation_exact([K_ONE, K_ONE], [K_HALF, K_THIRD])


# CEP:WHAT: Non-Fraction inputs (floats) raise ValueError naming the offending parameter across the bridge functions.
# CEP:WHY: design.md section 13.1 forbids floating-point values silently passing as exact ones, so the type gate must reject a float prior, a float joint mass, and a float outcome value.
# CEP:STATUS: complete
# CEP:FAILURE: a missing ValueError, or a message without the parameter name, fails.
# CEP:ASSUMES: the remaining arguments are valid CPT entries.
# CEP:COST: three invalid module calls.
# CEP:EVIDENCE: this file.
# CEP:SECURITY: no untrusted input.
def test_non_fraction_inputs_raise():
    with pytest.raises(ValueError, match="prior_one"):
        chain_marginal_probability(K_FLOAT_INPUT, K_P_B_ONE_GIVEN_A_ONE, K_P_B_ONE_GIVEN_A_ZERO, K_P_C_ONE_GIVEN_B_ONE, K_P_C_ONE_GIVEN_B_ZERO)
    with pytest.raises(ValueError, match="joint_probability"):
        conditional_probability(K_FLOAT_INPUT, K_MARGINAL_C_ONE)
    with pytest.raises(ValueError, match="values entry"):
        expectation_exact([K_FLOAT_INPUT], [K_ONE])
