# CEP:FILE: scripts/train_pvnp_campaign_model.py
# CEP:WHAT: The campaign training continuation run of the P versus NP campaign's wave 2 (the campaign owner's training directive, design.md Part XXI section 85.4 and docs/campaign.md): builds a larger seeded goal-mode corpus whose labels are the goal-mode acceptance decisions of the authoritative controller (the same documented feature mapping of si_agent/training.py and the same decide of prn_core/si/acceptance.py under the declared SI capability goal PRN-SI-GOAL-002, at a larger row count than the wave 1 corpus), resumes the hypothesis model from the persisted wave 1 goal weights of docs/weights/hypothesis_model_goal.json (the training persists across runs exactly as GOAL-001 requirement 7 mandates), trains time-boxed to a declared wall-clock budget with segment checkpointing so the run survives interruption, and persists the trained parameters, the decimated loss history, the full provenance, and the progress record (the held-out evaluation corpus's label agreement and mean squared error before and after the run, against the wave 1 weights) under docs/weights/pvnp_campaign_model.json.
# CEP:WHY: the campaign owner's wave 2 directive orders the model trained for about an hour with the weights committed and the progress inspected; the wave 1 training (scripts/train_hypothesis_model.py) is a fixed 300-epoch run of seconds, so the continuation needs its own time-boxed runner, and GOAL-001 requirement 7 plus design.md section 85.4 require the run to resume from the persisted wave 1 weights (never restarting from the random initialization) and to record the environment-dependent stopping honestly (the wall-clock budget, the epoch count reached, and the decimated loss history) instead of claiming the bitwise determinism of the epoch-boxed runs; the progress record exists because the directive asks how much progress the hour made, and the held-out label agreement against the controller's own decisions is the one honest progress metric the training objective wiring permits (the training objective teaches which candidates the controller admits, plan.md section 2.1; it never decides mathematical truth, GOAL-001 section 3).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: raises ImportError through the guarded reuse of si_agent/training.py if the authoritative acceptance side is not importable; raises ValueError for a non-positive budget, segment length, corpus row count, chunk size, or history stride, for a non-integer or boolean seed, and through the model's own guards for malformed parameters; a missing resume artifact raises FileNotFoundError so the run never silently restarts from random weights; the artifact is written atomically at the end of every segment so a failed write never leaves a partial document.
# CEP:ASSUMES: the repository root is the parent of scripts/; PYTHONPATH covers the repository root; CPU-only JAX with the pinned versions; the corpus labels are computed by the authoritative controller per row (deterministic given the seed and the goal record), so the corpora are reproducible; the training loop is deterministic per epoch (the wave 1 full-batch gradient step unchanged) but the STOPPING CONDITION is wall-clock and therefore environment-dependent, and the artifact records the epochs reached and the elapsed seconds instead of claiming reproducibility of the stopping point; the decimated history (every stride-th epoch) and the stride are recorded together so no entry is silently dropped; the checkpoint file is session working state and is never committed.
# CEP:COST: the declared wall-clock budget (the default 3600 seconds) of full-batch gradient steps on the (rows, 7) corpus in scan chunks of the declared chunk size, plus one label computation per corpus row and per evaluation row; the run is one CPU core.
# CEP:EVIDENCE: the JSON artifact docs/weights/pvnp_campaign_model.json with its provenance and progress record; the held-out agreement recomputation and the smoke training of tests/test_pvnp_campaign_weights.py prove the code path in CI without the hour.
# CEP:SECURITY: no untrusted input; no network; the goal record is the repository's declared policy data, never operator input; the checkpoint carries no secrets.

"""Train the hypothesis model for the P versus NP campaign, time-boxed, from
the persisted wave 1 goal weights, and persist the artifact with its progress
record (the campaign owner's wave 2 training directive).
"""

from __future__ import annotations

import json
import os
import pathlib
import platform
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402

from si_agent.hypothesis_model import (  # noqa: E402
    K_FEATURE_COUNT,
    HypothesisModelParams,
    _fit,
    params_from_json,
    params_to_json,
)
from si_agent.training import (  # noqa: E402
    K_CORPUS_KEY_COUNT,
    K_FEATURE_KEY_INDEX,
    K_GAIN_COLUMNS,
    K_NO_GAIN_FRACTION,
    K_NO_GAIN_KEY_INDEX,
    K_SI_FUNCTIONS,
    gate_inputs_from_features,
)
from prn_core.si.goal import campaign_goal  # noqa: E402

OUT_DIR = REPO / "docs" / "weights"

# The output artifact of the run.
ARTIFACT_NAME = "pvnp_campaign_model.json"

# The wave 1 goal artifact the run resumes from.
RESUME_ARTIFACT_NAME = "hypothesis_model_goal.json"

# The artifact schema version (distinct from the wave 1 artifact's 1.0: this
# schema adds the progress record and the stopping disclosure).
ARTIFACT_VERSION = "2.0"

# The JSON indentation of the written artifact (the wave 1 artifacts' indent).
K_ARTIFACT_JSON_INDENT: int = 2

# The index of the last loss-history entry (the wave 1 artifact's final loss,
# recorded under the post-update convention as the entry after the last epoch).
K_LAST_HISTORY_ENTRY: int = -1

# Seed of the wave 2 campaign training corpus (distinct from the wave 1
# corpus seed 20261218 of si_agent/training.py so the larger corpus is a new,
# seeded draw rather than a repetition of the wave 1 rows).
K_TRAIN_SEED: int = 20261219

# Row count of the wave 2 campaign training corpus.
K_TRAIN_ROWS: int = 2048

# Seed of the held-out evaluation corpus (drawn once, never trained on).
K_EVAL_SEED: int = 20261220

# Row count of the held-out evaluation corpus.
K_EVAL_ROWS: int = 512

# Total wall-clock training budget of the full run, in seconds (the campaign
# owner's about-one-hour directive).
K_BUDGET_SECONDS: float = 3600.0

# Epochs per training chunk (one jax.lax.scan call per chunk; the clock is
# checked between chunks so the stopping is wall-clock, never epoch-fixed;
# the per-chunk wall time grows from well under a second to tens of seconds
# as the parameters approach the trainer's float32 fixed point, where the
# subnormal gradient values slow the pinned CPU backend, so the chunk is kept
# small enough that one chunk's overshoot never endangers a segment call).
K_CHUNK_EPOCHS: int = 262144

# History decimation stride: the loss is recorded every stride-th epoch, so
# the artifact's history stays bounded and its length checks against the epoch
# count exactly (the entry count is the epoch count divided by the stride;
# the chunk size is a multiple of the stride so no chunk boundary drops an
# entry).
K_HISTORY_STRIDE: int = 8192

# The score threshold at which a prediction is read as the accepted label for
# the agreement metric.
K_AGREE_THRESHOLD: float = 0.5

# The checkpoint file of the run (session working state, never committed).
CHECKPOINT_PATH = pathlib.Path("/tmp/pvnp_train_checkpoint.json")

# The label rule recorded in the provenance: the same authoritative
# goal-mode rule of the wave 1 corpus, at this run's row count and seed.
K_LABEL_RULE: str = (
    "label = 1.0 if prn_core.si.acceptance.decide("
    "si_agent.training.gate_inputs_from_features(features), goal=goal)"
    ".accepted else 0.0"
    " (the goal-mode acceptance decisions of design.md section 82.3 under"
    " the declared SI capability goal PRN-SI-GOAL-002, the same rule as the"
    " wave 1 corpus of si_agent/training.py at a larger row count; the label"
    " comes from the acceptance predicate itself, never from the model)"
)

# The generator kind recorded in the corpus provenance (the wave 1 generator
# kind, at this run's row count and seed).
K_GENERATOR = "synthetic-seeded"


# The default wall-clock share of one segment invocation (the run's budget is
# consumed across successive invocations of this size; the smoke and the
# tests pass their own segment shares explicitly).
K_DEFAULT_SEGMENT_SECONDS: float = 540.0


# CEP:WHAT: Validates one positive configuration value: a number strictly above zero, with non-integers and booleans rejected when the integer flag is declared, returning the value unchanged when it passes.
# CEP:WHY: the time-boxed runner's configuration (the budget, the segment share, the chunk size, the stride, the row counts, the seeds) is the run's contract with its record, so every guard lives in this one helper and every caller fails loudly before any kernel work instead of broadcasting a silent default.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the value is not a number, is a boolean, is non-positive, or fails the declared integer requirement; never returns a coerced or default value.
# CEP:ASSUMES: the callers pass the configuration value to check; the integer flag is used only for the chunk size, the stride, and the row counts.
# CEP:COST: constant per validation.
# CEP:EVIDENCE: the guards of train_time_boxed, build_campaign_corpus, and _sample_features; the CI test's guard cases.
# CEP:SECURITY: no untrusted input; configuration values are the operator's own arguments.
def _validated_positive(value, name: str, integer: bool = False):
    """Validate one positive configuration value (an integer when declared)."""
    if integer and (not isinstance(value, int) or isinstance(value, bool)):
        raise ValueError(f"{name} must be an integer (bools are rejected)")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a number")
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


# CEP:WHAT: Deserializes one artifact's parameters from its JSON text: parses the document, requires the 'params' subdocument of the wave 1 artifact schema, and round trips it through the model's own params_from_json guard so a malformed artifact fails loudly.
# CEP:WHY: the run resumes from the wave 1 goal artifact and the CI test loads both artifacts, so the one extraction point keeps the schema requirement (the parameter document under 'params') explicit and every malformed artifact a ValueError instead of a silently reconstructed model.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for malformed JSON text or a document without the 'params' subdocument, and surfaces params_from_json's own shape and dtype guards.
# CEP:ASSUMES: the text came from the wave 1 or wave 2 artifact writer or follows its schema.
# CEP:COST: one parse plus one round trip; linear in the parameter entries.
# CEP:EVIDENCE: the resume of main and the round-trip test of tests/test_pvnp_campaign_weights.py.
# CEP:SECURITY: no untrusted input; the artifact text is data only.
def _params_of_artifact_text(text: str) -> HypothesisModelParams:
    """Deserialize an artifact's parameters from its JSON text."""
    document = json.loads(text)
    if not isinstance(document, dict) or "params" not in document:
        raise ValueError(
            "the artifact must carry a 'params' subdocument (the wave 1"
            " schema stores the parameter document under 'params')"
        )
    return params_from_json(json.dumps(document["params"]))


# CEP:WHAT: Builds one seeded campaign corpus feature matrix with the wave 1 corpus's own sampling shape at a parameterized row count: one PRNGKey split draws the uniform feature matrix and the no-claim mask, and the three gain columns are zeroed on the no-claim rows, exactly as si_agent/training.py's build_training_corpus samples the wave 1 corpus.
# CEP:WHY: the wave 1 corpus builder is fixed at K_CORPUS_ROWS rows by design, so the larger campaign corpus reuses the identical sampling shape (the same split, the same uniform draw, the same no-claim fraction and column zeroing) at the parameterized row count instead of duplicating a different generator; the labels are NOT computed here (the corpus builder below computes them through the authoritative mapping and controller) so this function carries no label rule of its own.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a non-integer or boolean seed or a non-positive row count.
# CEP:ASSUMES: the pinned CPU JAX backend makes the draws reproducible for equal seeds; the sampling shape mirrors si_agent/training.py exactly (the same two-key split, the same feature and no-claim key indices, the same gain columns).
# CEP:COST: one split, one uniform draw, one bernoulli draw, one column stack.
# CEP:EVIDENCE: tests/test_pvnp_campaign_weights.py (the corpus determinism and shape smoke).
# CEP:SECURITY: no untrusted input; randomness only through the explicit seed.
def _sample_features(seed: int, rows: int) -> jnp.ndarray:
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer (bools are rejected)")
    _validated_positive(rows, "rows", integer=True)
    key = jax.random.PRNGKey(seed)
    feature_key, no_gain_key = jax.random.split(key, K_CORPUS_KEY_COUNT)
    matrix = jax.random.uniform(
        feature_key, (rows, K_FEATURE_COUNT), dtype=jnp.float32
    )
    no_gain = jax.random.bernoulli(no_gain_key, K_NO_GAIN_FRACTION, (rows,))
    columns = [matrix[:, index] for index in range(K_FEATURE_COUNT)]
    for gain_index in K_GAIN_COLUMNS:
        columns[gain_index] = jnp.where(
            no_gain, jnp.zeros_like(columns[gain_index]), columns[gain_index]
        )
    return jnp.stack(columns, axis=1)


# CEP:WHAT: Builds the seeded goal-mode campaign corpus: the sampled feature matrix at the declared row count, every label computed by calling the authoritative acceptance controller's decide on the gate inputs of the documented feature mapping under the passed campaign goal, and the provenance dictionary recording the generator kind, the seed, the row count, the label rule, the no-claim fraction, the goal's name, and the prn_core.si functions consumed.
# CEP:WHY: the campaign training directive needs a corpus larger than the wave 1 corpus while keeping the labels' origin exactly the wave 1 wiring (the authoritative controller in goal mode, plan.md section 2.1 and GOAL-001 section 3), so this builder samples the matrix and then computes every label through gate_inputs_from_features and decide, reusing the mapping and the predicate rather than restating either; the provenance makes the corpus auditable as synthetic, seeded, and goal-labeled.
# CEP:STATUS: complete
# CEP:FAILURE: raises ImportError through si_agent.training's guarded import when the acceptance side is missing; raises ValueError for malformed seeds or row counts; every label is exactly 1.0 or 0.0.
# CEP:ASSUMES: decide is deterministic in its gate inputs and validates the goal record itself; the goal record is the repository's declared policy data.
# CEP:COST: one sampling pass plus rows acceptance decisions.
# CEP:EVIDENCE: tests/test_pvnp_campaign_weights.py (the label recomputation smoke on a small corpus).
# CEP:SECURITY: no untrusted input; the controller is called one-directionally for label computation only.
def build_campaign_corpus(
    seed: int, rows: int, goal
) -> tuple[jnp.ndarray, jnp.ndarray, dict]:
    _validated_positive(rows, "rows", integer=True)
    features = _sample_features(seed, rows)
    from si_agent.training import _import_si_modules

    _gate_inputs, _obligation_record, _performance_record, decide = (
        _import_si_modules()
    )
    labels = []
    for row_index in range(rows):
        feature_values = tuple(features[row_index].tolist())
        decision = decide(gate_inputs_from_features(feature_values), goal=goal)
        labels.append(1.0 if decision.accepted else 0.0)
    provenance = {
        "generator": K_GENERATOR,
        "label_rule": K_LABEL_RULE,
        "prn_core_si_functions": list(K_SI_FUNCTIONS),
        "row_count": rows,
        "seed": seed,
        "no_claim_fraction": K_NO_GAIN_FRACTION,
        "goal_name": goal.name,
    }
    return features, jnp.asarray(labels, dtype=jnp.float32), provenance


# CEP:WHAT: Evaluates one parameter set on a corpus: the mean squared error of the batched scores against the labels and the label agreement (the fraction of rows whose score thresholding at the declared threshold matches the label), returned as Python floats.
# CEP:WHY: the campaign owner's directive asks how much progress the training hour made, and the one honest progress metric under the training objective wiring is the model's agreement with the controller's own decisions on a held-out seeded corpus it never trained on, plus the mean squared error itself; both are computed by the same forward semantics the trainer uses.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError through the model's batch guards for a malformed corpus; non-finite parameters propagate as NaN and are visible.
# CEP:ASSUMES: the corpus arrays satisfy the model's batch contract (an (n, 7) float32 matrix aligned with an (n,) vector).
# CEP:COST: one batched forward pass plus two reductions.
# CEP:EVIDENCE: the progress record of the artifact; tests/test_pvnp_campaign_weights.py.
# CEP:SECURITY: no untrusted input.
def _evaluate(
    params: HypothesisModelParams, features: jnp.ndarray, labels: jnp.ndarray
) -> tuple[float, float]:
    hidden = jnp.tanh(features @ jnp.transpose(params.w1) + params.b1)
    predictions = jax.nn.sigmoid(hidden @ params.w2 + params.b2)
    differences = predictions - labels
    mse = float(jnp.mean(differences * differences))
    agreed = jnp.where(predictions >= K_AGREE_THRESHOLD, 1.0, 0.0) == labels
    agreement = float(jnp.mean(agreed))
    return mse, agreement


# CEP:WHAT: Loads the run's state: the checkpoint when one exists (the current parameters, the decimated history, the cumulative elapsed seconds, and the completed epoch count) or the fresh start (the persisted wave 1 goal parameters, an empty history, zero elapsed, zero epochs).
# CEP:WHY: the time-boxed run must survive interruption (the wall-clock budget spans several segment invocations of this script), so every segment checkpoints after each chunk and the next segment resumes from the checkpoint instead of restarting; the fresh start loads the persisted wave 1 goal weights through params_from_json so the training continues the campaign's model rather than a new draw, and a missing resume artifact is a loud failure, never a silent restart from random weights.
# CEP:STATUS: complete
# CEP:FAILURE: raises FileNotFoundError when the wave 1 goal artifact is missing; raises ValueError through params_from_json for a malformed resume document or checkpoint.
# CEP:ASSUMES: the checkpoint file is session working state; its schema is this script's own (params, history, elapsed_seconds, epochs).
# CEP:COST: one or two file reads.
# CEP:EVIDENCE: the segment loop of main (the resumed segments of the wave 2 record).
# CEP:SECURITY: no untrusted input beyond the artifacts' JSON text; the documents carry no secrets.
def _load_state() -> tuple[HypothesisModelParams, list[float], float, int, bool]:
    resume_path = OUT_DIR / RESUME_ARTIFACT_NAME
    if not resume_path.is_file():
        raise FileNotFoundError(
            f"the wave 1 goal artifact {resume_path} is required: the"
            " campaign training continues the persisted model, never a new"
            " draw (GOAL-001 requirement 7)"
        )
    resumed = _params_of_artifact_text(resume_path.read_text())
    if CHECKPOINT_PATH.is_file():
        checkpoint = json.loads(CHECKPOINT_PATH.read_text())
        params = params_from_json(json.dumps(checkpoint["params"]))
        return (
            params,
            [float(value) for value in checkpoint["history"]],
            float(checkpoint["elapsed_seconds"]),
            int(checkpoint["epochs"]),
            True,
        )
    return resumed, [], 0.0, 0, False


# CEP:WHAT: Checkpoints the run after every chunk: writes the full state document (the current parameters, the decimated history, the cumulative elapsed seconds, and the completed epoch count) to the declared checkpoint path as one JSON text, so an interrupted segment resumes from the last completed chunk.
# CEP:WHY: the wall-clock budget spans several segment invocations, so the state must survive between them; the path is a parameter (defaulting to the module constant for the run, a temporary path in the CI smoke) so a test or another tool can never clobber the run's session state, which the wave 2 review round found the earlier fixed-path form could do.
# CEP:STATUS: complete
# CEP:FAILURE: raises OSError through the write when the path is unwritable; a malformed state never arises because the writer is the only producer.
# CEP:ASSUMES: the checkpoint path is session working state outside the repository; its schema (params, history, elapsed_seconds, epochs) is this script's own.
# CEP:COST: one JSON dump and one write per chunk.
# CEP:EVIDENCE: the resumed segments of the wave 2 record; the smoke's separate path in tests/test_pvnp_campaign_weights.py.
# CEP:SECURITY: the checkpoint carries no secrets.
def _write_checkpoint(
    params: HypothesisModelParams,
    history: list[float],
    elapsed_seconds: float,
    epochs: int,
    checkpoint_path: pathlib.Path = CHECKPOINT_PATH,
) -> None:
    """Checkpoint the run after every chunk (session working state)."""
    checkpoint_path.write_text(
        json.dumps(
            {
                "params": json.loads(params_to_json(params)),
                "history": history,
                "elapsed_seconds": elapsed_seconds,
                "epochs": epochs,
            }
        )
    )


# CEP:WHAT: The time-boxed segment loop: when the prior elapsed time has already reached the budget it returns unchanged; otherwise it trains in scan chunks of the declared chunk size, records every stride-th epoch's post-update loss into the history, checkpoints after every chunk, and stops after the chunk that crosses the segment's wall-clock share or the run's total budget, returning the parameters, the history, the cumulative elapsed seconds, and the completed epoch count.
# CEP:WHY: the campaign owner's directive is a wall-clock training budget, so the loop's stopping condition is the clock (checked between chunks so the deterministic scan inside each chunk is the wave 1 trainer unchanged), and the checkpoint after every chunk keeps an interrupted run resumable to the epoch boundary; the decimation keeps the artifact bounded while the stride disclosure keeps the history honest, and the loop always trains at least one chunk per segment when the budget is not exhausted so no segment call is a no-op.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for non-positive budget, segment, chunk, or stride values and through _fit's guards for malformed batches; a checkpoint write failure surfaces loudly.
# CEP:ASSUMES: the corpus arrays satisfy the model's batch contract; the per-epoch sequence is deterministic (the wave 1 full-batch gradient step) while the number of epochs reached is environment-dependent and recorded as such; the elapsed accounting is the prior segments' recorded elapsed plus this segment's monotonic wall clock.
# CEP:COST: the trained wall-clock seconds of scan chunks plus one checkpoint write per chunk.
# CEP:EVIDENCE: the artifact's epoch count, elapsed seconds, and decimated history; the smoke training of the CI test.
# CEP:SECURITY: no untrusted input.
def train_time_boxed(
    params: HypothesisModelParams,
    features: jnp.ndarray,
    labels: jnp.ndarray,
    history: list[float],
    prior_elapsed: float,
    epochs_done: int,
    budget_seconds: float,
    segment_seconds: float,
    chunk_epochs: int = K_CHUNK_EPOCHS,
    stride: int = K_HISTORY_STRIDE,
    checkpoint_path: pathlib.Path = CHECKPOINT_PATH,
) -> tuple[HypothesisModelParams, list[float], float, int]:
    _validated_positive(budget_seconds, "budget_seconds")
    _validated_positive(segment_seconds, "segment_seconds")
    _validated_positive(chunk_epochs, "chunk_epochs", integer=True)
    _validated_positive(stride, "stride", integer=True)
    segment_start = time.monotonic()

    def _now() -> float:
        return prior_elapsed + (time.monotonic() - segment_start)

    if _now() >= budget_seconds:
        return params, history, _now(), epochs_done
    current = params
    while True:
        current, chunk_history = _fit(current, features, labels, chunk_epochs)
        for offset, value in enumerate(chunk_history.tolist(), start=1):
            if (epochs_done + offset) % stride == 0:
                history.append(float(value))
        epochs_done += chunk_epochs
        _write_checkpoint(current, history, _now(), epochs_done, checkpoint_path)
        if _now() >= budget_seconds or (
            time.monotonic() - segment_start >= segment_seconds
        ):
            break
    return current, history, _now(), epochs_done


# CEP:WHAT: The artifact assembly and atomic write: the final parameters as float32 JSON, the decimated loss history, the provenance (the training corpus provenance, the held-out evaluation corpus provenance, the model lineage with the resumed artifact, the wall-clock budget, the history stride, the epochs reached, the elapsed seconds, the agreement threshold, the stopping disclosure, and the environment versions), and the progress record (the training corpus's mean squared error and the held-out corpus's mean squared error and label agreement before the run against the wave 1 weights and after the run, plus the wave 1 goal artifact's recorded final loss), written to the output path as one document.
# CEP:WHY: design.md section 85.4 and GOAL-001 requirement 7 require the trained parameters and the training provenance in the repository, and the campaign owner's directive requires the progress inspection; the stopping disclosure states the environment dependence of the wall-clock stopping in the artifact itself so no later reader mistakes the run for a deterministic epoch-boxed one; the write assembles the full text before writing so a failed write never leaves a partial artifact.
# CEP:STATUS: complete
# CEP:FAILURE: raises OSError if the output directory cannot be created or written; never writes a partial document.
# CEP:ASSUMES: the artifact schema is version 2.0 (the wave 1 schema is 1.0 and carries no progress record); the wave 1 artifact records its own loss history with the final entry last.
# CEP:COST: linear in the parameter and history entries.
# CEP:EVIDENCE: tests/test_pvnp_campaign_weights.py (the artifact's schema, round trip, history length, and progress invariants).
# CEP:SECURITY: no untrusted input; the text carries no secrets.
def _write_artifact(
    params: HypothesisModelParams,
    history: list[float],
    elapsed_seconds: float,
    epochs: int,
    train_provenance: dict,
    eval_provenance: dict,
    progress: dict,
) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    document = {
        "version": ARTIFACT_VERSION,
        "params": json.loads(params_to_json(params)),
        "loss_history": history,
        "provenance": {
            **train_provenance,
            "eval_corpus": eval_provenance,
            "resumed_from": RESUME_ARTIFACT_NAME,
            "model_lineage": (
                "the wave 1 goal-mode parameters (docs/weights/"
                "hypothesis_model_goal.json: corpus seed 20261218, 64 rows,"
                " 300 epochs, model seed 20261217) continued by this"
                " time-boxed run"
            ),
            "budget_seconds": K_BUDGET_SECONDS,
            "history_stride": K_HISTORY_STRIDE,
            "chunk_epochs": K_CHUNK_EPOCHS,
            "epochs": epochs,
            "elapsed_seconds": elapsed_seconds,
            "agree_threshold": K_AGREE_THRESHOLD,
            "stopping_rule": (
                "wall-clock budget: the run trains in scan chunks until the"
                " cumulative elapsed seconds reach the budget; the epoch"
                " count reached is therefore environment-dependent and is"
                " recorded here rather than claimed reproducible (the"
                " per-epoch update sequence is the deterministic wave 1"
                " trainer, and the corpora are seeded and reproducible)"
            ),
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "jax": jax.__version__,
                "numpy": __import__("numpy").__version__,
            },
            "artifact_version": ARTIFACT_VERSION,
        },
        "progress": progress,
    }
    # The atomic write: the full text is assembled first, written to a
    # temporary sibling, then renamed over the artifact in one os.replace,
    # so a failed or interrupted write can never leave a partial document
    # (os.replace is atomic on the same filesystem).
    artifact_text = (
        json.dumps(document, indent=K_ARTIFACT_JSON_INDENT, sort_keys=True)
        + "\n"
    )
    temp_path = OUT_DIR / (ARTIFACT_NAME + ".tmp")
    temp_path.write_text(artifact_text)
    os.replace(temp_path, OUT_DIR / ARTIFACT_NAME)


# CEP:WHAT: Runs one training segment of the time-boxed campaign training: loads the run state (the checkpoint when one exists, otherwise the persisted wave 1 goal weights), rebuilds the training and held-out corpora deterministically from their seeds, fixes the before metrics (the wave 1 weights evaluated on the corpora when the run is fresh, otherwise the previous artifact's recorded before values), trains one wall-clock segment share of the budget through the time-boxed loop, evaluates the after metrics, and persists the artifact with its progress record.
# CEP:WHY: the wall-clock budget spans several invocations of this entry point, so every invocation must be resumable to the last completed chunk and must keep the before metrics stable across segments (the first segment's recorded before values are the run's semantics: the resumed wave 1 weights on the run's corpora); the corpora are rebuilt per invocation from their seeds because the labels come from the authoritative controller and are deterministic, so no corpus state needs persisting.
# CEP:STATUS: complete
# CEP:FAILURE: raises FileNotFoundError when the wave 1 goal artifact is missing, ImportError through the guarded corpus builder when the acceptance side is missing, and ValueError through the state, corpus, and loop guards; a missing previous artifact on a resumed run falls back to recomputing the before metrics from the wave 1 weights (the first segment was interrupted before its write, and those are exactly the values it would have recorded).
# CEP:ASSUMES: the persisted artifacts satisfy their schemas; the environment can service the declared segment share within the caller's process timeout.
# CEP:COST: two corpus builds plus one training segment share plus two evaluations and one atomic artifact write.
# CEP:EVIDENCE: the wave 2 record's segment log; the artifact's before metrics.
# CEP:SECURITY: no untrusted input; the goal record is the repository's declared policy data.
def main(segment_seconds: float = K_DEFAULT_SEGMENT_SECONDS) -> None:
    """Run one training segment of the time-boxed campaign training."""
    goal = campaign_goal()
    params, history, elapsed, epochs, _resumed = _load_state()

    # The corpora are rebuilt deterministically from their seeds every
    # segment (the labels come from the authoritative controller), so the
    # training data is identical across segments and runs.
    train_features, train_labels, train_provenance = build_campaign_corpus(
        K_TRAIN_SEED, K_TRAIN_ROWS, goal
    )
    eval_features, eval_labels, eval_provenance = build_campaign_corpus(
        K_EVAL_SEED, K_EVAL_ROWS, goal
    )
    eval_provenance = {
        **eval_provenance,
        "held_out": True,
        "note": "drawn once from its own seed, never trained on",
    }

    resume_path = OUT_DIR / RESUME_ARTIFACT_NAME
    wave1 = json.loads(resume_path.read_text())

    if epochs == 0 or not (OUT_DIR / ARTIFACT_NAME).is_file():
        wave1_params = _params_of_artifact_text(resume_path.read_text())
        before_train_mse, _ = _evaluate(wave1_params, train_features, train_labels)
        before_eval_mse, before_eval_agree = _evaluate(
            wave1_params, eval_features, eval_labels
        )
    else:
        prior_progress = json.loads((OUT_DIR / ARTIFACT_NAME).read_text())[
            "progress"
        ]
        before_train_mse = prior_progress["before"]["train_mse"]
        before_eval_mse = prior_progress["before"]["eval_mse"]
        before_eval_agree = prior_progress["before"]["eval_agreement"]

    final, history, total_elapsed, final_epochs = train_time_boxed(
        params,
        train_features,
        train_labels,
        history,
        elapsed,
        epochs,
        K_BUDGET_SECONDS,
        segment_seconds,
    )
    after_train_mse, _ = _evaluate(final, train_features, train_labels)
    after_eval_mse, after_eval_agree = _evaluate(final, eval_features, eval_labels)

    progress = {
        "before": {
            "train_mse": before_train_mse,
            "eval_mse": before_eval_mse,
            "eval_agreement": before_eval_agree,
        },
        "after": {
            "train_mse": after_train_mse,
            "eval_mse": after_eval_mse,
            "eval_agreement": after_eval_agree,
        },
        "wave1_goal_final_loss": wave1["loss_history"][K_LAST_HISTORY_ENTRY],
        "trained_seconds": total_elapsed,
    }
    _write_artifact(
        final,
        history,
        total_elapsed,
        final_epochs,
        train_provenance,
        eval_provenance,
        progress,
    )
    print(
        f"segment done: epochs {final_epochs}, elapsed {total_elapsed:.1f}s,"
        f" train_mse {before_train_mse:.6f} -> {after_train_mse:.6f},"
        f" eval_agreement {before_eval_agree:.4f} -> {after_eval_agree:.4f}"
    )


if __name__ == "__main__":
    _segment_seconds = K_DEFAULT_SEGMENT_SECONDS
    if len(sys.argv) > 1:
        _segment_seconds = float(sys.argv[1])
    main(segment_seconds=_segment_seconds)
