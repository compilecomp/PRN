# CEP:FILE: si_agent/tests/test_runner.py
# CEP:WHAT: Tests of the self-improvement cycle runner: the reduced differential battery slice (zero mismatches on the reduced domain), the gate-input assembly from recorded evidence (obligation statuses, traces, error contract, test results, and the performance vectors of the work model), the acceptance decision on the assembled inputs (accepted with the computational improvement kind), the not-applicable justification rule through the runner's own justifications, the cycle's non-mutating default (promotion not applied and the authoritative module untouched), and the anchored promotion mechanics on a temporary module copy (marker detection, anchored replacement, and the refusal on missing anchors).
# CEP:WHY: design.md section 84.3 requires testing the bypass-freedom property in Python (the runner must demonstrably leave the authoritative tree unchanged for a rejected or disallowed candidate) and the acceptance behavior on high-score-failing-correctness records; the promotion mechanics must be tested off-repository so the tests never mutate the authoritative tree.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any assertion failing; the promotion tests operate on temporary files only.
# CEP:ASSUMES: the reduced battery parameters keep the suite fast; the runner modules are importable with the repository root on PYTHONPATH.
# CEP:COST: the reduced battery slice dominates (seconds).
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input; temporary files only.

"""Runner tests: the cycle stages and the promotion mechanics (design.md 84.3)."""

import pathlib

import pytest

from prn_core.si.records import K_STATUS_CONDITIONAL
from prn_core.si.records import K_STATUS_PROVEN
from si_agent import runner
from si_agent.candidates import graph_validation_candidate as candidate_module


# The reduced battery parameters of the test slice (kept fast while still
# crossing every defect kind and both implementations).
K_REDUCED_MAX_SIZE: int = 3
K_REDUCED_RANDOM_SIZES: tuple[int, ...] = (20,)
K_REDUCED_DEFECT_CASES: int = 2


# CEP:WHAT: The reduced differential battery slice (exhaustive to size three, one seeded random size, two defect cases) reports zero verdict and message mismatches.
# CEP:WHY: design.md section 84.3 requires differential testing; the test keeps the suite fast by parameterizing the battery down while still crossing every defect kind and both implementations.
# CEP:STATUS: complete
# CEP:FAILURE: any nonzero mismatch counter fails.
# CEP:ASSUMES: the reduced parameters of the named constants.
# CEP:COST: seconds.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_reduced_differential_battery_has_no_mismatches():
    battery = candidate_module.differential_battery(
        exhaustive_max_size=K_REDUCED_MAX_SIZE,
        random_sizes=K_REDUCED_RANDOM_SIZES,
        defect_cases_per_size=K_REDUCED_DEFECT_CASES,
    )
    assert battery["verdict_mismatches"] == 0
    assert battery["message_mismatches"] == 0
    assert battery["exhaustive_cases"] > 0
    assert battery["random_cases"] > 0


# CEP:WHAT: The prove stage's obligation records use only proven and conditional statuses, with exactly three records.
# CEP:WHY: design.md section 80.1 requires Cm over satisfying statuses, and PRN-SI-001 section 5.2 forbids empirical-only support as proof, so the assembled obligations must stay within the satisfying pair.
# CEP:STATUS: complete
# CEP:FAILURE: any empirical, unproven, or invalid status or a wrong count fails.
# CEP:ASSUMES: the runner's prove_obligations.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_prove_obligations_are_proven_or_conditional():
    obligations = runner.prove_obligations()
    statuses = {record.status for record in obligations}
    assert statuses <= {K_STATUS_PROVEN, K_STATUS_CONDITIONAL}
    assert len(obligations) == 3


# CEP:WHAT: The compare stage assembles the gate-input record from recorded evidence (zero error, all tests passing, strict time and work improvements) and the decide stage accepts it with the computational improvement kind.
# CEP:WHY: design.md section 80.1 requires the acceptance predicate over exactly the assembled evidence, and section 84.3 requires the acceptance path tested end to end.
# CEP:STATUS: complete
# CEP:FAILURE: a non-accepted decision or a missing computational kind fails.
# CEP:ASSUMES: the synthetic evidence bundle with two timing sizes.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_gate_inputs_assembly_and_acceptance():
    evidence = {
        "battery": {
            "exhaustive_cases": 100,
            "random_cases": 100,
            "verdict_mismatches": 0,
            "message_mismatches": 0,
        },
        "timing": {
            "120": {
                "baseline_median_ms": 4.7,
                "candidate_median_ms": 1.4,
                "ratio": 3.4,
            },
            "360": {
                "baseline_median_ms": 42.0,
                "candidate_median_ms": 12.8,
                "ratio": 3.3,
            }
        },
        "regression_passed": True,
    }
    gate_inputs = runner.build_cycle_gate_inputs(evidence, runner.prove_obligations())
    assert gate_inputs.err_observed == 0.0
    assert gate_inputs.err_bound == 0.0
    assert gate_inputs.test_results == [True, True, True]
    assert gate_inputs.traces == gate_inputs.allowed_traces
    assert gate_inputs.perf_new.time < gate_inputs.perf_base.time
    assert gate_inputs.perf_new.work < gate_inputs.perf_base.work
    decision = runner.decide_candidate(gate_inputs)
    assert decision.accepted is True
    assert "computational" in decision.improvement_kinds


# CEP:WHAT: A battery verdict mismatch fails the Ce evidence, and the decide stage rejects the candidate.
# CEP:WHY: design.md section 84.3 requires each check failing individually to reject; a differential mismatch is the strongest rejection evidence.
# CEP:STATUS: complete
# CEP:FAILURE: an accepted decision on a mismatching battery fails the test.
# CEP:ASSUMES: the synthetic evidence bundle with one verdict mismatch.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_gate_inputs_reject_on_battery_mismatch():
    evidence = {
        "battery": {
            "exhaustive_cases": 100,
            "random_cases": 100,
            "verdict_mismatches": 1,
            "message_mismatches": 0,
        },
        "timing": {
            "360": {
                "baseline_median_ms": 42.0,
                "candidate_median_ms": 12.8,
                "ratio": 3.3,
            }
        },
        "regression_passed": True,
    }
    gate_inputs = runner.build_cycle_gate_inputs(evidence, runner.prove_obligations())
    assert gate_inputs.test_results[0] is False
    decision = runner.decide_candidate(gate_inputs)
    assert decision.accepted is False


# CEP:WHAT: The integrate stage with promotion disallowed leaves the authoritative module byte-identical, whether the candidate is not yet promoted or already authoritative.
# CEP:WHY: design.md section 84.3 requires the bypass-freedom property tested in Python: the runner must demonstrably leave the authoritative tree unchanged for a disallowed candidate.
# CEP:STATUS: complete
# CEP:FAILURE: any file change or a promoting status fails.
# CEP:ASSUMES: the repository root as the working directory.
# CEP:COST: one module read.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: reads the repository's own module only.
def test_integrate_candidate_default_never_touches_the_repository():
    module_path = pathlib.Path(runner.K_GRAPH_MODULE_PATH)
    before = module_path.read_text(encoding="utf-8")
    status = runner.integrate_candidate(allowed=False)
    # Both non-mutating outcomes are valid: not promoted yet, or the
    # candidate already authoritative (the committed post-promotion state).
    assert status in ("not_promoted", "already_authoritative")
    after = module_path.read_text(encoding="utf-8")
    assert before == after


# CEP:WHAT: The promotion mechanics on a temporary module copy: the marker is absent before, the anchored replacement removes the pre-cycle block and installs the candidate block, the end anchor and the following function survive, and a second application raises.
# CEP:WHY: design.md section 84.4 requires the promote step to be one exact anchored replacement; testing it on a copy keeps the repository non-mutating.
# CEP:STATUS: complete
# CEP:FAILURE: a surviving old block, a missing candidate function, or a silent second application fails.
# CEP:ASSUMES: the synthetic module text with the two anchors.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary files only.
def test_promotion_mechanics_on_a_temporary_module(tmp_path):
    module_path = tmp_path / "graph_properties.py"
    synthetic = (
        "# synthetic module header\n\n"
        + candidate_module.K_ANCHOR_START
        + "\n# the pre-cycle block marker\ndef old_function():\n    return None\n\n\n"
        + candidate_module.K_ANCHOR_END
        + "\ndef next_function():\n    return None\n"
    )
    module_path.write_text(synthetic, encoding="utf-8")
    assert candidate_module.already_applied(module_path) is False
    candidate_module.apply_promotion(module_path)
    patched = module_path.read_text(encoding="utf-8")
    assert candidate_module.already_applied(module_path) is True
    assert "old_function" not in patched
    assert candidate_module.K_ANCHOR_END in patched
    assert "def validate_adjacency" in patched
    assert "def next_function" in patched
    with pytest.raises(ValueError):
        candidate_module.apply_promotion(module_path)


# CEP:WHAT: apply_promotion refuses a module without the anchor boundaries by raising ValueError.
# CEP:WHY: the promotion must fail loudly on a drifted file instead of writing a malformed module.
# CEP:STATUS: complete
# CEP:FAILURE: a silent success or a different exception type fails.
# CEP:ASSUMES: a module with no anchors.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary files only.
def test_promotion_refuses_when_anchors_are_missing(tmp_path):
    module_path = tmp_path / "empty_module.py"
    module_path.write_text("def unrelated():\n    return None\n", encoding="utf-8")
    with pytest.raises(ValueError):
        candidate_module.apply_promotion(module_path)


# CEP:WHAT: The analyze stage reports the graph subsystem, the largest size, and the cell-visit model with the candidate strictly below the baseline.
# CEP:WHY: PRN-SI-001 section 6.1 requires the identified limitation to be structural, and the test pins the traversal-count model.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong subsystem, size, or work ordering fails.
# CEP:ASSUMES: the declared size.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_analyze_limitation_reports_the_traversal_model():
    limitation = runner.analyze_limitation(360)
    assert limitation["subsystem"] == "prn_core.mathematics.discrete"
    measurements = limitation["measurements"]
    assert measurements["largest_matrix_size"] == 360
    assert measurements["candidate_cell_visits_model"] < measurements["baseline_cell_visits_model"]


# CEP:WHAT: The select stage returns the one developed hypothesis from the ranked bank with its ranking recorded.
# CEP:WHY: design.md section 82.1 makes the learned model the selector; the test pins that the selection lands on the only developed candidate.
# CEP:STATUS: complete
# CEP:FAILURE: a selected undeveloped hypothesis or a wrong developed count fails.
# CEP:ASSUMES: the bank and the trained model.
# CEP:COST: one training run.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_select_hypothesis_picks_the_developed_candidate():
    selection = runner.select_hypothesis()
    assert selection["selected"].startswith("SI-H-")
    developed = [row for row in selection["ranking"] if row["developed"]]
    assert len(developed) == 1
    assert selection["selected"] == developed[0]["hypothesis_id"]
# CEP:ID: CS-439
# CEP:WHAT: The ledger-path guard: run_cycle refuses a ledger path under the authoritative trees of design.md section 81.2 (prn_core, formal, tests, benchmarks, tools, docs) before any stage runs.
# CEP:WHY: design.md section 81.2 forbids the agent writing the authoritative trees; a mistaken ledger argument must fail loudly instead of clobbering authoritative content.
# CEP:STATUS: complete
# CEP:FAILURE: run_cycle not raising ValueError for each forbidden prefix fails the test.
# CEP:ASSUMES: root-relative paths.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_run_cycle_refuses_forbidden_ledger_paths():
    for forbidden in (
        "prn_core/si/ledger.json",
        "formal/ledger.json",
        "tests/ledger.json",
        "benchmarks/ledger.json",
        "tools/ledger.json",
        "docs/ledger.json",
    ):
        with pytest.raises(ValueError, match="81.2"):
            runner.run_cycle(forbidden)
# CEP:ID: CS-440
# CEP:WHAT: The disallowed integration on a not-yet-promoted module: with promotion disallowed and the candidate marker absent, the integrate stage returns not_promoted and writes nothing.
# CEP:WHY: the committed repository state always carries the marker, so the not-promoted branch needs a marker-free module copy to be exercised at all.
# CEP:STATUS: complete
# CEP:FAILURE: an applied status or a file change fails the test.
# CEP:ASSUMES: the temporary module copy without the candidate marker.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: temporary files only.
def test_integrate_disallowed_on_unpromoted_module(tmp_path, monkeypatch):
    module_path = tmp_path / "graph_properties.py"
    module_path.write_text(
        candidate_module.K_ANCHOR_START
        + "\n# the pre-cycle block marker\ndef old_function():\n    return None\n\n\n"
        + candidate_module.K_ANCHOR_END
        + "\ndef next_function():\n    return None\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(runner, "K_GRAPH_MODULE_PATH", str(module_path))
    before = module_path.read_text(encoding="utf-8")
    assert runner.integrate_candidate(allowed=False) == "not_promoted"
    assert module_path.read_text(encoding="utf-8") == before
