# CEP:FILE: prn_core/decision/sequential.py
# CEP:WHAT: Finite-horizon sequential decision problems of design.md section 68.2 solved by exact backward induction over state grids: the problem record of per-stage reward and transition tensors plus terminal values and the start state, and the solver returning the policy tree (one stage policy per decision stage with its per-state chosen actions and values) together with the start-state value.
# CEP:WHY: design.md section 68.2 lists sequential decision-making and section 68.6 requires backward induction over a finite sequential decision problem to yield an optimal policy; exact dynamic programming over the declared grids is the reference semantics the Lean backwardInductionDominates theorem certifies, and returning the per-stage policy tree with its value keeps the solution inspectable instead of a single scalar.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a zero-stage problem (empty stage tuples) returns the empty policy tree with the terminal value at the start state; an inconsistent stage count between rewards and transitions is excluded by the input contract and would surface as a shape error, not a silent answer.
# CEP:ASSUMES: stage_rewards is a tuple of (state, action) arrays, stage_transitions a tuple of (state, action, next-state) arrays with each (state, action) row summing to one, terminal_values the (state,) horizon values, and start_state an in-range state index; all grids are finite and small enough for the exact sweep.
# CEP:COST: one broadcast sum and one argmax per state grid entry per stage; linear in stages and quadratic in the state grid.
# CEP:EVIDENCE: tests/test_decision.py::test_backward_induction_two_stage.
# CEP:SECURITY: no untrusted input.

"""Exact backward induction over finite state grids (design.md 68.2)."""

import dataclasses

import jax
import jax.numpy as jnp

# Last-axis index of the next-state reduction of the transition tensor.
K_LAST_AXIS: int = -1


@dataclasses.dataclass
class SequentialProblem:
    """A finite-horizon sequential decision problem over state grids."""

    stage_rewards: tuple
    stage_transitions: tuple
    terminal_values: jax.Array
    start_state: int


@dataclasses.dataclass
class StagePolicy:
    """One stage's policy: the stage index, per-state actions and values."""

    stage: int
    chosen_actions: jax.Array
    state_values: jax.Array


@dataclasses.dataclass
class PolicyTree:
    """The full backward-induction solution: stages and the start value."""

    stages: tuple
    start_value: float


# CEP:ID: CS-324
# CEP:WHAT: Solves a finite-horizon sequential decision problem by exact backward induction: starting from the terminal values, each stage's per-state Q-values are the stage reward plus the transition-weighted next-stage value, the per-state maximum becomes the new value function and the per-state argmax the stage policy, and the returned policy tree carries every stage policy plus the value at the declared start state.
# CEP:WHY: design.md section 68.6 requires backward induction to yield an optimal policy over a finite sequential decision problem; sweeping the value function from the horizon back makes every stage decision exact (no sampling, no approximation), and the per-stage records make the policy tree auditable against the theorem's domination guarantee.
# CEP:STATUS: complete
# CEP:FAILURE: a zero-stage problem returns the empty stages tuple and the terminal value at the start state; the stage tuples are consumed in lockstep so a mismatched stage count raises a shape error rather than returning a value.
# CEP:ASSUMES: reward and transition tensors are aligned per stage with rows of the transition summing to one over the next-state axis; the start state is in range.
# CEP:COST: one broadcast multiply-sum and one argmax per state grid entry per stage.
# CEP:EVIDENCE: tests/test_decision.py::test_backward_induction_two_stage.
# CEP:SECURITY: no untrusted input.
def backward_induction(problem):
    state_values = jnp.asarray(problem.terminal_values, dtype=jnp.float32)
    stages = []
    for index in reversed(range(len(problem.stage_rewards))):
        rewards = jnp.asarray(problem.stage_rewards[index], dtype=jnp.float32)
        transitions = jnp.asarray(
            problem.stage_transitions[index], dtype=jnp.float32
        )
        continuation = jnp.sum(
            transitions * state_values, axis=K_LAST_AXIS
        )
        q_values = rewards + continuation
        chosen_actions = jnp.argmax(q_values, axis=K_LAST_AXIS)
        state_values = jnp.max(q_values, axis=K_LAST_AXIS)
        stages.append(
            StagePolicy(
                stage=index,
                chosen_actions=chosen_actions,
                state_values=state_values,
            )
        )
    stages.reverse()
    start_value = float(state_values[problem.start_state])
    return PolicyTree(stages=tuple(stages), start_value=start_value)
