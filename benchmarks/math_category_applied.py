# CEP:FILE: benchmarks/math_category_applied.py
# CEP:WHAT: The PRN-Math-Applied category of PRN-MathBench (design.md section 46): applied problems solved through the PRN core - probability derivation and posterior relationships through the mathematics-to-probability bridge, scientific computation through the numerical quadrature engine, and constrained optimization through the golden-section optimizer with a declared penalty formulation - each checked against independent references (plain Fraction arithmetic, scipy.integrate.quad, and analytic constants).
# CEP:WHY: design.md section 46 defines the PRN-Math-Applied category (mathematical modeling, constrained optimization, probability derivation, scientific computation, mathematical analysis of probabilistic models) and sections 27 and 25 define the bridge the probability rows exercise; section 46.2 mandates independent references that never reuse prn_core code.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any deviation above its declared tolerance fails its row; a missing subsystem raises a RuntimeError from the adapter naming the module.
# CEP:ASSUMES: the probability_math bridge, the numerical quadrature, and the optimization subsystems are present and reached only through benchmarks/math_suite_adapter.py; the penalty weight is large enough that the penalized objective's minimum stays within the declared tolerance of the true constrained minimizer.
# CEP:COST: constant-time exact arithmetic per probability row; one quadrature and one golden-section run.
# CEP:EVIDENCE: the applied rows of the PRN-MathBench gate report.
# CEP:SECURITY: no untrusted input; deterministic (fixed fixture constants only).

"""PRN-Math-Applied: applied problems through the PRN core against independent references."""

import math
from fractions import Fraction

from scipy.integrate import quad

from benchmarks import math_suite_adapter as adapter
from benchmarks.math_suite_rows import outcome

# The regression network parameters as exact Fractions (design.md section 59).
K_PRIOR_ONE: Fraction = Fraction(2, 5)
K_CPT_B_A1: Fraction = Fraction(4, 5)
K_CPT_B_A0: Fraction = Fraction(1, 5)
K_CPT_C_B1: Fraction = Fraction(9, 10)
K_CPT_C_B0: Fraction = Fraction(1, 10)

# Independent hand-computed reference values of the regression network.
K_MARGINAL_REFERENCE: Fraction = Fraction(113, 250)
K_JOINT_REFERENCE: Fraction = Fraction(37, 125)
K_CONDITIONAL_REFERENCE: Fraction = Fraction(74, 113)

# The fair-die expectation problem constants (values as exact Fractions).
K_DIE_VALUES: tuple = tuple(Fraction(value) for value in range(1, 7))
K_DIE_WEIGHT: Fraction = Fraction(1, 6)
K_DIE_EXPECTATION_REFERENCE: Fraction = Fraction(7, 2)

# Scientific-computation quadrature constants: e to the minus x over [0, 2].
K_DECAY_LOW: float = 0.0
K_DECAY_HIGH: float = 2.0
K_DECAY_SUBINTERVALS: int = 2048
K_DECAY_TOLERANCE: float = 1e-6

# Constrained-optimization constants: minimize (x - 3/2) squared subject to x >= 5/2.
K_CONSTRAINED_CENTER: float = 1.5
K_CONSTRAINED_BOUND: float = 2.5
K_CONSTRAINED_LOW: float = 0.5
K_CONSTRAINED_HIGH: float = 4.0
K_CONSTRAINT_PENALTY: float = 10000.0
K_CONSTRAINED_TOLERANCE: float = 1e-3

# Float form of the literal 2 exponent base of the squared penalty.
K_PENALTY_EXPONENT: int = 2

# Violation floor of the constraint penalty (violations are non-negative).
K_PENALTY_FLOOR: float = 0.0

# Exact-rational comparison tolerance (Fraction equality is exact).
K_EXACT_TOLERANCE: float = 0.0


# CEP:ID: CS-128
# CEP:WHAT: The independent plain-Fraction reference of the regression marginal: the four-term expansion computed directly with fractions.Fraction arithmetic.
# CEP:WHY: The probability-derivation row must be judged by a reference that shares no code with the expression-AST bridge (design.md section 46.2), so this reference multiplies Fractions directly.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the regression network constants.
# CEP:COST: constant.
# CEP:EVIDENCE: the applied rows of the gate report.
# CEP:SECURITY: no untrusted input.
def reference_chain_marginal():
    p_not = Fraction(1) - K_PRIOR_ONE
    terms = (
        K_PRIOR_ONE * K_CPT_B_A1 * K_CPT_C_B1,
        K_PRIOR_ONE * (Fraction(1) - K_CPT_B_A1) * K_CPT_C_B0,
        p_not * K_CPT_B_A0 * K_CPT_C_B1,
        p_not * (Fraction(1) - K_CPT_B_A0) * K_CPT_C_B0,
    )
    return sum(terms)


# CEP:WHAT: The independent plain-Fraction reference of the regression joint P(A=1, C=1).
# CEP:WHY: The posterior row needs its own hand-computed reference independent of the bridge.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the regression network constants.
# CEP:COST: constant.
# CEP:EVIDENCE: the applied rows of the gate report.
# CEP:SECURITY: no untrusted input.
def reference_joint_marginal():
    return K_PRIOR_ONE * (
        K_CPT_B_A1 * K_CPT_C_B1 + (Fraction(1) - K_CPT_B_A1) * K_CPT_C_B0
    )


# CEP:WHAT: The plain-math float integrand of the scientific-computation row: e to the minus x.
# CEP:WHY: The quadrature row needs an independent scipy.integrate.quad reference over the same declared function (design.md section 47).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: float input.
# CEP:COST: constant.
# CEP:EVIDENCE: the applied rows of the gate report.
# CEP:SECURITY: no untrusted input.
def reference_decay_function(x_value):
    return math.exp(-x_value)


# CEP:WHAT: The penalized objective of the constrained-optimization row: (x - 3/2) squared plus the penalty weight times the squared constraint violation below the bound x >= 5/2.
# CEP:WHY: design.md section 46 applied category requires constrained optimization; the penalty formulation turns the constrained problem into an unimodal unconstrained objective the golden-section optimizer can minimize, with the analytic constrained minimizer as the reference.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: float input.
# CEP:COST: constant.
# CEP:EVIDENCE: the applied rows of the gate report.
# CEP:SECURITY: no untrusted input.
def constrained_objective(x_value):
    offset = x_value - K_CONSTRAINED_CENTER
    violation = max(K_PENALTY_FLOOR, K_CONSTRAINED_BOUND - x_value)
    return offset * offset + K_CONSTRAINT_PENALTY * violation ** K_PENALTY_EXPONENT


# CEP:ID: CS-176
# CEP:WHAT: Runs the PRN-Math-Applied category: probability derivation, posterior conditioning, model expectation, scientific quadrature, and constrained optimization rows with per-problem metrics.
# CEP:WHY: design.md section 46 PRN-Math-Applied with independent Fraction arithmetic, scipy.integrate.quad, and analytic constants as the references of section 46.2.
# CEP:STATUS: complete
# CEP:FAILURE: any exact deviation above 0 or any float deviation above its declared tolerance fails its row; a scipy reference whose own quad error bound reaches the declared tolerance raises ValueError so a degraded reference can never silently pass the quadrature row.
# CEP:ASSUMES: the adapter's probability, quadrature, and optimization wrappers delegate to the corresponding subsystems.
# CEP:COST: constant per problem plus one quadrature and one optimizer run.
# CEP:EVIDENCE: the applied rows of the gate report.
# CEP:SECURITY: no untrusted input.
def category_applied():
    marginal = adapter.chain_marginal_probability(
        K_PRIOR_ONE, K_CPT_B_A1, K_CPT_B_A0, K_CPT_C_B1, K_CPT_C_B0
    )
    marginal_reference = reference_chain_marginal()
    joint = adapter.joint_marginal_probability(
        K_PRIOR_ONE, K_CPT_B_A1, K_CPT_B_A0, K_CPT_C_B1, K_CPT_C_B0
    )
    joint_reference = reference_joint_marginal()
    conditional = adapter.conditional_probability(joint, marginal)
    expectation = adapter.expectation_exact(
        list(K_DIE_VALUES), [K_DIE_WEIGHT] * len(K_DIE_VALUES)
    )
    quadrature = adapter.quadrature_value(
        reference_decay_function, K_DECAY_LOW, K_DECAY_HIGH, K_DECAY_SUBINTERVALS
    )
    scipy_integral = quad(
        reference_decay_function, K_DECAY_LOW, K_DECAY_HIGH
    )
    if scipy_integral[1] >= K_DECAY_TOLERANCE:
        raise ValueError(
            "scipy reference error bound "
            + str(scipy_integral[1])
            + " is not below the declared tolerance "
            + str(K_DECAY_TOLERANCE)
        )
    minimizer = adapter.golden_section_minimum(
        constrained_objective, K_CONSTRAINED_LOW, K_CONSTRAINED_HIGH
    )
    rows = [
        outcome(
            "applied_probability_derivation",
            abs(float(marginal - marginal_reference)),
            K_EXACT_TOLERANCE,
            f"derived marginal {marginal} reference {marginal_reference}",
        ),
        outcome(
            "applied_marginal_regression_anchor",
            abs(float(marginal - K_MARGINAL_REFERENCE)),
            K_EXACT_TOLERANCE,
            f"derived marginal {marginal} anchor {K_MARGINAL_REFERENCE}",
        ),
        outcome(
            "applied_joint_probability",
            abs(float(joint - joint_reference)),
            K_EXACT_TOLERANCE,
            f"derived joint {joint} reference {joint_reference}",
        ),
        outcome(
            "applied_joint_anchor",
            abs(float(joint - K_JOINT_REFERENCE)),
            K_EXACT_TOLERANCE,
            f"derived joint {joint} anchor {K_JOINT_REFERENCE}",
        ),
        outcome(
            "applied_conditional_posterior",
            abs(float(conditional - K_CONDITIONAL_REFERENCE)),
            K_EXACT_TOLERANCE,
            f"derived conditional {conditional} anchor {K_CONDITIONAL_REFERENCE}",
        ),
        outcome(
            "applied_model_expectation",
            abs(float(expectation - K_DIE_EXPECTATION_REFERENCE)),
            K_EXACT_TOLERANCE,
            f"derived expectation {expectation} reference {K_DIE_EXPECTATION_REFERENCE}",
        ),
        outcome(
            "applied_science_quadrature",
            abs(quadrature - scipy_integral[0]),
            K_DECAY_TOLERANCE,
            "quadrature "
            + str(quadrature)
            + " scipy "
            + str(scipy_integral[0])
            + " with asserted scipy error bound "
            + str(scipy_integral[1])
            + " below "
            + str(K_DECAY_TOLERANCE),
        ),
        outcome(
            "applied_constrained_optimization",
            abs(minimizer - K_CONSTRAINED_BOUND),
            K_CONSTRAINED_TOLERANCE,
            f"minimizer {minimizer} analytic constrained optimum {K_CONSTRAINED_BOUND}",
        ),
    ]
    return "PRN-Math-Applied", rows
