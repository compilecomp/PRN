# CEP:FILE: prn_core/decision/expected_utility.py
# CEP:WHAT: Expected-utility maximization of design.md section 68.3 over finite outcome grids: the per-action expected utilities from conditional outcome probabilities, the optimal action with ties reported, and the constrained optimum over a declared feasible action set with an explicit empty-set status.
# CEP:WHY: design.md section 68.3 defines EU(a) = sum_i P(o_i | a) U(o_i) and requires the subsystem to select the action maximizing it over the declared action set while reporting ties; the constrained form is the section 68.2 "constrained decision optimization" capability, and an empty feasible set must surface as an explicit status rather than a plausible-looking index, per the design.md section 39 honest-failure rule.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: an empty feasible set returns an ActionChoice with empty_feasible_set True and no action instead of an index; ties are reported as the full tuple of maximizer indices, so a tie is never silently resolved by argmax alone.
# CEP:ASSUMES: conditional_probabilities is (action, outcome) with non-negative rows summing to one; utility_values is the (outcome,) evaluation of the utility record on the same grid; feasible_actions is a boolean mask aligned with the action axis.
# CEP:COST: one broadcast product and one row sum per call; the optimum is an argmax over the action axis.
# CEP:EVIDENCE: tests/test_decision.py.
# CEP:SECURITY: no untrusted input.

"""Expected utilities, optimal action with ties, constrained optimum (68.3)."""

import dataclasses

import jax.numpy as jnp

# Last-axis index of the outcome reduction inside each action row.
K_LAST_AXIS: int = -1


@dataclasses.dataclass
class ActionChoice:
    """One optimum report: the chosen action, its value, ties, and status."""

    best_index: int | None
    best_value: float | None
    ties: tuple
    empty_feasible_set: bool


# CEP:ID: CS-320
# CEP:WHAT: The expected utilities of every action: the (action, outcome) conditional probabilities weighted by the outcome utilities and summed over the outcome axis, yielding one EU per action.
# CEP:WHY: design.md section 68.3's EU(a) = sum_i P(o_i | a) U(o_i) is the quantity the whole subsystem maximizes; computing the full vector at once keeps the optimal-action and risk-sensitive consumers consistent with one kernel, and the outcome-axis reduction is the exact array counterpart of the Lean expectedUtilityMass.
# CEP:STATUS: complete
# CEP:FAILURE: none on valid inputs; rows that do not sum to one scale the action's EU by that row's total, which the input contract excludes.
# CEP:ASSUMES: conditional_probabilities rows sum to one and utility_values is aligned with the outcome axis.
# CEP:COST: one broadcast multiply and one reduction.
# CEP:EVIDENCE: tests/test_decision.py::test_design_example_eu_and_linearity.
# CEP:SECURITY: no untrusted input.
def expected_utilities(conditional_probabilities, utility_values):
    weighted = conditional_probabilities * utility_values
    return jnp.sum(weighted, axis=K_LAST_AXIS)


# CEP:WHAT: The unconstrained optimal action: the argmax index of the expected utilities, its value, and the tuple of all tied maximizer indices.
# CEP:WHY: design.md section 68.3 requires the selected action to be reported with ties; argmax alone resolves a tie silently, so the equality set is listed explicitly for the caller.
# CEP:STATUS: complete
# CEP:FAILURE: none; the action set is assumed non-empty through the input contract.
# CEP:ASSUMES: expected_utility_values is a finite one-dimensional array.
# CEP:COST: one argmax and one equality mask.
# CEP:EVIDENCE: tests/test_decision.py.
# CEP:SECURITY: no untrusted input.
def optimal_action(expected_utility_values):
    values = jnp.asarray(expected_utility_values)
    best_index = int(jnp.argmax(values))
    ties = tuple(
        int(index) for index in jnp.where(values == values[best_index])[0]
    )
    return ActionChoice(
        best_index=best_index,
        best_value=float(values[best_index]),
        ties=ties,
        empty_feasible_set=False,
    )


# CEP:ID: CS-321
# CEP:WHAT: The constrained optimal action over the declared feasible action set: infeasible actions are masked to minus infinity before the argmax, and an empty feasible set is returned as the explicit empty status instead of an index.
# CEP:WHY: design.md section 68.2 lists constrained decision optimization; masking keeps the constraint exact (the optimum is taken over exactly the declared feasible set) while the empty-set status implements the design.md section 39 rule that a failed search must not return a plausible-looking value.
# CEP:STATUS: complete
# CEP:FAILURE: an empty feasible set returns best_index None, best_value None, empty ties, and empty_feasible_set True; ties are the feasible maximizer indices.
# CEP:ASSUMES: feasible_actions is a boolean mask aligned with the action axis and expected utilities are finite so the mask value never collides with a real utility.
# CEP:COST: one mask, one argmax, one equality mask.
# CEP:EVIDENCE: tests/test_decision.py::test_constrained_optimum_and_empty_feasible_set.
# CEP:SECURITY: no untrusted input.
def constrained_optimal_action(expected_utility_values, feasible_actions):
    values = jnp.asarray(expected_utility_values)
    feasible = jnp.asarray(feasible_actions, dtype=jnp.bool_)
    masked = jnp.where(feasible, values, -jnp.inf)
    if not bool(jnp.any(feasible)):
        return ActionChoice(
            best_index=None,
            best_value=None,
            ties=(),
            empty_feasible_set=True,
        )
    best_index = int(jnp.argmax(masked))
    ties = tuple(
        int(index) for index in jnp.where(masked == masked[best_index])[0]
    )
    return ActionChoice(
        best_index=best_index,
        best_value=float(masked[best_index]),
        ties=ties,
        empty_feasible_set=False,
    )
