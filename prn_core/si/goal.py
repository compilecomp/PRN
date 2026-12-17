# CEP:FILE: prn_core/si/goal.py
# CEP:WHAT: The authoritative campaign-goal record and goal-advance predicate of design.md section 79.5 (PRN-SI-GOAL-002, maximum speed and thinking accuracy): the declared goal identity constants, the SiCampaignGoal record with the goal's name, version, and two declared regression limits (the two objective components are the time and err fields of the recorded performance vectors), the campaign_goal constructor of the declared record (both limits one, the no-regression campaign the Lean theorems of formal/PrnCore/SI/Goal.lean hypothesize), the goal_advance predicate (the Python mirror of the Lean siGoalAdvanceB over the two recorded performance components: strict improvement in execution time or in the thinking-accuracy error, with the other component at most its declared limit times the baseline value), and the factual goal_evidence text of the two-component comparison.
# CEP:WHY: design.md section 84.1 places the authoritative campaign-goal record in prn_core/si/goal.py as the Python mirror of the Lean goal functions of formal/PrnCore/SI/Goal.lean, section 79.5 declares the goal as the two-component target-specific objective (execution time and the thinking-accuracy error, both lower-is-better, no scalar score ever substituting for the two-component analysis), and section 80.5 makes the goal-advance predicate the strengthening the improvement gate applies in goal mode; this module is that predicate's authoritative home, consumed by the acceptance controller of prn_core/si/acceptance.py and never by the agent's own self-assessment.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: goal_advance raises ValueError when the goal record's limits are non-finite, non-positive, or not numbers, and raises TypeError when the goal record is not a SiCampaignGoal; the constructor of the declared record is fixed data with no failure path; a non-finite performance component makes the comparison itself false or true as the floats decide, never an exception, mirroring the finite-float assumption the acceptance side already carries.
# CEP:ASSUMES: the two objective components are the time and err fields of the recorded SiPerfRecord (both lower-is-better, finite floats on the Python side and rationals in the Lean model); the declared limits are fixed policy data declared before evaluation and binding both directions; the limit value one of the declared campaign means no regression purchased in either direction, and larger limits compose multiplicatively across chained advances (the documented boundary of the Lean transitivity and campaign-chain theorems, which hypothesize both limits one exactly).
# CEP:COST: goal_advance is four comparisons and two float multiplications; goal_evidence is constant text assembly.
# CEP:EVIDENCE: tests/test_si_goal.py (the advance cases, the regression cases, the limit semantics, and the guard behavior) and tests/test_si_acceptance.py (the goal-mode acceptance cases).
# CEP:SECURITY: no untrusted input; the goal record is repository-declared policy data, never agent-supplied.

"""The declared campaign goal and the goal-advance predicate (design.md 79.5 and 84.1)."""

import math
import numbers
from dataclasses import dataclass

# The declared goal identity of design.md section 79.5.
K_GOAL_NAME: str = "PRN-SI-GOAL-002"

# The declared goal's version: the first declaration of the campaign.
K_GOAL_VERSION: str = "0.1"

# The declared time regression limit of the campaign: one, the no-regression
# campaign (a thinking-accuracy improvement purchases no execution-time
# regression), matching the Lean transitivity and campaign-chain hypotheses.
K_GOAL_TIME_LIMIT: float = 1.0

# The declared thinking-accuracy-error regression limit of the campaign: one,
# the no-regression campaign (a speed improvement purchases no
# thinking-accuracy-error regression).
K_GOAL_ERR_LIMIT: float = 1.0


@dataclass(frozen=True)
class SiCampaignGoal:
    # CEP:WHAT: The campaign goal record: the goal's name, its version, and the two declared regression limits (the time limit bounds the execution-time regression purchased by a thinking-accuracy improvement, and the error limit bounds the thinking-accuracy-error regression purchased by a speed improvement); the objective components themselves live on the recorded performance vectors (SiPerfRecord), not on this record.
    # CEP:WHY: design.md section 79.5 defines the goal as a declared target-specific objective whose regression limits are declared policy data fixed before evaluation and binding both directions; this record is that declaration and the Python mirror of the Lean SiGoal structure (name, timeLimit, errLimit), plus the version field the Python side alone carries for the ledger's provenance (the Lean model needs no version because the goal is a parameter, not stored state).
    # CEP:STATUS: complete
    # CEP:FAILURE: none as a record; goal_advance validates the limits before consulting them.
    # CEP:ASSUMES: the limits are finite positive floats; the declared campaign record carries both limits at one.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_si_goal.py.
    # CEP:SECURITY: no untrusted input.
    """The campaign goal: name, version, and the two regression limits."""

    name: str
    version: str
    time_regression_limit: float
    err_regression_limit: float


# CEP:ID: CS-441
# CEP:WHAT: The declared campaign goal of design.md section 79.5 (PRN-SI-GOAL-002, maximum speed and thinking accuracy): the fixed record with both regression limits at one, the no-regression campaign.
# CEP:WHY: design.md section 79.5 declares the campaign's goal record as policy data fixed before evaluation, and the limit values one match the hypotheses of the Lean siGoalAdvanceTrans and siGoalCampaignMonotone theorems (the no-regression campaign); returning the record from one constructor keeps the single source of the declaration so the controller, the runner, and the tests all consult the identical goal.
# CEP:STATUS: complete
# CEP:FAILURE: none; fixed data.
# CEP:ASSUMES: the constants of this module.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_si_goal.py (the declared-goal fixture asserts the identity, the version, and both limit values).
# CEP:SECURITY: no untrusted input.
def campaign_goal() -> SiCampaignGoal:
    """The declared campaign goal record (design.md section 79.5)."""
    return SiCampaignGoal(
        name=K_GOAL_NAME,
        version=K_GOAL_VERSION,
        time_regression_limit=K_GOAL_TIME_LIMIT,
        err_regression_limit=K_GOAL_ERR_LIMIT,
    )


# CEP:ID: CS-479
# CEP:ID: CS-479
# CEP:ID: CS-479
# CEP:ID: CS-479
# CEP:ID: CS-479
# CEP:ID: CS-479
# CEP:WHAT: The goal-record guard: the record must be a SiCampaignGoal whose both limits are finite positive numbers (bools rejected), or the caller has not passed a goal record at all.
# CEP:WHY: the predicate must never consult an undeclared or malformed limit (a zero limit would silently demand strict improvement in both components at once, an infinite limit would silently admit unbounded regression, and a NaN limit would make every comparison false), so the guard rejects those records before any comparison runs.
# CEP:STATUS: complete
# CEP:FAILURE: raises TypeError for a non-SiCampaignGoal and ValueError for a non-number, boolean, non-finite, or non-positive limit, naming the offending limit.
# CEP:ASSUMES: the goal record arrived from the controller's caller (the declared record of this module or a test fixture).
# CEP:COST: four checks.
# CEP:EVIDENCE: tests/test_si_goal.py (the goal-guard tests).
# CEP:SECURITY: no untrusted input.
def _validate_goal(goal) -> None:
    if not isinstance(goal, SiCampaignGoal):
        raise TypeError(
            "goal must be a SiCampaignGoal record of prn_core/si/goal.py, got "
            + type(goal).__name__
        )
    for field_name, value in (
        ("time_regression_limit", goal.time_regression_limit),
        ("err_regression_limit", goal.err_regression_limit),
    ):
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            raise ValueError(
                f"the goal's {field_name} must be a real number (bools are"
                f" rejected): {value!r}"
            )
        if not math.isfinite(float(value)):
            raise ValueError(
                f"the goal's {field_name} must be finite: {value!r}"
            )
        if value <= 0.0:
            raise ValueError(
                f"the goal's {field_name} must be positive: {value!r}"
            )


# CEP:ID: CS-442
# CEP:WHAT: The goal-advance predicate, the Python mirror of the Lean siGoalAdvanceB: the candidate strictly improves at least one of the two objective components (execution time or the thinking-accuracy error) while the other component regresses at most to its declared limit times the baseline value.
# CEP:WHY: design.md section 79.5 defines goal advance as strict improvement in one objective component with neither component regressed beyond the declared regression limit, and section 80.5 makes this predicate the strengthening the improvement gate applies in goal mode; the two-disjunct form with the multiplicative bound states the limit exactly once for both directions, exactly as the Lean siGoalAdvance definition does over rationals.
# CEP:STATUS: complete
# CEP:FAILURE: returns False when neither disjunct holds (the candidate strictly improves neither component, or its improvement in one component is purchased by a regression beyond the declared limit in the other); the guard raises on a malformed goal record before any comparison.
# CEP:ASSUMES: the two performance records are the recorded finite-float vectors of the trusted evaluation side; both components are lower-is-better.
# CEP:COST: four comparisons and two float multiplications.
# CEP:EVIDENCE: tests/test_si_goal.py (the speed-advance, accuracy-advance, both-advance, no-advance, and beyond-limit regression cases).
# CEP:SECURITY: no untrusted input.
def goal_advance(base_perf, new_perf, goal: SiCampaignGoal) -> bool:
    """Does the candidate advance the declared goal (Lean siGoalAdvanceB)?"""
    _validate_goal(goal)
    time_strict = new_perf.time < base_perf.time
    err_strict = new_perf.err < base_perf.err
    err_within = new_perf.err <= goal.err_regression_limit * base_perf.err
    time_within = new_perf.time <= goal.time_regression_limit * base_perf.time
    return (time_strict and err_within) or (err_strict and time_within)


# CEP:ID: CS-443
# CEP:WHAT: The factual two-component evidence text of one goal evaluation: the four measured quantities (the baseline and candidate time and error) and the verdict's reason (which component strictly improved and whether the other stayed within its limit).
# CEP:WHY: design.md section 80.5 requires the decision to record the goal, the advance verdict, and the two-component evidence, so a rejection in goal mode is auditable from the record alone; the text is a pure function of the two records and the goal, so equal inputs yield the identical text.
# CEP:STATUS: complete
# CEP:FAILURE: none; a text builder; the goal record is validated first so a malformed record raises before the text is built.
# CEP:ASSUMES: the same records goal_advance evaluated.
# CEP:COST: constant text assembly.
# CEP:EVIDENCE: tests/test_si_goal.py (the evidence-text determinism test).
# CEP:SECURITY: no untrusted input.
def goal_evidence(base_perf, new_perf, goal: SiCampaignGoal) -> str:
    """The factual evidence text of the goal evaluation (design.md 80.5)."""
    _validate_goal(goal)
    time_strict = new_perf.time < base_perf.time
    err_strict = new_perf.err < base_perf.err
    err_within = new_perf.err <= goal.err_regression_limit * base_perf.err
    time_within = new_perf.time <= goal.time_regression_limit * base_perf.time
    parts = [
        f"baseline time {base_perf.time}, candidate time {new_perf.time}",
        f"baseline thinking-accuracy error {base_perf.err}, candidate"
        f" thinking-accuracy error {new_perf.err}",
        f"time regression limit {goal.time_regression_limit} times baseline,"
        f" error regression limit {goal.err_regression_limit} times baseline",
    ]
    if time_strict and err_within:
        parts.append("goal advanced: execution time strictly improved")
    elif err_strict and time_within:
        parts.append("goal advanced: thinking-accuracy error strictly improved")
    else:
        parts.append("goal not advanced: neither objective component")
    return "; ".join(parts)
