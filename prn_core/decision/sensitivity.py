# CEP:FILE: prn_core/decision/sensitivity.py
# CEP:WHAT: One-way decision sensitivity analysis of design.md section 68.2 over finite action and outcome grids: declared one-at-a-time perturbation records (one probability cell of one action's row, or one utility value, each within its declared delta), the exact switchover threshold at which the argmax changes (the root of the per-competitor linear crossing inequality solved over the finite action grid), and the typed report whose every entry carries the house quadruple (status, value, tolerance, interpretation) with the flip verdict, the exact threshold, and the switchover competitor.
# CEP:WHY: design.md section 68.2 lists decision sensitivity analysis as a required capability, and the decision's own inputs - the outcome probabilities and the utility values - are estimates whose perturbations must be priced before a recommendation is trusted; the lambda report of the risk module prices only the risk parameter of section 68.3, while this analysis prices the declared neighborhoods of the probabilities and utilities: each entry's exact switchover threshold turns the question of whether the chosen action survives its declared uncertainties into a machine-readable record instead of a narrative caveat, and the threshold is the exact root of a linear inequality over finite grids, so no sampling, magnitude sweep, or iterative search is involved.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a perturbation record whose action or outcome index falls outside the declared grids raises an index error rather than returning a clamped plausible threshold (jax gathers do not bounds-check); an undeclared perturbation record type raises a type error; an empty declared perturbation set returns the insensitive status with no switchover and the empty set named in the interpretation; a perturbation whose every competitor shares the winner's perturbation slope reports the no-crossing threshold instead of a division by zero.
# CEP:ASSUMES: conditional_probabilities is (action, outcome) with rows summing to one; utility_values is the (outcome,) utility table on the same grid; the declared deltas are non-negative magnitudes (the entry moves by any signed amount within the delta, one perturbation at a time); a perturbed probability row is the cell-shifted row - the declared-neighborhood model of the robustness layer's prior perturbations - so the perturbed expected utility is EU(a) + t * U(o_j); the winner of the threshold solve is the argmax of the unperturbed expected utilities.
# CEP:COST: one expected-utility pass, one slope vector, and one exact linear root per competitor per perturbation; no sampling anywhere.
# CEP:EVIDENCE: tests/test_decision.py::test_decision_sensitivity_flips_with_pinned_threshold and tests/test_decision.py::test_decision_sensitivity_stable_across_declared_set.
# CEP:SECURITY: no untrusted input.

"""One-way decision sensitivity over declared perturbations (design.md 68.2)."""

import dataclasses

import jax.numpy as jnp

from prn_core.decision.expected_utility import ActionChoice
from prn_core.decision.expected_utility import expected_utilities
from prn_core.decision.expected_utility import optimal_action

# First-axis index of the action grid of the probability matrix.
K_FIRST_AXIS: int = 0

# Last-axis index of the outcome grid of the probability matrix.
K_LAST_AXIS: int = -1

# Status of an entry whose declared delta strictly contains the exact
# switchover threshold, so a perturbation within the delta flips the argmax.
K_STATUS_FLIPS: str = "flips"

# Status of an entry whose declared delta stays at or inside the exact
# switchover threshold, so no perturbation within the delta flips the argmax.
K_STATUS_STABLE: str = "stable"

# Status of a report under which at least one declared perturbation flips
# the chosen action.
K_STATUS_SENSITIVE: str = "sensitive"

# Status of a report under which every declared perturbation leaves the
# chosen action stable.
K_STATUS_INSENSITIVE: str = "insensitive"

# The exact no-crossing answer of the threshold solve: no competitor's
# expected-utility line crosses the winner's under the perturbation, so no
# switchover exists at any magnitude.
K_NO_THRESHOLD: float = float("inf")

# The tolerance an empty declared perturbation set reports.
K_ZERO_DELTA: float = 0.0


@dataclasses.dataclass
class ProbabilityPerturbation:
    """One declared probability perturbation: a cell and its delta bound."""

    action_index: int
    outcome_index: int
    delta: float


@dataclasses.dataclass
class UtilityPerturbation:
    """One declared utility perturbation: a value and its delta bound."""

    outcome_index: int
    delta: float


@dataclasses.dataclass
class SensitivityEntry:
    """One perturbation's report: the house quadruple plus its payload."""

    status: str
    value: float
    tolerance: float
    interpretation: str
    perturbation: ProbabilityPerturbation | UtilityPerturbation
    switchover_index: int | None


@dataclasses.dataclass
class DecisionSensitivityReport:
    """The one-way report: the quadruple summary, entries, and base choice."""

    status: str
    value: float
    tolerance: float
    interpretation: str
    entries: tuple
    base_choice: ActionChoice
    chosen_action_changes: bool


# CEP:ID: CS-366
# CEP:WHAT: The per-action expected-utility slopes of one declared perturbation, the derivative of every action's expected utility with respect to the perturbation parameter: a probability perturbation of the cell P(o_j given a) has slope U(o_j) on that action and zero on every other, and a utility perturbation of the value U(o_j) has slope P(o_j given a) on every action, with the declared indices validated against the grids before any gather.
# CEP:WHY: the expected utility is exactly linear in the one-at-a-time perturbation parameter through these slopes, so the switchover solve stays closed-form arithmetic instead of a re-evaluation per candidate magnitude; jax gathers do not bounds-check indices, so validating the declared indices is the only thing standing between an out-of-range record and a silently clamped plausible slope (the design.md section 39 honest-failure rule).
# CEP:STATUS: complete
# CEP:FAILURE: an action or outcome index outside the declared grids raises an index error naming the offending record; an undeclared perturbation record type raises a type error instead of falling into the utility branch.
# CEP:ASSUMES: the perturbation record is one of the two declared types and its indices address the passed grids.
# CEP:COST: one zero vector and one indexed write, or one column read, plus range comparisons.
# CEP:EVIDENCE: tests/test_decision.py::test_decision_sensitivity_flips_with_pinned_threshold.
# CEP:SECURITY: no untrusted input.
def perturbation_slopes(perturbation, probabilities, utilities):
    action_count = probabilities.shape[K_FIRST_AXIS]
    outcome_count = probabilities.shape[K_LAST_AXIS]
    if isinstance(perturbation, ProbabilityPerturbation):
        if not 0 <= perturbation.action_index < action_count:
            raise IndexError(
                "probability perturbation action index out of range"
            )
        if not 0 <= perturbation.outcome_index < outcome_count:
            raise IndexError(
                "probability perturbation outcome index out of range"
            )
        slopes = jnp.zeros(action_count, dtype=probabilities.dtype)
        return slopes.at[perturbation.action_index].set(
            float(utilities[perturbation.outcome_index])
        )
    if not isinstance(perturbation, UtilityPerturbation):
        raise TypeError("undeclared perturbation record type")
    if not 0 <= perturbation.outcome_index < outcome_count:
        raise IndexError("utility perturbation outcome index out of range")
    return probabilities[:, perturbation.outcome_index]


# CEP:ID: CS-365
# CEP:WHAT: The exact switchover threshold of a one-way perturbation, returned with the competitor attaining it: the smallest perturbation magnitude at which the argmax of the expected utilities changes, solved exactly as the root of the per-competitor linear crossing inequality EU_b + s_b t = EU_w + s_w t over the finite action grid (the minimal absolute gap over slope difference), with the no-crossing answer when every competitor shares the winner's slope.
# CEP:WHY: design.md section 68.2's decision sensitivity analysis must state the perturbation magnitude at which the recommendation changes; the expected utilities are exactly linear in the one-at-a-time parameter, so the crossing is a linear inequality whose root is one closed-form division over the finite grid - no magnitude sweep, no sampling, and no iterative root search, which is what keeps the reported threshold exact rather than approximate.
# CEP:STATUS: complete
# CEP:FAILURE: a competitor tied with the winner at the base yields the exact zero threshold (any favorable-direction perturbation flips the argmax); every competitor slope equal to the winner's yields the no-crossing threshold with no switchover index instead of a division by zero.
# CEP:ASSUMES: expected_utility_values and slopes are aligned finite one-dimensional arrays and the winner is the argmax of the values, so every competitor gap is at most zero.
# CEP:COST: one exact linear root per competitor; linear in the action grid.
# CEP:EVIDENCE: tests/test_decision.py::test_decision_sensitivity_flips_with_pinned_threshold.
# CEP:SECURITY: no untrusted input.
def switchover_threshold(expected_utility_values, slopes, winner):
    values = [float(value) for value in expected_utility_values]
    slope_values = [float(slope) for slope in slopes]
    threshold = K_NO_THRESHOLD
    switchover_index = None
    for index in range(len(values)):
        if index == winner:
            continue
        gap = values[index] - values[winner]
        slope_difference = slope_values[index] - slope_values[winner]
        if slope_difference == 0.0:
            continue
        crossing = -gap / slope_difference
        if abs(crossing) < threshold:
            threshold = abs(crossing)
            switchover_index = index
    return threshold, switchover_index


# CEP:ID: CS-364
# CEP:WHAT: The one-way decision sensitivity report over the declared perturbation set: the base optimal action with ties, and per declared perturbation an entry carrying the house quadruple (the flips or stable status against the declared delta, the exact switchover threshold as the value, the declared delta as the tolerance, and an interpretation naming the verdict) plus the payload (the declared record and the switchover competitor), and the report-level summary (the sensitive or insensitive status, the smallest threshold across the set, the widest declared delta, the flip flag, and the entry tuple).
# CEP:WHY: design.md section 68.2 requires decision sensitivity analysis over the decision's own inputs; the report makes every declared perturbation's verdict machine-readable in the house result style, so the caller sees not only whether the chosen action flips within the declared set but exactly how much perturbation the choice tolerates before flipping - the number the capability exists to produce, next to the risk-parameter report the section 68.3 family already carries.
# CEP:STATUS: complete
# CEP:FAILURE: an empty declared perturbation set returns the insensitive status with no entries, the no-crossing value, the zero tolerance, and the empty set named in the interpretation; an entry's status is flips exactly when the declared delta strictly exceeds the exact threshold, so the knife-edge equality (a tie at the boundary) stays stable under the argmax convention; index and type errors of malformed records surface from the slope kernel rather than as plausible thresholds.
# CEP:ASSUMES: the file-header contract of this module; the declared deltas are non-negative magnitudes.
# CEP:COST: one expected-utility pass, then one slope vector and one exact solve per perturbation; no sampling anywhere.
# CEP:EVIDENCE: tests/test_decision.py::test_decision_sensitivity_flips_with_pinned_threshold and tests/test_decision.py::test_decision_sensitivity_stable_across_declared_set.
# CEP:SECURITY: no untrusted input.
def decision_sensitivity_report(conditional_probabilities, utility_values, perturbations):
    probabilities = jnp.asarray(conditional_probabilities, dtype=jnp.float32)
    utilities = jnp.asarray(utility_values, dtype=jnp.float32)
    base_eus = expected_utilities(probabilities, utilities)
    base_choice = optimal_action(base_eus)
    winner = base_choice.best_index
    entries = []
    for index, perturbation in enumerate(perturbations):
        slopes = perturbation_slopes(perturbation, probabilities, utilities)
        threshold, switchover_index = switchover_threshold(
            base_eus, slopes, winner
        )
        delta = abs(float(perturbation.delta))
        if threshold == K_NO_THRESHOLD:
            status = K_STATUS_STABLE
            interpretation = (
                "declared perturbation number " + str(index)
                + " has no switchover (no competitor's expected-utility "
                "line crosses the winner's), so the chosen action is "
                "stable at any magnitude"
            )
        elif threshold < delta:
            status = K_STATUS_FLIPS
            interpretation = (
                "declared perturbation number " + str(index)
                + " reaches its switchover threshold " + str(threshold)
                + " within the declared delta " + str(delta)
                + ", so the chosen action flips to action "
                + str(switchover_index)
            )
        else:
            status = K_STATUS_STABLE
            interpretation = (
                "declared perturbation number " + str(index)
                + " stays inside its switchover threshold " + str(threshold)
                + ", so the chosen action is stable within the declared "
                "delta " + str(delta)
            )
        entries.append(
            SensitivityEntry(
                status=status,
                value=threshold,
                tolerance=delta,
                interpretation=interpretation,
                perturbation=perturbation,
                switchover_index=switchover_index,
            )
        )
    if not entries:
        return DecisionSensitivityReport(
            status=K_STATUS_INSENSITIVE,
            value=K_NO_THRESHOLD,
            tolerance=K_ZERO_DELTA,
            interpretation=(
                "the declared perturbation set is empty, so the chosen "
                "action is trivially stable and no switchover exists"
            ),
            entries=(),
            base_choice=base_choice,
            chosen_action_changes=False,
        )
    value = min(entry.value for entry in entries)
    tolerance = max(entry.tolerance for entry in entries)
    changes = any(entry.status == K_STATUS_FLIPS for entry in entries)
    if changes:
        status = K_STATUS_SENSITIVE
        flipping = next(
            index
            for index, entry in enumerate(entries)
            if entry.status == K_STATUS_FLIPS
        )
        interpretation = (
            "declared perturbation number " + str(flipping)
            + " flips the chosen action within its declared delta; the "
            "smallest switchover threshold across the set is "
            + str(value)
        )
    else:
        status = K_STATUS_INSENSITIVE
        interpretation = (
            "every declared perturbation stays inside its own switchover "
            "threshold; the smallest threshold across the set is "
            + str(value) + ", the exact margin of the chosen action"
        )
    return DecisionSensitivityReport(
        status=status,
        value=value,
        tolerance=tolerance,
        interpretation=interpretation,
        entries=tuple(entries),
        base_choice=base_choice,
        chosen_action_changes=changes,
    )
