# CEP:FILE: prn_core/decision/influence.py
# CEP:WHAT: Single-decision influence diagrams of design.md section 68.2 over finite grids: the diagram record of one decision node, one information node (the observation grid with its prior, typically a PRN posterior marginal), and one chance node (the conditional outcome distributions given information value and action), the conditional expected utilities E[U | f, a], the evaluation of a fixed strategy (a per-observation action choice) with explicit strategy validation, and the optimal strategy with per-observation ties.
# CEP:WHY: design.md section 68.2 lists influence diagrams and section 68.4 defines the value of information over exactly this structure; making the strategy evaluation explicit (a response function from information values to actions) is what lets the acquisition module price the difference between the best strategy and the best fixed action, and jax gathers do not bounds-check indices, so the validation is what keeps an invalid strategy from returning a clamped plausible value.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a strategy with out-of-range action indices or a strategy length not matching the observation grid raises an index error rather than returning a clamped value; an observation grid whose prior sums to another value than one scales the strategy values by that total (excluded by the input contract).
# CEP:ASSUMES: observation_probabilities is the (observation,) prior over information values (a PRN posterior marginal over the information node's grid); conditional_probabilities is (observation, action, outcome) with each (observation, action) slice summing to one; outcome_values and utility_values are aligned (outcome,) arrays; strategies are (observation,) arrays of in-range action indices.
# CEP:COST: one broadcast product and reductions per evaluation plus one bounds comparison per strategy evaluation; the optimal strategy is a per-observation argmax.
# CEP:EVIDENCE: tests/test_decision.py::test_influence_diagram_strategy_evaluation.
# CEP:SECURITY: no untrusted input.

"""Single-decision influence diagrams: strategies and their values (68.2)."""

import dataclasses

import jax
import jax.numpy as jnp

# Last-axis index of the outcome reduction and the action axis.
K_LAST_AXIS: int = -1

# First-axis index of the observation grid and the strategy length check.
K_FIRST_AXIS: int = 0


@dataclasses.dataclass
class SingleDecisionDiagram:
    """One decision node, one information node, one chance outcome node."""

    observation_probabilities: jax.Array
    conditional_probabilities: jax.Array
    outcome_values: jax.Array
    utility_values: jax.Array


@dataclasses.dataclass
class StrategyEvaluation:
    """A strategy: per-observation actions, its value, and its ties."""

    strategy: jax.Array
    expected_value: float
    ties: tuple


# CEP:WHAT: The conditional expected utilities of the diagram: E[U | f, a] for every information value and action, the (observation, action) matrix of posterior expected utilities.
# CEP:WHY: design.md section 68.4's inner expectation is this matrix; computing it once keeps the strategy evaluation and the value of information consistent with one kernel.
# CEP:STATUS: complete
# CEP:FAILURE: none on valid inputs; slices that do not sum to one scale their column by that total (excluded by the contract).
# CEP:ASSUMES: the (observation, action, outcome) conditionals sum to one over the outcome axis and the utilities are aligned.
# CEP:COST: one broadcast multiply and one reduction.
# CEP:EVIDENCE: tests/test_decision.py.
# CEP:SECURITY: no untrusted input.
def conditional_expected_utilities(diagram):
    weighted = diagram.conditional_probabilities * diagram.utility_values
    return jnp.sum(weighted, axis=K_LAST_AXIS)


# CEP:WHAT: The expected utility of one fixed strategy: the prior-weighted sum of the conditional expected utilities of the actions the strategy chooses per information value, after validating the strategy's length and its action indices against the diagram's grids.
# CEP:WHY: design.md section 68.2 requires evaluation of strategies, not only of actions; the response-function form is the influence-diagram reading of a policy and its value is the baseline the optimal strategy improves on, and jax's gather silently clamps out-of-range indices, so the explicit validation is the only thing standing between an invalid strategy and a plausible clamped value (design.md section 39's honest-failure rule).
# CEP:STATUS: complete
# CEP:FAILURE: a strategy whose length differs from the observation count or whose action indices fall outside the action axis raises an index error with the reason in the message; no value is returned for an invalid strategy.
# CEP:ASSUMES: the strategy is an (observation,) array of integer action indices.
# CEP:COST: two elementwise comparisons and one gather and one sum per evaluation.
# CEP:EVIDENCE: tests/test_decision.py::test_influence_diagram_strategy_evaluation.
# CEP:SECURITY: no untrusted input.
def evaluate_strategy(diagram, strategy):
    posterior = conditional_expected_utilities(diagram)
    observation_count = posterior.shape[K_FIRST_AXIS]
    action_count = posterior.shape[K_LAST_AXIS]
    if strategy.shape[0] != observation_count:
        raise IndexError(
            "strategy length does not match the observation grid"
        )
    if bool(
        jnp.any((strategy < 0) | (strategy >= action_count))
    ):
        raise IndexError("strategy action index out of range")
    chosen = posterior[jnp.arange(strategy.shape[0]), strategy]
    return jnp.sum(diagram.observation_probabilities * chosen)


# CEP:ID: CS-325
# CEP:WHAT: The optimal strategy of a single-decision influence diagram: per information value the action maximizing the conditional expected utility, reported with the strategy's expected value and the per-observation tie tuples.
# CEP:WHY: design.md section 68.3 requires the selected action to be reported with ties, and the influence-diagram counterpart is the per-observation tie report; the strategy's value is exactly E_f[max_a E[U|f,a]], the informed value the acquisition module prices against the no-information optimum.
# CEP:STATUS: complete
# CEP:FAILURE: ties are listed explicitly per observation so a tie is never silently resolved; an empty observation grid returns the empty strategy with value zero.
# CEP:ASSUMES: the diagram's grids are finite and the observation grid is non-empty.
# CEP:COST: one argmax per observation plus one strategy evaluation.
# CEP:EVIDENCE: tests/test_decision.py::test_influence_diagram_strategy_evaluation.
# CEP:SECURITY: no untrusted input.
def optimal_strategy(diagram):
    posterior = conditional_expected_utilities(diagram)
    strategy = jnp.argmax(posterior, axis=K_LAST_AXIS)
    expected_value = float(evaluate_strategy(diagram, strategy))
    ties = []
    for index in range(posterior.shape[0]):
        row = posterior[index]
        ties.append(
            tuple(
                int(action)
                for action in jnp.where(
                    row == row[int(strategy[index])]
                )[0]
            )
        )
    return StrategyEvaluation(
        strategy=strategy,
        expected_value=expected_value,
        ties=tuple(ties),
    )
