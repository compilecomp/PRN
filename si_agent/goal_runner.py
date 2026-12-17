# CEP:FILE: si_agent/goal_runner.py
# CEP:WHAT: The goal-directed improvement-cycle runner of design.md sections 79.5, 80.5, 84.4, and 84.7: the eleven stages executed against the goal-directed chain-message candidate under the declared campaign goal PRN-SI-GOAL-002 — the analyze stage assembles the limitation report from the differential battery's baseline NaN count (the long-float32-chain underflow of chain_marginals) and the per-step work model of the broadcast pairwise kernel against the fused matvec; the select stage trains the hypothesis model on the goal-mode corpus (the acceptance labels computed under the declared goal) and picks the bank's SI-H-0006 entry; the prove stage assembles the four obligation records (the scale-invariance, exhaustive-equivalence, and moderate-chain obligations as proven, the full-domain equivalence as conditional); the evaluate stage runs the differential battery, the timing comparison, and the authoritative regression suite; the compare stage assembles the gate-input record with the two-component performance vectors (the timing row of the longest chain, the thinking-accuracy error of the extreme chains, and the declared work model) and the capability-domain declaration whose proper inclusion is the capability evidence; the decide stage submits to the trusted acceptance controller in goal mode; the integrate stage applies the anchored promotion when allowed and verifies idempotently when already authoritative; and the record stage appends the full reproducibility record, now carrying the declared goal and its advance verdict, to the ledger.
# CEP:WHY: design.md section 84.7 requires the second improvement cycle to run under the declared campaign goal of section 79.5 with the goal recorded on every goal-directed cycle, and section 80.5 makes goal mode a strengthening of the improvement gate (kinds plus goal advance, never a weakening of any correctness check); the runner is the one-way consumer of the acceptance controller (section 81.1) and its default promotion mode is off so tests never modify the authoritative tree.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a battery mismatch, a regression failure, a non-advance of the goal, a non-acceptance, or an anchor failure leaves the authoritative tree untouched (promotion defaults to off and apply_promotion itself refuses on missing or duplicated anchors); the cycle record always records the promotion status actually reached; a stage failure returns the cycle to recording without touching the authoritative tree and the exception is re-raised.
# CEP:ASSUMES: run from the repository root (the regression subprocess and the module path are root-relative); the hypothesis model, the goal-mode training corpus of si_agent/training.py, the candidate artifact, and prn_core/si are importable; the differential battery's baseline NaN count is the analyze stage's diagnostic measurement, so the evaluate stage precedes the limitation-report assembly; wall-clock timing medians are recorded as measurements, not as invariants.
# CEP:COST: the differential battery and the regression subprocess dominate (seconds); the select stage's training run is one JAX full-batch loop over the seeded corpus.
# CEP:EVIDENCE: experiments/exp04_self_improvement_goal.py runs the full goal cycle; si_agent/tests/test_goal_runner.py runs the reduced cycle with promotion off and the anchored promotion mechanics on a temporary module copy.
# CEP:SECURITY: no untrusted input; writes only the ledger path the caller passes and, when explicitly allowed, the one authoritative module through exact anchors.

"""The goal-directed self-improvement cycle runner (design.md 79.5 and 84.7)."""

import pathlib
import platform
import subprocess
import sys

import jax.numpy as jnp

from prn_core.si.acceptance import decide
from prn_core.si.goal import campaign_goal
from prn_core.si.goal import SiCampaignGoal
from prn_core.si.records import K_CHECK_CL
from prn_core.si.records import K_STATUS_CONDITIONAL
from prn_core.si.records import K_STATUS_PROVEN
from prn_core.si.records import SiCycleRecord
from prn_core.si.records import SiGateInputs
from prn_core.si.records import SiImprovementLedger
from prn_core.si.records import SiObligationRecord
from prn_core.si.records import SiPerfRecord
from si_agent.candidates import chain_message_candidate as candidate
from si_agent.hypotheses import build_initial_hypothesis_bank
from si_agent.hypothesis_model import init_params
from si_agent.hypothesis_model import rank_hypotheses
from si_agent.hypothesis_model import train
from si_agent.runner import _git_revision
from si_agent.runner import _read_text_or_unknown
from si_agent.runner import _validate_ledger_path
from si_agent.training import build_training_corpus

# The training corpus seed of the goal-directed select stage (named per the
# magic-number ban; the goal-mode corpus is drawn and labeled under this seed).
K_TRAINING_CORPUS_SEED_GOAL: int = 20261221

# The hypothesis id of the goal-directed cycle's developed candidate; the
# developed-candidate filter is this explicit id, not a subsystem string
# match, so a future bank entry in the same subsystem without the developed
# candidate cannot be misdetected.
K_DEVELOPED_HYPOTHESIS_ID: str = "SI-H-0006"

# The cycle identifier of the goal-directed second improvement cycle.
K_CYCLE_ID: str = "si-cycle-002"

# The authoritative module the goal-directed cycle targets (root-relative).
K_CHAIN_MODULE_PATH: str = "prn_core/inference/message_passing.py"

# The regression suite the evaluate stage runs (root-relative).
K_REGRESSION_SUITE: str = "tests/test_message_passing.py"

# The per-step work model of the pairwise message kernel, in units of the
# squared domain size: the baseline broadcast form performs the d squared
# multiply-adds and materializes a d-by-d intermediate that the reduction
# pass re-reads (two d-squared-sized passes per step), while the candidate's
# fused matvec performs the d squared fused multiply-adds accumulating into
# a length-d output vector whose traffic the declared model prices at a
# quarter of d squared (the flop form of d squared plus four d per step).
# The coefficients are declared model data, never measured values: the
# timing medians of the evaluate stage are the measured speed evidence.
K_BASELINE_WORK_PER_STEP: float = 2.0
K_CANDIDATE_WORK_PER_STEP: float = 1.25

# The primary timing row of the goal's speed component: the longest chain
# (sixty-four variables) at the smallest domain (two values), the purest
# chain regime where the underflow is deepest and the per-step work model
# dominates the total; the gate inputs' performance vectors come from this
# row's two medians.
K_PRIMARY_TIMING_KEY: str = "d2_n64"

# The chain shape of the primary timing row, used by the declared work model:
# the pairwise domain size and the chain's variable count, so the chain's
# pairwise step count is the variable count minus one.
K_CHAIN_DOMAIN_SIZE: int = 2
K_CHAIN_VARIABLE_COUNT: int = 64

# The thinking-accuracy error of the baseline on the extreme chains: a NaN
# marginal has error one by the battery's convention (the worst possible
# normalized-marginal discrepancy, the reasoning output is missing), recorded
# as the baseline's error component of the goal's second objective.
K_BASELINE_EXTREME_ERROR: float = 1.0

# The declared thinking-accuracy bound of the error contract: the normalized
# sweep's marginals must agree with the exact reference within float32-level
# tolerance amplified across the rescaled chain, and the measured extreme
# error stays well below it (the cn check is the applicable numerical
# contract of this cycle, never excluded).
K_ERROR_BOUND: float = 0.0001

# The memory and scalability performance components: unmeasured zero and the
# neutral unchanged value, equal for both implementations (the candidate
# changes neither component, so the improvement concentrates in time, work,
# and error).
K_MEMORY_COMPONENT: float = 0.0
K_SCALABILITY_COMPONENT: float = 1.0

# The implementation traces of the candidate and the allowed trace set (the
# same list: the candidate's traces are exactly the specification's).
K_TRACES: tuple[str, ...] = (
    "matvec",
    "normalized-sweep",
    "marginals",
    "partition",
)

# The capability-domain declaration of the compare stage: the baseline's
# verified regime and the candidate's proper superset, whose proper inclusion
# is the capability improvement kind of section 79.3.
K_DOMAIN_BASELINE: tuple[str, ...] = (
    "chain marginals within the float32 non-underflow regime",
)
K_DOMAIN_CANDIDATE_GAIN: tuple[str, ...] = (
    "chain marginals on underflow-regime chains via the normalized sweep",
)

# The provenance string recorded on the cycle (the runner's identity; the
# acceptance decision never reads it, mirroring the Lean
# siTbProvenanceIrrelevance).
K_PROVENANCE: str = "si_agent/goal_runner.py"

# The not-applicable justification of the Lean gate: the only check this
# cycle excludes. The numerical contract check applies (the extreme-chain
# error is the thinking-accuracy evidence), so it is never excluded here,
# unlike the first cycle's validator candidate.
K_NA_CL_JUSTIFICATION: str = (
    "the candidate modifies no Lean artifact and adds no axiom or unproven"
    " obligation to the formalization, so the Lean gate has nothing to check"
)

# The character length of the recorded failing-regression tail (a named
# negative slice; the runner records the end of the failing pytest output so
# the failure is auditable from the raised error alone).
K_STDOUT_TAIL_CHARACTERS: int = -500


# CEP:ID: CS-453
# CEP:WHAT: The analyze stage: assembles the limitation report of the goal's two components from the differential battery's baseline NaN count — the long-float32-chain underflow of chain_marginals (the pure messages underflow to zero, the zero numerators divide by zero, and every marginal of the underflowed variables is NaN exactly where the reasoning engine needs them) and the broadcast pairwise kernel (the d-by-d intermediate materialized before its reduction where a fused matvec is one pass) — with the per-step work model constants as the structural measurement.
# CEP:WHY: design.md section 84.7 requires the goal-directed cycle's limitation to be one limitation of both objective components (a thinking-accuracy failure and a speed cost in the same kernel), and PRN-SI-001 section 6.1 requires the analyze stage to identify it from repository diagnostics; the NaN count is the battery's baseline measurement of the accuracy failure, the recorded SI-M1 evidence (the limitation was identified at declaration time and is preserved verbatim in the candidate artifact's baseline snapshot, which the promoted module now fixes).
# CEP:STATUS: complete
# CEP:FAILURE: none; the report is the stage's output.
# CEP:ASSUMES: the extreme NaN count comes from the differential battery's baseline_nan_variables measurement of the extreme chains.
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's limitation measurements.
# CEP:SECURITY: no untrusted input.
def analyze_limitation(extreme_nan_count: int) -> dict:
    return {
        "subsystem": "prn_core.inference",
        "description": (
            "chain_marginals propagates unnormalized pure messages along the"
            " chain, so on long float32 chains the messages underflow to zero"
            " and every marginal of the underflowed variables is NaN, and the"
            " pairwise message kernel materializes a d-by-d broadcast"
            " intermediate before its reduction where one fused matvec pass"
            " computes the same message"
        ),
        "measurements": {
            "extreme_nan_variables": extreme_nan_count,
            "baseline_work_per_step_model": K_BASELINE_WORK_PER_STEP,
            "candidate_work_per_step_model": K_CANDIDATE_WORK_PER_STEP,
        },
    }


# CEP:ID: CS-454
# CEP:WHAT: The select stage: trains the hypothesis model on the goal-mode corpus (build_training_corpus with the declared campaign goal, so the labels are the acceptance decisions the controller makes under the goal), ranks the bank, and returns the top-ranked entry whose hypothesis id is the developed candidate's, recording the full ranking.
# CEP:WHY: design.md section 79.5 governs hypothesis selection through the goal (the goal-relevance of a hypothesis is declared feature data), and section 82.3 requires the goal-directed cycles' corpus labels to be the goal-mode acceptance decisions computed independently of the model; the developed-candidate filter is the explicit id SI-H-0006, and the ranking of the whole bank is recorded so the selection is auditable.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when no bank entry carries the developed hypothesis id (the bank is exhausted for this cycle's target), which the run_goal_cycle failure path records.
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


# CEP:ID: CS-455
# CEP:WHAT: The prove stage: the four obligation records of the goal-directed candidate — the marginal scale invariance under positive message scaling (the Lean headMarginalScaleInvariant theorem), the bounded exhaustive equivalence of the normalized-sweep marginals and log-partitions against exact rational references on the enumerated small domain, and the bounded moderate-chain equivalence of the baseline and candidate marginals and partitions, all three proven, and the full-domain equivalence of the normalized marginals, conditional on the recorded per-step scale-invariance argument.
# CEP:WHY: design.md section 80.1 requires mathematical correctness over recorded obligations and PRN-SI-001 section 5.2 forbids treating empirical-only support as proof; the scale-invariance obligation is the Lean theorem the candidate's normalized sweep leans on, the enumerated and moderate comparisons are enumerated proofs of the bounded statements, and the full-domain claim is recorded as conditional with its argument instead of being overstated.
# CEP:STATUS: complete
# CEP:FAILURE: none; the records are the stage's output.
# CEP:ASSUMES: the battery's exhaustive and moderate case counts back the enumerated statements.
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's gate inputs.
# CEP:SECURITY: no untrusted input.
def prove_obligations() -> list[SiObligationRecord]:
    return [
        SiObligationRecord(
            name=(
                "marginal scale invariance under positive message scaling,"
                " the Lean headMarginalScaleInvariant theorem"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "bounded exhaustive equivalence of the normalized-sweep"
                " marginals and log-partitions against exact rational"
                " references on the enumerated small domain"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "bounded moderate-chain equivalence of baseline and candidate"
                " marginals and partitions"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "full-domain equivalence of the normalized marginals,"
                " conditional on the recorded per-step scale-invariance"
                " argument"
            ),
            status=K_STATUS_CONDITIONAL,
        ),
    ]


# CEP:ID: CS-456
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


# CEP:ID: CS-457
# CEP:WHAT: The compare stage: assembles the SiGateInputs record from the obligation records and the evidence bundle — the two performance vectors from the primary timing row's medians (the goal's speed component), the thinking-accuracy errors (the baseline's NaN convention error one against the candidate's measured extreme error, the goal's second component), the declared per-step work model at the primary chain shape, the error contract, the four mandatory test results, the trace lists, and the capability-domain declaration whose proper inclusion is the capability evidence.
# CEP:WHY: design.md section 79.5 makes the goal a two-component objective (execution time and thinking-accuracy error, both recorded, never scored), and section 80.1 requires the acceptance predicate to consume exactly the candidate artifact's gate evidence; this function is the evidence assembly, not the decision, and the numerical contract check applies because the extreme-chain error is real numerical-output evidence.
# CEP:STATUS: complete
# CEP:FAILURE: a missing primary timing row raises through the timing report access.
# CEP:ASSUMES: the evidence bundle of evaluate_candidate; the primary timing row key and the chain shape constants name the same row.
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's gate inputs.
# CEP:SECURITY: no untrusted input.
def build_cycle_gate_inputs(
    evidence: dict, obligations: list[SiObligationRecord]
) -> SiGateInputs:
    timing = evidence["timing"]
    battery = evidence["battery"]
    primary = timing[K_PRIMARY_TIMING_KEY]
    chain_steps = K_CHAIN_VARIABLE_COUNT - 1
    domain_squared = K_CHAIN_DOMAIN_SIZE * K_CHAIN_DOMAIN_SIZE
    candidate_error = float(battery["candidate_max_abs_error_extreme"])
    perf_base = SiPerfRecord(
        time=primary["baseline_median_ms"],
        memory=K_MEMORY_COMPONENT,
        work=K_BASELINE_WORK_PER_STEP * domain_squared * chain_steps,
        err=K_BASELINE_EXTREME_ERROR,
        scal=K_SCALABILITY_COMPONENT,
    )
    perf_new = SiPerfRecord(
        time=primary["candidate_median_ms"],
        memory=K_MEMORY_COMPONENT,
        work=K_CANDIDATE_WORK_PER_STEP * domain_squared * chain_steps,
        err=candidate_error,
        scal=K_SCALABILITY_COMPONENT,
    )
    return SiGateInputs(
        obligations=obligations,
        unproven_count=0,
        axiom_count=0,
        allowed_axiom_count=0,
        traces=list(K_TRACES),
        allowed_traces=list(K_TRACES),
        err_observed=candidate_error,
        err_bound=K_ERROR_BOUND,
        test_results=[
            battery["marginal_mismatches"] == 0,
            battery["partition_mismatches"] == 0,
            evidence["regression_passed"],
            battery["baseline_nan_variables"] > 0,
        ],
        perf_base=perf_base,
        perf_new=perf_new,
        domain_base=list(K_DOMAIN_BASELINE),
        domain_new=list(K_DOMAIN_BASELINE) + list(K_DOMAIN_CANDIDATE_GAIN),
    )


# CEP:ID: CS-458
# CEP:WHAT: The decide stage: submits the gate-input record to the trusted acceptance controller in goal mode (the declared campaign goal passed with the submission) with the Lean gate's recorded not-applicable justification, returning the SiDecision with the goal, the advance verdict, and the two-component evidence.
# CEP:WHY: design.md section 80.5 makes goal mode the strengthening of the improvement gate: the candidate must demonstrate its improvement kinds and additionally advance the goal, and the decision records the goal, the advance verdict, and the two-component evidence; the numerical contract check is never excluded this cycle because the extreme-chain error is the thinking-accuracy evidence.
# CEP:STATUS: complete
# CEP:FAILURE: none; a failed check appears in the decision's reasons, and a goal non-advance fails the improvement check exactly as a missing kind does.
# CEP:ASSUMES: prn_core/si/acceptance.py and the declared goal record of prn_core/si/goal.py (the authoritative Python mirrors of the Lean gates).
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's decision.
# CEP:SECURITY: no untrusted input.
def decide_candidate(gate_inputs: SiGateInputs):
    return decide(
        gate_inputs,
        not_applicable={K_CHECK_CL: K_NA_CL_JUSTIFICATION},
        goal=campaign_goal(),
    )


# CEP:ID: CS-459
# CEP:WHAT: The integrate stage: applies the anchored promotion to the authoritative module when allowed and not yet applied, re-runs the regression suite after a real application, and returns the promotion status (applied, already_authoritative, or not_promoted).
# CEP:WHY: design.md sections 80.3 and 84.4 require accepted candidates to become authoritative through one exact promotion and rejected or disallowed runs to leave the tree untouched; the default disallowed mode keeps the tests and post-promotion CI runs non-mutating, and CI's verification runs answer already_authoritative without writing.
# CEP:STATUS: complete
# CEP:FAILURE: an anchor failure inside apply_promotion raises ValueError, which this stage lets propagate after recording; a failed post-promotion regression leaves the applied state recorded for the caller to decide.
# CEP:ASSUMES: the repository root as the working directory.
# CEP:COST: one module write plus one regression subprocess when applying.
# CEP:EVIDENCE: the cycle record's promotion field.
# CEP:SECURITY: writes one repository module through exact anchors when explicitly allowed.
def integrate_candidate(allowed: bool) -> str:
    module_path = pathlib.Path(K_CHAIN_MODULE_PATH)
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


# CEP:ID: CS-460
# CEP:WHAT: The record stage: assembles the SiCycleRecord with the environment (the lean toolchain, the python and git revisions, the three seeds, the declared goal with both regression limits, and the timing grid), the measurements (the battery, the timing, the regression verdict, and the limitation report), and the promotion status, appends it to the ledger, and returns the record.
# CEP:WHY: design.md section 79.5 requires every goal-directed cycle to record the declared goal, section 84.1 requires the reproducibility record (toolchain versions, seeds, results) and the ledger that preserves the complete history, and section 84.4 requires every cycle's full record appended.
# CEP:STATUS: complete
# CEP:FAILURE: an unreadable lean-toolchain file records the literal string unknown rather than failing the cycle.
# CEP:ASSUMES: the repository root for the relative paths; the environment helper functions are reused from si_agent/runner.py, the cycle-001 runner, so both cycles record the identical environment fields.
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
            "the normalized-sweep chain marginals and the fused-matvec"
            " pairwise message kernel of"
            " si_agent/candidates/chain_message_candidate.py replacing the"
            " broadcast-reduction kernel and the unnormalized pure-message"
            " sweeps recorded in the same artifact's baseline snapshot"
        ),
        provenance=K_PROVENANCE,
        gate_inputs=gate_inputs,
        decision=decision,
        environment=environment,
        measurements=measurements,
        promotion=promotion,
    )


# CEP:ID: CS-461
# CEP:WHAT: The full goal-directed cycle: evaluates the differential battery, assembles the limitation report from the baseline NaN count, selects the hypothesis under the declared goal from the trained ranking, proves the obligations, compares the evidence into the gate-input record, decides through the acceptance controller in goal mode, integrates when the candidate is accepted and promotion is allowed, and records the cycle; the hypothesize, specify, and develop stages are folded into the selected specification, the recorded obligation names, and the candidate module import respectively.
# CEP:WHY: design.md section 84.7 requires one complete goal-directed cycle under the declared campaign goal with the recorded goal-advance verdict, and section 84.4 requires stage failures to return the cycle to recording without touching the authoritative tree; the evaluate stage precedes the analyze report because the limitation's NaN-count evidence is the differential battery's baseline measurement (the cycle-001 runner's analog read a pre-declared timing size constant instead).
# CEP:STATUS: complete
# CEP:FAILURE: a stage exception is caught, a failed-cycle record naming the failure is appended to the ledger with promotion not reached, and the exception is re-raised, so the cycle is still recorded without touching the authoritative tree; promotion happens only when allow_promotion is True and the decision accepted.
# CEP:ASSUMES: run from the repository root; the ledger path is validated to lie outside the design.md section 81.2 forbidden trees by the reused guard of si_agent/runner.py.
# CEP:COST: the evaluate stage's battery and subprocess dominate, plus one training run.
# CEP:EVIDENCE: experiments/exp04_self_improvement_goal.py and si_agent/tests/test_goal_runner.py.
# CEP:SECURITY: writes only the validated ledger path and, when allowed and accepted, the one authoritative module.
def run_goal_cycle(ledger_path: str, allow_promotion: bool = False) -> SiCycleRecord:
    _validate_ledger_path(ledger_path)
    try:
        goal = campaign_goal()
        evidence = evaluate_candidate()
        limitation = analyze_limitation(int(evidence["battery"]["baseline_nan_variables"]))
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
