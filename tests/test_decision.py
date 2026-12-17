# CEP:FILE: tests/test_decision.py
# CEP:WHAT: Tests of the PRN-Decision subsystem (design.md section 68): the design.md section 68.3 worked example with its hand value, EU linearity in the outcome distribution, utility records on declared domains with the exponential lambda-to-zero limit, the loss record as the negated utility record, optimal actions with ties and the constrained optimum with the empty feasible set, risk-sensitive choice flipping across lambda with hand EU values, two-stage backward induction against hand-solved stage values and policies, influence-diagram strategy evaluation with its no-information baseline and the explicit invalid-strategy raises, the value of information with the uninformative equality case, the informative strict case, and the zero-mass posterior row, the expected value of sample information below the full observation value, the dual objectives (information gain versus EVI) on a fixture where they rank sources differently plus the empty candidate list, the one-way decision sensitivity analysis with its hand-pinned switchover thresholds on the flip fixture and the stable fixture plus the empty declared set, and the stopping rule declining an observation whose EVI is below its cost.
# CEP:WHY: design.md section 68 lists every one of these capabilities as required and section 68.6 pins the Lean targets (EU linearity, optimal-action existence, VOI non-negativity with its equality case, backward induction, the stopping rule); the hand-computed fixtures are the numerical regressions against those certified statements.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: wrong EU, VOI, EVSI, mutual information, stage values, strategy values, switchover thresholds, or stopping decisions fail.
# CEP:ASSUMES: float32 tolerance is a named constant; the fixture families are constant tuples.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""PRN-Decision subsystem tests (design.md section 68)."""

import jax.numpy as jnp
import pytest

from prn_core.decision.acquisition import evaluate_information_sources
from prn_core.decision.acquisition import expected_value_of_information
from prn_core.decision.acquisition import expected_value_of_sample_information
from prn_core.decision.acquisition import mutual_information
from prn_core.decision.acquisition import posterior_state_probabilities
from prn_core.decision.acquisition import stopping_decision
from prn_core.decision.acquisition import value_of_information
from prn_core.decision.expected_utility import constrained_optimal_action
from prn_core.decision.expected_utility import expected_utilities
from prn_core.decision.expected_utility import optimal_action
from prn_core.decision.influence import SingleDecisionDiagram
from prn_core.decision.influence import conditional_expected_utilities
from prn_core.decision.influence import evaluate_strategy
from prn_core.decision.influence import optimal_strategy
from prn_core.decision.risk import lambda_sensitivity_report
from prn_core.decision.risk import risk_sensitive_choice
from prn_core.decision.sensitivity import ProbabilityPerturbation
from prn_core.decision.sensitivity import UtilityPerturbation
from prn_core.decision.sensitivity import decision_sensitivity_report
from prn_core.decision.sequential import SequentialProblem
from prn_core.decision.sequential import backward_induction
from prn_core.decision.utility import ExponentialUtility
from prn_core.decision.utility import LinearUtility
from prn_core.decision.utility import PiecewiseLinearUtility
from prn_core.decision.utility import domain_violations
from prn_core.decision.utility import exponential_utility_value
from prn_core.decision.utility import negated_record

# Float comparison tolerance of the exact-value assertions.
K_FLOAT_TOLERANCE: float = 1e-6

# Tolerance of the lambda-to-zero limit assertion (the float32 tail around
# the identity at the 1e-6 parameter).
K_LIMIT_TOLERANCE: float = 1e-3

# Risk parameter magnitude whose exact utility still carries the first-order
# curvature lam * o^2 / 2 = 0.005 away from the identity, pinned to its hand
# value rather than to the limit.
K_LIMIT_RISK_PARAMETER: float = 1e-4

# Smaller risk parameter of the convergence fixture: its deviation from the
# identity is the first-order curvature lam * o^2 / 2 = 5e-5.
K_LIMIT_SMALL_PARAMETER: float = 1e-6

# Hand value of the exponential utility at the 1e-4 parameter: the identity
# ten minus the exact curvature (1 - e^-0.001) / 1e-4 = 9.9950017, which the
# impossible |value - ten| < 1e-3 assertion of the earlier revision ignored.
K_LIMIT_EXACT_VALUE: float = 9.9950017

# Loss-record hand values at the linear fixture's grid: -(2*1+1) and -(2*2+1).
K_LOSS_AT_ONE: float = -3.0
K_LOSS_AT_TWO: float = -5.0

# Linear-record fixture: slope, intercept, declared domain, and its grid.
K_LINEAR_SLOPE: float = 2.0
K_LINEAR_INTERCEPT: float = 1.0
K_LINEAR_DOMAIN: tuple = (-5.0, 5.0)
K_LINEAR_GRID: tuple = (1.0, 2.0)

# Hand values of the linear record on its grid: 2*1+1 and 2*2+1.
K_LINEAR_VALUE_AT_ONE: float = 3.0
K_LINEAR_VALUE_AT_TWO: float = 5.0

# Piecewise-record fixture: knots, knot values, declared domain, and the
# probe grid (two probes outside the knot range, two inside).
K_PIECEWISE_KNOTS: tuple = (0.0, 1.0, 2.0)
K_PIECEWISE_VALUES: tuple = (0.0, 10.0, 0.0)
K_PIECEWISE_DOMAIN: tuple = (0.0, 2.0)
K_PIECEWISE_PROBE: tuple = (-0.5, 0.5, 1.5, 2.5)

# Hand values of the piecewise record on the probe grid: both clamped ends
# carry the boundary knot value and both interior probes interpolate to 5.
K_PIECEWISE_EXPECTED_VALUES: tuple = (0.0, 5.0, 5.0, 0.0)

# Probe values reported as outside the piecewise record's declared domain.
K_PIECEWISE_VIOLATIONS: tuple = (-0.5, 2.5)

# The design.md section 68.3 worked example: outcomes A, B, C with
# probabilities 0.70, 0.20, 0.10 and utilities 100, 30, -100.
K_DESIGN_PROBABILITIES: tuple = ((0.70, 0.20, 0.10))
K_DESIGN_UTILITIES: tuple = ((100.0, 30.0, -100.0))

# Hand-computed EU of the design.md section 68.3 worked example:
# 0.70 * 100 + 0.20 * 30 + 0.10 * -100.
K_DESIGN_EU: float = 66.0

# Mixture weight of the linearity fixture.
K_MIXTURE_WEIGHT: float = 0.25

# Second distribution of the linearity fixture and its hand EU: 0.2*100 + 0.5*30 + 0.3*-100.
K_SECOND_PROBABILITIES: tuple = ((0.20, 0.50, 0.30))
K_SECOND_EU: float = 5.0

# Hand-computed mixture EU: 0.25 * 66 + 0.75 * 5 = 16.5 + 3.75.
K_MIXTURE_EU: float = 20.25

# Alternative action of the ties fixture: EU = 0.1*100 + 0.2*30 + 0.7*-100.
K_ALTERNATIVE_EU: float = -54.0

# Exponential utility hand values: U(0.1, 10) = (1 - e^-1)/0.1 and the
# identity at lambda zero.
K_EXP_UTILITY_AT_TEN: float = 6.3212058
K_EXP_LIMIT_OUTCOME: float = 10.0

# Exponential-record fixture: the record's parameter, its declared domain,
# the outcome grid it is evaluated on, and the outcome at which the
# utility of the family vanishes.
K_EXP_RECORD_PARAMETER: float = 0.1
K_EXP_RECORD_DOMAIN: tuple = (0.0, 10.0)
K_EXP_RECORD_GRID: tuple = (0.0, 5.0, 10.0)
K_EXP_ZERO_OUTCOME: float = 0.0

# Risk fixture outcomes (a certain five against a fifty-fifty zero or ten).
K_RISK_OUTCOMES: tuple = ((0.0, 5.0, 10.0))
K_RISK_CERTAIN: tuple = ((0.0, 1.0, 0.0))
K_RISK_GAMBLE: tuple = ((0.5, 0.0, 0.5))

# Hand EU values of the risk fixture: the certain five at lam 0.1 is
# (1 - e^-0.5)/0.1, the gamble is half of (1 - e^-1)/0.1; at lam -0.1 the
# certain five is (1 - e^0.5)/-0.1 and the gamble half of (1 - e^1)/-0.1.
K_RISK_POSITIVE_CERTAIN: float = 3.9346934
K_RISK_POSITIVE_GAMBLE: float = 3.1606028
K_RISK_NEGATIVE_CERTAIN: float = 6.4872127
K_RISK_NEGATIVE_GAMBLE: float = 8.5914091

# Risk parameters of the lambda-sensitivity sweep: positive aversion,
# negative seeking, the neutral zero, and the swept pair.
K_RISK_PARAMETER_POSITIVE: float = 0.1
K_RISK_PARAMETER_NEGATIVE: float = -0.1
K_RISK_PARAMETER_NEUTRAL: float = 0.0
K_RISK_PARAMETERS: tuple = (
    K_RISK_PARAMETER_POSITIVE,
    K_RISK_PARAMETER_NEGATIVE,
)

# Two-stage fixture grids: two states, two actions per stage.
K_STAGE_STATE_COUNT: int = 2
K_STAGE_ACTION_COUNT: int = 2

# Terminal values of the two-stage fixture.
K_STAGE_TERMINAL: tuple = ((0.0, 10.0))

# Stage rewards of the two-stage fixture: the diagonal reward matrices of
# the first and second stages.
K_STAGE_FIRST_REWARDS: tuple = ((2.0, 0.0), (0.0, 2.0))
K_STAGE_SECOND_REWARDS: tuple = ((6.0, 0.0), (0.0, 6.0))

# Stage transition kernels of the two-stage fixture: the deterministic
# identity matrix and the stochastic matrix mixing the second next state
# (each stage applies the same kernel from every state and action).
K_STAGE_IDENTITY_KERNEL: tuple = ((1.0, 0.0), (0.0, 1.0))
K_STAGE_MIXED_KERNEL: tuple = ((1.0, 0.0), (0.5, 0.5))
K_STAGE_DETERMINISTIC: tuple = (
    K_STAGE_IDENTITY_KERNEL,
    K_STAGE_IDENTITY_KERNEL,
)
K_STAGE_STOCHASTIC: tuple = (
    K_STAGE_MIXED_KERNEL,
    K_STAGE_MIXED_KERNEL,
)

# Start state of the two-stage fixture (the state of the start value).
K_STAGE_START_STATE: int = 0

# Hand-solved stage values: the last stage maximizes 6 vs 6 plus the terminal
# through deterministic transitions (10, 16); the first stage maximizes
# 2 + 10 versus 0 + half of (10, 16) at state zero (13) and 0 + 10 versus
# 2 + 13 at state one (15).
K_STAGE_LAST_VALUES: tuple = ((10.0, 16.0))
K_STAGE_FIRST_VALUES: tuple = ((13.0, 15.0))

# Hand-solved policies: every state takes the second action on both stages.
K_STAGE_POLICY: tuple = ((1, 1))

# Hand-solved value at the declared start state.
K_STAGE_START_VALUE: float = 13.0

# Out-of-range and misaligned strategies of the influence fixture (the
# explicit validation fixtures of the strategy evaluation).
K_STRATEGY_OUT_OF_RANGE: tuple = (0, 2)
K_STRATEGY_MISALIGNED: tuple = (0,)

# Fixed a1-always strategy of the influence fixture and the optimal
# a1-then-a2 strategy with its per-observation ties.
K_STRATEGY_FIXED: tuple = (0, 0)
K_INFLUENCE_BEST_STRATEGY: tuple = (0, 1)
K_INFLUENCE_BEST_TIES: tuple = ((0,), (1,))

# Tie indices of the repeated worked-example rows of the ties fixture.
K_OPTIMAL_TIE_INDICES: tuple = (0, 2)

# Zero-mass observation row of the degenerate likelihood fixture.
K_ZERO_MASS_LIKELIHOOD: tuple = ((0.5, 0.5), (0.0, 0.0))

# Row index of the zero-mass observation of the degenerate fixture.
K_ZERO_MASS_ROW: int = 1

# Influence fixture: prior over two information values.
K_INFLUENCE_PRIOR: tuple = ((0.5, 0.5))

# Influence fixture conditionals: (observation, action, outcome) slices.
K_INFLUENCE_F1_A1: tuple = ((0.70, 0.20, 0.10))
K_INFLUENCE_F1_A2: tuple = ((0.10, 0.20, 0.70))
K_INFLUENCE_F2_A1: tuple = ((0.20, 0.30, 0.50))
K_INFLUENCE_F2_A2: tuple = ((0.40, 0.40, 0.20))

# Hand EU matrix: f1 gives 66 and -54; f2 gives -21 and 32.
K_INFLUENCE_EU_MATRIX: tuple = ((66.0, -54.0), (-21.0, 32.0))

# Hand value of the optimal strategy (a1 then a2): 0.5 * 66 + 0.5 * 32.
K_INFLUENCE_OPTIMAL_VALUE: float = 49.0

# Hand value of the fixed a1-always strategy: 0.5 * 66 + 0.5 * -21.
K_INFLUENCE_FIXED_VALUE: float = 22.5

# Hand no-information value (the same a1-always marginal): max of 22.5 and -11.
K_INFLUENCE_NOINFO_VALUE: float = 22.5

# Hand VOI of the influence fixture: 49 - 22.5.
K_INFLUENCE_VOI: float = 26.5

# Two-state acquisition fixture: uniform prior and diagonal utility.
K_ACQ_PRIOR: tuple = ((0.5, 0.5))
K_ACQ_UTILITY: tuple = ((10.0, 0.0), (0.0, 10.0))

# Uninformative and perfect observation models of the two-state fixture.
K_ACQ_UNINFORMATIVE: tuple = ((0.5, 0.5), (0.5, 0.5))
K_ACQ_PERFECT: tuple = ((1.0, 0.0), (0.0, 1.0))

# Noisy observation model: columns (0.75, 0.25) and (0.25, 0.75).
K_ACQ_NOISY: tuple = ((0.75, 0.25), (0.25, 0.75))

# Hand VOI of the noisy model: best posterior EU 7.5 against prior best 5.
K_ACQ_NOISY_VOI: float = 2.5

# Hand VOI of the perfect model: 10 against the prior best 5.
K_ACQ_PERFECT_VOI: float = 5.0

# Sample likelihood of the EVSI fixture: one noisy readout of the observation.
K_SAMPLE_LIKELIHOOD: tuple = ((0.75, 0.25), (0.25, 0.75))

# Hand EVSI: half-informed posterior best 7.5 against prior best 5.
K_SAMPLE_EVSI: float = 2.5

# Natural log of two: the hand mutual information of the perfect model.
K_MI_LN_TWO: float = 0.6931472

# Dual-objective fixture: six states in three payoff groups of two.
K_DUAL_STATES: int = 6
K_DUAL_ACTIONS: int = 3
K_DUAL_GROUP_SIZE: int = 2
K_DUAL_UTILITY: float = 10.0

# Partition-blind likelihood: the observation reveals odd versus even only.
K_DUAL_BLIND_LIKELIHOOD: float = 1.0

# Group-revealing likelihood: three quarters inside the group, one eighth out.
K_DUAL_GROUP_LIKELIHOOD: float = 0.75
K_DUAL_OTHER_LIKELIHOOD: float = 0.125

# Candidate source count of the dual-objective fixture.
K_DUAL_SOURCE_COUNT: int = 2

# Hand values: the blind source has zero VOI and ln 2 nats of information;
# the group source has VOI 7.5 - 10/3 and mutual information ln 3 - H(3/4, 1/8, 1/8).
K_DUAL_BLIND_VOI: float = 0.0
K_DUAL_BLIND_MI: float = 0.6931472
K_DUAL_GROUP_VOI: float = 4.1666667
K_DUAL_GROUP_MI: float = 0.3629903

# Stopping fixture: an EVI of five against costs above and below it.
K_STOP_EVI: float = 5.0
K_STOP_HIGH_COST: float = 6.0
K_STOP_LOW_COST: float = 4.0

# Net values of the stopping fixture: five minus six and five minus four.
K_STOP_NEGATIVE_NET: float = -1.0
K_STOP_POSITIVE_NET: float = 1.0

# Sensitivity fixture (a): the design.md section 68.3 worked example row
# (EU 66) against the close competitor row (EU 63); the declared
# perturbation targets are the winner's top-outcome probability cell and
# the top utility value.
K_SENS_COMPETITOR_ROW: tuple = ((0.75, 0.10, 0.15))
K_SENS_COMPETITOR_EU: float = 63.0

# Perturbation target indices of the sensitivity fixtures: the top
# outcome's cell and value, and the tail outcome shared by both rows.
K_SENS_TOP_OUTCOME: int = 0
K_SENS_TAIL_OUTCOME: int = 2

# Declared delta of the probability perturbation (past its switchover).
K_SENS_PROBABILITY_DELTA: float = 0.05

# Hand switchover threshold of the probability perturbation: the EU gap
# 66 - 63 divided by the top utility 100 = 0.03, the exact root of the
# linear crossing inequality.
K_SENS_PROBABILITY_THRESHOLD: float = 0.03

# Declared delta of the utility perturbation (past its switchover).
K_SENS_UTILITY_DELTA: float = 100.0

# Hand switchover threshold of the utility perturbation: the EU gap 3
# divided by the slope difference 0.75 - 0.70 = 60.
K_SENS_UTILITY_THRESHOLD: float = 60.0

# Sensitivity fixture (b): the worked example row against the stable
# competitor row (EU 59), whose tail outcome probability column is shared
# with the winner so no utility perturbation of it can flip the choice.
K_SENS_STABLE_ROW: tuple = ((0.60, 0.30, 0.10))
K_SENS_STABLE_ROW_EU: float = 59.0

# Declared delta of the stable fixture's perturbations.
K_SENS_STABLE_DELTA: float = 0.05

# Hand switchover threshold of the stable fixture's probability
# perturbation: the EU gap 66 - 59 divided by the top utility 100 = 0.07.
K_SENS_STABLE_PROBABILITY_THRESHOLD: float = 0.07

# The exact no-crossing answer of the threshold solve.
K_SENS_NO_THRESHOLD: float = float("inf")

# Tolerance of the switchover-threshold assertions: the utility threshold
# inherits the float32 representation tail of the probability-column
# slope difference.
K_SENS_THRESHOLD_TOLERANCE: float = 1e-4


# CEP:WHAT: The design.md section 68.3 worked example EU, its linearity in the outcome distribution, and the mixture identity.
# CEP:WHY: The worked example's own numbers are the regression anchor for the EU kernel, and the mixture identity is the numerical counterpart of the Lean expectedUtilityLinear theorem.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong design EU, a wrong second EU, or a wrong mixture EU fails.
# CEP:ASSUMES: the worked example's probabilities and utilities as declared.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_design_example_eu_and_linearity():
    probabilities = jnp.asarray(K_DESIGN_PROBABILITIES, dtype=jnp.float32)
    utilities = jnp.asarray(K_DESIGN_UTILITIES, dtype=jnp.float32)
    single = expected_utilities(
        probabilities[jnp.newaxis, :], utilities
    )
    assert abs(float(single[0]) - K_DESIGN_EU) < K_FLOAT_TOLERANCE
    second = jnp.asarray(K_SECOND_PROBABILITIES, dtype=jnp.float32)
    mixture = (
        K_MIXTURE_WEIGHT * probabilities
        + (1.0 - K_MIXTURE_WEIGHT) * second
    )
    mixture_eu = float(
        expected_utilities(mixture[jnp.newaxis, :], utilities)[0]
    )
    assert abs(mixture_eu - K_MIXTURE_EU) < K_FLOAT_TOLERANCE
    expected_mixture_eu = (
        K_MIXTURE_WEIGHT * K_DESIGN_EU
        + (1.0 - K_MIXTURE_WEIGHT) * K_SECOND_EU
    )
    assert abs(mixture_eu - expected_mixture_eu) < K_FLOAT_TOLERANCE


# CEP:WHAT: The utility records evaluate on declared domains: the linear record, the clamped piecewise-linear record, the domain-violation report, the negated loss record of the linear record, and the exponential record matches its kernel including the lambda-to-zero limit (the exact curvature hand value at the 1e-4 parameter, the identity convergence at the 1e-6 parameter, and the monotone shrink of the deviation between them) and the risk-averse bound.
# CEP:WHY: design.md section 68.2 requires utility and loss records with declared domains; the exponential assertions are the numerical counterparts of the Lean expUtilityZero, expUtilityMono, expUtilityLeOutcome, and the lambda-limit convention, with the limit fixture pinned to the exact family curvature (the identity deviation at a small parameter is lam o^2 over two, not zero) so the convergence claim is tested against the family's true values rather than an impossible flat identity.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong record value, a missed domain violation, a wrong loss value, or a wrong limit value fails.
# CEP:ASSUMES: the piecewise knots and values as declared.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_utility_records_evaluate_on_domains():
    linear = LinearUtility(
        slope=K_LINEAR_SLOPE,
        intercept=K_LINEAR_INTERCEPT,
        domain=K_LINEAR_DOMAIN,
    )
    grid = jnp.asarray(K_LINEAR_GRID, dtype=jnp.float32)
    linear_values = [float(v) for v in linear.evaluate(grid)]
    assert abs(linear_values[0] - K_LINEAR_VALUE_AT_ONE) < (
        K_FLOAT_TOLERANCE
    )
    assert abs(linear_values[1] - K_LINEAR_VALUE_AT_TWO) < (
        K_FLOAT_TOLERANCE
    )
    piecewise = PiecewiseLinearUtility(
        knots=K_PIECEWISE_KNOTS,
        values=K_PIECEWISE_VALUES,
        domain=K_PIECEWISE_DOMAIN,
    )
    probe = jnp.asarray(K_PIECEWISE_PROBE, dtype=jnp.float32)
    values = [float(v) for v in piecewise.evaluate(probe)]
    assert all(
        abs(a - b) < K_FLOAT_TOLERANCE
        for a, b in zip(values, K_PIECEWISE_EXPECTED_VALUES)
    )
    assert domain_violations(linear, probe) == []
    assert domain_violations(piecewise, probe) == list(
        K_PIECEWISE_VIOLATIONS
    )
    assert (
        abs(
            exponential_utility_value(
                K_EXP_RECORD_PARAMETER, K_EXP_ZERO_OUTCOME
            )
        )
        < K_FLOAT_TOLERANCE
    )
    assert (
        abs(
            exponential_utility_value(
                K_EXP_RECORD_PARAMETER, K_EXP_LIMIT_OUTCOME
            )
            - K_EXP_UTILITY_AT_TEN
        )
        < K_FLOAT_TOLERANCE
    )
    near_limit = float(
        exponential_utility_value(
            K_LIMIT_RISK_PARAMETER, K_EXP_LIMIT_OUTCOME
        )
    )
    assert abs(near_limit - K_LIMIT_EXACT_VALUE) < K_LIMIT_TOLERANCE
    closer_limit = float(
        exponential_utility_value(
            K_LIMIT_SMALL_PARAMETER, K_EXP_LIMIT_OUTCOME
        )
    )
    assert abs(closer_limit - K_EXP_LIMIT_OUTCOME) < K_LIMIT_TOLERANCE
    assert (
        abs(near_limit - K_EXP_LIMIT_OUTCOME)
        > abs(closer_limit - K_EXP_LIMIT_OUTCOME)
    )
    assert (
        exponential_utility_value(0.0, K_EXP_LIMIT_OUTCOME)
        == K_EXP_LIMIT_OUTCOME
    )
    loss = negated_record(linear)
    loss_values = [float(v) for v in loss.evaluate(grid)]
    assert abs(loss_values[0] - K_LOSS_AT_ONE) < K_FLOAT_TOLERANCE
    assert abs(loss_values[1] - K_LOSS_AT_TWO) < K_FLOAT_TOLERANCE
    assert domain_violations(loss, probe) == []
    record = ExponentialUtility(
        risk_parameter=K_EXP_RECORD_PARAMETER,
        domain=K_EXP_RECORD_DOMAIN,
    )
    outcome_grid = jnp.asarray(K_EXP_RECORD_GRID, dtype=jnp.float32)
    record_values = [float(v) for v in record.evaluate(outcome_grid)]
    kernel_values = [
        float(exponential_utility_value(K_EXP_RECORD_PARAMETER, outcome))
        for outcome in K_EXP_RECORD_GRID
    ]
    assert all(
        abs(a - b) < K_FLOAT_TOLERANCE
        for a, b in zip(record_values, kernel_values)
    )
    assert all(
        value <= outcome
        for value, outcome in zip(record_values, K_EXP_RECORD_GRID)
    )
    assert all(
        lower <= upper
        for lower, upper in zip(record_values, record_values[1:])
    )


# CEP:WHAT: The optimal action reports ties, the constrained optimum respects the declared feasible set, and the empty feasible set surfaces the explicit empty status.
# CEP:WHY: design.md section 68.3 requires ties to be reported with the selection, and the honest empty-set status implements the design.md section 39 rule that a failed search returns no plausible value.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong optimum, a missing tie, or an index returned on the empty set fails.
# CEP:ASSUMES: the three-action fixture with the design.md section 68.3 worked example repeated.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_optimal_action_ties_and_constrained():
    probabilities = jnp.asarray(
        (
            K_DESIGN_PROBABILITIES,
            K_INFLUENCE_F1_A2,
            K_DESIGN_PROBABILITIES,
        ),
        dtype=jnp.float32,
    )
    utilities = jnp.asarray(K_DESIGN_UTILITIES, dtype=jnp.float32)
    action_eus = expected_utilities(probabilities, utilities)
    choice = optimal_action(action_eus)
    assert choice.best_index == 0
    assert abs(choice.best_value - K_DESIGN_EU) < K_FLOAT_TOLERANCE
    assert choice.ties == K_OPTIMAL_TIE_INDICES
    assert not choice.empty_feasible_set
    restricted = constrained_optimal_action(
        action_eus, jnp.asarray((False, True, False))
    )
    assert restricted.best_index == 1
    assert abs(restricted.best_value - K_ALTERNATIVE_EU) < K_FLOAT_TOLERANCE
    assert restricted.ties == (1,)
    empty = constrained_optimal_action(
        action_eus, jnp.asarray((False, False, False))
    )
    assert empty.best_index is None
    assert empty.best_value is None
    assert empty.ties == ()
    assert empty.empty_feasible_set


# CEP:WHAT: Risk-sensitive choice under the exponential family: the certain five is chosen under positive risk aversion and the gamble under negative risk seeking, with the hand EU values, and the lambda-sensitivity report flags the flip.
# CEP:WHY: design.md section 68.3 requires reporting the sensitivity of the chosen action to the risk parameter; the fixture makes the choice actually flip across lambda so the report's flag is exercised, not vacuous.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong hand EU, a wrong chosen action, or a missing flip flag fails.
# CEP:ASSUMES: the certain-five versus fifty-fifty-zero-or-ten fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_risk_sensitive_choice_flips_with_lambda():
    probabilities = jnp.asarray(
        (K_RISK_CERTAIN, K_RISK_GAMBLE), dtype=jnp.float32
    )
    outcomes = jnp.asarray(K_RISK_OUTCOMES, dtype=jnp.float32)
    positive = risk_sensitive_choice(
        probabilities, outcomes, K_RISK_PARAMETER_POSITIVE
    )
    assert positive.best_index == 0
    assert (
        abs(positive.best_value - K_RISK_POSITIVE_CERTAIN)
        < K_FLOAT_TOLERANCE
    )
    negative = risk_sensitive_choice(
        probabilities, outcomes, K_RISK_PARAMETER_NEGATIVE
    )
    assert negative.best_index == 1
    assert (
        abs(negative.best_value - K_RISK_NEGATIVE_GAMBLE)
        < K_FLOAT_TOLERANCE
    )
    neutral = risk_sensitive_choice(
        probabilities, outcomes, K_RISK_PARAMETER_NEUTRAL
    )
    assert neutral.best_index == 0
    assert neutral.ties == (0, 1)
    report = lambda_sensitivity_report(
        probabilities, outcomes, K_RISK_PARAMETERS
    )
    assert report.chosen_action_changes
    assert report.distinct_chosen_actions == (0, 1)
    assert report.entries[0].chosen_index == 0
    assert report.entries[1].chosen_index == 1
    assert (
        abs(report.entries[0].chosen_value - K_RISK_POSITIVE_CERTAIN)
        < K_FLOAT_TOLERANCE
    )
    assert (
        abs(report.entries[1].chosen_value - K_RISK_NEGATIVE_GAMBLE)
        < K_FLOAT_TOLERANCE
    )


# CEP:WHAT: Two-stage backward induction reproduces the hand-solved stage values, stage policies, and start value of the fixture.
# CEP:WHY: design.md section 68.6 requires backward induction to yield the optimal policy over a finite sequential problem; the hand-solved fixture is the numerical regression against the Lean backwardInductionDominates guarantee.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong stage value, a wrong stage policy, or a wrong start value fails.
# CEP:ASSUMES: the two-state, two-stage fixture with one stochastic transition.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_backward_induction_two_stage():
    first_rewards = jnp.asarray(
        K_STAGE_FIRST_REWARDS, dtype=jnp.float32
    )
    second_rewards = jnp.asarray(
        K_STAGE_SECOND_REWARDS, dtype=jnp.float32
    )
    deterministic = jnp.asarray(
        K_STAGE_DETERMINISTIC, dtype=jnp.float32
    )
    stochastic = jnp.asarray(K_STAGE_STOCHASTIC, dtype=jnp.float32)
    terminal = jnp.asarray(K_STAGE_TERMINAL, dtype=jnp.float32)
    problem = SequentialProblem(
        stage_rewards=(first_rewards, second_rewards),
        stage_transitions=(stochastic, deterministic),
        terminal_values=terminal,
        start_state=K_STAGE_START_STATE,
    )
    tree = backward_induction(problem)
    assert abs(tree.start_value - K_STAGE_START_VALUE) < K_FLOAT_TOLERANCE
    assert len(tree.stages) == K_STAGE_STATE_COUNT
    first, second = tree.stages
    assert first.stage == 0
    assert second.stage == 1
    first_values = [float(v) for v in first.state_values]
    second_values = [float(v) for v in second.state_values]
    assert all(
        abs(a - b) < K_FLOAT_TOLERANCE
        for a, b in zip(first_values, K_STAGE_FIRST_VALUES)
    )
    assert all(
        abs(a - b) < K_FLOAT_TOLERANCE
        for a, b in zip(second_values, K_STAGE_LAST_VALUES)
    )
    first_actions = [int(a) for a in first.chosen_actions]
    second_actions = [int(a) for a in second.chosen_actions]
    assert first_actions == list(K_STAGE_POLICY)
    assert second_actions == list(K_STAGE_POLICY)


# CEP:WHAT: Influence-diagram strategy evaluation: the conditional EU matrix, the fixed strategy's value, the optimal strategy's value, the no-information baseline, the VOI of the diagram's information node, and the index errors of out-of-range and misaligned strategies.
# CEP:WHY: design.md section 68.2 requires evaluation of strategies on single-decision influence diagrams; the fixture's hand values tie the diagram's optimal strategy to the acquisition kernel's informed value, and the raise assertions pin the explicit validation that keeps an invalid strategy from returning a clamped plausible value.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong matrix entry, strategy value, baseline, VOI, or a missing raise fails.
# CEP:ASSUMES: the two-observation, two-action, three-outcome fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_influence_diagram_strategy_evaluation():
    prior = jnp.asarray(K_INFLUENCE_PRIOR, dtype=jnp.float32)
    conditionals = jnp.asarray(
        (
            (K_INFLUENCE_F1_A1, K_INFLUENCE_F1_A2),
            (K_INFLUENCE_F2_A1, K_INFLUENCE_F2_A2),
        ),
        dtype=jnp.float32,
    )
    outcomes = jnp.asarray(K_DESIGN_UTILITIES, dtype=jnp.float32)
    diagram = SingleDecisionDiagram(
        observation_probabilities=prior,
        conditional_probabilities=conditionals,
        outcome_values=outcomes,
        utility_values=outcomes,
    )
    posterior = conditional_expected_utilities(diagram)
    matrix = [[float(v) for v in row] for row in posterior]
    expected_matrix = [
        list(row) for row in K_INFLUENCE_EU_MATRIX
    ]
    assert all(
        abs(a - b) < K_FLOAT_TOLERANCE
        for row_a, row_b in zip(matrix, expected_matrix)
        for a, b in zip(row_a, row_b)
    )
    fixed = jnp.asarray(K_STRATEGY_FIXED, dtype=jnp.int32)
    fixed_value = float(evaluate_strategy(diagram, fixed))
    assert abs(fixed_value - K_INFLUENCE_FIXED_VALUE) < K_FLOAT_TOLERANCE
    best = optimal_strategy(diagram)
    assert [int(a) for a in best.strategy] == list(
        K_INFLUENCE_BEST_STRATEGY
    )
    assert best.ties == K_INFLUENCE_BEST_TIES
    assert abs(best.expected_value - K_INFLUENCE_OPTIMAL_VALUE) < (
        K_FLOAT_TOLERANCE
    )
    voi = float(
        value_of_information(
            diagram.observation_probabilities,
            conditional_expected_utilities(diagram),
        )
    )
    assert abs(voi - K_INFLUENCE_VOI) < K_FLOAT_TOLERANCE
    noinfo = jnp.max(
        jnp.sum(
            prior[:, jnp.newaxis]
            * conditional_expected_utilities(diagram),
            axis=0,
        )
    )
    assert abs(float(noinfo) - K_INFLUENCE_NOINFO_VALUE) < (
        K_FLOAT_TOLERANCE
    )
    with pytest.raises(IndexError):
        evaluate_strategy(
            diagram,
            jnp.asarray(K_STRATEGY_OUT_OF_RANGE, dtype=jnp.int32),
        )
    with pytest.raises(IndexError):
        evaluate_strategy(
            diagram,
            jnp.asarray(K_STRATEGY_MISALIGNED, dtype=jnp.int32),
        )


# CEP:WHAT: The expected value of information is non-negative with the uninformative equality case at zero, the informative strict case at its hand value, the noisy model's hand value, and the zero-mass posterior row; mutual information is zero for the uninformative source and ln 2 for the perfect one.
# CEP:WHY: design.md section 68.6 requires VOI non-negativity and the equality case pins the uninformative edge; the same grids carry the dual information-gain objective so both objectives are checked on one fixture, and the degenerate row pins the guarded normalization against a silent NaN.
# CEP:STATUS: complete
# CEP:FAILURE: a negative VOI, a nonzero uninformative VOI, a NaN in the degenerate posterior, or a wrong hand value fails.
# CEP:ASSUMES: the two-state diagonal-utility fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_voi_bounds_and_hand_values():
    prior = jnp.asarray(K_ACQ_PRIOR, dtype=jnp.float32)
    utility = jnp.asarray(K_ACQ_UTILITY, dtype=jnp.float32)
    uninformative = jnp.asarray(K_ACQ_UNINFORMATIVE, dtype=jnp.float32)
    perfect = jnp.asarray(K_ACQ_PERFECT, dtype=jnp.float32)
    noisy = jnp.asarray(K_ACQ_NOISY, dtype=jnp.float32)
    zero_voi = float(
        expected_value_of_information(prior, uninformative, utility)
    )
    assert abs(zero_voi) < K_FLOAT_TOLERANCE
    perfect_voi = float(
        expected_value_of_information(prior, perfect, utility)
    )
    assert perfect_voi >= 0.0
    assert abs(perfect_voi - K_ACQ_PERFECT_VOI) < K_FLOAT_TOLERANCE
    noisy_voi = float(
        expected_value_of_information(prior, noisy, utility)
    )
    assert noisy_voi >= 0.0
    assert abs(noisy_voi - K_ACQ_NOISY_VOI) < K_FLOAT_TOLERANCE
    zero_gain = float(mutual_information(prior, uninformative))
    assert abs(zero_gain) < K_FLOAT_TOLERANCE
    perfect_gain = float(mutual_information(prior, perfect))
    assert abs(perfect_gain - K_MI_LN_TWO) < K_FLOAT_TOLERANCE
    degenerate = jnp.asarray(K_ZERO_MASS_LIKELIHOOD, dtype=jnp.float32)
    degenerate_posterior = posterior_state_probabilities(prior, degenerate)
    assert bool(jnp.all(jnp.isfinite(degenerate_posterior)))
    assert bool(
        jnp.all(
            degenerate_posterior[K_ZERO_MASS_ROW]
            == jnp.zeros_like(degenerate_posterior[K_ZERO_MASS_ROW])
        )
    )


# CEP:WHAT: The expected value of sample information of one noisy readout equals its hand value and stays below the full observation's expected value of information.
# CEP:WHY: design.md section 68.2 lists the expected value of sample information next to the expected value of information; the fixture prices one noisy readout of a perfect measurement at exactly half its value.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong EVSI or an EVSI above the full EVI fails.
# CEP:ASSUMES: the two-state fixture with the noisy sample likelihood.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_expected_value_of_sample_information():
    prior = jnp.asarray(K_ACQ_PRIOR, dtype=jnp.float32)
    utility = jnp.asarray(K_ACQ_UTILITY, dtype=jnp.float32)
    perfect = jnp.asarray(K_ACQ_PERFECT, dtype=jnp.float32)
    sample_likelihood = jnp.asarray(K_SAMPLE_LIKELIHOOD, dtype=jnp.float32)
    evsi = float(
        expected_value_of_sample_information(
            prior, perfect, sample_likelihood, utility
        )
    )
    assert abs(evsi - K_SAMPLE_EVSI) < K_FLOAT_TOLERANCE
    full_evi = float(
        expected_value_of_information(prior, perfect, utility)
    )
    assert evsi <= full_evi + K_FLOAT_TOLERANCE


# CEP:WHAT: The dual objectives rank the two candidate sources differently: the information-gain objective prefers the partition-blind source while the decision-utility objective recommends the group-revealing source, the report discloses the driver, and the empty candidate list yields the explicit empty report.
# CEP:WHY: design.md section 68.5 requires both objectives and the disclosure of which one drove the recommendation because they are not the same objective; the fixture makes them genuinely disagree instead of agreeing trivially, and the empty-input answer is the honest-failure contract of the report.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong hand value, an agreeing report, a wrong driver string, or an exception on the empty candidate list fails.
# CEP:ASSUMES: the six-state three-action fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_dual_objectives_rank_sources_differently():
    prior = jnp.full((K_DUAL_STATES,), 1.0 / K_DUAL_STATES)
    utility = jnp.zeros((K_DUAL_ACTIONS, K_DUAL_STATES))
    blind = jnp.zeros((K_DUAL_GROUP_SIZE, K_DUAL_STATES))
    group = jnp.zeros((K_DUAL_ACTIONS, K_DUAL_STATES))
    for state in range(K_DUAL_STATES):
        utility = utility.at[state // K_DUAL_GROUP_SIZE, state].set(
            K_DUAL_UTILITY
        )
        for parity in range(K_DUAL_GROUP_SIZE):
            if state % K_DUAL_GROUP_SIZE == parity:
                blind = blind.at[parity, state].set(K_DUAL_BLIND_LIKELIHOOD)
        for source in range(K_DUAL_ACTIONS):
            if state // K_DUAL_GROUP_SIZE == source:
                group = group.at[source, state].set(K_DUAL_GROUP_LIKELIHOOD)
            else:
                group = group.at[source, state].set(K_DUAL_OTHER_LIKELIHOOD)
    blind_voi = float(
        expected_value_of_information(prior, blind, utility)
    )
    group_voi = float(
        expected_value_of_information(prior, group, utility)
    )
    blind_gain = float(mutual_information(prior, blind))
    group_gain = float(mutual_information(prior, group))
    assert abs(blind_voi - K_DUAL_BLIND_VOI) < K_FLOAT_TOLERANCE
    assert abs(group_voi - K_DUAL_GROUP_VOI) < K_FLOAT_TOLERANCE
    assert abs(blind_gain - K_DUAL_BLIND_MI) < K_FLOAT_TOLERANCE
    assert abs(group_gain - K_DUAL_GROUP_MI) < K_FLOAT_TOLERANCE
    report = evaluate_information_sources(
        prior, (blind, group), utility, ("blind", "group")
    )
    assert report.recommended_source == "group"
    assert report.information_gain_choice == "blind"
    assert not report.objectives_agree
    assert report.driver == "expected_value_of_information"
    assert len(report.entries) == K_DUAL_SOURCE_COUNT
    empty = evaluate_information_sources(prior, (), utility, ())
    assert empty.entries == ()
    assert empty.recommended_source == ""
    assert empty.information_gain_choice == ""
    assert empty.objectives_agree
    assert empty.driver == "expected_value_of_information"


# CEP:WHAT: The one-way decision sensitivity analysis on the flip fixture: the small probability perturbation of the winner's top-outcome cell flips the chosen action with the exact threshold 0.03 pinned by hand (the EU gap over the utility slope), the utility perturbation of the top value flips with the exact threshold 60 (the EU gap over the probability slope difference), and the report is sensitive with the flip flag, the smallest threshold as its value, and the widest delta as its tolerance.
# CEP:WHY: design.md section 68.2 lists decision sensitivity analysis; the fixture pins the exact switchover thresholds as the roots of the linear crossing inequalities so the analysis is checked against hand arithmetic instead of a direction-only verdict, and the design.md section 68.3 worked example row (EU 66) is the winner under analysis.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong base choice, a wrong threshold, a wrong status, or a wrong switchover competitor fails.
# CEP:ASSUMES: the worked example row against the close competitor row with EU 63.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_decision_sensitivity_flips_with_pinned_threshold():
    probabilities = jnp.asarray(
        (K_DESIGN_PROBABILITIES, K_SENS_COMPETITOR_ROW), dtype=jnp.float32
    )
    utilities = jnp.asarray(K_DESIGN_UTILITIES, dtype=jnp.float32)
    base_eus = expected_utilities(probabilities, utilities)
    assert abs(float(base_eus[0]) - K_DESIGN_EU) < K_FLOAT_TOLERANCE
    assert abs(float(base_eus[1]) - K_SENS_COMPETITOR_EU) < (
        K_FLOAT_TOLERANCE
    )
    report = decision_sensitivity_report(
        probabilities,
        utilities,
        (
            ProbabilityPerturbation(
                action_index=0,
                outcome_index=K_SENS_TOP_OUTCOME,
                delta=K_SENS_PROBABILITY_DELTA,
            ),
            UtilityPerturbation(
                outcome_index=K_SENS_TOP_OUTCOME,
                delta=K_SENS_UTILITY_DELTA,
            ),
        ),
    )
    assert report.base_choice.best_index == 0
    assert abs(report.base_choice.best_value - K_DESIGN_EU) < (
        K_FLOAT_TOLERANCE
    )
    assert report.chosen_action_changes
    assert report.status == "sensitive"
    probability_entry, utility_entry = report.entries
    assert probability_entry.status == "flips"
    assert (
        abs(probability_entry.value - K_SENS_PROBABILITY_THRESHOLD)
        < K_SENS_THRESHOLD_TOLERANCE
    )
    assert probability_entry.tolerance == K_SENS_PROBABILITY_DELTA
    assert probability_entry.switchover_index == 1
    assert probability_entry.perturbation.action_index == 0
    assert (
        probability_entry.perturbation.outcome_index == K_SENS_TOP_OUTCOME
    )
    assert utility_entry.status == "flips"
    assert (
        abs(utility_entry.value - K_SENS_UTILITY_THRESHOLD)
        < K_SENS_THRESHOLD_TOLERANCE
    )
    assert utility_entry.tolerance == K_SENS_UTILITY_DELTA
    assert utility_entry.switchover_index == 1
    assert (
        abs(report.value - K_SENS_PROBABILITY_THRESHOLD)
        < K_SENS_THRESHOLD_TOLERANCE
    )
    assert report.tolerance == K_SENS_UTILITY_DELTA


# CEP:WHAT: The one-way decision sensitivity analysis on the stable fixture: the competitor's probability perturbation stays inside its 0.07 switchover threshold within the declared delta, the utility perturbation of the shared tail outcome shifts both actions equally so the exact no-crossing threshold is reported with no switchover competitor, the report is insensitive with the flip flag unset, and the empty declared set returns the explicit empty report.
# CEP:WHY: design.md section 68.2 requires decision sensitivity analysis; the stable fixture pins both stable modes - a finite threshold beyond the declared delta and the exact no-crossing answer of a perturbation whose slope is shared by every action - so stability is checked as arithmetic, not as an unexercised branch, and the empty-input answer is the honest-failure contract of the house report style.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong threshold, a wrong status, a spurious switchover competitor, or an exception on the empty declared set fails.
# CEP:ASSUMES: the worked example row against the stable competitor row with EU 59 and the shared 0.10 tail column.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_decision_sensitivity_stable_across_declared_set():
    probabilities = jnp.asarray(
        (K_DESIGN_PROBABILITIES, K_SENS_STABLE_ROW), dtype=jnp.float32
    )
    utilities = jnp.asarray(K_DESIGN_UTILITIES, dtype=jnp.float32)
    base_eus = expected_utilities(probabilities, utilities)
    assert abs(float(base_eus[1]) - K_SENS_STABLE_ROW_EU) < (
        K_FLOAT_TOLERANCE
    )
    report = decision_sensitivity_report(
        probabilities,
        utilities,
        (
            ProbabilityPerturbation(
                action_index=1,
                outcome_index=K_SENS_TOP_OUTCOME,
                delta=K_SENS_STABLE_DELTA,
            ),
            UtilityPerturbation(
                outcome_index=K_SENS_TAIL_OUTCOME,
                delta=K_SENS_STABLE_DELTA,
            ),
        ),
    )
    assert not report.chosen_action_changes
    assert report.status == "insensitive"
    probability_entry, utility_entry = report.entries
    assert probability_entry.status == "stable"
    assert (
        abs(probability_entry.value - K_SENS_STABLE_PROBABILITY_THRESHOLD)
        < K_SENS_THRESHOLD_TOLERANCE
    )
    assert probability_entry.tolerance == K_SENS_STABLE_DELTA
    assert probability_entry.switchover_index == 1
    assert utility_entry.status == "stable"
    assert utility_entry.value == K_SENS_NO_THRESHOLD
    assert utility_entry.tolerance == K_SENS_STABLE_DELTA
    assert utility_entry.switchover_index is None
    assert (
        abs(report.value - K_SENS_STABLE_PROBABILITY_THRESHOLD)
        < K_SENS_THRESHOLD_TOLERANCE
    )
    assert report.tolerance == K_SENS_STABLE_DELTA
    empty = decision_sensitivity_report(probabilities, utilities, ())
    assert empty.entries == ()
    assert empty.status == "insensitive"
    assert not empty.chosen_action_changes
    assert empty.value == K_SENS_NO_THRESHOLD
    assert empty.base_choice.best_index == 0


# CEP:WHAT: The stopping rule declines an observation whose EVI is below its cost with a negative net value and accepts one whose EVI exceeds its cost with a positive net value.
# CEP:WHY: design.md section 68.6's stopping target: the rule that halts when the expected value of the next observation is at most its cost never accepts a negative-value observation; the fixture checks both sides of the boundary with the net values.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted negative-value observation or a declined positive-value one fails.
# CEP:ASSUMES: the EVI and cost are in the same units.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_stopping_rule_declines_negative_net_value():
    declined = stopping_decision(K_STOP_EVI, K_STOP_HIGH_COST)
    assert not declined.accept
    assert abs(declined.net_value - K_STOP_NEGATIVE_NET) < (
        K_FLOAT_TOLERANCE
    )
    assert declined.reason == (
        "stop: the value of information is at most its cost"
    )
    accepted = stopping_decision(K_STOP_EVI, K_STOP_LOW_COST)
    assert accepted.accept
    assert abs(accepted.net_value - K_STOP_POSITIVE_NET) < (
        K_FLOAT_TOLERANCE
    )
    assert accepted.reason == (
        "acquire: the value of information exceeds its cost"
    )
    boundary = stopping_decision(K_STOP_EVI, K_STOP_EVI)
    assert not boundary.accept
    assert abs(boundary.net_value) < K_FLOAT_TOLERANCE
