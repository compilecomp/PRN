# CEP:FILE: tests/test_si_goal.py
# CEP:WHAT: Tests of the campaign-goal module and the goal mode of the acceptance controller of design.md Part XX (sections 79.5, 80.5, and 84.3): the declared goal identity of PRN-SI-GOAL-002 (version 0.1, both regression limits at one, the frozen record); the goal-advance truth table (the speed-only, accuracy-only, both-strict, and neither rows, the two beyond-limit regression rows, and the weak-bound equality rows); the multiplicative ten-percent limit semantics at and beyond the exact float bound in both directions; the guard behavior (TypeError for a non-record and ValueError for zero, negative, NaN, infinite, and boolean limits, identically from both goal functions); the evidence text's determinism and component naming; the goal-mode acceptance recording the goal, the advance verdict, and the two-component evidence with the goal check inside the improvement gate's evidence; the strengthening theorem's Python mirror (a capability-only candidate accepted without the goal and rejected under it, at both the decide and the gate level); the no-compensation witness under the goal (an invalid obligation rejecting a goal-advancing all-zeros improvement, the Lean siGoalRejectWitness mirror); the not-applicable exclusion rule preserved under the goal mode; the backward-compatible default goal fields of the no-goal decision; the decision payload round trip with the legacy no-goal-key defaults; the goal mode's purity; and the two-component objective's indifference to memory, work, and scalability.
# CEP:WHY: design.md section 84.3 requires the goal mode of the acceptance controller to be tested like every other mode, section 79.5 declares the campaign goal whose predicate these tests pin to the Python mirror of the Lean siGoalAdvance definition of formal/PrnCore/SI/Goal.lean, and section 80.5 states the strengthening and the no-compensation-under-the-goal guarantees whose Python mirrors are exactly the accepted-under-goal, strengthened-gate, and invalid-obligation-witness cases; the fixtures are fixed module-level data and the boundary constants are the predicate's own float products, so the suite is deterministic by construction (standard.md chapter 28.3: no clock, no random source, no instance state).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any identity, truth-table, limit-semantics, guard, evidence, goal-mode-acceptance, strengthening, no-compensation, not-applicable, backward-compatibility, serialization-round-trip, purity, or unconsulted-component assertion failing.
# CEP:ASSUMES: the module-level fixtures (the declared goal record, the performance pairs over the shared filler, the malformed-goal records, and the two goal-mode gate fixtures); the at-boundary constants are computed from the limit and the baseline values so the boundary rows sit exactly on the predicate's own float product.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input; the goal record is repository-declared policy data, never agent-supplied.

"""Campaign-goal tests: the record, the advance predicate, the goal mode."""

import dataclasses

import pytest

from prn_core.si.acceptance import decide
from prn_core.si.acceptance import evaluate_gates
from prn_core.si.goal import K_GOAL_ERR_LIMIT
from prn_core.si.goal import K_GOAL_NAME
from prn_core.si.goal import K_GOAL_TIME_LIMIT
from prn_core.si.goal import K_GOAL_VERSION
from prn_core.si.goal import SiCampaignGoal
from prn_core.si.goal import campaign_goal
from prn_core.si.goal import goal_advance
from prn_core.si.goal import goal_evidence
from prn_core.si.records import K_CHECK_CE
from prn_core.si.records import K_CHECK_CI
from prn_core.si.records import K_CHECK_CL
from prn_core.si.records import K_CHECK_CM
from prn_core.si.records import K_CHECK_CN
from prn_core.si.records import K_CHECK_I
from prn_core.si.records import K_IMPROVEMENT_CAPABILITY
from prn_core.si.records import K_IMPROVEMENT_COMPUTATIONAL
from prn_core.si.records import K_IMPROVEMENT_NUMERICAL
from prn_core.si.records import K_STATUS_INVALID
from prn_core.si.records import K_STATUS_PROVEN
from prn_core.si.records import SiGateInputs
from prn_core.si.records import SiObligationRecord
from prn_core.si.records import SiPerfRecord
from prn_core.si.records import _decision_from_payload
from prn_core.si.records import _decision_payload

# The five correctness checks the goal never touches (design.md section 80.5:
# the goal strengthens the improvement gate alone).
K_CORRECTNESS_CHECKS: tuple = (
    K_CHECK_CM,
    K_CHECK_CL,
    K_CHECK_CI,
    K_CHECK_CN,
    K_CHECK_CE,
)

# The evidence phrase naming a strictly improved execution time.
K_TEXT_TIME_STRICT: str = "execution time strictly improved"

# The evidence phrase naming a strictly improved thinking-accuracy error.
K_TEXT_ERR_STRICT: str = "thinking-accuracy error strictly improved"

# The evidence phrase naming a goal that did not advance.
K_TEXT_NOT_ADVANCED: str = "goal not advanced"

# The goal-check phrase the improvement gate's evidence carries in goal mode.
K_TEXT_GOAL_CHECK: str = "goal check:"

# The not-applicable justification for the Lean gate under the goal mode.
K_CL_EXCLUSION: str = "the candidate modifies no Lean artifact"

# The name of the test-fixture goals (the guards validate before the name is
# ever consulted).
K_FIXTURE_GOAL_NAME: str = "goal-fixture"

# The three payload keys the goal-directed revision added to the decision
# payload (dropped for the legacy-payload fixture).
K_GOAL_PAYLOAD_KEYS: tuple = ("goal", "goal_advanced", "goal_evidence")

# The baseline execution time of the goal fixtures: one, the unit.
K_BASE_TIME: float = 1.0

# The baseline thinking-accuracy error of the goal fixtures: one half.
K_BASE_ERR: float = 0.5

# A strictly improved execution time: a thirty percent speed gain.
K_SPEED_TIME: float = 0.7

# A strictly improved thinking-accuracy error: one tenth of the baseline.
K_ACCURACY_ERR: float = 0.1

# An error regressed twenty percent, beyond the no-regression limit of one.
K_ERR_REGRESSED: float = 0.6

# A time regressed twenty percent, beyond both the no-regression limit of one
# and the ten-percent bound of the ten-percent goal.
K_TIME_REGRESSED: float = 1.2

# A ten percent declared regression allowance (the fixture goal's limits).
K_TEN_PERCENT: float = 1.1

# A strictly improved execution time under the ten-percent goal.
K_TIME_WITHIN_TEN: float = 0.9

# A strictly improved thinking-accuracy error for the symmetric time-limit case.
K_ERR_GAIN: float = 0.45

# The error exactly at the ten percent bound: the predicate's own float
# product of the limit and the baseline error.
K_ERR_AT_TEN: float = K_TEN_PERCENT * K_BASE_ERR

# An error one hundredth beyond the ten percent bound: blocked.
K_ERR_BEYOND_TEN: float = 0.56

# The time exactly at the ten percent bound: the predicate's own float
# product of the limit and the baseline time.
K_TIME_AT_TEN: float = K_TEN_PERCENT * K_BASE_TIME

# A wildly large value for a performance component the goal never consults.
K_WILD_COMPONENT: float = 999.0

# The filler value for the three performance components the goal predicate
# never consults (memory, work, and scalability).
K_FILLER: float = 1.0

# The disclosed numerical error bound of the goal-mode gate fixtures.
K_ERR_CONTRACT_BOUND: float = 1.0

# A negative regression limit: an undeclarable limit.
K_NEGATIVE_LIMIT: float = -1.0


# CEP:WHAT: The performance-record fixture builder: a SiPerfRecord with the given time and thinking-accuracy error and the shared filler value in the three components the goal predicate never consults.
# CEP:WHY: every truth-table record and gate fixture of this suite varies exactly the two objective components of design.md section 79.5, so the builder fills memory, work, and scalability with one shared filler constant that documents their irrelevance to the goal (the two-component objective, never a five-component score).
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure fixture builder over the module constants.
# CEP:ASSUMES: the filler constant.
# CEP:COST: constant.
# CEP:EVIDENCE: the module-level performance fixtures and the truth-table test of this file.
# CEP:SECURITY: no untrusted input.
def perf_of(time, err):
    """A performance record with the unconsulted components filled.

    The filler documents that the goal reads time and error alone.
    """
    return SiPerfRecord(
        time=time, memory=K_FILLER, work=K_FILLER, err=err, scal=K_FILLER
    )


# The truth-table performance pairs over the shared base record (time at the
# baseline value, error at the baseline value, the filler elsewhere): the base
# record, the speed-only record, the accuracy-only record, the both-strict
# record, the error-regressed record, and the time-regressed record.
K_BASE_PERF: SiPerfRecord = perf_of(K_BASE_TIME, K_BASE_ERR)
K_SPEED_ONLY_PERF: SiPerfRecord = perf_of(K_SPEED_TIME, K_BASE_ERR)
K_ACCURACY_ONLY_PERF: SiPerfRecord = perf_of(K_BASE_TIME, K_ACCURACY_ERR)
K_BOTH_STRICT_PERF: SiPerfRecord = perf_of(K_SPEED_TIME, K_ACCURACY_ERR)
K_ERR_REGRESSED_PERF: SiPerfRecord = perf_of(K_SPEED_TIME, K_ERR_REGRESSED)
K_TIME_REGRESSED_PERF: SiPerfRecord = perf_of(K_TIME_REGRESSED, K_ACCURACY_ERR)

# The all-ones and all-zeros performance vectors of the no-compensation
# witness under the goal (the exact Lean siGoalRejectWitness vectors).
K_ALL_ONES_PERF: SiPerfRecord = SiPerfRecord(
    time=1.0, memory=1.0, work=1.0, err=1.0, scal=1.0
)
K_ALL_ZEROS_PERF: SiPerfRecord = SiPerfRecord(
    time=0.0, memory=0.0, work=0.0, err=0.0, scal=0.0
)

# A plain string standing in for a non-goal argument: TypeError.
K_GOAL_NOT_A_RECORD: str = "not-a-goal-record"

# A goal with a zero time limit: it would silently demand strict improvement
# in both components at once, so the guard rejects it.
K_GOAL_ZERO_TIME_LIMIT: SiCampaignGoal = SiCampaignGoal(
    name=K_FIXTURE_GOAL_NAME,
    version=K_GOAL_VERSION,
    time_regression_limit=0.0,
    err_regression_limit=K_GOAL_ERR_LIMIT,
)

# A goal with a negative time limit: an undeclarable allowance.
K_GOAL_NEGATIVE_TIME_LIMIT: SiCampaignGoal = SiCampaignGoal(
    name=K_FIXTURE_GOAL_NAME,
    version=K_GOAL_VERSION,
    time_regression_limit=K_NEGATIVE_LIMIT,
    err_regression_limit=K_GOAL_ERR_LIMIT,
)

# A goal with a NaN time limit: every comparison would come out false.
K_GOAL_NAN_TIME_LIMIT: SiCampaignGoal = SiCampaignGoal(
    name=K_FIXTURE_GOAL_NAME,
    version=K_GOAL_VERSION,
    time_regression_limit=float("nan"),
    err_regression_limit=K_GOAL_ERR_LIMIT,
)

# A goal with an infinite time limit: it would silently admit unbounded
# regression.
K_GOAL_INF_TIME_LIMIT: SiCampaignGoal = SiCampaignGoal(
    name=K_FIXTURE_GOAL_NAME,
    version=K_GOAL_VERSION,
    time_regression_limit=float("inf"),
    err_regression_limit=K_GOAL_ERR_LIMIT,
)

# A goal with a boolean error limit: a boolean is not a declared number, so
# the guard rejects it even though the value one would read as a limit.
K_GOAL_BOOLEAN_ERR_LIMIT: SiCampaignGoal = SiCampaignGoal(
    name=K_FIXTURE_GOAL_NAME,
    version=K_GOAL_VERSION,
    time_regression_limit=K_GOAL_TIME_LIMIT,
    err_regression_limit=True,
)

# A goal with a zero error limit on the second field: the guard validates
# both limits, not only the first.
K_GOAL_ZERO_ERR_LIMIT: SiCampaignGoal = SiCampaignGoal(
    name=K_FIXTURE_GOAL_NAME,
    version=K_GOAL_VERSION,
    time_regression_limit=K_GOAL_TIME_LIMIT,
    err_regression_limit=0.0,
)

# The goal-mode passing fixture: one proven obligation, a clean Lean gate, an
# allowed trace, an observed error within its bound, one passing test, equal
# capability domains, and the both-strict performance record against the base
# record (a strict improvement in both objective components).
K_GOAL_PASSING_GATES: SiGateInputs = SiGateInputs(
    obligations=[SiObligationRecord(name="ob1", status=K_STATUS_PROVEN)],
    unproven_count=0,
    axiom_count=0,
    allowed_axiom_count=0,
    traces=["trace_a"],
    allowed_traces=["trace_a"],
    err_observed=0.0,
    err_bound=K_ERR_CONTRACT_BOUND,
    test_results=[True],
    perf_base=K_BASE_PERF,
    perf_new=K_BOTH_STRICT_PERF,
    domain_base=["cap_a"],
    domain_new=["cap_a"],
    input_support_base=["support_a"],
    input_support_new=["support_a"],
)

# The no-compensation witness under the goal: one invalid obligation, an
# otherwise perfect gate set, and the all-zeros performance against the
# all-ones baseline (the goal advance holds with both components strictly
# better, yet the failed correctness check rejects: the Python mirror of the
# Lean siGoalRejectWitness).
K_GOAL_REJECT_WITNESS_GATES: SiGateInputs = SiGateInputs(
    obligations=[SiObligationRecord(name="ob1", status=K_STATUS_INVALID)],
    unproven_count=0,
    axiom_count=0,
    allowed_axiom_count=0,
    traces=[],
    allowed_traces=[],
    err_observed=0.0,
    err_bound=K_ERR_CONTRACT_BOUND,
    test_results=[True],
    perf_base=K_ALL_ONES_PERF,
    perf_new=K_ALL_ZEROS_PERF,
    domain_base=[],
    domain_new=[],
    input_support_base=[],
    input_support_new=[],
)


# CEP:ID: CS-471
# CEP:WHAT: The shared guard assertion: both goal functions — goal_advance and goal_evidence — raise the expected exception type when handed the given malformed goal record over the fixed base and speed-only performance pair.
# CEP:WHY: design.md section 79.5 makes the regression limits declared policy data that bind the evaluation, so the predicate must never consult an undeclared or malformed limit; the helper exercises both functions in one call so a malformed record can never pass one function while silently failing the other, and design.md section 84.3 requires guard behavior to be pinned by tests rather than stated only in prose.
# CEP:STATUS: complete
# CEP:FAILURE: either function not raising, or raising a different exception type.
# CEP:ASSUMES: the base and speed-only performance fixtures; the malformed-goal module constants.
# CEP:COST: two guarded calls.
# CEP:EVIDENCE: the guard test of this module.
# CEP:SECURITY: no untrusted input.
def assert_goal_guard_rejects(goal, expected_exception):
    """Both goal functions raise on a malformed goal record.

    The guard fires before any comparison runs.
    """
    with pytest.raises(expected_exception):
        goal_advance(K_BASE_PERF, K_SPEED_ONLY_PERF, goal)
    with pytest.raises(expected_exception):
        goal_evidence(K_BASE_PERF, K_SPEED_ONLY_PERF, goal)


# CEP:ID: CS-472
# CEP:WHAT: The legacy-payload fixture builder: the canonical decision payload of prn_core/si/records.py with the three goal keys removed, the exact shape a writer before the goal-directed revision would have produced.
# CEP:WHY: design.md section 84.1's improvement ledger predates the goal-directed revision, so the decision reconstruction must be tested on payloads written without the goal keys; the helper derives the legacy payload from the canonical builder so the two shapes can never drift apart inside the test.
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure fixture builder over the controller's own payload.
# CEP:ASSUMES: the goal payload keys constant; the payload came from _decision_payload.
# CEP:COST: constant.
# CEP:EVIDENCE: the round-trip test of this module.
# CEP:SECURITY: no untrusted input.
def legacy_decision_payload(decision):
    """The decision payload without the goal keys.

    The legacy shape a pre-goal writer would have stored.
    """
    payload = _decision_payload(decision)
    for key in K_GOAL_PAYLOAD_KEYS:
        del payload[key]
    return payload


# CEP:WHAT: The declared goal identity: the campaign_goal constructor returns the PRN-SI-GOAL-002 record with version 0.1 and both regression limits at one (the no-regression campaign of design.md section 79.5), two constructor calls return equal records, and the SiCampaignGoal dataclass is frozen so field assignment raises FrozenInstanceError.
# CEP:WHY: design.md section 79.5 declares the goal as policy data fixed before evaluation, and section 84.1 places the declared record in prn_core/si/goal.py; pinning the name, the version, both limit values, the constructor determinism, and the frozen-ness keeps the record exactly the declaration the controller, the runner, and the Lean theorems consult (the limit values one match the hypotheses of the Lean siGoalAdvanceTrans and siGoalCampaignMonotone theorems).
# CEP:STATUS: complete
# CEP:FAILURE: a wrong name, version, or limit value; unequal constructor calls; or an assignment succeeding on the frozen record.
# CEP:ASSUMES: the declared constants of prn_core/si/goal.py.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_declared_goal_identity_is_frozen_record():
    """The declared goal record carries the design-declared identity.

    The record is frozen: field assignment raises.
    """
    goal = campaign_goal()
    assert goal.name == "PRN-SI-GOAL-002"
    assert goal.version == "0.1"
    assert goal.time_regression_limit == 1.0
    assert goal.err_regression_limit == 1.0
    assert campaign_goal() == goal
    with pytest.raises(dataclasses.FrozenInstanceError):
        goal.version = "another-version"


# CEP:WHAT: The goal-advance truth table on the declared goal (both limits at one) over the shared base record (time one, error one half): the speed-only advance (time strictly better, error equal) is true, the accuracy-only advance (time equal, error strictly better) is true, the both-strict advance is true, the neither case is false, a speed improvement purchasing a twenty percent error regression is false, and an accuracy improvement purchasing a twenty percent time regression is false; the weak bound is pinned by the equality of the non-advancing components in the two single-component rows.
# CEP:WHY: design.md section 79.5 defines goal advance as strict improvement in at least one objective component with neither component regressed beyond the declared limit, and the Python mirror of the Lean siGoalAdvanceB must answer exactly this table: the two single-component rows sit at the weak bound (the limit comparison is a weak inequality, so the non-advancing component may sit exactly at the baseline value), and the two regression rows prove the limit binds both directions (a speed improvement may not purchase an accuracy regression, and an accuracy improvement may not purchase a speed regression).
# CEP:STATUS: complete
# CEP:FAILURE: any row of the table answering differently, or a single-component row's non-advancing component not sitting exactly at the baseline value.
# CEP:ASSUMES: the declared goal record with both limits at one; the module-level performance pairs.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_goal_advance_truth_table():
    """The truth table of the goal-advance predicate.

    Every row is one advance case of design.md section 79.5.
    """
    goal = campaign_goal()
    # The speed-only row: the time strictly improves and the error sits
    # exactly at the baseline value.
    assert goal_advance(K_BASE_PERF, K_SPEED_ONLY_PERF, goal) is True
    # The accuracy-only row: the error strictly improves and the time sits
    # exactly at the baseline value.
    assert goal_advance(K_BASE_PERF, K_ACCURACY_ONLY_PERF, goal) is True
    # The both-strict row: both components strictly improve.
    assert goal_advance(K_BASE_PERF, K_BOTH_STRICT_PERF, goal) is True
    # The neither row: no component improves.
    assert goal_advance(K_BASE_PERF, K_BASE_PERF, goal) is False
    # A speed improvement may not purchase an error regression beyond the
    # limit of one: twenty percent regressed is rejected.
    assert goal_advance(K_BASE_PERF, K_ERR_REGRESSED_PERF, goal) is False
    # An accuracy improvement may not purchase a time regression beyond the
    # limit of one.
    assert goal_advance(K_BASE_PERF, K_TIME_REGRESSED_PERF, goal) is False
    # The weak bound pinned: the non-advancing component of each
    # single-component row sits exactly at the baseline value, not below it.
    assert K_SPEED_ONLY_PERF.err == K_BASE_PERF.err
    assert K_ACCURACY_ONLY_PERF.time == K_BASE_PERF.time


# CEP:WHAT: The multiplicative limit semantics of a goal with both limits at the ten percent allowance: a speed improvement may purchase an error regression exactly to the bound (the predicate's own float product of the limit and the baseline error) but not one hundredth beyond, and symmetrically an accuracy improvement may purchase a time regression exactly to the bound but not a twenty percent regression beyond it.
# CEP:WHY: design.md section 79.5 states the regression limits compose multiplicatively with the baseline value and bind both directions; computing the boundary constants from the limit and the baseline values makes the at-boundary rows sit exactly on the predicate's own float product, so the weak inequality is pinned at the exact boundary rather than near it, while the beyond-bound rows prove the block is strict in both directions (the Python mirror of the Lean siGoalAdvance limit clause).
# CEP:STATUS: complete
# CEP:FAILURE: an at-boundary regression being rejected (the limit treated as strict), or a beyond-bound regression being admitted.
# CEP:ASSUMES: the ten-percent goal fixture; the computed boundary constants equal the predicate's own float products.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_ten_percent_limit_semantics():
    """The ten percent regression allowance in both directions.

    The boundary sits exactly on the predicate's own float product.
    """
    goal = SiCampaignGoal(
        name=K_FIXTURE_GOAL_NAME,
        version=K_GOAL_VERSION,
        time_regression_limit=K_TEN_PERCENT,
        err_regression_limit=K_TEN_PERCENT,
    )
    # A speed improvement may purchase a ten percent error regression: the
    # error sits exactly at the bound.
    assert (
        goal_advance(K_BASE_PERF, perf_of(K_TIME_WITHIN_TEN, K_ERR_AT_TEN), goal)
        is True
    )
    # An error one hundredth beyond the bound is blocked.
    assert (
        goal_advance(
            K_BASE_PERF, perf_of(K_TIME_WITHIN_TEN, K_ERR_BEYOND_TEN), goal
        )
        is False
    )
    # Symmetrically, an accuracy improvement may purchase a ten percent time
    # regression: the time sits exactly at the bound.
    assert (
        goal_advance(K_BASE_PERF, perf_of(K_TIME_AT_TEN, K_ERR_GAIN), goal)
        is True
    )
    # A twenty percent time regression is beyond the ten percent bound.
    assert (
        goal_advance(K_BASE_PERF, perf_of(K_TIME_REGRESSED, K_ERR_GAIN), goal)
        is False
    )


# CEP:WHAT: The guards of both goal functions: a non-goal argument (a plain string) raises TypeError, and the undeclarable limits raise ValueError — a zero time limit, a negative time limit, a NaN time limit, an infinite time limit, a boolean error limit, and a zero error limit — with goal_evidence rejecting every malformed record exactly as goal_advance does.
# CEP:WHY: design.md section 79.5 makes the limits declared policy data binding the evaluation, so the predicate must never consult an undeclared or malformed limit: a zero limit would silently demand strict improvement in both components at once, a negative limit is not an allowance at all, a NaN limit would make every comparison false, an infinite limit would silently admit unbounded regression, and a boolean is not a declared number; the guard fires before any comparison in both functions, which the helper pins in one call per malformed record.
# CEP:STATUS: complete
# CEP:FAILURE: either function not raising on any malformed record, or raising the wrong exception type.
# CEP:ASSUMES: the malformed-goal module constants; the guard helper.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_goal_guards_reject_malformed_goal_records():
    """The guards of both goal functions reject malformed records.

    TypeError for a non-record, ValueError for undeclarable limits.
    """
    assert_goal_guard_rejects(K_GOAL_NOT_A_RECORD, TypeError)
    assert_goal_guard_rejects(K_GOAL_ZERO_TIME_LIMIT, ValueError)
    assert_goal_guard_rejects(K_GOAL_NEGATIVE_TIME_LIMIT, ValueError)
    assert_goal_guard_rejects(K_GOAL_NAN_TIME_LIMIT, ValueError)
    assert_goal_guard_rejects(K_GOAL_INF_TIME_LIMIT, ValueError)
    assert_goal_guard_rejects(K_GOAL_BOOLEAN_ERR_LIMIT, ValueError)
    assert_goal_guard_rejects(K_GOAL_ZERO_ERR_LIMIT, ValueError)


# CEP:WHAT: The goal-evidence text is a pure function of its inputs (two calls over equal records give the identical text), the advancing speed-only text names the execution time component, the advancing accuracy-only text names the thinking-accuracy error component, and the non-advancing pair names the goal as not advanced.
# CEP:WHY: design.md section 80.5 requires the decision to record the two-component evidence so a goal-mode rejection is auditable from the record alone, and section 84.1 places the evidence text in the goal module; determinism (equal inputs give the identical text) and component naming (the advancing component named, the non-advance named) are the content contract of that text, and the speed-only and non-advancing texts differ so the naming is not vacuous.
# CEP:STATUS: complete
# CEP:FAILURE: an unstable text, a missing component name, or the advancing and non-advancing texts coming out identical.
# CEP:ASSUMES: the module-level performance pairs; the declared goal record.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_goal_evidence_deterministic_and_names_components():
    """The evidence text is deterministic and names the deciding component.

    Equal inputs give the identical text.
    """
    goal = campaign_goal()
    first = goal_evidence(K_BASE_PERF, K_SPEED_ONLY_PERF, goal)
    second = goal_evidence(K_BASE_PERF, K_SPEED_ONLY_PERF, goal)
    assert first == second
    assert K_TEXT_TIME_STRICT in first
    accuracy_text = goal_evidence(K_BASE_PERF, K_ACCURACY_ONLY_PERF, goal)
    assert K_TEXT_ERR_STRICT in accuracy_text
    no_advance_text = goal_evidence(K_BASE_PERF, K_BASE_PERF, goal)
    assert K_TEXT_NOT_ADVANCED in no_advance_text
    assert first != no_advance_text


# CEP:WHAT: The goal-mode acceptance of the passing fixture: the verdict is accepted under the declared goal, the decision records the goal name, the advance verdict true, and the non-empty two-component evidence equal to the goal module's own evidence text over the same records, the improvement gate passes and its evidence carries the goal check text, and the same gates are accepted without the goal too.
# CEP:WHY: design.md section 80.5 strengthens the improvement gate with the goal advance while leaving every other check untouched, and acceptance under the goal implies acceptance without it (the strengthening is never a weakening); the decision's goal fields are the recorded goal verdict of section 80.5 — the goal, the advance verdict, and the two-component evidence — and the improvement gate's evidence text is where the goal check is recorded, which this test pins together with the no-goal acceptance of the same gates.
# CEP:STATUS: complete
# CEP:FAILURE: a rejected verdict, a wrong or empty goal field, an evidence text differing from the goal module's own, a missing goal check in the gate's evidence, or the no-goal decision of the same gates being rejected.
# CEP:ASSUMES: the goal-mode passing fixture; the declared goal record.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_goal_mode_acceptance_records_goal_fields():
    """Goal-mode acceptance records the goal, verdict, and evidence.

    The improvement gate's evidence carries the goal check.
    """
    decision = decide(K_GOAL_PASSING_GATES, goal=campaign_goal())
    assert decision.accepted is True
    assert decision.goal == K_GOAL_NAME
    assert decision.goal_advanced is True
    assert decision.goal_evidence != ""
    assert decision.goal_evidence == goal_evidence(
        K_GOAL_PASSING_GATES.perf_base, K_GOAL_PASSING_GATES.perf_new, campaign_goal()
    )
    by_check = {result.check: result for result in decision.checks}
    assert by_check[K_CHECK_I].passed is True
    assert K_TEXT_GOAL_CHECK in by_check[K_CHECK_I].evidence
    # The strengthening never weakens: the same gates are accepted without
    # the goal too (acceptance under the goal implies acceptance without it).
    assert decide(K_GOAL_PASSING_GATES).accepted is True


# CEP:WHAT: The strengthening theorem's Python mirror: a capability-only candidate (equal performance vectors, the capability domain grown) is accepted without the goal and rejected under it, the rejection flips exactly the improvement gate (every other check passes), the failing gate's evidence names the goal as not advanced, the reason text names the failing check, and the gate-level evaluation shows the same flip on the improvement gate alone.
# CEP:WHY: design.md section 80.5 states the goal mode is a strengthening, never a weakening: the improvement gate additionally requires the goal advance, so a candidate whose improvement kind holds (capability expansion, kind A of section 79.3) but that advances neither objective component is rejected under the goal and accepted without it — exactly the separation the Lean siGoalAcceptImpliesAccept theorem's strengthening direction states, mirrored at both the decide level and the evaluate_gates level so the strengthening is pinned on the gate and on the decision.
# CEP:STATUS: complete
# CEP:FAILURE: the no-goal decision being rejected, the goal-mode decision being accepted, any correctness check flipping with the goal, a missing non-advance naming in the gate evidence, or the gate-level values differing from the decision-level ones.
# CEP:ASSUMES: the passing fixture with the candidate performance equalized and the capability domain grown.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test; the Lean counterpart is the goal-mode strengthening theorem of formal/PrnCore/SI/Goal.lean.
# CEP:SECURITY: no untrusted input.
def test_goal_mode_strengthened_gate_rejects_capability_only():
    """The goal mode strengthens the improvement gate and nothing else.

    The same gates accept without the goal and reject under it.
    """
    capability_gates = dataclasses.replace(
        K_GOAL_PASSING_GATES,
        perf_new=K_BASE_PERF,
        domain_new=["cap_a", "cap_b"],
    )
    without_goal = decide(capability_gates)
    assert without_goal.accepted is True
    assert without_goal.improvement_kinds == [K_IMPROVEMENT_CAPABILITY]
    under_goal = decide(capability_gates, goal=campaign_goal())
    assert under_goal.accepted is False
    assert under_goal.goal_advanced is False
    by_check = {result.check: result for result in under_goal.checks}
    improvement = by_check[K_CHECK_I]
    assert improvement.passed is False
    assert K_TEXT_NOT_ADVANCED in improvement.evidence
    assert under_goal.reasons[0].startswith("check i failed:")
    assert len(under_goal.reasons) == 1
    # Every other check is untouched by the goal: the strengthening flips
    # exactly the improvement gate.
    for check in K_CORRECTNESS_CHECKS:
        assert by_check[check].passed is True
    # The gate-level mirror: the same strengthening at the evaluate_gates
    # level, on the improvement gate alone.
    plain = {result.check: result for result in evaluate_gates(capability_gates)}
    assert plain[K_CHECK_I].passed is True
    goaled = {
        result.check: result
        for result in evaluate_gates(capability_gates, goal=campaign_goal())
    }
    assert goaled[K_CHECK_I].passed is False
    for check in K_CORRECTNESS_CHECKS:
        assert goaled[check].passed is True


# CEP:WHAT: The no-compensation witness under the goal: one invalid obligation, an otherwise perfect gate set, and the all-zeros performance against the all-ones baseline — a goal advance with both objective components strictly better — is rejected through the Cm check alone, with the goal advance still recorded true on the decision and the computational and numerical improvement kinds still reported.
# CEP:WHY: design.md sections 80.3 and 80.5 keep the no-compensation rule under the goal: a goal-advancing candidate that fails any correctness check is rejected exactly as before, regardless of any weighted score of the two components — the Python mirror of the Lean siGoalRejectWitness; the improvement kinds remain reported because reporting is evidence, never compensation, and the reason text names the invalid obligation so the rejection is auditable from the record.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted verdict, a passing Cm, any other check failing, a missing goal-advance verdict, a wrong kind list, or a reason text that does not name the invalid obligation.
# CEP:ASSUMES: the witness fixture mirrors the Lean siGoalRejectWitness field-for-field; the declared goal record.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test; the Lean counterpart is siGoalRejectWitness in formal/PrnCore/SI/Goal.lean.
# CEP:SECURITY: no untrusted input.
def test_no_compensation_under_goal_rejects_witness():
    """The no-compensation witness under the goal is rejected.

    The goal advance cannot purchase a failed correctness check.
    """
    assert goal_advance(K_ALL_ONES_PERF, K_ALL_ZEROS_PERF, campaign_goal()) is True
    decision = decide(K_GOAL_REJECT_WITNESS_GATES, goal=campaign_goal())
    assert decision.goal_advanced is True
    assert decision.accepted is False
    by_check = {result.check: result for result in decision.checks}
    assert by_check[K_CHECK_CM].passed is False
    for check in (K_CHECK_CL, K_CHECK_CI, K_CHECK_CN, K_CHECK_CE, K_CHECK_I):
        assert by_check[check].passed is True
    assert decision.improvement_kinds == [
        K_IMPROVEMENT_COMPUTATIONAL,
        K_IMPROVEMENT_NUMERICAL,
    ]
    assert decision.reasons == [
        "check cm failed: obligation 'ob1' has the non-satisfying status 'invalid'"
    ]


# CEP:WHAT: The goal mode does not disturb the not-applicable exclusion rule: the passing fixture with the Lean gate excluded under a real justification is still accepted under the declared goal, the exclusion is recorded with the caller's justification text on the excluded check, and the goal fields are still recorded on the decision.
# CEP:WHY: design.md section 80.5 states every correctness check is untouched by the goal and section 80.1 requires a non-applying check to be recorded as not applicable with a justification instead of being silently skipped; the two mechanisms compose — the goal strengthens only the improvement gate, and the justified exclusion applies exactly as without the goal, which the accepted verdict under both mechanisms pins.
# CEP:STATUS: complete
# CEP:FAILURE: a rejected verdict under the exclusion, a missing justification on the excluded check, the exclusion leaking onto another check, or the goal fields missing from the decision.
# CEP:ASSUMES: the goal-mode passing fixture; the Lean-gate exclusion justification.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_goal_mode_respects_not_applicable_exclusion():
    """The goal mode preserves the not-applicable exclusion rule.

    A justified Lean-gate exclusion still accepts under the goal.
    """
    decision = decide(
        K_GOAL_PASSING_GATES,
        not_applicable={K_CHECK_CL: K_CL_EXCLUSION},
        goal=campaign_goal(),
    )
    assert decision.accepted is True
    assert decision.reasons == []
    by_check = {result.check: result for result in decision.checks}
    excluded = by_check[K_CHECK_CL]
    assert excluded.not_applicable is True
    assert excluded.justification == K_CL_EXCLUSION
    for check in (K_CHECK_CM, K_CHECK_CI, K_CHECK_CN, K_CHECK_CE, K_CHECK_I):
        assert by_check[check].not_applicable is False
    assert decision.goal == K_GOAL_NAME
    assert decision.goal_advanced is True


# CEP:WHAT: The no-goal decision carries the default goal fields: an empty goal name, a false advance verdict, and an empty evidence text, with the verdict accepted exactly as the section 80.1 predicate decides it.
# CEP:WHY: design.md section 80.5's closing paragraph: when no goal is declared, the controller evaluates exactly the section 80.1 predicate and nothing changes — the goal fields default on the record so every pre-goal consumer of the decision shape keeps working, which is the backward-compatibility contract of the record's goal-directed revision.
# CEP:STATUS: complete
# CEP:FAILURE: a non-default goal field on a no-goal decision, or a changed verdict.
# CEP:ASSUMES: the goal-mode passing fixture evaluated without a goal.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_without_goal_decision_carries_default_goal_fields():
    """The no-goal decision carries the default goal fields.

    The goal mode is opt-in and nothing changes without it.
    """
    decision = decide(K_GOAL_PASSING_GATES)
    assert decision.accepted is True
    assert decision.goal == ""
    assert decision.goal_advanced is False
    assert decision.goal_evidence == ""


# CEP:WHAT: The decision payload round trip: the canonical payload of a goal-mode decision carries the goal name, the payload reconstructs an equal decision through _decision_from_payload, and a legacy payload (the canonical payload without the three goal keys) reconstructs with the defaults — an empty goal, a false advance verdict, and an empty evidence — while preserving the verdict, the checks, and their goal-mode evidence.
# CEP:WHY: design.md section 84.1 requires the reproducibility record to carry the decision, and the improvement ledger's first cycles predate the goal-directed revision; the reconstruction must keep the recorded goal fields on current payloads and must default them on legacy payloads so a stored record reloads as the decision the controller produced at its own time, which the round trip and the legacy-default pair pin.
# CEP:STATUS: complete
# CEP:FAILURE: a reconstructed decision differing from the original, a legacy payload failing to reconstruct, or a legacy reconstruction carrying non-default goal fields.
# CEP:ASSUMES: the goal-mode decision of the passing fixture; the payload functions of prn_core/si/records.py.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_decision_payload_goal_round_trip_and_legacy_defaults():
    """The payload round trip preserves the goal fields; legacy payloads default.

    A payload without the goal keys reconstructs the pre-goal defaults.
    """
    decision = decide(K_GOAL_PASSING_GATES, goal=campaign_goal())
    payload = _decision_payload(decision)
    assert payload["goal"] == K_GOAL_NAME
    rebuilt = _decision_from_payload(payload)
    assert rebuilt == decision
    legacy_decision = _decision_from_payload(legacy_decision_payload(decision))
    assert legacy_decision.goal == ""
    assert legacy_decision.goal_advanced is False
    assert legacy_decision.goal_evidence == ""
    assert legacy_decision.accepted is True
    assert legacy_decision.checks == decision.checks


# CEP:WHAT: The goal mode is a pure function of its inputs: two decide calls over the identical gate inputs and the declared goal return equal decisions — the dataclass equality carrying through the list fields — with equal canonical payloads, for an accepted decision and for the rejected no-compensation witness decision.
# CEP:WHY: design.md section 80.4's independence requires the decision to be a function of the gate inputs, the exclusion mapping, and the declared goal alone — no clock, no random source, no instance state; the payload equality pins the serialized form of that purity as well, and the rejected-decision pair proves purity holds for the failure path exactly as for the acceptance path.
# CEP:STATUS: complete
# CEP:FAILURE: any pair of identical calls returning unequal decisions or unequal payloads.
# CEP:ASSUMES: the two goal-mode gate fixtures; fresh but equal goal records from campaign_goal on every call.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_goal_mode_decide_is_pure():
    """Two identical goal-mode decide calls return equal decisions.

    Purity includes the payload equality, accepted or rejected.
    """
    first = decide(K_GOAL_PASSING_GATES, goal=campaign_goal())
    second = decide(K_GOAL_PASSING_GATES, goal=campaign_goal())
    assert first == second
    assert _decision_payload(first) == _decision_payload(second)
    rejected_first = decide(K_GOAL_REJECT_WITNESS_GATES, goal=campaign_goal())
    rejected_second = decide(K_GOAL_REJECT_WITNESS_GATES, goal=campaign_goal())
    assert rejected_first == rejected_second
    assert (
        _decision_payload(rejected_first) == _decision_payload(rejected_second)
    )


# CEP:WHAT: The two-component objective never consults memory, work, or scalability: two performance pairs identical in time and error but wildly different in the other three components give the same advance verdict (true, from the strict time improvement with the error at the baseline value) and the identical evidence text.
# CEP:WHY: design.md section 79.5 defines the goal as the pair of execution time and thinking-accuracy error, never a scalar and never a five-component score, and section 80.5 evaluates the goal-advance predicate over the two recorded performance components alone; the predicate reads exactly the two components by construction, and this test pins that wildly different memory, work, and scalability values cannot move the goal verdict or its evidence — the two-component analysis no weighted score can substitute for.
# CEP:STATUS: complete
# CEP:FAILURE: the two pairs answering differently on the advance verdict, or their evidence texts differing.
# CEP:ASSUMES: the wild-component constant; both pairs share the base time, the baseline error, and the strictly improved time.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_goal_outputs_ignore_memory_work_scal():
    """The two-component objective ignores memory, work, and scalability.

    Wildly different unconsulted components leave verdict and text equal.
    """
    goal = campaign_goal()
    wild_base = SiPerfRecord(
        time=K_BASE_TIME,
        memory=K_WILD_COMPONENT,
        work=K_WILD_COMPONENT,
        err=K_BASE_ERR,
        scal=K_WILD_COMPONENT,
    )
    wild_new = SiPerfRecord(
        time=K_SPEED_TIME,
        memory=0.0,
        work=0.0,
        err=K_BASE_ERR,
        scal=0.0,
    )
    calm_base = SiPerfRecord(
        time=K_BASE_TIME,
        memory=0.0,
        work=0.0,
        err=K_BASE_ERR,
        scal=0.0,
    )
    calm_new = SiPerfRecord(
        time=K_SPEED_TIME,
        memory=K_WILD_COMPONENT,
        work=K_WILD_COMPONENT,
        err=K_BASE_ERR,
        scal=K_WILD_COMPONENT,
    )
    assert goal_advance(wild_base, wild_new, goal) is True
    assert goal_advance(calm_base, calm_new, goal) is True
    assert goal_evidence(wild_base, wild_new, goal) == goal_evidence(
        calm_base, calm_new, goal
    )
