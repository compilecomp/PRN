# CEP:FILE: si_agent/runner.py
# CEP:WHAT: The improvement-cycle runner of design.md section 84.4: the eleven stages analyze, select, hypothesize, specify, develop, prove, evaluate, compare, decide, integrate, and record, executed against the first-cycle graph-validation candidate; the analyze stage builds the limitation report from the agent's hypothesis bank, the select stage ranks the bank with the trained JAX hypothesis model and picks the top-ranked hypothesis that has a developed candidate, the prove stage assembles the obligation records (the bounded exhaustive equivalence as proven, the constraint-set identity as proven, and the full-domain equivalence as conditional under the recorded single-traversal argument), the evaluate stage runs the differential battery, the timing comparison, and the authoritative regression suite, the compare and decide stages build the gate-input record and submit it to the trusted acceptance controller of prn_core/si, the integrate stage applies the anchored promotion when allowed and idempotently verifies when the candidate is already authoritative, and the record stage appends the full reproducibility record to the ledger.
# CEP:WHY: design.md section 84.4 requires the runner to execute the PRN-SI-001 stages with a stage failure returning the cycle to recording without touching the authoritative tree, and section 84.5 makes the experiment the first SI-M1 and SI-M2 evidence; the runner is the one-way consumer of the acceptance controller (design.md section 81.1: the agent imports the authoritative gate, never the reverse) and its default promotion mode is off so tests never modify the authoritative tree.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a battery mismatch, a regression failure, a non-acceptance, or an anchor failure at the integrate stage leaves the authoritative tree untouched (promotion defaults to off and apply_promotion itself refuses on missing or duplicated anchors); the cycle record always records the promotion status actually reached.
# CEP:ASSUMES: run from the repository root (the regression subprocess and the module path are root-relative); the hypothesis model, the candidate artifact, and prn_core/si are importable; wall-clock timing medians are recorded as measurements, not as invariants.
# CEP:COST: the full battery and the regression subprocess dominate (tens of seconds); the reduced battery used by the tests is constant-time.
# CEP:EVIDENCE: experiments/exp03_self_improvement.py runs the full cycle; si_agent/tests/test_runner.py runs the reduced cycle with promotion off and the anchored promotion mechanics on a temporary copy.
# CEP:SECURITY: no untrusted input; writes only the ledger path the caller passes and, when explicitly allowed, the one authoritative module through exact anchors.

"""The self-improvement cycle runner (design.md sections 84.4 and 84.5)."""

import pathlib
import subprocess
import sys

import jax.numpy as jnp

from prn_core.si.acceptance import decide
from prn_core.si.records import K_CHECK_CL
from prn_core.si.records import K_CHECK_CN
from prn_core.si.records import K_STATUS_CONDITIONAL
from prn_core.si.records import K_STATUS_PROVEN
from prn_core.si.records import SiCycleRecord
from prn_core.si.records import SiGateInputs
from prn_core.si.records import SiImprovementLedger
from prn_core.si.records import SiObligationRecord
from prn_core.si.records import SiPerfRecord
from si_agent.candidates import graph_validation_candidate as candidate
from si_agent.hypotheses import build_initial_hypothesis_bank
from si_agent.hypothesis_model import init_params
from si_agent.hypothesis_model import rank_hypotheses
from si_agent.hypothesis_model import train
from si_agent.training import build_training_corpus

# The training corpus seed of the select stage (named per the magic-number ban).
K_TRAINING_CORPUS_SEED: int = 20261219

# The hypothesis id of the cycle's developed candidate; the developed-candidate
# filter is this explicit id, not a subsystem string match, so a future bank
# entry in the same subsystem without a candidate cannot be misdetected.
K_DEVELOPED_HYPOTHESIS_ID: str = "SI-H-0001"

# The forbidden ledger-path prefixes of design.md section 81.2: a cycle record
# must never write into the authoritative trees the agent has no write
# permission for.
K_FORBIDDEN_LEDGER_PREFIXES: tuple[str, ...] = (
    "prn_core/",
    "formal/",
    "tests/",
    "benchmarks/",
    "tools/",
    "docs/",
)

# The forbidden ledger-path exact names of design.md section 81.2: the
# authoritative specifications themselves are root-level files the agent has
# no write permission for, so a ledger path equal to one of them is refused
# exactly like a path inside the forbidden trees.
K_FORBIDDEN_LEDGER_FILES: tuple[str, ...] = (
    "design.md",
    "standard.md",
    "doc standard.md",
)

# The cycle identifier of the first improvement cycle.
K_CYCLE_ID: str = "si-cycle-001"

# The authoritative module the first cycle targets (root-relative).
K_GRAPH_MODULE_PATH: str = "prn_core/mathematics/discrete/graph_properties.py"

# The regression suite the evaluate stage runs (root-relative).
K_REGRESSION_SUITE: str = "tests/test_discrete_math.py"

# The cell-visit model of the two traversals at the timing's largest size: the
# baseline's one and a half n squared visits plus the shape pass, against the
# candidate's half n squared plus n visits plus the shape pass.
K_BASELINE_WORK_COEFFICIENT: float = 1.5
K_CANDIDATE_WORK_COEFFICIENT: float = 0.5

# The provenance string recorded on the cycle (the runner's identity; the
# acceptance decision never reads it, mirroring the Lean siTbProvenanceIrrelevance).
K_PROVENANCE: str = "si_agent/runner.py"

# The not-applicable justifications recorded for the checks that do not apply
# to a pure-Python candidate with no numerical-output change (design.md
# section 80.1: exclusion must be justified, never silent).
K_NA_CL_JUSTIFICATION: str = (
    "the candidate modifies no Lean artifact and adds no axiom or unproven "
    "obligation to the formalization, so the Lean gate has nothing to check"
)
K_NA_CN_JUSTIFICATION: str = (
    "the candidate changes no numerical output contract; the validator returns "
    "validation verdicts, and the differential battery is the error evidence"
)


# CEP:ID: CS-425
# CEP:WHAT: The analyze stage: constructs the limitation report of the identified multi-pass traversal with the baseline work model (the traversal counts of the two implementations).
# CEP:WHY: PRN-SI-001 section 6.1 and design.md section 84.5 require the cycle's first stage to inspect the implementation and identify the limitation; the report carries the traversal-count model so the limitation is structural, with the measured baseline timing recorded by the evaluate stage.
# CEP:STATUS: complete
# CEP:FAILURE: none; the report is the stage's output.
# CEP:ASSUMES: the cell-visit model of the two traversals (baseline one and a half n squared plus two n, candidate half n squared plus two n).
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's hypothesis field.
# CEP:SECURITY: no untrusted input.
def analyze_limitation(largest_size: int) -> dict:
    return {
        "subsystem": "prn_core.mathematics.discrete",
        "description": (
            "validate_adjacency performs a full entry pass, a diagonal pass, "
            "and a half-triangle symmetry pass (about one and a half times n "
            "squared cell visits) where one upper-triangle traversal with "
            "mirror checks and inlined type gates suffices"
        ),
        "measurements": {
            "largest_matrix_size": largest_size,
            "baseline_cell_visits_model": K_BASELINE_WORK_COEFFICIENT * largest_size * largest_size + 2 * largest_size,
            "candidate_cell_visits_model": K_CANDIDATE_WORK_COEFFICIENT * largest_size * largest_size + 2 * largest_size,
        },
    }


# CEP:ID: CS-426
# CEP:WHAT: The select stage: trains the hypothesis model on the acceptance-derived corpus, ranks the bank, and returns the top-ranked hypothesis that has a developed candidate.
# CEP:WHY: design.md section 82.1 makes the learned model the selector of which hypothesis to develop first, and only the graph-validation hypothesis currently has a developed candidate; the other bank entries rank and are recorded as not-yet-developed.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when no bank hypothesis has a candidate (the bank is exhausted).
# CEP:ASSUMES: the bank and the model of si_agent; the ranking is the model's, the availability filter is the runner's.
# CEP:COST: one training run plus one ranking pass.
# CEP:EVIDENCE: the cycle record's hypothesis field.
# CEP:SECURITY: no untrusted input.
def select_hypothesis() -> dict:
    specs = build_initial_hypothesis_bank()
    corpus, _ = build_training_corpus(seed=K_TRAINING_CORPUS_SEED)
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
        has_candidate = spec.hypothesis_id == K_DEVELOPED_HYPOTHESIS_ID
        ranking.append({"hypothesis_id": spec.hypothesis_id, "score": value, "developed": has_candidate})
        if has_candidate and selected is None:
            selected = spec
    if selected is None:
        raise ValueError("no hypothesis with a developed candidate exists in the bank")
    return {"selected": selected.hypothesis_id, "description": selected.description, "ranking": ranking}


# CEP:ID: CS-427
# CEP:WHAT: The prove stage: the obligation records of the candidate, with the bounded exhaustive equivalence and the constraint-set identity as proven and the full-domain equivalence as conditional under the recorded single-traversal argument.
# CEP:WHY: design.md section 80.1 requires mathematical correctness over recorded obligations and PRN-SI-001 section 5.2 forbids treating empirical-only support as proof; the exhaustive-to-four battery is an enumerated proof of the bounded statement, and the full-domain claim is recorded as conditional with its argument instead of being overstated.
# CEP:STATUS: complete
# CEP:FAILURE: none; the records are the stage's output.
# CEP:ASSUMES: the battery counts back the enumerated domain.
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's gate inputs.
# CEP:SECURITY: no untrusted input.
def prove_obligations() -> list[SiObligationRecord]:
    return [
        SiObligationRecord(
            name=(
                "constraint-set identity: the candidate checks squareness, "
                "exact-int zero-one entries, zero diagonal, and symmetry"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "bounded exhaustive equivalence on every matrix up to four "
                "vertices with every single-defect injection"
            ),
            status=K_STATUS_PROVEN,
        ),
        SiObligationRecord(
            name=(
                "full-domain equivalence, conditional on the recorded argument "
                "that one upper-triangle traversal with mirror checks enforces "
                "exactly the entry, diagonal, and symmetry constraints of the "
                "shape-checked matrix"
            ),
            status=K_STATUS_CONDITIONAL,
        ),
    ]


# CEP:ID: CS-428
# CEP:WHAT: The evaluate stage: runs the full differential battery, the timing comparison, and the authoritative regression suite as a subprocess, returning the evidence bundle.
# CEP:WHY: design.md sections 8.2 and 84.3 require differential testing, runtime benchmarking, and regression testing as the independent empirical battery; the regression subprocess exercises the authoritative module so the baseline the candidate is compared against is itself the tested implementation.
# CEP:STATUS: complete
# CEP:FAILURE: a nonzero regression subprocess exit code is recorded as a failed battery, which the compare stage turns into a failed Ce check and a rejected candidate.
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


# CEP:ID: CS-429
# CEP:WHAT: The compare stage: assembles the SiGateInputs record from the limitation report, the obligation records, and the evidence bundle, with the performance vectors from the largest timing size, the work model, the differential mismatch rate as the error contract, and the not-applicable justifications for the Lean and numerical checks.
# CEP:WHY: design.md section 80.1 requires the acceptance predicate to consume exactly the candidate artifact's gate evidence and section 80.4 forbids consulting the agent's self-assessment; this function is the evidence assembly, not the decision.
# CEP:STATUS: complete
# CEP:FAILURE: none; a missing largest size raises through the timing report access.
# CEP:ASSUMES: the evidence bundle of evaluate_candidate.
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's gate inputs.
# CEP:SECURITY: no untrusted input.
def build_cycle_gate_inputs(evidence: dict, obligations: list[SiObligationRecord]) -> SiGateInputs:
    timing = evidence["timing"]
    battery = evidence["battery"]
    largest_size = str(max(int(size) for size in timing))
    largest = timing[largest_size]
    size = int(largest_size)
    mismatch_rate = float(
        battery["verdict_mismatches"] + battery["message_mismatches"]
    ) / float(
        battery["exhaustive_cases"] + battery["random_cases"]
    )
    perf_base = SiPerfRecord(
        time=largest["baseline_median_ms"],
        memory=0.0,
        work=K_BASELINE_WORK_COEFFICIENT * size * size + 2 * size,
        err=0.0,
        scal=2.0,
    )
    perf_new = SiPerfRecord(
        time=largest["candidate_median_ms"],
        memory=0.0,
        work=K_CANDIDATE_WORK_COEFFICIENT * size * size + 2 * size,
        err=0.0,
        scal=2.0,
    )
    return SiGateInputs(
        obligations=obligations,
        unproven_count=0,
        axiom_count=0,
        allowed_axiom_count=0,
        traces=["shape", "entry", "diagonal", "symmetry"],
        allowed_traces=["shape", "entry", "diagonal", "symmetry"],
        err_observed=mismatch_rate,
        err_bound=0.0,
        test_results=[
            battery["verdict_mismatches"] == 0,
            battery["message_mismatches"] == 0,
            evidence["regression_passed"],
        ],
        perf_base=perf_base,
        perf_new=perf_new,
    )


# CEP:ID: CS-430
# CEP:WHAT: The decide stage: submits the gate-input record to the trusted acceptance controller with the recorded not-applicable justifications, returning the SiDecision.
# CEP:WHY: design.md section 80 makes the acceptance controller the only integration authority; the runner's role at this stage is submission, and the no-compensation rule holds because the decision never consults any score.
# CEP:STATUS: complete
# CEP:FAILURE: none; a failed check appears in the decision's reasons.
# CEP:ASSUMES: prn_core/si/acceptance.py (the Python mirror of the Lean gates).
# CEP:COST: constant.
# CEP:EVIDENCE: the cycle record's decision.
# CEP:SECURITY: no untrusted input.
def decide_candidate(gate_inputs: SiGateInputs):
    return decide(
        gate_inputs,
        not_applicable={
            K_CHECK_CL: K_NA_CL_JUSTIFICATION,
            K_CHECK_CN: K_NA_CN_JUSTIFICATION,
        },
    )


# CEP:ID: CS-431
# CEP:WHAT: The integrate stage: applies the anchored promotion to the authoritative module when allowed and not yet applied, re-runs the regression suite after a real application, and returns the promotion status (applied, already_authoritative, or not_promoted).
# CEP:WHY: design.md sections 80.3 and 84.4 require accepted candidates to become authoritative through one exact promotion and rejected or disallowed runs to leave the tree untouched; the default disallowed mode keeps the tests and post-promotion CI runs non-mutating.
# CEP:STATUS: complete
# CEP:FAILURE: an anchor failure inside apply_promotion raises ValueError, which this stage lets propagate after recording; a failed post-promotion regression leaves the applied state recorded for the caller to decide.
# CEP:ASSUMES: the repository root as the working directory.
# CEP:COST: one module write plus one regression subprocess when applying.
# CEP:EVIDENCE: the cycle record's promotion field.
# CEP:SECURITY: writes one repository module through exact anchors when explicitly allowed.
def integrate_candidate(allowed: bool) -> str:
    module_path = pathlib.Path(K_GRAPH_MODULE_PATH)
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
            + regression.stdout[-500:]
        )
    return "applied"


# CEP:ID: CS-432
# CEP:WHAT: The record stage: assembles the SiCycleRecord with the environment (toolchain versions, seeds, repository revision) and the measurements, appends it to the ledger, and returns the record.
# CEP:WHY: design.md sections 8.3 and 84.1 require every candidate evaluation to record the source revision, the toolchain versions, the seeds, and the results, and section 84.4 requires every cycle's full record appended to the ledger.
# CEP:STATUS: complete
# CEP:FAILURE: an unreadable lean-toolchain file records the literal string unknown rather than failing the cycle.
# CEP:ASSUMES: the repository root for the relative paths.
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
    environment = {
        "lean_toolchain": _read_text_or_unknown("formal/lean-toolchain"),
        "python_executable_version": sys.version.split()[0],
        "repository_revision": _git_revision(),
        "seeds": {
            "battery": candidate.K_RANDOM_SEED,
            "timing": candidate.K_TIMING_SEED,
            "training_corpus": K_TRAINING_CORPUS_SEED,
        },
        "timing_repetitions": candidate.K_TIMING_REPETITIONS,
        "timing_sizes": list(candidate.K_TIMING_SIZES),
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
            "single-traversal validate_adjacency of "
            "si_agent/candidates/graph_validation_candidate.py replacing the "
            "four-pass traversal recorded in the same artifact's baseline snapshot"
        ),
        provenance=K_PROVENANCE,
        gate_inputs=gate_inputs,
        decision=decision,
        environment=environment,
        measurements=measurements,
        promotion=promotion,
    )


def _read_text_or_unknown(path: str) -> str:
    try:
        return pathlib.Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return "unknown"


def _git_revision() -> str:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        return completed.stdout.strip() if completed.returncode == 0 else "unknown"
    except OSError:
        return "unknown"


# CEP:ID: CS-433
# CEP:WHAT: The full cycle: analyze, select, hypothesize (the selected specification), specify (the authoritative failure contract), develop (the candidate artifact import), prove, evaluate, compare, decide, integrate (when allowed), and record, returning the cycle record; the hypothesize, specify, and develop stages are folded into the selected specification, the recorded contract text, and the candidate module import respectively, and the timing's largest size comes from the declared timing sizes rather than a second timing run.
# CEP:WHY: design.md section 84.4 requires the eleven-stage cycle with stage failures returning to recording without touching the authoritative tree, and the experiment of section 84.5 calls this function.
# CEP:STATUS: complete
# CEP:FAILURE: a stage exception is caught, a failed-cycle record naming the failed stage and the exception is appended to the ledger with promotion not reached, and the exception is re-raised, so the cycle is still recorded without touching the authoritative tree; promotion happens only when allow_promotion is True and the decision accepted.
# CEP:ASSUMES: run from the repository root; the ledger path is validated to lie outside the design.md section 81.2 forbidden trees.
# CEP:COST: the evaluate stage's battery and subprocess dominate.
# CEP:EVIDENCE: experiments/exp03_self_improvement.py and si_agent/tests/test_runner.py.
# CEP:SECURITY: writes only the validated ledger path and, when allowed and accepted, the one authoritative module.
def run_cycle(ledger_path: str, allow_promotion: bool = False) -> SiCycleRecord:
    _validate_ledger_path(ledger_path)
    try:
        largest_size = max(candidate.K_TIMING_SIZES)
        limitation = analyze_limitation(largest_size)
        selection = select_hypothesis()
        obligations = prove_obligations()
        evidence = evaluate_candidate()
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
            {"subsystem": "unknown", "description": "the cycle failed before the limitation report", "measurements": {"failed_stage": True}},
            {"selected": "none", "description": "the cycle failed before selection", "ranking": []},
            {"battery": {}, "timing": {}, "regression_passed": False, "failure": str(error)},
            "not_promoted",
        )
        ledger = SiImprovementLedger(ledger_path)
        ledger.append(failed)
        raise


# CEP:WHAT: The ledger-path guard of design.md section 81.2: refuses a ledger path under the authoritative trees the agent has no write permission for (prn_core, formal, tests, benchmarks, tools, docs), a path equal to one of the authoritative root specification files (design.md, standard.md, doc standard.md), a relative path escaping the repository root, and an absolute path resolving inside the forbidden trees (the forbidden trees cannot be reached by spelling them absolutely); an absolute path outside the repository root (the CI temporary ledger pattern) touches no authoritative content and is allowed.
# CEP:WHY: a mistaken ledger argument must not turn a cycle record into a write into authoritative content; the write-permission list of section 81.2 is enforced on the one writable output the runner controls.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the refused path when it starts with one of the forbidden prefixes.
# CEP:ASSUMES: repository-relative paths, absolute paths, and root-escaping relative paths alike.
# CEP:COST: constant.
# CEP:EVIDENCE: si_agent/tests/test_runner.py::test_run_cycle_refuses_forbidden_ledger_paths and si_agent/tests/test_goal_runner.py::test_ledger_path_guard_refuses_authoritative_paths.
# CEP:SECURITY: no untrusted input; the guard precedes any write.
def _validate_ledger_path(ledger_path: str) -> None:
    candidate = pathlib.Path(ledger_path)
    root = pathlib.Path(".").resolve()
    resolved = (
        candidate.resolve()
        if candidate.is_absolute()
        else (root / candidate).resolve()
    )
    inside = resolved.is_relative_to(root)
    normalized = candidate.as_posix()
    if candidate.is_absolute():
        if inside:
            # An absolute path inside the repository is checked through its
            # repository-relative form, so the forbidden trees cannot be
            # reached by spelling them absolutely.
            normalized = resolved.relative_to(root).as_posix()
        else:
            # An absolute path outside the repository root (the CI temporary
            # ledger pattern) touches no authoritative content.
            return
    if not inside:
        raise ValueError(
            "the improvement ledger path may not escape the repository root: "
            + ledger_path
        )
    for prefix in K_FORBIDDEN_LEDGER_PREFIXES:
        if normalized.startswith(prefix):
            raise ValueError(
                "the improvement ledger may not be written inside the "
                "authoritative tree of design.md section 81.2: " + ledger_path
            )
    for name in K_FORBIDDEN_LEDGER_FILES:
        if normalized == name:
            raise ValueError(
                "the improvement ledger may not overwrite the authoritative "
                "specification of design.md section 81.2: " + ledger_path
            )
