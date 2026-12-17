# CEP:FILE: si_agent/tests/test_reuse_runner.py
# CEP:WHAT: Tests of the third goal-directed PRN-SI improvement cycle (si-cycle-003, design.md sections 84.4 and 84.8): the ledger-path guard of the reuse runner, the prove stage's five obligation records (the two Lean reuse identities as proven, the two bounded report equivalences as proven, and the conditional full-domain bitwise claim), the analyze stage's structural enumeration limitation report, the select stage's goal-mode ranking picking the bank's SI-H-0003 entry, the gate-input assembly with the goal-mode acceptance decision (accepted, goal advanced, the computational improvement kind), the goal-mode rejection when neither objective component improves, the full reduced cycle with promotion off leaving the authoritative module byte-identical, the real differential battery's exact-equality report on a reduced case set, the promoted run_correction_loop's bitwise identity with the candidate's baseline snapshot, the anchored promotion mechanics on a reconstructed pre-cycle copy of the authoritative module (the idempotent detection, the byte-for-byte round-trip identity with the committed promoted module, and the integrate stage's already_authoritative verdict without writing), the stage-failure path appending one failed record without touching the authoritative tree, and the exp05 verification mode passing end to end on the committed post-promotion state with the reduced evidence.
# CEP:WHY: design.md section 84.3 requires the acceptance path, the bypass-freedom, and the evidence assembly to be tested per CI run; the reduced-battery monkeypatch is the declared speed technique of the runner tests (substituting the candidate artifact's two evidence generators while leaving every other stage untouched), while the battery exactness and the promoted-module identity tests consume the real artifacts on reduced case sets so the exact-equality claim itself is CI evidence.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: wrong records, statuses, verdicts, counts, a mutated authoritative module, or a nonzero experiment exit code fails.
# CEP:ASSUMES: run from the repository root with the test dependencies installed; the promoted state of prn_core/diagnostics/correction.py is committed (the anchored promotion test reconstructs the pre-cycle layout by inverting the declared replacements).
# CEP:COST: the select-stage test runs one corpus build and one training run; the battery and promoted-identity tests run the reduced real case sets; the rest is constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary files only; the authoritative module is read only.

"""Tests of the third goal-directed improvement cycle (design.md 84.8)."""

import pathlib

import pytest

from experiments import exp05_self_improvement_reuse as exp05
from prn_core.diagnostics.correction import run_correction_loop
from prn_core.si.goal import K_GOAL_NAME
from prn_core.si.goal import campaign_goal
from prn_core.si.records import K_STATUS_CONDITIONAL
from prn_core.si.records import K_STATUS_PROVEN
from prn_core.si.records import SiImprovementLedger
from si_agent import reuse_runner
from si_agent.candidates import correction_reuse_candidate as candidate_module

# The reduced battery's case counts and structural counts.
K_REDUCED_EXHAUSTIVE_CASES: int = 3
K_REDUCED_MODERATE_CASES: int = 2
K_REDUCED_BASELINE_ENUMERATIONS: int = 8
K_REDUCED_CANDIDATE_GATHERS: int = 18

# The reduced battery's error measurement: the exact zero of the reuse.
K_REDUCED_MAX_DIFFERENCE: float = 0.0

# The promoted-identity test's graph shapes: the three-variable binary chain
# (the third declared shape) and the mixed four-variable graph (the fifth).
K_IDENTITY_DOMAINS: tuple = ((2, 2, 2), (2, 3, 2, 3))

# The neutral uniform potential of the resolver test's fixture tables.
K_RESOLVER_POTENTIAL: float = 0.5

# The binary domain size of the resolver test's fixtures.
K_RESOLVER_DOMAIN: int = 2

# The unused variable marker of the resolver test's added-factor candidate.
K_RESOLVER_NO_VARIABLE: int = -1

# The first unary factor's position in the resolver test's base list.
K_RESOLVER_UNARY_POSITION: int = 1

# The alternative candidate's unary variable of the resolver test.
K_RESOLVER_ALTERNATIVE_VARIABLE: int = 1

# The unknown-kind marker string of the resolver test's third candidate.
K_RESOLVER_UNKNOWN_KIND: str = "unknown_kind"

# The reduced timing fixture's medians: the candidate strictly faster than
# the baseline on every row (the goal's speed component).
K_REDUCED_V3_C16_BASELINE_MS: float = 200.0
K_REDUCED_V3_C16_CANDIDATE_MS: float = 80.0
K_REDUCED_V3_C48_BASELINE_MS: float = 640.0
K_REDUCED_V3_C48_CANDIDATE_MS: float = 240.0
K_REDUCED_V4_C32_BASELINE_MS: float = 1000.0
K_REDUCED_V4_C32_CANDIDATE_MS: float = 540.0

# The reduced differential battery fixture: the real battery's six keys with
# small deterministic values (zero report mismatches, the exact zero report
# difference, and the structural enumeration counts of the reduced set).
K_REDUCED_BATTERY: dict = {
    "exhaustive_cases": K_REDUCED_EXHAUSTIVE_CASES,
    "moderate_cases": K_REDUCED_MODERATE_CASES,
    "report_mismatches": 0,
    "max_report_field_difference": K_REDUCED_MAX_DIFFERENCE,
    "baseline_enumerations": K_REDUCED_BASELINE_ENUMERATIONS,
    "candidate_gathers": K_REDUCED_CANDIDATE_GATHERS,
}

# The reduced timing fixture: the real comparison's three rows with the
# medians above and the ratios computed from them.
K_REDUCED_TIMING: dict = {
    "v3_c16": {
        "baseline_median_ms": K_REDUCED_V3_C16_BASELINE_MS,
        "candidate_median_ms": K_REDUCED_V3_C16_CANDIDATE_MS,
        "ratio": K_REDUCED_V3_C16_BASELINE_MS / K_REDUCED_V3_C16_CANDIDATE_MS,
    },
    "v3_c48": {
        "baseline_median_ms": K_REDUCED_V3_C48_BASELINE_MS,
        "candidate_median_ms": K_REDUCED_V3_C48_CANDIDATE_MS,
        "ratio": K_REDUCED_V3_C48_BASELINE_MS / K_REDUCED_V3_C48_CANDIDATE_MS,
    },
    reuse_runner.K_PRIMARY_TIMING_KEY: {
        "baseline_median_ms": K_REDUCED_V4_C32_BASELINE_MS,
        "candidate_median_ms": K_REDUCED_V4_C32_CANDIDATE_MS,
        "ratio": K_REDUCED_V4_C32_BASELINE_MS / K_REDUCED_V4_C32_CANDIDATE_MS,
    },
}


# CEP:WHAT: The reduced evidence bundle: fresh copies of the battery and timing fixtures plus a passing regression verdict.
# CEP:WHY: the gate-input assembly and goal-mode tests consume exactly the evidence shape the evaluate stage returns; fresh copies keep the shared module-level fixtures immutable across tests.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure fixture assembly.
# CEP:ASSUMES: the fixture constants above.
# CEP:COST: constant.
# CEP:EVIDENCE: the tests that consume the bundle.
# CEP:SECURITY: no untrusted input.
def _reduced_evidence() -> dict:
    return {
        "battery": dict(K_REDUCED_BATTERY),
        "timing": {key: dict(row) for key, row in K_REDUCED_TIMING.items()},
        "regression_passed": True,
    }


# CEP:WHAT: Installs the reduced evidence onto the candidate artifact (the reduced battery and the reduced timing comparison) so a full cycle runs in seconds instead of the real battery's cost.
# CEP:WHY: design.md section 84.3's bypass-freedom and goal-mode evidence must be testable per CI run; the reduced-battery monkeypatch is the declared speed technique of the runner tests, substituting the candidate artifact's two evidence generators while leaving every other stage (the real select, prove, compare, decide, integrate, and record) untouched.
# CEP:STATUS: complete
# CEP:FAILURE: none; monkeypatch reverts after the test.
# CEP:ASSUMES: the reuse runner's candidate module reference is the same module object the patch mutates.
# CEP:COST: constant.
# CEP:EVIDENCE: the full-cycle tests below.
# CEP:SECURITY: no untrusted input; nothing on disk is modified.
def _install_reduced_evidence(monkeypatch) -> None:
    monkeypatch.setattr(
        reuse_runner.candidate,
        "differential_battery",
        lambda: dict(K_REDUCED_BATTERY),
    )
    monkeypatch.setattr(
        reuse_runner.candidate,
        "timing_comparison",
        lambda: {key: dict(row) for key, row in K_REDUCED_TIMING.items()},
    )


# The prove stage's expected obligation count (the two Lean reuse
# identities, the two bounded report equivalences, and the conditional
# full-domain bitwise claim).
K_EXPECTED_OBLIGATION_COUNT: int = 5


# CEP:WHAT: The ledger-path guard: run_reuse_cycle refuses a ledger path under the authoritative trees of design.md section 81.2 (prn_core, formal, tests, benchmarks, tools, docs), a path equal to one of the authoritative root specification files, a repository-root escape, and an absolute path resolving inside the forbidden trees, all before any stage runs (an absolute path outside the repository root, the CI temporary ledger pattern, is allowed).
# CEP:WHY: design.md section 81.2 forbids the agent writing the authoritative trees and the authoritative specifications themselves; a mistaken ledger argument must fail loudly instead of clobbering authoritative content; the guard is the first-cycle runner's, reused by the reuse runner.
# CEP:STATUS: complete
# CEP:FAILURE: run_reuse_cycle not raising ValueError for each forbidden case fails the test.
# CEP:ASSUMES: repository-relative and absolute path inputs alike.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_run_reuse_cycle_refuses_forbidden_ledger_paths():
    for forbidden in (
        "prn_core/si/ledger.json",
        "formal/ledger.json",
        "tests/ledger.json",
        "benchmarks/ledger.json",
        "tools/ledger.json",
        "docs/ledger.json",
        "design.md",
        "standard.md",
        "doc standard.md",
        str(pathlib.Path("prn_core/ledger.json").resolve()),
        "../outside_ledger.json",
    ):
        with pytest.raises(ValueError, match="81.2|repository root"):
            reuse_runner.run_reuse_cycle(forbidden)


# CEP:WHAT: The prove stage's obligation records use only the proven and conditional statuses, with exactly five records.
# CEP:WHY: design.md section 80.1 requires mathematical correctness over satisfying obligation statuses, and PRN-SI-001 section 5.2 forbids empirical-only support as proof; the correction-reuse candidate carries the two Lean identities, the two bounded report equivalences, and the conditional full-domain claim.
# CEP:STATUS: complete
# CEP:FAILURE: any empirical, unproven, or invalid status or a wrong count fails.
# CEP:ASSUMES: the reuse runner's prove_obligations.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_prove_obligations_are_proven_or_conditional():
    obligations = reuse_runner.prove_obligations()
    assert len(obligations) == K_EXPECTED_OBLIGATION_COUNT
    for record in obligations:
        assert record.status in (K_STATUS_PROVEN, K_STATUS_CONDITIONAL)


# CEP:WHAT: The analyze stage reports the structural enumeration limitation: the baseline's total full enumerations and the candidate's total single gathers of the moderate set, with the declared work-model constants.
# CEP:WHY: design.md section 84.8 requires the third cycle's limitation to be the per-candidate re-enumeration, and the recorded evidence is the battery's structural counts; the work-model constants are declared data the gate inputs consume.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong subsystem, missing counts, or missing model constants fails.
# CEP:ASSUMES: the battery's structural counts.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_analyze_limitation_reports_the_enumeration_model():
    report = reuse_runner.analyze_limitation(
        K_REDUCED_BASELINE_ENUMERATIONS, K_REDUCED_CANDIDATE_GATHERS
    )
    assert report["subsystem"] == "prn_core.diagnostics"
    assert (
        report["measurements"]["baseline_enumerations"]
        == K_REDUCED_BASELINE_ENUMERATIONS
    )
    assert (
        report["measurements"]["candidate_gathers"]
        == K_REDUCED_CANDIDATE_GATHERS
    )
    assert (
        report["measurements"]["baseline_work_per_candidate_model"]
        == reuse_runner.K_BASELINE_WORK_PER_CANDIDATE
    )
    assert (
        report["measurements"]["candidate_work_per_candidate_model"]
        == reuse_runner.K_CANDIDATE_WORK_PER_CANDIDATE
    )


# CEP:WHAT: The select stage trains the goal-mode corpus and ranks the bank with the top-ranked developed entry SI-H-0003, recording the full ranking.
# CEP:WHY: design.md sections 79.5 and 82.3 require the goal-directed selection to rank under the goal-mode acceptance labels; the developed-candidate filter is the explicit id SI-H-0003, and the recorded ranking keeps the selection auditable.
# CEP:STATUS: complete
# CEP:FAILURE: a selection other than SI-H-0003 or a missing ranking fails.
# CEP:ASSUMES: the goal-mode corpus and the scorer of si_agent.
# CEP:COST: one corpus build and one training run.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_select_hypothesis_picks_the_reuse_candidate():
    selection = reuse_runner.select_hypothesis(campaign_goal())
    assert selection["selected"] == reuse_runner.K_DEVELOPED_HYPOTHESIS_ID
    assert len(selection["ranking"]) > 0


# CEP:WHAT: The gate-input assembly over the reduced evidence and the goal-mode decision: the decision is accepted with the declared goal recorded and advanced, the improvement kinds are exactly the computational kind, the error components are the exact zero of both implementations, and the work model strictly improves.
# CEP:WHY: design.md sections 80.5 and 84.8 make goal mode the strengthening of the improvement gate; the reuse advances the goal through the time component alone (the exact-zero error is unchanged), which is exactly the two-component analysis of section 79.5.
# CEP:STATUS: complete
# CEP:FAILURE: a non-accepted decision, a missing goal field, a non-advance, a wrong kind list, or a non-improving work model fails.
# CEP:ASSUMES: the reduced evidence bundle and the real prove stage.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_gate_inputs_assembly_and_goal_mode_acceptance():
    evidence = _reduced_evidence()
    gate_inputs = reuse_runner.build_cycle_gate_inputs(
        evidence, reuse_runner.prove_obligations()
    )
    assert gate_inputs.err_observed == 0.0
    assert gate_inputs.perf_base.err == gate_inputs.perf_new.err == 0.0
    assert gate_inputs.perf_new.time < gate_inputs.perf_base.time
    assert gate_inputs.perf_new.work < gate_inputs.perf_base.work
    assert gate_inputs.domain_new == gate_inputs.domain_base
    decision = reuse_runner.decide_candidate(gate_inputs)
    assert decision.accepted is True
    assert decision.goal == K_GOAL_NAME
    assert decision.goal_advanced is True
    assert decision.improvement_kinds == ["computational"]


# CEP:WHAT: The goal-mode rejection when neither objective component improves: equal times and equal errors make the goal non-advancing and the decision rejected.
# CEP:WHY: design.md section 80.5 requires the goal advance to be part of the improvement gate; a candidate that improves nothing fails the gate exactly as a candidate without improvement kinds does.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted decision or a goal advance on the no-improvement evidence fails.
# CEP:ASSUMES: the reduced evidence with the primary row's two medians made equal.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_goal_mode_rejects_when_neither_component_improves():
    evidence = _reduced_evidence()
    primary = evidence["timing"][reuse_runner.K_PRIMARY_TIMING_KEY]
    primary["candidate_median_ms"] = primary["baseline_median_ms"]
    gate_inputs = reuse_runner.build_cycle_gate_inputs(
        evidence, reuse_runner.prove_obligations()
    )
    decision = reuse_runner.decide_candidate(gate_inputs)
    assert decision.accepted is False
    assert decision.goal_advanced is False


# CEP:WHAT: The full reduced cycle with promotion off: the record carries the cycle id, the accepted goal-mode decision, and a non-promoting or already-authoritative promotion status, the ledger holds exactly one cycle record with the goal fields, and the authoritative module is byte-identical.
# CEP:WHY: design.md sections 84.4 and 84.8 require the cycle to be recorded in full and the default promotion mode to leave the authoritative tree untouched (the bypass-freedom of section 81.3 exercised through the runner).
# CEP:STATUS: complete
# CEP:FAILURE: a wrong cycle id, a non-accepted decision, a promoting status, a missing ledger record, or any file change on the authoritative module fails.
# CEP:ASSUMES: the reduced evidence installed onto the candidate artifact.
# CEP:COST: one corpus build, one training run, and one ledger write.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: reads the repository's own module only; writes the temporary ledger only.
def test_full_reuse_cycle_with_reduced_battery_promotion_off(tmp_path, monkeypatch):
    module_path = pathlib.Path(reuse_runner.K_CORRECTION_MODULE_PATH)
    before = module_path.read_bytes()
    _install_reduced_evidence(monkeypatch)
    ledger_path = str(tmp_path / "reuse_ledger.json")
    record = reuse_runner.run_reuse_cycle(ledger_path, allow_promotion=False)
    assert record.cycle_id == reuse_runner.K_CYCLE_ID
    assert record.decision.accepted is True
    assert record.decision.goal == K_GOAL_NAME
    assert record.decision.goal_advanced is True
    assert record.promotion in ("not_promoted", "already_authoritative")
    assert module_path.read_bytes() == before
    reloaded = SiImprovementLedger(ledger_path).load()
    assert len(reloaded) == 1
    assert reloaded[0].cycle_id == reuse_runner.K_CYCLE_ID
    assert reloaded[0].decision.goal == K_GOAL_NAME
    assert reloaded[0].decision.goal_advanced is True


# CEP:WHAT: The real differential battery's exact-equality report on a reduced case set: one exhaustive shape (three cycling cases) and one moderate shape (two seeded cases) produce zero report mismatches and the exact zero report-field difference.
# CEP:WHY: the runner tests substitute the battery for speed, so the exact-equality claim itself needs its own CI evidence on the real artifacts: the reduced case set runs the real baseline snapshot and the real candidate implementation on identical inputs and compares the complete reports.
# CEP:STATUS: complete
# CEP:FAILURE: any report mismatch or a nonzero report-field difference fails.
# CEP:ASSUMES: the reduced case limits only, never the comparison rules.
# CEP:COST: five real cases times one baseline and one candidate loop.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_differential_battery_reports_exact_equality():
    battery = candidate_module.differential_battery(
        exhaustive_case_limit=1, moderate_case_limit=1
    )
    assert battery["exhaustive_cases"] > 0
    assert battery["moderate_cases"] > 0
    assert battery["report_mismatches"] == 0
    assert battery["max_report_field_difference"] == 0.0


# CEP:WHAT: The changed-position resolver of the promoted module: an added_factor candidate resolves to the appended position, an alternative_distribution candidate on a unary-bearing variable resolves to that unary's position, and an unknown kind resolves to the no-change marker.
# CEP:WHY: the resolver is the reuse's position bookkeeping (the one fresh gather per candidate depends on it), so the three resolutions are pinned directly against the authoritative module's own constructor behavior.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong position for any of the three kinds fails.
# CEP:ASSUMES: the promoted module's _changed_factor_position and the candidate kind constants.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_changed_factor_position_resolves_the_three_kinds():
    from prn_core.diagnostics.correction import (
        CandidateCorrection,
        K_KIND_ADDED_FACTOR,
        K_KIND_ALTERNATIVE_DISTRIBUTION,
        _changed_factor_position,
    )

    base_factors = [
        ([0], [K_RESOLVER_POTENTIAL] * K_RESOLVER_DOMAIN),
        ([1], [K_RESOLVER_POTENTIAL] * K_RESOLVER_DOMAIN),
        (
            [0, 1],
            [[K_RESOLVER_POTENTIAL] * K_RESOLVER_DOMAIN] * K_RESOLVER_DOMAIN,
        ),
    ]
    added = CandidateCorrection(
        name="a", kind=K_KIND_ADDED_FACTOR, variable=K_RESOLVER_NO_VARIABLE,
        scope=(0, 1),
        table=[
            [K_RESOLVER_POTENTIAL] * K_RESOLVER_DOMAIN
        ] * K_RESOLVER_DOMAIN,
    )
    alternative = CandidateCorrection(
        name="b", kind=K_KIND_ALTERNATIVE_DISTRIBUTION,
        variable=K_RESOLVER_ALTERNATIVE_VARIABLE,
        scope=(), table=[K_RESOLVER_POTENTIAL] * K_RESOLVER_DOMAIN,
    )
    unknown = CandidateCorrection(
        name="c", kind=K_RESOLVER_UNKNOWN_KIND, variable=0,
        scope=(), table=[K_RESOLVER_POTENTIAL] * K_RESOLVER_DOMAIN,
    )
    from prn_core.diagnostics.correction import K_NO_CHANGED_POSITION
    assert _changed_factor_position(base_factors, added) == len(base_factors)
    assert (
        _changed_factor_position(base_factors, alternative)
        == K_RESOLVER_UNARY_POSITION
    )
    assert (
        _changed_factor_position(base_factors, unknown)
        == K_NO_CHANGED_POSITION
    )


# CEP:WHAT: The promoted authoritative run_correction_loop is bitwise identical to the candidate artifact's baseline snapshot on real exhaustive cases of two declared shapes (the pre-cycle semantics the snapshot preserves).
# CEP:WHY: the reuse's correctness claim is the bitwise identity of the promoted loop with the pre-cycle loop; testing the promoted module directly against the frozen snapshot keeps the committed state's claim CI evidence even after future waves change either side.
# CEP:STATUS: complete
# CEP:FAILURE: any report field difference fails.
# CEP:ASSUMES: the promoted state of prn_core/diagnostics/correction.py and the snapshot of the candidate artifact.
# CEP:COST: two loop runs on one exhaustive case.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_promoted_loop_is_bitwise_identical_to_baseline_snapshot():
    for shape_index, domains in enumerate(K_IDENTITY_DOMAINS):
        for case_index, threshold in enumerate(
            candidate_module.K_EXHAUSTIVE_THRESHOLDS
        ):
            _, factors, counts, candidates, _case_threshold = (
                candidate_module._exhaustive_case(
                    domains, shape_index, case_index
                )
            )
            converted = candidate_module._exact_tables_to_arrays(factors)
            baseline = candidate_module.baseline_run_correction_loop(
                domains, converted, counts, candidates, threshold
            )
            promoted = run_correction_loop(
                domains, converted, counts, candidates, threshold
            )
            assert candidate_module._reports_identical(baseline, promoted) is True


# CEP:WHAT: The promotion mechanics on a temporary copy of the authoritative module: the promoted state is inverted with the artifact's declared replacements into the pre-cycle layout, the candidate is not yet applied on the copy, the anchored application installs it, already_applied then reports True (the idempotence the integrate stage consumes), un-promoting and re-applying reproduces the authoritative promoted module byte-for-byte (the round-trip identity), and the integrate stage over the patched copy answers already_authoritative without writing.
# CEP:WHY: design.md section 84.4 requires the promote step to be one exact anchored replacement and repeated runs to verify instead of re-applying; testing on a reconstructed pre-cycle copy keeps the repository non-mutating while the round-trip identity proves the anchors still match the committed promoted state, which is exactly what CI's verification runs exercise.
# CEP:STATUS: complete
# CEP:FAILURE: a promoted block not found exactly once in the authoritative module, a silent non-application, a failed round-trip identity, or a not-yet-applied verdict after application fails.
# CEP:ASSUMES: the temporary copy carries the pre-cycle module layout the candidate artifact's anchors expect.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary files only.
def test_anchored_promotion_on_temporary_module_copy(tmp_path, monkeypatch):
    authoritative = pathlib.Path(reuse_runner.K_CORRECTION_MODULE_PATH)
    module_path = tmp_path / "correction.py"
    # After the wave's application run the authoritative module is the
    # promoted state, so the pre-cycle layout the anchors expect is
    # reconstructed by inverting the artifact's declared replacements: each
    # promoted block becomes its recorded pre-cycle block again (an incorrect
    # reconstruction makes the anchored application below raise, so the test
    # still proves the real anchor contract).
    text = authoritative.read_text(encoding="utf-8")
    for old_text, new_text in candidate_module.K_PROMOTION_REPLACEMENTS:
        if text.count(new_text) != 1:
            raise AssertionError(
                "the promoted authoritative module does not carry the "
                "declared promotion block exactly once"
            )
        text = text.replace(new_text, old_text)
    module_path.write_text(text, encoding="utf-8")
    # The reconstructed pre-cycle layout differs from the promoted
    # authoritative state (the promotion changes real content).
    assert text != authoritative.read_text(encoding="utf-8")
    assert candidate_module.already_applied(module_path) is False
    candidate_module.apply_promotion(module_path)
    assert candidate_module.already_applied(module_path) is True
    # Un-promoting and re-applying the anchored promotion reproduces the
    # authoritative promoted module byte-for-byte (the round-trip identity).
    assert module_path.read_text(encoding="utf-8") == authoritative.read_text(
        encoding="utf-8"
    )
    monkeypatch.setattr(
        reuse_runner, "K_CORRECTION_MODULE_PATH", str(module_path)
    )
    before = module_path.read_bytes()
    assert reuse_runner.integrate_candidate(allowed=False) == "already_authoritative"
    assert module_path.read_bytes() == before


# CEP:WHAT: The stage-failure path: a monkeypatched evaluate stage that raises makes run_reuse_cycle append one failed record (the cycle id, the not-promoted status, and the absent decision) and re-raise, and the authoritative module is still byte-identical.
# CEP:WHY: design.md section 84.4 requires a stage failure to return the cycle to recording without touching the authoritative tree, so the failed cycle is ledger-recorded and the exception propagates to the caller as the gate failure.
# CEP:STATUS: complete
# CEP:FAILURE: a missing ledger record, a promoting status, a present decision, or any file change on the authoritative module fails.
# CEP:ASSUMES: the monkeypatched evaluate stage raises before any evidence exists.
# CEP:COST: constant plus the ledger write.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary ledger only; the authoritative module is read only.
def test_run_reuse_cycle_stage_failure_appends_failed_record(tmp_path, monkeypatch):
    module_path = pathlib.Path(reuse_runner.K_CORRECTION_MODULE_PATH)
    before = module_path.read_bytes()

    def _failing_evaluate():
        raise RuntimeError("the evaluate stage failed for the test")

    monkeypatch.setattr(reuse_runner, "evaluate_candidate", _failing_evaluate)
    ledger_path = str(tmp_path / "failed_ledger.json")
    with pytest.raises(RuntimeError):
        reuse_runner.run_reuse_cycle(ledger_path)
    reloaded = SiImprovementLedger(ledger_path).load()
    assert len(reloaded) == 1
    assert reloaded[0].cycle_id == reuse_runner.K_CYCLE_ID
    assert reloaded[0].promotion == "not_promoted"
    assert reloaded[0].decision is None
    assert module_path.read_bytes() == before


# CEP:WHAT: The experiment's verification mode over the reduced evidence with the candidate marked already applied (the committed post-promotion state CI verifies against): every experiment assertion passes, the exit code is zero, and the authoritative module stays byte-identical.
# CEP:WHY: design.md section 84.8 makes the experiment a CI gate that re-verifies the promoted state idempotently without mutating the tree; the test simulates that committed state (already_applied True, promotion off, reduced battery) and exercises the experiment's full assertion list end to end.
# CEP:STATUS: complete
# CEP:FAILURE: a nonzero exit code or any file change on the authoritative module fails.
# CEP:ASSUMES: the reduced evidence installed onto the candidate artifact and the already-applied simulation of the committed state.
# CEP:COST: one corpus build, one training run, and one regression subprocess.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary ledger only; the authoritative module is read only.
def test_exp05_verification_mode_passes_on_the_committed_state(tmp_path, monkeypatch):
    module_path = pathlib.Path(reuse_runner.K_CORRECTION_MODULE_PATH)
    before = module_path.read_bytes()
    _install_reduced_evidence(monkeypatch)
    monkeypatch.setattr(
        reuse_runner.candidate,
        "already_applied",
        lambda module_path: True,
    )
    ledger_path = str(tmp_path / "exp05_ledger.json")
    assert exp05.run_experiment(ledger_path, allow_promotion=False) == 0
    assert module_path.read_bytes() == before
