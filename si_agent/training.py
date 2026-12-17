# CEP:FILE: si_agent/training.py
# CEP:WHAT: The seeded training pipeline of the PRN-SI hypothesis scorer (design.md sections 82.3 and 84.2): a guarded import of the authoritative acceptance side, the documented deterministic mapping from the seven hypothesis features to the SiGateInputs record of the shared finite model (the goal-directed expected time gain maps into the time reduction and the goal-directed expected accuracy gain maps into the error reduction of the candidate's performance vector), the seeded synthetic training corpus whose labels the acceptance predicate itself computes — the plain decisions when no goal is declared, and the goal-mode acceptance decisions (decide with the declared campaign goal) when one is passed, so goal-directed cycles train on exactly what the authoritative controller accepts under the goal — and the train_model entry point returning the final parameters with the per-epoch loss history.
# CEP:WHY: design.md section 82.3 requires initial training to use seeded synthetic cycles with independently computed outcome labels (simulated acceptance decisions generated from the acceptance predicate itself, never from the model) with recorded provenance, requires the goal-directed cycles' corpus labels to be the goal-mode acceptance decisions under the declared campaign goal, and section 84.2 places this pipeline in si_agent/training.py; the one-directional import of prn_core.si is the trust boundary of design.md sections 81.1 and 81.3 (prn_core never imports si_agent), so the goal record is a pass-through to the authoritative decide and the label is never computed on the agent side.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: build_training_corpus raises ImportError with the documented contract message when prn_core.si.acceptance or prn_core.si.records is not importable (the parallel authoritative module lands in the same wave; the test suite skips cleanly until it exists), raises ValueError for a non-integer or boolean seed, and surfaces the controller's own goal-record guards (the TypeError and ValueError of prn_core/si/goal.py's validation) when a malformed goal is passed through to decide; gate_inputs_from_features raises ValueError for malformed features; train_model surfaces the corpus and trainer guards unchanged.
# CEP:ASSUMES: the prn_core.si.records field names follow the shared finite model of formal/PrnCore/SI/Basic.lean in snake_case (SiGateInputs with obligations, unproven_count, axiom_count, allowed_axiom_count, traces, allowed_traces, err_observed, err_bound, test_results, perf_base, perf_new, domain_base, domain_new, input_support_base, input_support_new; SiObligationRecord with name and status; SiPerfRecord with the five lower-is-better components time, memory, work, err, scal), the statuses are the strings 'proven' and 'unproven' of the Lean proof-status vocabulary, prn_core.si.acceptance.decide returns a decision record with the accepted boolean and accepts the goal argument of prn_core.si.goal.SiCampaignGoal (imported here only for the goal pass-through's type annotation), and decide validates the goal record itself so the corpus never revalidates it; the whole mapping lives in one function so any field-name deviation is a single-point correction that fails loudly at construction.
# CEP:COST: the corpus is K_CORPUS_ROWS uniform draws plus K_CORPUS_ROWS acceptance decisions (plain or goal mode); training is the declared epoch count of full-batch gradient steps inside one scan.
# CEP:EVIDENCE: si_agent/tests/test_training.py (corpus determinism, provenance, plain and goal-mode label recomputation, and train_model determinism).
# CEP:SECURITY: no untrusted input; the agent calls the acceptance controller only to compute training labels, never from inside its own candidate evaluation (design.md section 80.4).

"""Seeded, acceptance-labeled training for the hypothesis scorer (design.md 82.3).

The corpus labels are the acceptance predicate's own decisions: plain
decisions when no goal is declared, and the goal-mode acceptance decisions
(design.md section 82.3) when a campaign goal is passed, so goal-directed
cycles train on what the authoritative controller accepts under the goal.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import jax
import jax.numpy as jnp

from si_agent.hypothesis_model import K_FEATURE_COUNT
from si_agent.hypothesis_model import K_MODEL_SEED
from si_agent.hypothesis_model import K_TRAINING_EPOCHS
from si_agent.hypothesis_model import HypothesisModelParams
from si_agent.hypothesis_model import _fit
from si_agent.hypothesis_model import _validated_feature_values
from si_agent.hypothesis_model import init_params
from si_agent.hypotheses import K_FEATURE_NAMES

if TYPE_CHECKING:
    # The authoritative campaign-goal record, imported only for the goal
    # parameter's annotation (a typing-only import so the module import
    # itself stays free of the guarded prn_core.si dependency); the label
    # computation passes the record through to prn_core.si.acceptance.decide,
    # whose own goal guards validate it (design.md section 82.3).
    from prn_core.si.goal import SiCampaignGoal

# Fixed seed of the seeded synthetic corpus (design.md section 82.3).
K_CORPUS_SEED: int = 20261218

# Row count of the seeded synthetic corpus.
K_CORPUS_ROWS: int = 64

# Key count of the corpus key split: the feature matrix key and the no-claim mask key.
K_CORPUS_KEY_COUNT: int = 2

# Index of the split key that draws the feature matrix.
K_FEATURE_KEY_INDEX: int = 0

# Index of the split key that draws the no-claim mask.
K_NO_GAIN_KEY_INDEX: int = 1

# Fraction of rows drawn as no-claim rows (the three gain features zeroed)
# so the improvement check is the deciding failing check for a declared
# fraction of the corpus instead of never firing.
K_NO_GAIN_FRACTION: float = 0.25

# Column indices of the declared features inside the sampled matrix (schema
# order): the two goal-directed gains and the capability gain occupy the
# three middle columns.
K_TIME_GAIN_COLUMN: int = 2
K_ACCURACY_GAIN_COLUMN: int = 3
K_CAPABILITY_GAIN_COLUMN: int = 4

# The expected-gain columns that the no-claim mask zeroes (both goal-directed
# gains plus the capability gain), so a no-claim row demonstrates no
# improvement kind at all.
K_GAIN_COLUMNS: tuple[int, ...] = (
    K_TIME_GAIN_COLUMN,
    K_ACCURACY_GAIN_COLUMN,
    K_CAPABILITY_GAIN_COLUMN,
)

# Column axis of the stacked feature matrix.
K_COLUMN_AXIS: int = 1

# Verification-cost threshold above which the regression-guard obligation is
# left unproven (the Cm and Cl gate inputs of the shared finite model).
K_UNPROVEN_THRESHOLD: float = 0.5

# The disclosed Lean axiom allowance of the synthetic candidate.
K_ALLOWED_AXIOM_COUNT: int = 2

# Scale mapping the risk feature into the observed numerical error.
K_ERROR_SCALE: float = 0.5

# The numerical contract's declared error bound (the Cn gate input).
K_ERROR_BOUND: float = 0.25

# Mandatory tests of the synthetic candidate's empirical battery.
K_TEST_TOTAL: int = 2

# Severity threshold above which one mandatory battery test fails (Ce).
K_SEVERITY_TEST_THRESHOLD: float = 0.5

# Capability-gain threshold above which the verified capability domain grows.
K_CAPABILITY_THRESHOLD: float = 0.5

# Baseline time cost of the synthetic subsystem, before the severity weight.
K_BASE_TIME: float = 1.0

# Baseline memory cost, before the locality weight.
K_BASE_MEMORY: float = 1.0

# Baseline computational work (equal in the candidate and the baseline).
K_BASE_WORK: float = 1.0

# Baseline numerical error component, before the expected-accuracy-gain
# reduction of the candidate's error component.
K_BASE_ERROR: float = 0.1

# Baseline scalability cost (equal in both performance vectors).
K_BASE_SCALABILITY: float = 1.0

# Time weight of severity in the baseline performance vector: a severe
# limitation makes the baseline slower.
K_SEVERITY_TIME_WEIGHT: float = 1.0

# Memory weight of locality in the baseline performance vector.
K_LOCALITY_MEMORY_WEIGHT: float = 0.5

# The full fraction before the time-gain reduction.
K_FULL_FRACTION: float = 1.0

# The time-reduction fraction the synthetic candidate claims: the expected
# time gain itself (the strict improvement of the baseline time cost).
K_TIME_REDUCTION: float = 1.0

# The error-reduction fraction the synthetic candidate claims from its
# expected thinking-accuracy gain, mirroring the time gain's reduction of
# the time component: the accuracy gain itself reduces the baseline error
# component (the campaign goal's second objective component, design.md
# section 79.5).
K_ACCURACY_ERROR_SCALE: float = 1.0

# Obligation names and proof statuses of the synthetic candidate.
K_CORE_OBLIGATION_NAME: str = "correctness:core"
K_REGRESSION_OBLIGATION_NAME: str = "correctness:regression-guard"
K_STATUS_PROVEN: str = "proven"
K_STATUS_UNPROVEN: str = "unproven"

# Implementation trace vocabulary of the synthetic candidate (Ci passes).
K_CORE_TRACE: str = "trace:core"
K_EXTENDED_TRACE: str = "trace:extended"

# Verified capability domain entries (the improvement check of kind A).
K_BASELINE_DOMAIN: str = "domain:baseline"
K_CAPABILITY_DOMAIN: str = "domain:capability"

# Supported input domain entries (equal in candidate and baseline).
K_BASELINE_SUPPORT: str = "support:baseline"

# The generator kind recorded in the corpus provenance.
K_CORPUS_GENERATOR: str = "synthetic-seeded"

# The documented label rule recorded in the corpus provenance when no
# campaign goal is declared (the plain acceptance decisions).
K_LABEL_RULE: str = (
    "label = 1.0 if prn_core.si.acceptance.decide("
    "si_agent.training.gate_inputs_from_features(features)).accepted else 0.0"
    " (design.md section 82.3: the label comes from the acceptance predicate"
    " itself, never from the model); the gate inputs follow the documented"
    " mapping: verification cost sets the regression-guard obligation status"
    " and the unproven count, severity sets one mandatory test result, risk"
    " sets the observed numerical error against the declared bound, the"
    " expected capability gain grows the verified capability domain, and"
    " severity, locality, the expected time gain, and the expected accuracy"
    " gain set the two performance vectors (the time gain reduces the time"
    " component and the accuracy gain reduces the error component)"
)

# The documented goal-mode label rule recorded in the corpus provenance when
# a campaign goal is declared: the goal-mode acceptance decisions of
# design.md section 82.3 (the same acceptance predicate with the goal).
K_GOAL_LABEL_RULE: str = (
    "label = 1.0 if prn_core.si.acceptance.decide("
    "si_agent.training.gate_inputs_from_features(features), goal=goal)"
    ".accepted else 0.0 (design.md section 82.3: for goal-directed cycles"
    " the corpus labels are the goal-mode acceptance decisions under the"
    " declared campaign goal, computed independently of the model)"
)

# The authoritative functions the corpus consumes, recorded in the provenance.
K_SI_FUNCTIONS: tuple[str, ...] = (
    "prn_core.si.acceptance.decide",
    "prn_core.si.records.SiGateInputs",
    "prn_core.si.records.SiObligationRecord",
    "prn_core.si.records.SiPerfRecord",
)


# CEP:ID: CS-394
# CEP:WHAT: The guarded import of the authoritative acceptance side: prn_core.si.records (SiGateInputs, SiObligationRecord, SiPerfRecord) and prn_core.si.acceptance (decide), raising ImportError with the documented contract when either module is missing.
# CEP:WHY: design.md sections 81.1 and 81.3 make the dependency one-directional (the agent imports the acceptance controller; prn_core never imports si_agent), and the parallel wave writes prn_core/si concurrently with this directory, so the import failure must name the documented contract instead of leaking an opaque stack trace.
# CEP:STATUS: complete
# CEP:FAILURE: raises ImportError naming the expected modules and the design references when prn_core.si.acceptance or prn_core.si.records is not importable.
# CEP:ASSUMES: prn_core is importable from the repository root (the tests run with PYTHONPATH=.).
# CEP:COST: one import attempt per corpus build; cached by Python's module system afterwards.
# CEP:EVIDENCE: si_agent/tests/test_training.py skips cleanly before the sibling lands and exercises the corpus once it lands.
# CEP:SECURITY: first-party imports only; no dynamic import of untrusted modules.
def _import_si_modules():
    try:
        from prn_core.si.records import SiGateInputs
        from prn_core.si.records import SiObligationRecord
        from prn_core.si.records import SiPerfRecord
        from prn_core.si.acceptance import decide
    except ImportError as error:
        raise ImportError(
            "si_agent.training requires the authoritative acceptance side of"
            " design.md sections 80 and 84.1: prn_core.si.records"
            " (SiGateInputs, SiObligationRecord, SiPerfRecord) and"
            " prn_core.si.acceptance (decide). The prn_core/si package is not"
            f" importable in this checkout yet: {error}. The documented"
            " contract of the parallel module is the SiGateInputs structure"
            " of formal/PrnCore/SI/Basic.lean in snake_case and decide"
            " returning a decision record with the accepted boolean."
        ) from error
    return SiGateInputs, SiObligationRecord, SiPerfRecord, decide


# CEP:ID: CS-395
# CEP:WHAT: The documented deterministic mapping from one seven-feature hypothesis vector to the SiGateInputs record of the shared finite model: the verification cost sets the regression-guard obligation's status and the unproven count (Cm and Cl), the severity sets one mandatory test result (Ce), the risk sets the observed numerical error against the declared bound (Cn), the expected capability gain grows the verified capability domain (the improvement check of kind A), and the severity, the locality, and the two goal-directed expected gains set the two rational performance vectors (kind B and kind C): the expected time gain reduces the candidate's time component exactly as before, and the expected accuracy gain reduces the candidate's error component (the campaign goal's thinking-accuracy objective, design.md sections 79.5 and 82.1).
# CEP:WHY: design.md section 82.3 requires the training labels to come from the acceptance predicate on gate inputs derived deterministically from the features, and design.md section 82.1 declares one expected-gain feature per goal component so both goal-directed gains must reach the performance evidence the predicate reads; concentrating the whole mapping in one function makes the derivation exactly the documented rule that the provenance records and the tests recompute, and it exercises every one of the six checks somewhere in the corpus (a no-claim row fails the improvement check, a severe row fails Ce, a costly row fails Cm and Cl, and a risky row fails Cn).
# CEP:STATUS: complete
# CEP:FAILURE: malformed features raise ValueError through the shared schema guard; a field-name deviation in the sibling records raises loudly at construction (TypeError), never silently.
# CEP:ASSUMES: the field names and statuses follow formal/PrnCore/SI/Basic.lean as declared in the module header; decide is deterministic in its gate inputs (the sibling contract).
# CEP:COST: constant per row; no randomness.
# CEP:EVIDENCE: si_agent/tests/test_training.py::test_labels_are_acceptance_derived (the plain decisions) and si_agent/tests/test_training.py::test_goal_mode_corpus_labels_are_goal_mode_decisions (the goal-mode decisions on the same mapping).
# CEP:SECURITY: no untrusted input; the gate inputs are synthetic label-computation evidence only, never a real candidate submission.
def gate_inputs_from_features(features):
    values = _validated_feature_values(features)
    (
        severity,
        locality,
        expected_time_gain,
        expected_accuracy_gain,
        expected_capability_gain,
        verification_cost,
        risk,
    ) = values
    SiGateInputs, SiObligationRecord, SiPerfRecord, _decide = _import_si_modules()
    unproven = verification_cost > K_UNPROVEN_THRESHOLD
    obligations = [
        SiObligationRecord(name=K_CORE_OBLIGATION_NAME, status=K_STATUS_PROVEN),
        SiObligationRecord(
            name=K_REGRESSION_OBLIGATION_NAME,
            status=(K_STATUS_UNPROVEN if unproven else K_STATUS_PROVEN),
        ),
    ]
    failing_tests = severity > K_SEVERITY_TEST_THRESHOLD
    test_results = [not failing_tests] * K_TEST_TOTAL
    capability_growth = expected_capability_gain > K_CAPABILITY_THRESHOLD
    domain_base = [K_BASELINE_DOMAIN]
    domain_new = domain_base + ([K_CAPABILITY_DOMAIN] if capability_growth else [])
    base_time = K_BASE_TIME + K_SEVERITY_TIME_WEIGHT * severity
    base_memory = K_BASE_MEMORY + K_LOCALITY_MEMORY_WEIGHT * locality
    candidate_time = base_time * (
        K_FULL_FRACTION - K_TIME_REDUCTION * expected_time_gain
    )
    base_error = K_BASE_ERROR
    candidate_error = base_error * (
        K_FULL_FRACTION - K_ACCURACY_ERROR_SCALE * expected_accuracy_gain
    )
    perf_base = SiPerfRecord(
        time=base_time,
        memory=base_memory,
        work=K_BASE_WORK,
        err=base_error,
        scal=K_BASE_SCALABILITY,
    )
    perf_new = SiPerfRecord(
        time=candidate_time,
        memory=base_memory,
        work=K_BASE_WORK,
        err=candidate_error,
        scal=K_BASE_SCALABILITY,
    )
    return SiGateInputs(
        obligations=obligations,
        unproven_count=(1 if unproven else 0),
        axiom_count=0,
        allowed_axiom_count=K_ALLOWED_AXIOM_COUNT,
        traces=[K_CORE_TRACE],
        allowed_traces=[K_CORE_TRACE, K_EXTENDED_TRACE],
        err_observed=K_ERROR_SCALE * risk,
        err_bound=K_ERROR_BOUND,
        test_results=test_results,
        perf_base=perf_base,
        perf_new=perf_new,
        domain_base=domain_base,
        domain_new=domain_new,
        input_support_base=[K_BASELINE_SUPPORT],
        input_support_new=[K_BASELINE_SUPPORT],
    )


# CEP:ID: CS-396
# CEP:WHAT: Builds the seeded synthetic training corpus: one split of the corpus seed's PRNGKey draws the (rows, 7) uniform feature matrix and the no-claim mask, the three gain columns are zeroed on no-claim rows, every label is computed by calling the authoritative acceptance predicate on the gate inputs that the documented mapping derives from that row's features — without the goal argument when goal is None (the plain acceptance decisions) and with the declared campaign goal when one is passed (the goal-mode acceptance decisions of design.md section 82.3, so goal-directed cycles train on what the authoritative controller accepts under the goal) — and the returned provenance dictionary records the generator kind, the seed, the row count, the label rule (plain or goal mode), the goal's name when one is declared, the feature names, the no-claim fraction, and the prn_core.si functions consumed.
# CEP:WHY: design.md section 82.3 requires seeded synthetic cycles with independently computed outcome labels and recorded provenance for every training row, and requires the goal-directed cycles' labels to be the goal-mode acceptance decisions (the same acceptance predicate with the declared campaign goal, computed independently of the model); the no-claim mixture exists so the improvement check is the deciding failing check for a declared fraction of rows instead of never firing, and the provenance makes the corpus auditable as synthetic rather than ledger data and as plain-labeled or goal-labeled.
# CEP:STATUS: complete
# CEP:FAILURE: raises ImportError through the guarded import when the acceptance side is missing, ValueError for a non-integer or boolean seed, and the controller's own goal-record guards (the TypeError or ValueError of prn_core/si/goal.py's validation) when a malformed goal record is passed through to decide; every label is exactly 1.0 (accepted) or 0.0 (rejected); never draws randomness outside the split keys.
# CEP:ASSUMES: decide is deterministic in its gate inputs and validates the goal record itself when one is passed; the goal parameter defaults to None so the plain-label corpus callers (the cycle runner's select stage) are unchanged; the corpus is fixed training data, and replacing it with ledger rows (design.md section 82.3) is a caller decision that the provenance distinguishes.
# CEP:COST: K_CORPUS_ROWS uniform draws plus K_CORPUS_ROWS acceptance decisions (plain or goal mode).
# CEP:EVIDENCE: si_agent/tests/test_training.py (corpus determinism, provenance, the plain label recomputation, and the goal-mode label recomputation).
# CEP:SECURITY: no untrusted input; the acceptance controller is called one-directionally for label computation only, in plain or goal mode alike.
# CEP:TENSOR: matrix float32 (64, 7) row-major; no_claim bool (64,); features_matrix float32 (64, 7).
def build_training_corpus(
    seed: int, goal: SiCampaignGoal | None = None
) -> tuple[list[tuple[tuple[float, ...], float]], dict]:
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer (bools are rejected)")
    _gate_inputs, _obligation_record, _performance_record, decide = _import_si_modules()
    key = jax.random.PRNGKey(seed)
    feature_key, no_gain_key = jax.random.split(key, K_CORPUS_KEY_COUNT)
    matrix = jax.random.uniform(
        feature_key,
        (K_CORPUS_ROWS, K_FEATURE_COUNT),
        dtype=jnp.float32,
    )
    no_gain = jax.random.bernoulli(
        no_gain_key,
        K_NO_GAIN_FRACTION,
        (K_CORPUS_ROWS,),
    )
    columns = [matrix[:, index] for index in range(K_FEATURE_COUNT)]
    for gain_index in K_GAIN_COLUMNS:
        columns[gain_index] = jnp.where(
            no_gain,
            jnp.zeros_like(columns[gain_index]),
            columns[gain_index],
        )
    features_matrix = jnp.stack(columns, axis=K_COLUMN_AXIS)
    rows = []
    for row_index in range(K_CORPUS_ROWS):
        feature_values = tuple(features_matrix[row_index].tolist())
        decision = decide(
            gate_inputs_from_features(feature_values), goal=goal
        )
        label = 1.0 if decision.accepted else 0.0
        rows.append((feature_values, label))
    provenance = {
        "generator": K_CORPUS_GENERATOR,
        "label_rule": (K_LABEL_RULE if goal is None else K_GOAL_LABEL_RULE),
        "prn_core_si_functions": list(K_SI_FUNCTIONS),
        "row_count": K_CORPUS_ROWS,
        "seed": seed,
        "feature_names": list(K_FEATURE_NAMES),
        "no_claim_fraction": K_NO_GAIN_FRACTION,
        "goal_name": ("" if goal is None else goal.name),
    }
    return rows, provenance


# CEP:ID: CS-397
# CEP:WHAT: Trains the hypothesis scorer end to end: builds the fixed seeded plain corpus (no campaign goal declared, the default the cycle runner's select stage consumes), casts it to the (rows, 7) float32 feature matrix and the (rows,) float32 label vector, initializes the parameters from the seed argument, and runs the fixed epoch budget of full-batch gradient steps, returning the final parameters and the per-epoch post-update loss history as Python floats.
# CEP:WHY: design.md section 82.2 requires the model's parameters, the training corpus, and the training configuration to be recorded with every use; train_model fixes all three (the corpus seed constant K_CORPUS_SEED, the seed argument for the initialization, the epoch constant), so two calls with equal arguments are bitwise identical, which the determinism test asserts; goal-directed callers build their corpus through build_training_corpus with the declared goal and train on the returned rows themselves.
# CEP:STATUS: complete
# CEP:FAILURE: surfaces the corpus ImportError and the trainer's ValueError guards unchanged.
# CEP:ASSUMES: the corpus is the fixed seeded synthetic plain corpus (K_CORPUS_SEED, goal None); the seed argument initializes the model only; the loss history follows the post-update convention of the scan (one entry per epoch, the loss after that epoch's update); the corpus provenance is available separately through build_training_corpus.
# CEP:COST: one corpus build plus the declared epoch count of full-batch gradient steps.
# CEP:EVIDENCE: si_agent/tests/test_training.py::test_train_model_is_deterministic.
# CEP:SECURITY: no untrusted input; deterministic.
def train_model(
    seed: int = K_MODEL_SEED, epochs: int = K_TRAINING_EPOCHS
) -> tuple[HypothesisModelParams, list[float]]:
    rows, _provenance = build_training_corpus(K_CORPUS_SEED)
    features = jnp.asarray(
        [list(row[0]) for row in rows],
        dtype=jnp.float32,
    )
    labels = jnp.asarray(
        [row[1] for row in rows],
        dtype=jnp.float32,
    )
    initial = init_params(seed)
    final, history = _fit(initial, features, labels, epochs)
    return final, [float(value) for value in history.tolist()]
