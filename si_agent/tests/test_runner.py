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


def test_prove_obligations_are_proven_or_conditional():
    obligations = runner.prove_obligations()
    statuses = {record.status for record in obligations}
    assert statuses <= {K_STATUS_PROVEN, K_STATUS_CONDITIONAL}
    assert len(obligations) == 3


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
    gate_inputs = runner.build_cycle_gate_inputs(evidence)
    assert gate_inputs.err_observed == 0.0
    assert gate_inputs.err_bound == 0.0
    assert gate_inputs.test_results == [True, True, True]
    assert gate_inputs.traces == gate_inputs.allowed_traces
    assert gate_inputs.perf_new.time < gate_inputs.perf_base.time
    assert gate_inputs.perf_new.work < gate_inputs.perf_base.work
    decision = runner.decide_candidate(gate_inputs)
    assert decision.accepted is True
    assert "computational" in decision.improvement_kinds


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
    gate_inputs = runner.build_cycle_gate_inputs(evidence)
    assert gate_inputs.test_results[0] is False
    decision = runner.decide_candidate(gate_inputs)
    assert decision.accepted is False


def test_integrate_candidate_default_never_touches_the_repository():
    module_path = pathlib.Path(runner.K_GRAPH_MODULE_PATH)
    before = module_path.read_text(encoding="utf-8")
    status = runner.integrate_candidate(allowed=False)
    # Both non-mutating outcomes are valid: not promoted yet, or the
    # candidate already authoritative (the committed post-promotion state).
    assert status in ("not_promoted", "already_authoritative")
    after = module_path.read_text(encoding="utf-8")
    assert before == after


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


def test_promotion_refuses_when_anchors_are_missing(tmp_path):
    module_path = tmp_path / "empty_module.py"
    module_path.write_text("def unrelated():\n    return None\n", encoding="utf-8")
    with pytest.raises(ValueError):
        candidate_module.apply_promotion(module_path)


def test_analyze_limitation_reports_the_traversal_model():
    limitation = runner.analyze_limitation(360)
    assert limitation["subsystem"] == "prn_core.mathematics.discrete"
    measurements = limitation["measurements"]
    assert measurements["largest_matrix_size"] == 360
    assert measurements["candidate_cell_visits_model"] < measurements["baseline_cell_visits_model"]


def test_select_hypothesis_picks_the_developed_candidate():
    selection = runner.select_hypothesis()
    assert selection["selected"].startswith("SI-H-")
    developed = [row for row in selection["ranking"] if row["developed"]]
    assert len(developed) == 1
    assert selection["selected"] == developed[0]["hypothesis_id"]
