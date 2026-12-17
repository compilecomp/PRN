# CEP:FILE: si_agent/tests/test_goal_runner.py
# CEP:WHAT: Tests of the goal-directed self-improvement cycle runner (design.md sections 84.3 and 84.7): the reduced-battery evidence assembly and the goal-mode acceptance on the assembled gate inputs (the declared goal recorded, the advance verdict, all three improvement kinds, the two-component performance vectors, the proper capability-domain inclusion, and the four mandatory test results), the goal-mode rejection of a no-advance variant through the acceptance controller called directly (the strengthening property: the same gate inputs are accepted without the goal and rejected under it), the select stage's goal-directed pick of the developed SI-H-0006 hypothesis from the trained ranking, the prove stage's four obligation records within the satisfying statuses, the analyze stage's underflow limitation report with the per-step work model, the full goal cycle on a reduced battery with promotion off (the declared goal on the decision, the ledger round trip, and the authoritative chain module byte-identical before and after — the bypass-freedom evidence of cycle 002), the anchored promotion mechanics on a temporary module copy with idempotent already_applied detection through the integrate stage, the stage-failure path appending a failed record without touching the authoritative module, and the experiment's verification mode over the reduced evidence simulating the committed post-promotion state.
# CEP:WHY: design.md section 84.3 requires the bypass-freedom property tested in Python (the runner must demonstrably leave the authoritative tree unchanged for a disallowed or failed cycle), section 80.5 requires the goal mode to strengthen the improvement gate (a candidate that advances neither objective component is rejected in goal mode while the identical evidence is accepted without the goal, so the goal never weakens and always binds), and section 84.7 makes the experiment a CI gate whose assertion logic is exercised here over the reduced evidence before the real candidate artifact's full battery runs in CI.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any assertion failing; the promotion tests operate on temporary files only.
# CEP:ASSUMES: the reduced battery and timing fixtures keep the suite fast while preserving every key the runner and the experiment read; the runner modules are importable with the repository root on PYTHONPATH; the candidate artifact's battery, timing, and promotion API is the declared one.
# CEP:COST: the full-cycle tests dominate (one select-stage training run and one regression subprocess each, seconds apiece).
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input; temporary files only.

"""Goal-runner tests: the goal cycle stages and the promotion mechanics (design.md 84.3 and 84.7)."""

import dataclasses
import pathlib

import pytest

from experiments import exp04_self_improvement_goal as exp04
from prn_core.si.acceptance import decide
from prn_core.si.goal import campaign_goal
from prn_core.si.goal import K_GOAL_NAME
from prn_core.si.records import K_STATUS_CONDITIONAL
from prn_core.si.records import K_STATUS_PROVEN
from prn_core.si.records import SiImprovementLedger
from si_agent import goal_runner
from si_agent.candidates import chain_message_candidate as candidate_module

# The reduced battery's case counts (small deterministic fixtures standing in
# place of the real battery's measured counts; the mismatch counts and the
# baseline NaN count carry the accepted-candidate and limitation evidence).
K_REDUCED_EXHAUSTIVE_CASES: int = 16
K_REDUCED_MODERATE_CASES: int = 8
K_REDUCED_EXTREME_CASES: int = 2
K_REDUCED_NAN_VARIABLES: int = 60
K_REDUCED_MAX_ABS_ERROR: float = 0.0000005

# The reduced timing fixture medians: every candidate median strictly below
# its baseline median so the goal's speed component advances on the fixture
# exactly as the real timing grid shows it.
K_REDUCED_D2_BASELINE_MS: float = 4.0
K_REDUCED_D2_CANDIDATE_MS: float = 1.6
K_REDUCED_D4_BASELINE_MS: float = 7.5
K_REDUCED_D4_CANDIDATE_MS: float = 2.5
K_REDUCED_D8_BASELINE_MS: float = 6.0
K_REDUCED_D8_CANDIDATE_MS: float = 2.4
K_REDUCED_D16_BASELINE_MS: float = 5.0
K_REDUCED_D16_CANDIDATE_MS: float = 2.5

# The reduced differential battery fixture: the real battery's seven keys with
# small deterministic values (zero mismatches, a positive NaN count, and an
# extreme error below the runner's declared bound).
K_REDUCED_BATTERY: dict = {
    "exhaustive_cases": K_REDUCED_EXHAUSTIVE_CASES,
    "moderate_cases": K_REDUCED_MODERATE_CASES,
    "extreme_cases": K_REDUCED_EXTREME_CASES,
    "marginal_mismatches": 0,
    "partition_mismatches": 0,
    "baseline_nan_variables": K_REDUCED_NAN_VARIABLES,
    "candidate_max_abs_error_extreme": K_REDUCED_MAX_ABS_ERROR,
}

# The reduced timing fixture: the real comparison's four (domain, chain
# length) rows with the medians above and the ratios computed from them.
K_REDUCED_TIMING: dict = {
    goal_runner.K_PRIMARY_TIMING_KEY: {
        "baseline_median_ms": K_REDUCED_D2_BASELINE_MS,
        "candidate_median_ms": K_REDUCED_D2_CANDIDATE_MS,
        "ratio": K_REDUCED_D2_BASELINE_MS / K_REDUCED_D2_CANDIDATE_MS,
    },
    "d4_n64": {
        "baseline_median_ms": K_REDUCED_D4_BASELINE_MS,
        "candidate_median_ms": K_REDUCED_D4_CANDIDATE_MS,
        "ratio": K_REDUCED_D4_BASELINE_MS / K_REDUCED_D4_CANDIDATE_MS,
    },
    "d8_n32": {
        "baseline_median_ms": K_REDUCED_D8_BASELINE_MS,
        "candidate_median_ms": K_REDUCED_D8_CANDIDATE_MS,
        "ratio": K_REDUCED_D8_BASELINE_MS / K_REDUCED_D8_CANDIDATE_MS,
    },
    "d16_n16": {
        "baseline_median_ms": K_REDUCED_D16_BASELINE_MS,
        "candidate_median_ms": K_REDUCED_D16_CANDIDATE_MS,
        "ratio": K_REDUCED_D16_BASELINE_MS / K_REDUCED_D16_CANDIDATE_MS,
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
# CEP:ASSUMES: the goal runner's candidate module reference is the same module object the patch mutates.
# CEP:COST: constant.
# CEP:EVIDENCE: the full-cycle tests below.
# CEP:SECURITY: no untrusted input; nothing on disk is modified.
def _install_reduced_evidence(monkeypatch) -> None:
    monkeypatch.setattr(
        goal_runner.candidate,
        "differential_battery",
        lambda: dict(K_REDUCED_BATTERY),
    )
    monkeypatch.setattr(
        goal_runner.candidate,
        "timing_comparison",
        lambda: {key: dict(row) for key, row in K_REDUCED_TIMING.items()},
    )


# The prove stage's expected obligation count (the scale-invariance
# obligation, the two bounded equivalences, and the conditional full-domain
# claim).
K_EXPECTED_OBLIGATION_COUNT: int = 4


# CEP:WHAT: The ledger-path guard: run_goal_cycle refuses a ledger path under the authoritative trees of design.md section 81.2 (prn_core, formal, tests, benchmarks, tools, docs), a path equal to one of the authoritative root specification files, a repository-root escape, and an absolute path resolving inside the forbidden trees, all before any stage runs (an absolute path outside the repository root, the CI temporary ledger pattern, is allowed).
# CEP:WHY: design.md section 81.2 forbids the agent writing the authoritative trees and the authoritative specifications themselves; a mistaken ledger argument must fail loudly instead of clobbering authoritative content; the guard is the first-cycle runner's, reused by the goal runner, and the completed cases (the specification files, the absolute path, and the escape) are the goal wave's reviewer findings fixed.
# CEP:STATUS: complete
# CEP:FAILURE: run_goal_cycle not raising ValueError for each forbidden case fails the test.
# CEP:ASSUMES: repository-relative and absolute path inputs alike.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_run_goal_cycle_refuses_forbidden_ledger_paths():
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
            goal_runner.run_goal_cycle(forbidden)


# CEP:WHAT: The prove stage's obligation records use only the proven and conditional statuses, with exactly four records.
# CEP:WHY: design.md section 80.1 requires mathematical correctness over satisfying obligation statuses, and PRN-SI-001 section 5.2 forbids empirical-only support as proof; the goal-directed candidate carries the scale-invariance, the two bounded equivalences, and the conditional full-domain claim.
# CEP:STATUS: complete
# CEP:FAILURE: any empirical, unproven, or invalid status or a wrong count fails.
# CEP:ASSUMES: the goal runner's prove_obligations.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_prove_obligations_are_proven_or_conditional():
    obligations = goal_runner.prove_obligations()
    statuses = {record.status for record in obligations}
    assert statuses <= {K_STATUS_PROVEN, K_STATUS_CONDITIONAL}
    assert len(obligations) == K_EXPECTED_OBLIGATION_COUNT


# CEP:WHAT: The analyze stage reports the inference subsystem, the baseline's NaN count of the extreme chains, and the per-step work model with the candidate strictly below the baseline.
# CEP:WHY: design.md section 84.7 requires the goal-directed cycle's limitation to cover both objective components (the NaN reasoning-accuracy failure and the kernel's speed cost); the test pins the subsystem, the counted evidence, and the structural work ordering.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong subsystem, count, or work ordering fails.
# CEP:ASSUMES: the declared count and work constants.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_analyze_limitation_reports_the_underflow_model():
    limitation = goal_runner.analyze_limitation(K_REDUCED_NAN_VARIABLES)
    assert limitation["subsystem"] == "prn_core.inference"
    measurements = limitation["measurements"]
    assert measurements["extreme_nan_variables"] == K_REDUCED_NAN_VARIABLES
    assert (
        measurements["candidate_work_per_step_model"]
        < measurements["baseline_work_per_step_model"]
    )


# CEP:WHAT: The select stage returns the one goal-directed developed hypothesis from the trained ranking of the real bank over the goal-mode corpus.
# CEP:WHY: design.md sections 82.1 and 82.3 make the learned model the selector under the goal (the corpus labels are the goal-mode acceptance decisions), and only the chain-message hypothesis has a developed candidate; the test pins that the selection lands on it.
# CEP:STATUS: complete
# CEP:FAILURE: a selected undeveloped hypothesis, a wrong developed count, or a selection other than the declared id fails.
# CEP:ASSUMES: the bank, the goal-mode corpus, and the trained scorer of si_agent.
# CEP:COST: one corpus build plus one training run plus one ranking pass.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_select_hypothesis_picks_the_goal_directed_candidate():
    selection = goal_runner.select_hypothesis(campaign_goal())
    assert selection["selected"].startswith("SI-H-")
    developed = [row for row in selection["ranking"] if row["developed"]]
    assert len(developed) == 1
    assert selection["selected"] == developed[0]["hypothesis_id"]
    assert developed[0]["hypothesis_id"] == goal_runner.K_DEVELOPED_HYPOTHESIS_ID


# CEP:WHAT: The compare stage assembles the gate-input record from the reduced evidence (the extreme error inside its bound, the four passing test results, the strict two-component improvements, and the proper capability-domain inclusion) and the decide stage accepts it in goal mode with the declared goal recorded and advanced and all three improvement kinds.
# CEP:WHY: design.md sections 80.1 and 80.5 require the acceptance predicate over exactly the assembled evidence in goal mode, and section 84.3 requires the acceptance path tested end to end.
# CEP:STATUS: complete
# CEP:FAILURE: a non-accepted decision, a missing goal or advance verdict, a missing kind, or a wrong evidence field fails.
# CEP:ASSUMES: the reduced evidence bundle.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-480
# CEP:ID: CS-480
# CEP:ID: CS-480
def test_gate_inputs_assembly_and_goal_mode_acceptance():
    gate_inputs = goal_runner.build_cycle_gate_inputs(
        _reduced_evidence(), goal_runner.prove_obligations()
    )
    assert gate_inputs.err_observed == K_REDUCED_MAX_ABS_ERROR
    assert gate_inputs.err_bound == goal_runner.K_ERROR_BOUND
    assert gate_inputs.test_results == [True, True, True, True]
    assert gate_inputs.traces == gate_inputs.allowed_traces
    assert gate_inputs.perf_new.time < gate_inputs.perf_base.time
    assert gate_inputs.perf_new.work < gate_inputs.perf_base.work
    assert gate_inputs.perf_new.err < gate_inputs.perf_base.err
    assert gate_inputs.domain_base[0] in gate_inputs.domain_new
    assert len(gate_inputs.domain_new) == len(gate_inputs.domain_base) + 1
    decision = goal_runner.decide_candidate(gate_inputs)
    assert decision.accepted is True
    assert decision.goal == K_GOAL_NAME
    assert decision.goal_advanced is True
    assert "capability" in decision.improvement_kinds
    assert "computational" in decision.improvement_kinds
    assert "numerical" in decision.improvement_kinds


# CEP:WHAT: The goal-mode strengthening: a gate-inputs variant whose performance vector is identical to the baseline's (neither objective component improves; the error is equal) is rejected by the acceptance controller called directly with the declared campaign goal, while the identical gate inputs without a goal are accepted.
# CEP:WHY: design.md section 80.5 makes the goal mode a strengthening of the improvement gate — acceptance under the goal implies acceptance without it, and a candidate that advances neither component is rejected in goal mode — so the pair of decisions on the same evidence is the property under test; the variant keeps every other field (the obligations, the error contract, the tests, the domains) intact so the goal check is the only difference.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted goal-mode decision, an advanced verdict on the variant, or a rejected plain-mode decision fails.
# CEP:ASSUMES: the variant construction through dataclasses.replace on the assembled gate inputs.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_goal_mode_rejects_when_neither_component_improves():
    gate_inputs = goal_runner.build_cycle_gate_inputs(
        _reduced_evidence(), goal_runner.prove_obligations()
    )
    variant = dataclasses.replace(
        gate_inputs,
        perf_new=dataclasses.replace(gate_inputs.perf_base),
    )
    decision_with_goal = decide(variant, goal=campaign_goal())
    assert decision_with_goal.accepted is False
    assert decision_with_goal.goal_advanced is False
    assert decision_with_goal.goal == K_GOAL_NAME
    decision_without_goal = decide(variant)
    assert decision_without_goal.accepted is True


# CEP:WHAT: The full goal cycle on the reduced battery with promotion off: the decision is accepted with the declared goal recorded and advanced, the record round-trips through the ledger with the goal fields intact, and the authoritative chain module is byte-identical before and after the cycle — the bypass-freedom evidence of cycle 002.
# CEP:WHY: design.md section 84.3 requires the bypass-freedom property tested in Python (the runner must demonstrably leave the authoritative tree unchanged for a disallowed candidate) and section 84.7 requires the goal-directed cycle to record the goal and its advance verdict; the reduced battery keeps the cycle seconds long while the select, prove, compare, decide, integrate, and record stages all run for real.
# CEP:STATUS: complete
# CEP:FAILURE: a non-accepted decision, a missing goal or advance on the recorded or reloaded decision, a promoting status other than the non-mutating pair, or any file change on the authoritative module fails.
# CEP:ASSUMES: the reduced evidence installed onto the candidate artifact; the repository root as the working directory.
# CEP:COST: one corpus build, one training run, and one regression subprocess.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: reads the repository's own module only; writes the temporary ledger only.
# CEP:ID: CS-481
# CEP:ID: CS-481
# CEP:ID: CS-481
def test_full_goal_cycle_with_reduced_battery_promotion_off(tmp_path, monkeypatch):
    module_path = pathlib.Path(goal_runner.K_CHAIN_MODULE_PATH)
    before = module_path.read_bytes()
    _install_reduced_evidence(monkeypatch)
    ledger_path = str(tmp_path / "goal_ledger.json")
    record = goal_runner.run_goal_cycle(ledger_path, allow_promotion=False)
    assert record.cycle_id == goal_runner.K_CYCLE_ID
    assert record.decision.accepted is True
    assert record.decision.goal == K_GOAL_NAME
    assert record.decision.goal_advanced is True
    assert record.promotion in ("not_promoted", "already_authoritative")
    assert module_path.read_bytes() == before
    reloaded = SiImprovementLedger(ledger_path).load()
    assert len(reloaded) == 1
    assert reloaded[0].cycle_id == goal_runner.K_CYCLE_ID
    assert reloaded[0].decision.goal == K_GOAL_NAME
    assert reloaded[0].decision.goal_advanced is True


# CEP:WHAT: The promotion mechanics on a temporary copy of the authoritative module: the promoted state is inverted with the artifact's declared replacements into the pre-cycle layout, the candidate is not yet applied on the copy, the anchored application installs it, already_applied then reports True (the idempotence the integrate stage consumes), un-promoting and re-applying reproduces the authoritative promoted module byte-for-byte (the round-trip identity), and the integrate stage over the patched copy answers already_authoritative without writing.
# CEP:WHY: design.md section 84.4 requires the promote step to be one exact anchored replacement and repeated runs to verify instead of re-applying; testing on a reconstructed pre-cycle copy keeps the repository non-mutating while the round-trip identity proves the anchors still match the committed promoted state, which is exactly what CI's verification runs exercise.
# CEP:STATUS: complete
# CEP:FAILURE: a promoted block not found exactly once in the authoritative module, a silent non-application, a failed round-trip identity, or a not-yet-applied verdict after application fails.
# CEP:ASSUMES: the temporary copy carries the pre-cycle module layout the candidate artifact's anchors expect.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary files only.
# CEP:ID: CS-482
# CEP:ID: CS-482
# CEP:ID: CS-482
def test_anchored_promotion_on_temporary_module_copy(tmp_path, monkeypatch):
    authoritative = pathlib.Path(goal_runner.K_CHAIN_MODULE_PATH)
    module_path = tmp_path / "message_passing.py"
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
    monkeypatch.setattr(goal_runner, "K_CHAIN_MODULE_PATH", str(module_path))
    before = module_path.read_bytes()
    assert goal_runner.integrate_candidate(allowed=False) == "already_authoritative"
    assert module_path.read_bytes() == before


# CEP:WHAT: The stage-failure path: a monkeypatched evaluate stage that raises makes run_goal_cycle append one failed record (the cycle id, the not-promoted status, and the absent decision) and re-raise, and the authoritative module is still byte-identical.
# CEP:WHY: design.md section 84.4 requires a stage failure to return the cycle to recording without touching the authoritative tree, so the failed cycle is ledger-recorded and the exception propagates to the caller as the gate failure.
# CEP:STATUS: complete
# CEP:FAILURE: a missing ledger record, a promoting status, a present decision, or any file change on the authoritative module fails.
# CEP:ASSUMES: the monkeypatched evaluate stage raises before any evidence exists.
# CEP:COST: constant plus the ledger write.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary ledger only; the authoritative module is read only.
# CEP:ID: CS-483
# CEP:ID: CS-483
# CEP:ID: CS-483
def test_run_goal_cycle_stage_failure_appends_failed_record(tmp_path, monkeypatch):
    module_path = pathlib.Path(goal_runner.K_CHAIN_MODULE_PATH)
    before = module_path.read_bytes()

    def _failing_evaluate():
        raise RuntimeError("the evaluate stage failed for the test")

    monkeypatch.setattr(goal_runner, "evaluate_candidate", _failing_evaluate)
    ledger_path = str(tmp_path / "failed_ledger.json")
    with pytest.raises(RuntimeError):
        goal_runner.run_goal_cycle(ledger_path)
    reloaded = SiImprovementLedger(ledger_path).load()
    assert len(reloaded) == 1
    assert reloaded[0].cycle_id == goal_runner.K_CYCLE_ID
    assert reloaded[0].promotion == "not_promoted"
    assert reloaded[0].decision is None
    assert module_path.read_bytes() == before


# CEP:WHAT: The experiment's verification mode over the reduced evidence with the candidate marked already applied (the committed post-promotion state CI verifies against): every experiment assertion passes, the exit code is zero, and the authoritative module stays byte-identical.
# CEP:WHY: design.md section 84.7 makes the experiment a CI gate that re-verifies the promoted state idempotently without mutating the tree; the test simulates that committed state (already_applied True, promotion off, reduced battery) and exercises the experiment's full assertion list end to end before the real candidate artifact lands.
# CEP:STATUS: complete
# CEP:FAILURE: a nonzero exit code or any file change on the authoritative module fails.
# CEP:ASSUMES: the reduced evidence installed onto the candidate artifact and the already-applied simulation of the committed state.
# CEP:COST: one corpus build, one training run, and one regression subprocess.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary ledger only; the authoritative module is read only.
def test_exp04_verification_mode_passes_on_the_committed_state(tmp_path, monkeypatch):
    module_path = pathlib.Path(goal_runner.K_CHAIN_MODULE_PATH)
    before = module_path.read_bytes()
    _install_reduced_evidence(monkeypatch)
    monkeypatch.setattr(
        goal_runner.candidate,
        "already_applied",
        lambda module_path: True,
    )
    ledger_path = str(tmp_path / "exp04_ledger.json")
    assert exp04.run_experiment(ledger_path, allow_promotion=False) == 0
    assert module_path.read_bytes() == before
