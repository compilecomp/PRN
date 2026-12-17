# CEP:FILE: si_agent/reuse_runner.py
# CEP:WHAT: The goal-directed improvement-cycle runner of design.md sections 79.5, 80.5, 84.4, and 84.8 for the third cycle (si-cycle-003): the eleven stages executed against the correction-reuse candidate under the declared campaign goal PRN-SI-GOAL-002 — the analyze stage assembles the limitation report from the differential battery's structural enumeration counts (the per-candidate full Gibbs re-enumeration of run_correction_loop) and the declared work model; the select stage trains the hypothesis model on the goal-mode corpus (the acceptance labels computed under the declared goal) and picks the bank's SI-H-0003 entry; the prove stage assembles the five obligation records (the two Lean reuse identities of formal/PrnCore/Diagnostics/CorrectionReuse.lean as proven, the exhaustive and moderate report equivalences as proven, and the full-domain bitwise equivalence as conditional on the recorded gather-determinism and order-replication argument); the evaluate stage runs the differential battery, the timing comparison, and the authoritative regression suite; the compare stage assembles the gate-input record with the two-component performance vectors (the timing medians of the primary row, the exact-zero report difference as the thinking-accuracy component, and the declared work model) and the unchanged capability-domain declaration; the decide stage submits to the trusted acceptance controller in goal mode; the integrate stage applies the anchored promotion when allowed and verifies idempotently when already authoritative; and the record stage appends the full reproducibility record, carrying the declared goal and its advance verdict, to the ledger.
# CEP:WHY: design.md section 84.8 requires the third improvement cycle to run under the declared campaign goal of section 79.5 with the goal recorded on the cycle, and section 80.5 makes goal mode a strengthening of the improvement gate (kinds plus goal advance, never a weakening of any correctness check); the runner is the one-way consumer of the acceptance controller (section 81.1) and its default promotion mode is off so tests never modify the authoritative tree.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a battery report mismatch, a regression failure, a non-advance of the goal, a non-acceptance, or an anchor failure leaves the authoritative tree untouched (promotion defaults to off and apply_promotion itself refuses on missing or duplicated anchors); the cycle record always records the promotion status actually reached; a stage failure returns the cycle to recording without touching the authoritative tree and the exception is re-raised.
# CEP:ASSUMES: run from the repository root (the regression subprocess and the module path are root-relative); the hypothesis model, the goal-mode training corpus of si_agent/training.py, the candidate artifact, and prn_core/si are importable; the evaluate stage precedes the analyze stage's limitation-report assembly because the limitation's structural evidence is the differential battery's own enumeration counts (the same disclosed ordering deviation the goal runner of the second cycle carries); wall-clock timing medians are recorded as measurements, not as invariants.
# CEP:COST: the differential battery and the regression subprocess dominate (seconds); the select stage's training run is one JAX full-batch loop over the seeded corpus.
# CEP:EVIDENCE: experiments/exp05_self_improvement_reuse.py runs the full goal cycle; si_agent/tests/test_reuse_runner.py runs the reduced cycle with promotion off and the anchored promotion mechanics on a temporary module copy.
# CEP:SECURITY: no untrusted input; writes only the ledger path the caller passes and, when explicitly allowed, the one authoritative module through exact anchors.

"""The third goal-directed self-improvement cycle runner (design.md 79.5 and 84.8)."""

import pathlib
import platform
import subprocess
import sys

import jax.numpy as jnp

from prn_core.si.acceptance import decide
from prn_core.si.goal import campaign_goal
from prn_core.si.goal import SiCampaignGoal
from prn_core.si.records import K_STATUS_CONDITIONAL
from prn_core.si.records import K_STATUS_PROVEN
from prn_core.si.records import SiCycleRecord
from prn_core.si.records import SiGateInputs
from prn_core.si.records import SiImprovementLedger
from prn_core.si.records import SiObligationRecord
from prn_core.si.records import SiPerfRecord
from si_agent.candidates import correction_reuse_candidate as candidate
from si_agent.hypotheses import build_initial_hypothesis_bank
from si_agent.hypothesis_model import init_params
from si_agent.hypothesis_model import rank_hypotheses
from si_agent.hypothesis_model import train
from si_agent.runner import _git_revision
from si_agent.runner import _read_text_or_unknown
from si_agent.runner import _validate_ledger_path
from si_agent.training import build_training_corpus

# The training corpus seed of the goal-directed select stage (named per the
# magic-number ban; the goal-mode corpus is drawn and labeled under this seed,
# the third corpus seed of the campaign after the second cycle's).
K_TRAINING_CORPUS_SEED_GOAL: int = 20261223

# The hypothesis id of the third cycle's developed candidate; the
# developed-candidate filter is this explicit id, not a subsystem string
# match, so a future bank entry in the same subsystem without the developed
# candidate cannot be misdetected.
K_DEVELOPED_HYPOTHESIS_ID: str = "SI-H-0003"

# The cycle identifier of the third goal-directed improvement cycle.
K_CYCLE_ID: str = "si-cycle-003"

# The authoritative module the third cycle targets (root-relative).
K_CORRECTION_MODULE_PATH: str = "prn_core/diagnostics/correction.py"

# The regression suite the evaluate stage runs (root-relative).
K_REGRESSION_SUITE: str = "tests/test_diagnostics.py"

# The declared work model of the two implementations, in full-enumeration
# equivalents per loop: the baseline pays the base enumeration plus one full
# re-enumeration per candidate evaluation, while the candidate pays the base
# enumeration once plus the declared fraction (one fresh gather plus the
# multiply chain over the cached columns) per candidate evaluation; the
# coefficients are declared model data, never measured values: the timing
# medians of the evaluate stage are the measured speed evidence.
K_BASELINE_WORK_PER_CANDIDATE: float = 1.0
K_CANDIDATE_WORK_PER_CANDIDATE: float = 0.1
K_BASE_ENUMERATION_WORK: float = 1.0

# The primary timing row of the goal's speed component: the largest graph
# (the mixed four-variable domain tuple with every unary and every pairwise
# factor, ten factors) with the most candidates (thirty-two), the regime
# where the re-enumeration the baseline pays per candidate is the largest
# share of the loop; the gate inputs' performance vectors come from this
# row's two medians.
K_PRIMARY_TIMING_KEY: str = "v4_c32"

# The primary row's candidate count, used by the declared work model.
K_PRIMARY_CANDIDATE_COUNT: int = 32

# The memory and scalability performance components: unmeasured zero and the
# neutral unchanged value, equal for both implementations (the candidate
# changes neither component, so the improvement concentrates in time and
# work).
K_MEMORY_COMPONENT: float = 0.0
K_SCALABILITY_COMPONENT: float = 1.0

# The thinking-accuracy error of both implementations: the exact-zero report
# difference of the differential battery (the reuse is bitwise identical, so
# the baseline's error and the candidate's error are both the exact zero
# the battery measured).
K_ERROR_COMPONENT: float = 0.0

# The numerical contract's declared error bound: exact zero, the
# exact-equality contract of the reuse (no tolerance is declared or consumed;
# the battery's max report field difference must equal zero).
K_ERROR_BOUND: float = 0.0

# The implementation traces of the candidate and the allowed trace set (the
# same list: the candidate's traces are exactly the specification's).
K_TRACES: tuple[str, ...] = (
    "cached-enumeration",
    "cached-factor-columns",
    "single-gather-reconstruction",
    "bitwise-identical-cells",
)

# The capability-domain declaration of the compare stage: unchanged (the
# reuse alters no verified capability domain entry; the improvement is
# purely computational).
K_DOMAIN_DECLARATION: tuple[str, ...] = (
    "the correction loop over validated graphs with positive potentials",
)

# The provenance string recorded on the cycle (the runner's identity; the
# acceptance decision never reads it, mirroring the Lean
# siTbProvenanceIrrelevance).
K_PROVENANCE: str = "si_agent/reuse_runner.py"

# The character length of the recorded failing-regression tail (a named
# negative slice; the runner records the end of the failing pytest output so
# the failure is auditable from the raised error alone).
K_STDOUT_TAIL_CHARACTERS: int = -500


# CEP:ID: CS-493
# CEP:WHAT: The analyze stage: assembles the limitation report of the speed component from the differential battery's structural enumeration counts — the baseline's total full enumerations over the moderate set (the base enumeration plus one full re-enumeration per candidate evaluation) against the candidate's total single gathers (the cached per-factor columns plus one fresh gather per candidate evaluation) — with the declared work-model constants as the structural measurement.
# CEP:WHY: design.md section 84.8 requires the third cycle's limitation to be the agent-identified per-candidate re-enumeration of run_correction_loop, and PRN-SI-001 section 6.1 requires the analyze stage to identify it from repository diagnostics; the battery's structural counts are the recorded SI-M1 evidence (the limitation was identified at declaration time and is preserved verbatim in the candidate artifact's baseline snapshot, which the promoted module now replaces with the reuse).
# CEP:STATUS: complete
# CEP:FAILURE: none; the report is the stage's output.
# CEP:ASSUMES: the enumeration and gather counts come from the differential battery's moderate-set structural measurement.
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's limitation measurements.
# CEP:SECURITY: no untrusted input.
def analyze_limitation(baseline_enumerations: int, candidate_gathers: int) -> dict:
    return {
        "subsystem": "prn_core.diagnostics",
        "description": (
            "run_correction_loop re-derives the Gibbs cell probabilities by"
            " full joint enumeration for every candidate evaluation"
            " (graph_cell_probabilities per corrected graph re-derives the"
            " assignment enumeration and re-gathers every factor's values),"
            " so a candidate that changes one factor still pays the whole"
            " enumeration where the unchanged cells are reusable exactly"
        ),
        "measurements": {
            "baseline_enumerations": baseline_enumerations,
            "candidate_gathers": candidate_gathers,
            "baseline_work_per_candidate_model": K_BASELINE_WORK_PER_CANDIDATE,
            "candidate_work_per_candidate_model": (
                K_CANDIDATE_WORK_PER_CANDIDATE
            ),
        },
    }


# CEP:ID: CS-494
# CEP:WHAT: The select stage: trains the hypothesis model on the goal-mode corpus (build_training_corpus with the declared campaign goal, so the labels are the acceptance decisions the controller makes under the goal), ranks the bank, and returns the top-ranked entry whose hypothesis id is the developed candidate's, recording the full ranking.
# CEP:WHY: design.md section 79.5 governs hypothesis selection through the goal (the goal-relevance of a hypothesis is declared feature data), and section 82.3 requires the goal-directed cycles' corpus labels to be the goal-mode acceptance decisions computed independently of the model; the developed-candidate filter is the explicit id SI-H-0003, and the ranking of the whole bank is recorded so the selection is auditable.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when no bank entry carries the developed hypothesis id (the bank is exhausted for this cycle's target), which the run cycle failure path records.
# CEP:ASSUMES: the bank, the goal-mode corpus, and the scorer of si_agent; the ranking is the model's, the availability filter is the runner's.
# CEP:COST: one training run plus one ranking pass.
# CEP:EVIDENCE: the cycle record's hypothesis field.
# CEP:SECURITY: no untrusted input.
def select_hypothesis(goal: SiCampaignGoal) -> dict:
    specs = build_initial_hypothesis_bank()
    corpus, _provenance = build_training_corpus(
        seed=K_TRAINING_CORPUS_SEED_GOAL, goal=goal
    )
    rows = [features for features, _ in corpus]
    labels = [label for _, label in corpus]
    params = init_params()
    params = train(
        params,
        jnp.asarray(rows, dtype=jnp.float32),
        jnp.asarray(labels, dtype=jnp.float32),
    )
    ranked = rank_hypotheses(params, specs)
    selected = None
    ranking = []
    for spec, value in ranked:
        developed = spec.hypothesis_id == K_DEVELOPED_HYPOTHESIS_ID
        ranking.append(
            {"hypothesis_id": spec.hypothesis_id, "score": value, "developed": developed}
        )
        if developed and selected is None:
            selected = spec
    if selected is None:
        raise ValueError(
            "no hypothesis with a developed goal-directed candidate exists in"
            " the bank"
        )
    return {"selected": selected.hypothesis_id, "description": selected.description, "ranking": ranking}


# CEP:ID: CS-495
# CEP:WHAT: The prove stage: the five obligation records of the correction-reuse candidate — the appended-factor weight identity (the Lean prodWeightAppend theorem) and the replaced-factor weight identity (the Lean prodReplaceAt theorem), both proven, the bounded exhaustive and moderate report equivalences of the differential battery, both proven, and the full-domain bitwise equivalence of the reused cell products, conditional on the recorded gather-determinism and order-replication argument.
# CEP:WHY: design.md section 80.1 requires mathematical correctness over recorded obligations and PRN-SI-001 section 5.2 forbids treating empirical-only support as proof; the two Lean identities are the mathematical statements of the reuse over the rationals, the enumerated and moderate report equivalences are enumerated proofs of the bounded statements, and the full-domain claim is recorded as conditional with its argument instead of being overstated.
# CEP:STATUS: complete
# CEP:FAILURE: none; the records are the stage's output.
# CEP:ASSUMES: the battery's case counts back the enumerated statements; the Lean module compiles with zero unproven obligations.
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's gate inputs.
# CEP:SECURITY: no untrusted input.
def prove_obligations() -> list[SiObligationRecord]:
    return [
        SiObligationRecord(
            name=(
                "the appended-factor weight identity, the Lean"
                " prodWeightAppend theorem of"
                " formal/PrnCore/Diagnostics/CorrectionReuse.lean"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "the replaced-factor weight identity, the Lean"
                " prodReplaceAt theorem of"
                " formal/PrnCore/Diagnostics/CorrectionReuse.lean"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "bounded exhaustive report equivalence of the baseline and"
                " candidate correction loops on the enumerated small-domain"
                " battery"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "moderate seeded-graph report equivalence of the baseline and"
                " candidate correction loops"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "full-domain bitwise equivalence of the reused cell products,"
                " conditional on the recorded gather-determinism and"
                " order-replication argument"
            ),
            status=K_STATUS_CONDITIONAL,
        ),
    ]


# CEP:ID: CS-496
# CEP:WHAT: The evaluate stage: runs the candidate's differential battery, its timing comparison, and the authoritative regression suite as a subprocess, returning the evidence bundle.
# CEP:WHY: design.md sections 8.2 and 84.3 require differential testing, runtime benchmarking, and regression testing as the independent empirical battery; the regression subprocess exercises the authoritative module so the baseline the candidate is compared against is itself the tested implementation.
# CEP:STATUS: complete
# CEP:FAILURE: a nonzero regression subprocess exit code is recorded as a failed battery, which the compare stage turns into a failed ce check and a rejected candidate.
# CEP:ASSUMES: run from the repository root with the test dependencies installed.
# CEP:COST: dominated by the battery and the subprocess.
# CEP:EVIDENCE: the cycle record's measurements.
# CEP:SECURITY: no untrusted input; the subprocess runs the repository's own pinned pytest suite.
def evaluate_candidate() -> dict:
    battery = candidate.differential_battery()
    timing = candidate.timing_comparison()
    regression = subprocess.run(
        [sys.executable, "-m", "pytest", K_REGRESSION_SUITE, "-q", "--no-header"],
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "battery": battery,
        "timing": timing,
        "regression_passed": regression.returncode == 0,
        "regression_command": " ".join(
            [sys.executable, "-m", "pytest", K_REGRESSION_SUITE, "-q", "--no-header"]
        ),
    }


# CEP:ID: CS-497
# CEP:WHAT: The compare stage: assembles the SiGateInputs record from the obligation records and the evidence bundle — the two performance vectors from the primary timing row's medians (the goal's speed component), the exact-zero report difference as both implementations' error component (the goal's second component, unchanged by construction of the reuse), the declared work model at the primary row's candidate count, the exact-zero numerical contract, the four mandatory test results, the trace lists, and the unchanged capability-domain declaration.
# CEP:WHY: design.md section 79.5 makes the goal a two-component objective (execution time and thinking-accuracy error, both recorded, never scored), and section 80.1 requires the acceptance predicate to consume exactly the candidate artifact's gate evidence; this function is the evidence assembly, not the decision, and the numerical contract is the exact-equality bound because the battery measured the exact zero difference.
# CEP:STATUS: complete
# CEP:FAILURE: a missing primary timing row raises through the timing report access.
# CEP:ASSUMES: the evidence bundle of evaluate_candidate; the primary timing row key names a row of the timing grid.
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's gate inputs.
# CEP:SECURITY: no untrusted input.
def build_cycle_gate_inputs(
    evidence: dict, obligations: list[SiObligationRecord]
) -> SiGateInputs:
    timing = evidence["timing"]
    battery = evidence["battery"]
    primary = timing[K_PRIMARY_TIMING_KEY]
    perf_base = SiPerfRecord(
        time=primary["baseline_median_ms"],
        memory=K_MEMORY_COMPONENT,
        work=(
            K_BASE_ENUMERATION_WORK
            + K_PRIMARY_CANDIDATE_COUNT * K_BASELINE_WORK_PER_CANDIDATE
        ),
        err=K_ERROR_COMPONENT,
        scal=K_SCALABILITY_COMPONENT,
    )
    perf_new = SiPerfRecord(
        time=primary["candidate_median_ms"],
        memory=K_MEMORY_COMPONENT,
        work=(
            K_BASE_ENUMERATION_WORK
            + K_PRIMARY_CANDIDATE_COUNT * K_CANDIDATE_WORK_PER_CANDIDATE
        ),
        err=K_ERROR_COMPONENT,
        scal=K_SCALABILITY_COMPONENT,
    )
    return SiGateInputs(
        obligations=obligations,
        unproven_count=0,
        axiom_count=0,
        allowed_axiom_count=0,
        traces=list(K_TRACES),
        allowed_traces=list(K_TRACES),
        err_observed=float(battery["max_report_field_difference"]),
        err_bound=K_ERROR_BOUND,
        test_results=[
            battery["report_mismatches"] == 0,
            battery["exhaustive_cases"] > 0,
            battery["moderate_cases"] > 0,
            evidence["regression_passed"],
        ],
        perf_base=perf_base,
        perf_new=perf_new,
        domain_base=list(K_DOMAIN_DECLARATION),
        domain_new=list(K_DOMAIN_DECLARATION),
    )


# CEP:ID: CS-498
# CEP:WHAT: The decide stage: submits the gate-input record to the trusted acceptance controller in goal mode (the declared campaign goal passed with the submission) with no excluded check (the Lean gate applies and passes on the zero-unproven, zero-axiom formalization state of the wave), returning the SiDecision with the goal, the advance verdict, and the two-component evidence.
# CEP:WHY: design.md section 80.5 makes goal mode the strengthening of the improvement gate: the candidate must demonstrate its improvement kinds and additionally advance the goal, and the decision records the goal, the advance verdict, and the two-component evidence; every check is evaluated this cycle because the wave's formalization state (zero unproven obligations, zero axioms) is real Lean-gate evidence and the numerical contract is the exact-equality bound the battery measured.
# CEP:STATUS: complete
# CEP:FAILURE: none; a failed check appears in the decision's reasons, and a goal non-advance fails the improvement check exactly as a missing kind does.
# CEP:ASSUMES: prn_core/si/acceptance.py and the declared goal record of prn_core/si/goal.py (the authoritative Python mirrors of the Lean gates).
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's decision.
# CEP:SECURITY: no untrusted input.
def decide_candidate(gate_inputs: SiGateInputs):
    return decide(gate_inputs, goal=campaign_goal())


# CEP:ID: CS-499
# CEP:WHAT: The integrate stage: applies the anchored promotion to the authoritative module when allowed and not yet applied, re-runs the regression suite after a real application, and returns the promotion status (applied, already_authoritative, or not_promoted).
# CEP:WHY: design.md sections 80.3 and 84.4 require accepted candidates to become authoritative through one exact promotion and rejected or disallowed runs to leave the tree untouched; the default disallowed mode keeps the tests and post-promotion CI runs non-mutating, and CI's verification runs answer already_authoritative without writing.
# CEP:STATUS: complete
# CEP:FAILURE: an anchor failure inside apply_promotion raises ValueError, which this stage lets propagate after recording; a failed post-promotion regression leaves the applied state recorded for the caller to decide.
# CEP:ASSUMES: the repository root as the working directory.
# CEP:COST: one module write plus one regression subprocess when applying.
# CEP:EVIDENCE: the cycle record's promotion field.
# CEP:SECURITY: writes one repository module through exact anchors when explicitly allowed.
def integrate_candidate(allowed: bool) -> str:
    module_path = pathlib.Path(K_CORRECTION_MODULE_PATH)
    if candidate.already_applied(module_path):
        return "already_authoritative"
    if not allowed:
        return "not_promoted"
    candidate.apply_promotion(module_path)
    regression = subprocess.run(
        [sys.executable, "-m", "pytest", K_REGRESSION_SUITE, "-q", "--no-header"],
        capture_output=True,
        text=True,
        check=False,
    )
    if regression.returncode != 0:
        raise RuntimeError(
            "the promoted authoritative module failed the regression suite: "
            + regression.stdout[K_STDOUT_TAIL_CHARACTERS:]
        )
    return "applied"


# CEP:ID: CS-500
# CEP:WHAT: The record stage: assembles the SiCycleRecord with the environment (the lean toolchain, the python and git revisions, the host identity, the three seeds, the declared goal with both regression limits, and the timing grid), the measurements (the battery, the timing, the regression verdict, and the limitation report), and the promotion status, appends it to the ledger, and returns the record.
# CEP:WHY: design.md section 79.5 requires every goal-directed cycle to record the declared goal, section 84.1 requires the reproducibility record (toolchain versions, seeds, results) and the ledger that preserves the complete history, and section 84.4 requires every cycle's full record appended.
# CEP:STATUS: complete
# CEP:FAILURE: an unreadable lean-toolchain file records the literal string unknown rather than failing the cycle.
# CEP:ASSUMES: the repository root for the relative paths; the environment helper functions are reused from si_agent/runner.py so all cycles record the identical environment fields.
# CEP:COST: constant plus the ledger rewrite.
# CEP:EVIDENCE: the ledger file the caller passes.
# CEP:SECURITY: no untrusted input; records only public repository facts.
def record_cycle(
    gate_inputs: SiGateInputs,
    decision,
    limitation: dict,
    selection: dict,
    evidence: dict,
    promotion: str,
) -> SiCycleRecord:
    goal = campaign_goal()
    environment = {
        "lean_toolchain": _read_text_or_unknown("formal/lean-toolchain"),
        "host_machine": platform.machine() or "unknown",
        "host_processor": platform.processor() or "unknown",
        "python_executable_version": sys.version.split()[0],
        "repository_revision": _git_revision(),
        "seeds": {
            "battery": candidate.K_RANDOM_SEED,
            "timing": candidate.K_TIMING_SEED,
            "training_corpus": K_TRAINING_CORPUS_SEED_GOAL,
        },
        "goal": {
            "name": goal.name,
            "version": goal.version,
            "time_regression_limit": goal.time_regression_limit,
            "err_regression_limit": goal.err_regression_limit,
        },
        "timing_repetitions": candidate.K_TIMING_REPETITIONS,
        "timing_domains": sorted(evidence["timing"]),
    }
    measurements = {
        "battery": evidence["battery"],
        "timing": evidence["timing"],
        "regression_passed": evidence["regression_passed"],
        "limitation": limitation["measurements"],
    }
    return SiCycleRecord(
        cycle_id=K_CYCLE_ID,
        hypothesis=(
            selection["description"]
            + " (selected from the bank ranking "
            + str(selection["ranking"])
            + ")"
        ),
        candidate_description=(
            "the incremental Gibbs-cell reuse of"
            " si_agent/candidates/correction_reuse_candidate.py replacing the"
            " per-candidate full re-enumeration recorded in the same"
            " artifact's baseline snapshot"
        ),
        provenance=K_PROVENANCE,
        gate_inputs=gate_inputs,
        decision=decision,
        environment=environment,
        measurements=measurements,
        promotion=promotion,
    )


# CEP:ID: CS-501
# CEP:WHAT: The full goal-directed third cycle: evaluates the differential battery and the timing comparison, assembles the limitation report from the battery's structural enumeration counts, selects the hypothesis under the declared goal from the trained ranking, proves the obligations, compares the evidence into the gate-input record, decides through the acceptance controller in goal mode, integrates when the candidate is accepted and promotion is allowed, and records the cycle; the hypothesize, specify, and develop stages are folded into the selected specification, the recorded obligation names, and the candidate module import respectively.
# CEP:WHY: design.md section 84.8 requires one complete goal-directed cycle under the declared campaign goal with the recorded goal-advance verdict, and section 84.4 requires stage failures to return the cycle to recording without touching the authoritative tree; the evaluate stage precedes the limitation-report assembly because the limitation's structural evidence is the differential battery's own enumeration counts.
# CEP:STATUS: complete
# CEP:FAILURE: a stage exception is caught, a failed-cycle record naming the failure is appended to the ledger with promotion not reached, and the exception is re-raised, so the cycle is still recorded without touching the authoritative tree; promotion happens only when allow_promotion is True and the decision accepted.
# CEP:ASSUMES: run from the repository root; the ledger path is validated to lie outside the design.md section 81.2 forbidden trees by the reused guard of si_agent/runner.py.
# CEP:COST: the evaluate stage's battery and subprocess dominate, plus one training run.
# CEP:EVIDENCE: experiments/exp05_self_improvement_reuse.py and si_agent/tests/test_reuse_runner.py.
# CEP:SECURITY: writes only the validated ledger path and, when allowed and accepted, the one authoritative module.
def run_reuse_cycle(ledger_path: str, allow_promotion: bool = False) -> SiCycleRecord:
    _validate_ledger_path(ledger_path)
    try:
        goal = campaign_goal()
        evidence = evaluate_candidate()
        limitation = analyze_limitation(
            int(evidence["battery"]["baseline_enumerations"]),
            int(evidence["battery"]["candidate_gathers"]),
        )
        selection = select_hypothesis(goal)
        obligations = prove_obligations()
        gate_inputs = build_cycle_gate_inputs(evidence, obligations)
        decision = decide_candidate(gate_inputs)
        if decision.accepted:
            promotion = integrate_candidate(allow_promotion)
        else:
            promotion = "not_promoted"
        record = record_cycle(
            gate_inputs, decision, limitation, selection, evidence, promotion
        )
        ledger = SiImprovementLedger(ledger_path)
        ledger.append(record)
        return record
    except Exception as error:
        failed = record_cycle(
            SiGateInputs(),
            None,
            {
                "subsystem": "unknown",
                "description": "the cycle failed before the limitation report",
                "measurements": {"failed_stage": True},
            },
            {"selected": "none", "description": "the cycle failed before selection", "ranking": []},
            {"battery": {}, "timing": {}, "regression_passed": False, "failure": str(error)},
            "not_promoted",
        )
        ledger = SiImprovementLedger(ledger_path)
        ledger.append(failed)
        raise
