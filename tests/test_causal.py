# CEP:FILE: tests/test_causal.py
# CEP:WHAT: Tests of the PRN-Causal subsystem (design.md section 67) over exact rational fixtures: the three-node confounded model where the level 1 conditional and the level 2 interventional distribution differ by an eighth while the backdoor adjustment recovers the interventional value exactly, the truncated factorization of the surgery model (normalization, per-assignment factorization without the intervened mechanism, and the point-mass mechanism of the intervened variable), the hand-computed level 3 counterfactual of a noisy outcome model whose value differs from both its observational and interventional counterparts, the unidentifiable effect whose positivity failure returns the Manski interval containing the true interventional value, the UNSUPPORTED refusal outside the stated conditions, the greedy discovery of the chain structure from its joint with the backwards candidate reported as rejected and never re-tested, the insufficient discovery status under an undecidable conditional-independence test, the loud ValueError on out-of-domain outcome and treatment values in the bound and adjustment kernels, and the validation airlock of malformed models.
# CEP:WHY: design.md section 67.5's formal targets are kernel-checked in Lean, and these tests pin the Python kernels against independently hand-computed fractions so every level 1, level 2, and level 3 quantity, every identification status, and every discovery status is exact ground truth rather than a sampled approximation.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: wrong probabilities, statuses, edges, or violations fail.
# CEP:ASSUMES: the fixtures are the module constants; every expected value is hand-computed exact arithmetic.
# CEP:COST: constant; full enumeration over fixtures of at most four binary variables.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Causal subsystem tests: association, intervention, counterfactual, identification, bounds, discovery."""

from fractions import Fraction

import pytest

from prn_core.causal.bounds import K_CONDITION_COVERAGE
from prn_core.causal.bounds import K_CONDITION_ORDER
from prn_core.causal.bounds import manski_bounds
from prn_core.causal.counterfactual import counterfactual_query
from prn_core.causal.discovery import conditional_independence
from prn_core.causal.discovery import greedy_discovery
from prn_core.causal.discovery import K_STATUS_DISCOVERED
from prn_core.causal.discovery import K_STATUS_INSUFFICIENT
from prn_core.causal.discovery import K_VERDICT_INDEPENDENT
from prn_core.causal.discovery import K_VERDICT_UNDECIDABLE
from prn_core.causal.identification import backdoor_adjustment
from prn_core.causal.identification import identify_effect
from prn_core.causal.identification import K_STATUS_BOUNDED
from prn_core.causal.identification import K_STATUS_IDENTIFIED
from prn_core.causal.identification import K_STATUS_UNSUPPORTED
from prn_core.causal.intervention import graph_surgery
from prn_core.causal.intervention import interventional_distribution
from prn_core.causal.intervention import intervention_query
from prn_core.causal.intervention import observational_conditional
from prn_core.causal.scm import CausalVariable
from prn_core.causal.scm import joint_distribution
from prn_core.causal.scm import mechanism_mass
from prn_core.causal.scm import Scm
from prn_core.causal.scm import validate_scm
from prn_core.causal.scm import variable_position

# Domain size of every fixture variable.
K_BINARY: int = 2

# Zero mass of accumulators.
K_ZERO_MASS: Fraction = Fraction(0)

# Hand fractions of the fixtures.
K_HALF: Fraction = Fraction(1, 2)
K_THIRD: Fraction = Fraction(1, 3)
K_TWO_THIRDS: Fraction = Fraction(2, 3)
K_THREE_QUARTERS: Fraction = Fraction(3, 4)
K_SEVEN_EIGHTHS: Fraction = Fraction(7, 8)
K_ONE_EIGHTH: Fraction = Fraction(1, 8)
K_THREE_EIGHTHS: Fraction = Fraction(3, 8)
K_FIVE_EIGHTHS: Fraction = Fraction(5, 8)

# Noise laws of the fixtures.
K_HALF_LAW: tuple = ((0, Fraction(1, 2)), (1, Fraction(1, 2)))
K_HALF_ONLY_LAW: tuple = ((0, Fraction(1, 2)),)
K_QUARTER_LAW: tuple = ((0, Fraction(1, 4)), (1, Fraction(1, 4)), (2, Fraction(1, 4)), (3, Fraction(1, 4)))
K_THIRD_LAW: tuple = ((0, Fraction(1, 3)), (1, Fraction(1, 3)), (2, Fraction(1, 3)))

# Mechanism thresholds of the fixtures (probability numerator over the law size).
K_CONF_X_THRESHOLD: tuple = (1, 3)
K_CONF_Y_THRESHOLD: tuple = ((1, 3), (2, 4))
K_UNID_Y_THRESHOLD: tuple = ((1, 2), (2, 3))
K_CF_Y_THRESHOLD: tuple = (2, 1)
K_CHAIN_THRESHOLD: tuple = (1, 3)
K_Q_THRESHOLD: tuple = (0, 2)
K_T_THRESHOLD: tuple = (0, 1, 2)

# Structural equations of the fixtures.
K_IDENTITY_EQUATION: object = lambda parent_values, noise: noise
K_PARENT_COPY_EQUATION: object = lambda parent_values, noise: parent_values[0]
K_CONF_X_EQUATION: object = lambda parent_values, noise: 1 if noise < K_CONF_X_THRESHOLD[parent_values[0]] else 0
K_CONF_Y_EQUATION: object = lambda parent_values, noise: 1 if noise < K_CONF_Y_THRESHOLD[parent_values[0]][parent_values[1]] else 0
K_UNID_Y_EQUATION: object = lambda parent_values, noise: 1 if noise < K_UNID_Y_THRESHOLD[parent_values[0]][parent_values[1]] else 0
K_CF_Y_EQUATION: object = lambda parent_values, noise: 1 if noise < K_CF_Y_THRESHOLD[parent_values[0]] else 0
K_CHAIN_CHILD_EQUATION: object = lambda parent_values, noise: 1 if noise < K_CHAIN_THRESHOLD[parent_values[0]] else 0
K_Q_EQUATION: object = lambda parent_values, noise: 1 if noise < K_Q_THRESHOLD[parent_values[0]] else 0
K_T_EQUATION: object = lambda parent_values, noise: 1 if noise < K_T_THRESHOLD[parent_values[0] + parent_values[1]] else 0
K_OUT_OF_RANGE_EQUATION: object = lambda parent_values, noise: 2

# Candidate edge sets of the discovery fixtures.
K_CHAIN_CANDIDATES: tuple = (("A", "B"), ("B", "C"), ("A", "C"))
K_BACKWARDS_CANDIDATES: tuple = (("A", "B"), ("B", "C"), ("A", "C"), ("C", "A"))
K_UNDECIDABLE_CANDIDATES: tuple = (("P", "Q"), ("P", "T"), ("Q", "T"), ("R", "T"))

# First value outside the binary domain of the fixture variables.
K_OUT_OF_DOMAIN_VALUE: int = K_BINARY

# Abduced noise assignments of the counterfactual fixture (one half each).
K_CF_NOISE_A: tuple = (1, 1)
K_CF_NOISE_B: tuple = (1, 2)
K_CF_POSTERIOR_COUNT: int = 2


# CEP:WHAT: Builds the three-node confounded fixture: the confounder Z (a fair coin), the treatment X whose mechanism is a quarter or three quarters by the confounder, and the outcome Y whose mechanism depends on both the treatment and the confounder.
# CEP:WHY: The confounder opens a backdoor path from X to Y, so the level 1 conditional P(Y|X) differs from the level 2 interventional P(Y|do(X)) by a hand-computed eighth while the backdoor adjustment over the full pre-treatment block recovers the interventional value exactly.
# CEP:STATUS: complete
# CEP:FAILURE: construction performs no validation; validate_scm is asserted in the tests.
# CEP:ASSUMES: the declared equations match the hand-computed mechanism tables.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers.
# CEP:SECURITY: no untrusted input.
def confounded_model():
    return Scm(
        variables=(
            CausalVariable(name="Z", domain=K_BINARY, parents=(), equation=K_IDENTITY_EQUATION, noise=K_HALF_LAW),
            CausalVariable(name="X", domain=K_BINARY, parents=("Z",), equation=K_CONF_X_EQUATION, noise=K_QUARTER_LAW),
            CausalVariable(name="Y", domain=K_BINARY, parents=("X", "Z"), equation=K_CONF_Y_EQUATION, noise=K_QUARTER_LAW),
        )
    )


# CEP:WHAT: Builds the unidentifiable fixture: the confounder Z (a fair coin), the treatment X that copies the confounder deterministically, and the outcome Y whose mechanism depends on both the treatment and the confounder.
# CEP:WHY: The deterministic copy makes the stratum mass of the treatment value and the zero confounder state equal zero, so positivity fails, the backdoor point estimate is refused, and the Manski interval with the hand-computed endpoints three eighths and seven eighths is returned instead.
# CEP:STATUS: complete
# CEP:FAILURE: construction performs no validation; validate_scm is asserted in the tests.
# CEP:ASSUMES: the declared equations match the hand-computed mechanism tables.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_causal.py::test_unidentified_bounds_contain_true.
# CEP:SECURITY: no untrusted input.
def unidentifiable_model():
    return Scm(
        variables=(
            CausalVariable(name="Z", domain=K_BINARY, parents=(), equation=K_IDENTITY_EQUATION, noise=K_HALF_LAW),
            CausalVariable(name="X", domain=K_BINARY, parents=("Z",), equation=K_PARENT_COPY_EQUATION, noise=K_QUARTER_LAW),
            CausalVariable(name="Y", domain=K_BINARY, parents=("X", "Z"), equation=K_UNID_Y_EQUATION, noise=K_QUARTER_LAW),
        )
    )


# CEP:WHAT: Builds the counterfactual fixture: the treatment X (a fair coin) and the outcome Y whose mechanism is two thirds or one third by the treatment, over three uniform noise states.
# CEP:WHY: The observed evidence X one and Y zero abduces the outcome noise to the states one and two, so the counterfactual under setting X to zero lands at one half while the observational conditional lands at one third and the interventional at two thirds: all three levels of causation yield three different hand-computed fractions.
# CEP:STATUS: complete
# CEP:FAILURE: construction performs no validation; validate_scm is asserted in the tests.
# CEP:ASSUMES: the declared equations match the hand-computed mechanism tables.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_causal.py::test_counterfactual_hand_value.
# CEP:SECURITY: no untrusted input.
def counterfactual_model():
    return Scm(
        variables=(
            CausalVariable(name="X", domain=K_BINARY, parents=(), equation=K_IDENTITY_EQUATION, noise=K_HALF_LAW),
            CausalVariable(name="Y", domain=K_BINARY, parents=("X",), equation=K_CF_Y_EQUATION, noise=K_THIRD_LAW),
        )
    )


# CEP:WHAT: Builds the chain fixture: the root A (a fair coin), the mediator B whose mechanism is a quarter or three quarters by A, and the outcome C whose mechanism is a quarter or three quarters by B.
# CEP:WHY: The chain factorizes as P(A) P(B|A) P(C|B), so A is independent of C given B while both adjacent pairs are marginally dependent: the exact tests license exactly the chain A to B to C and nothing else.
# CEP:STATUS: complete
# CEP:FAILURE: construction performs no validation; validate_scm is asserted in the tests.
# CEP:ASSUMES: the declared equations match the hand-computed mechanism tables.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_causal.py::test_discovery_recovers_chain.
# CEP:SECURITY: no untrusted input.
def chain_model():
    return Scm(
        variables=(
            CausalVariable(name="A", domain=K_BINARY, parents=(), equation=K_IDENTITY_EQUATION, noise=K_HALF_LAW),
            CausalVariable(name="B", domain=K_BINARY, parents=("A",), equation=K_CHAIN_CHILD_EQUATION, noise=K_QUARTER_LAW),
            CausalVariable(name="C", domain=K_BINARY, parents=("B",), equation=K_CHAIN_CHILD_EQUATION, noise=K_QUARTER_LAW),
        )
    )


# CEP:WHAT: Builds the undecidable-discovery fixture: the root P (a fair coin), the variable Q whose mechanism is zero or one half by P, the root R (a fair coin), and the outcome T whose mechanism depends on P and Q only.
# CEP:WHY: The Q mechanism leaves the stratum of P zero and Q one with zero mass, so the conditional-independence test of R against T given P and Q is undecidable and greedy discovery must return the insufficient status rather than claim a DAG.
# CEP:STATUS: complete
# CEP:FAILURE: construction performs no validation; validate_scm is asserted in the tests.
# CEP:ASSUMES: the declared equations match the hand-computed mechanism tables.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_causal.py::test_discovery_insufficient_never_claims.
# CEP:SECURITY: no untrusted input.
def undecidable_model():
    return Scm(
        variables=(
            CausalVariable(name="P", domain=K_BINARY, parents=(), equation=K_IDENTITY_EQUATION, noise=K_HALF_LAW),
            CausalVariable(name="Q", domain=K_BINARY, parents=("P",), equation=K_Q_EQUATION, noise=K_QUARTER_LAW),
            CausalVariable(name="R", domain=K_BINARY, parents=(), equation=K_IDENTITY_EQUATION, noise=K_HALF_LAW),
            CausalVariable(name="T", domain=K_BINARY, parents=("P", "Q", "R"), equation=K_T_EQUATION, noise=K_QUARTER_LAW),
        )
    )


# CEP:WHAT: The confounded fixture distinguishes the three levels of causation and the backdoor adjustment recovers the interventional value: the observational conditional P(Y one | X one) is seven eighths, the interventional P(Y one | do(X one)) is three quarters, their difference is one eighth, and the backdoor adjustment over the confounder returns exactly the interventional three quarters.
# CEP:WHY: design.md section 67.1 requires the subsystem to never report a level 2 quantity as a level 1 quantity, and section 67.4 requires the backdoor adjustment to equal the interventional distribution when its stated conditions hold; both are pinned here against hand-computed exact fractions.
# CEP:STATUS: complete
# CEP:FAILURE: wrong levels, wrong difference, or a backdoor estimate that misses the interventional value fails.
# CEP:ASSUMES: the confounded fixture and its hand-computed values.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_confounder_levels_differ_and_backdoor_recovers():
    model = confounded_model()
    assert validate_scm(model) == []
    report = intervention_query(model, "Y", "X", 1)
    observational = dict(report.observational)[1]
    interventional = dict(report.interventional)[1]
    assert observational == K_SEVEN_EIGHTHS
    assert interventional == K_THREE_QUARTERS
    assert observational - interventional == K_ONE_EIGHTH
    backdoor = backdoor_adjustment(model, "Y", 1, "X", 1, ("Z",))
    assert backdoor.identified
    assert all(check.holds for check in backdoor.conditions)
    assert backdoor.estimate == interventional
    identification = identify_effect(model, "Y", 1, "X", 1, ("Z",))
    assert identification.status == K_STATUS_IDENTIFIED
    assert identification.estimate == K_THREE_QUARTERS


# CEP:WHAT: The truncated factorization of the surgery model: the surgery joint sums to one, every assignment with the fixed treatment value has mass equal to the product of the unintervened mechanisms with the fixed value flowing into the outcome's parents, every assignment off the fixed value has mass zero, and the intervened variable's mechanism is the point mass of the fixed value.
# CEP:WHY: design.md section 67.4 defines the interventional distribution by removing the intervened variable's mechanism and fixing its value; pinning the removed factor, the fixed-value flow, and the normalization matches truncatedFactorizationMass and surgeryJointNormalized in the Lean file with exact fractions.
# CEP:STATUS: complete
# CEP:FAILURE: a nonzero off-support mass or a mismatched product fails.
# CEP:ASSUMES: the confounded fixture under surgery at X one.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_truncated_factorization_normalization():
    model = confounded_model()
    joint = joint_distribution(model)
    assert sum((mass for _, mass in joint), K_ZERO_MASS) == 1
    surgery = graph_surgery(model, "X", 1)
    rows = joint_distribution(surgery)
    assert sum((mass for _, mass in rows), K_ZERO_MASS) == 1
    z_pos = variable_position(model, "Z")
    x_pos = variable_position(model, "X")
    y_pos = variable_position(model, "Y")
    for assignment, mass in rows:
        unintervened = (
            mechanism_mass(model.variables[z_pos], (), assignment[z_pos])
            * mechanism_mass(
                model.variables[y_pos],
                (assignment[x_pos], assignment[z_pos]),
                assignment[y_pos],
            )
        )
        if assignment[x_pos] == 1:
            assert mass == unintervened
        else:
            assert mass == 0
    intervened = surgery.variables[x_pos]
    assert mechanism_mass(intervened, (), 1) == 1
    assert mechanism_mass(intervened, (), 0) == 0


# CEP:WHAT: The hand-computed counterfactual of the noisy outcome model: given the evidence X one and Y zero, the abduction posterior puts one half on each of the outcome noise states one and two, the prediction under setting X to zero returns one half for Y one, and all three levels of causation yield three different fractions (observational one third, interventional two thirds, counterfactual one half).
# CEP:WHY: design.md section 67.1's level 3 quantity must be its own computation distinct from conditioning the interventional distribution; the trace carries the abduced posterior and the predicted distribution so the three steps are each checked against hand values.
# CEP:STATUS: complete
# CEP:FAILURE: wrong posterior, wrong prediction, or a level collision fails.
# CEP:ASSUMES: the counterfactual fixture and its hand-computed values.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_counterfactual_hand_value():
    model = counterfactual_model()
    assert validate_scm(model) == []
    trace = counterfactual_query(model, {"X": 1, "Y": 0}, "X", 0, "Y")
    assert dict(trace.prediction)[1] == K_HALF
    assert len(trace.abduction) == K_CF_POSTERIOR_COUNT
    posterior = dict(trace.abduction)
    assert posterior[K_CF_NOISE_A] == K_HALF
    assert posterior[K_CF_NOISE_B] == K_HALF
    observational = observational_conditional(model, "Y", "X", 1)
    interventional = interventional_distribution(model, "Y", "X", 0)
    assert dict(observational)[1] == K_THIRD
    assert dict(interventional)[1] == K_TWO_THIRDS
    assert dict(trace.prediction)[1] != dict(observational)[1]
    assert dict(trace.prediction)[1] != dict(interventional)[1]


# CEP:WHAT: The unidentifiable effect returns bounds containing the true value: positivity fails on the zero confounder stratum, the status is bounded with the endpoints three eighths and seven eighths, the true interventional effect five eighths lies inside the interval, and the Manski self-audit confirms the containment.
# CEP:WHY: design.md section 67.4 requires an identification interval with sound endpoints rather than an invented point estimate when the effect is not identified; the endpoints and the true value are all hand-computed exact fractions.
# CEP:STATUS: complete
# CEP:FAILURE: wrong endpoints, a missing containment, or an invented point estimate fails.
# CEP:ASSUMES: the unidentifiable fixture and its hand-computed values.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_unidentified_bounds_contain_true():
    model = unidentifiable_model()
    assert validate_scm(model) == []
    identification = identify_effect(model, "Y", 1, "X", 1, ("Z",))
    assert identification.status == K_STATUS_BOUNDED
    assert identification.estimate is None
    assert identification.lower == K_THREE_EIGHTHS
    assert identification.upper == K_SEVEN_EIGHTHS
    true_rows = interventional_distribution(model, "Y", "X", 1)
    true_effect = dict(true_rows)[1]
    assert true_effect == K_FIVE_EIGHTHS
    assert identification.lower <= true_effect <= identification.upper
    audit = manski_bounds(model, "Y", 1, "X", 1, ("Z",))
    assert audit.contained is True
    assert audit.true_effect == K_FIVE_EIGHTHS
    assert audit.interval.lower == K_THREE_EIGHTHS
    assert audit.interval.upper == K_SEVEN_EIGHTHS


# CEP:WHAT: The UNSUPPORTED refusal outside the stated conditions: an empty adjustment set on the confounded fixture fails the coverage condition, and an adjustment set containing the outcome itself fails the order condition; both return the UNSUPPORTED status with no estimate and no interval, and the failed condition names are reported.
# CEP:WHY: design.md section 67.4 requires reporting UNSUPPORTED when even bounds cannot be established, and design.md section 19 forbids converting an unknown into a certified value; the refused queries must carry which stated conditions failed.
# CEP:STATUS: complete
# CEP:FAILURE: a point estimate, an interval, or an unreported failed condition on a refused query fails.
# CEP:ASSUMES: the confounded and unidentifiable fixtures.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_unsupported_when_conditions_fail():
    confounded = confounded_model()
    empty = identify_effect(confounded, "Y", 1, "X", 1, ())
    assert empty.status == K_STATUS_UNSUPPORTED
    assert empty.estimate is None
    assert empty.lower is None
    assert empty.upper is None
    failed = [check.name for check in empty.conditions if not check.holds]
    assert K_CONDITION_COVERAGE in failed
    unidentifiable = unidentifiable_model()
    descendant = identify_effect(unidentifiable, "Y", 1, "X", 1, ("Y",))
    assert descendant.status == K_STATUS_UNSUPPORTED
    failed_late = [check.name for check in descendant.conditions if not check.holds]
    assert K_CONDITION_ORDER in failed_late


# CEP:WHAT: Greedy discovery recovers the chain A to B to C from its joint: the status is discovered, the edge set is exactly the two chain edges, every test is decidable, and the removed candidate A to C is backed by an independence verdict given the mediator.
# CEP:WHY: design.md section 67.2 lists causal discovery as a required capability and section 67.1 forbids claiming structure the tests do not license; the discovered status must carry the exact edge set the exact tests support.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong edge set, an undecidable test, or a claimed edge without a dependence verdict fails.
# CEP:ASSUMES: the chain fixture and its candidate set.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_discovery_recovers_chain():
    model = chain_model()
    assert validate_scm(model) == []
    result = greedy_discovery(model, K_CHAIN_CANDIDATES)
    assert result.status == K_STATUS_DISCOVERED
    assert result.edges == (("A", "B"), ("B", "C"))
    assert all(test.verdict != K_VERDICT_UNDECIDABLE for test in result.tests)
    removed = [test for test in result.tests if test.verdict == K_VERDICT_INDEPENDENT]
    assert len(removed) >= 1
    assert all(test.source == "A" and test.target == "C" for test in removed)


# CEP:WHAT: The backwards candidate regression: adding the order-rejected candidate C to A to the chain's candidate set keeps the discovery fully supported: the status stays discovered, the edge set stays exactly the two chain edges, the backwards candidate is reported as rejected and never re-tested by a conditional-independence test, and the reason never names a pruning contradiction the joint does not exhibit.
# CEP:WHY: design.md section 67.1 forbids claiming structure the tests do not license, and an order-rejected candidate is a statement about the declared causal order rather than about the joint; re-testing it in the final verification pass would demote a fully supported DAG to the insufficient status with the misleading contradiction reason, which is exactly what this test pins against.
# CEP:STATUS: complete
# CEP:FAILURE: an insufficient status, a wrong edge set, a re-test of the backwards candidate, or a contradiction reason on a fully supported DAG fails.
# CEP:ASSUMES: the chain fixture and the backwards candidate set.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_discovery_backwards_candidate_rejected():
    model = chain_model()
    assert validate_scm(model) == []
    result = greedy_discovery(model, K_BACKWARDS_CANDIDATES)
    assert result.status == K_STATUS_DISCOVERED
    assert result.edges == (("A", "B"), ("B", "C"))
    assert result.rejected == (("C", "A"),)
    retested = [
        test for test in result.tests
        if test.source == "C" and test.target == "A"
    ]
    assert retested == []
    assert "contradicts" not in result.reason
    assert all(test.verdict != K_VERDICT_UNDECIDABLE for test in result.tests)


# CEP:WHAT: The insufficient discovery status: the undecidable fixture returns insufficient because the conditional-independence test of R against T given P and Q hits a conditioning stratum of zero mass, and the direct call of that test returns the undecidable verdict with the stratum named.
# CEP:WHY: design.md section 67.1 forbids claiming discovery the tests do not license; an undecidable test must demote the result instead of silently treating the stratum as evidence of independence.
# CEP:STATUS: complete
# CEP:FAILURE: a discovered status or a decidable verdict for the zero-mass stratum fails.
# CEP:ASSUMES: the undecidable fixture and its candidate set.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_discovery_insufficient_never_claims():
    model = undecidable_model()
    assert validate_scm(model) == []
    result = greedy_discovery(model, K_UNDECIDABLE_CANDIDATES)
    assert result.status == K_STATUS_INSUFFICIENT
    assert any(test.verdict == K_VERDICT_UNDECIDABLE for test in result.tests)
    joint = joint_distribution(model)
    names = [variable.name for variable in model.variables]
    domains = tuple(variable.domain for variable in model.variables)
    direct = conditional_independence(joint, names, domains, "R", "T", ("P", "Q"))
    assert direct.verdict == K_VERDICT_UNDECIDABLE


# CEP:WHAT: The validation airlock rejects malformed models: a parent declared after its child, a noise law that does not sum to one, and an equation returning a value outside its domain each produce violations naming the defect, while the confounded fixture passes cleanly.
# CEP:WHY: design.md section 67.5's theorems are stated over well-formed models; the airlock must report every structural defect loudly instead of crashing or passing silently, so the causal queries never run on an ill-formed model.
# CEP:STATUS: complete
# CEP:FAILURE: a missing violation or a rejected valid model fails.
# CEP:ASSUMES: the malformed fixtures and the confounded fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_validate_scm_rejects_disordered_parents():
    disordered = Scm(
        variables=(
            CausalVariable(name="Y", domain=K_BINARY, parents=("X",), equation=K_IDENTITY_EQUATION, noise=K_HALF_LAW),
            CausalVariable(name="X", domain=K_BINARY, parents=(), equation=K_IDENTITY_EQUATION, noise=K_HALF_LAW),
        )
    )
    violations = validate_scm(disordered)
    assert violations != []
    assert any("not declared earlier" in message for message in violations)
    unnormalized = Scm(
        variables=(
            CausalVariable(name="Z", domain=K_BINARY, parents=(), equation=K_IDENTITY_EQUATION, noise=K_HALF_ONLY_LAW),
        )
    )
    assert validate_scm(unnormalized) != []
    out_of_range = Scm(
        variables=(
            CausalVariable(name="Z", domain=K_BINARY, parents=(), equation=K_OUT_OF_RANGE_EQUATION, noise=K_HALF_LAW),
        )
    )
    range_violations = validate_scm(out_of_range)
    assert any("outside its domain" in message for message in range_violations)
    assert validate_scm(confounded_model()) == []


# CEP:WHAT: Out-of-domain query values raise loudly: a Manski bound or a backdoor adjustment asked for an outcome value outside the outcome's domain, or a treatment value outside the treatment's domain, raises ValueError naming the offending value and variable instead of silently returning a zero mass or a zero effect.
# CEP:WHY: design.md section 67.4 requires a transformation applied outside its stated conditions to be a failure rather than a shortcut, and graph surgery already raises ValueError on out-of-domain intervention values; the bound and adjustment kernels must keep the same discipline so an impossible query value is never converted into the silent zero of a probability that was never computed.
# CEP:STATUS: complete
# CEP:FAILURE: a silent zero estimate, a silent zero effect, or a missing ValueError on an out-of-domain value fails.
# CEP:ASSUMES: the confounded fixture with binary domains.
# CEP:COST: constant; the raises fire before any enumeration.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_out_of_domain_values_raise():
    model = confounded_model()
    with pytest.raises(ValueError):
        manski_bounds(model, "Y", K_OUT_OF_DOMAIN_VALUE, "X", 1, ("Z",))
    with pytest.raises(ValueError):
        backdoor_adjustment(model, "Y", 1, "X", K_OUT_OF_DOMAIN_VALUE, ("Z",))
    with pytest.raises(ValueError):
        identify_effect(model, "Y", 1, "X", K_OUT_OF_DOMAIN_VALUE, ("Z",))
