# CEP:FILE: tests/test_pvnp_campaign_weights.py
# CEP:WHAT: Tests of the P versus NP campaign's wave 2 training continuation: the corpus builder's determinism and label recomputation, the time-boxed segment loop's smoke run and history bookkeeping with its configuration guards, and the persisted artifact's schema, parameter round trip, provenance, stopping disclosure, and progress invariants.
# CEP:WHY: design.md Part XXI section 85.4 and GOAL-001 requirement 7 require the campaign's trained parameters and provenance to be persisted and auditable, and the campaign owner's wave 2 directive requires the progress record to be inspectable; the artifact tests keep the committed JSON honest (the schema the record describes, the exact float32 round trip, the history length checking against the epoch count through the declared stride, the environment-dependent stopping disclosed rather than claimed reproducible, and the before and after progress fields present and finite), and the corpus and loop tests prove the training code path in CI without the hour (a seeded small corpus and a one-chunk smoke).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Any schema, round trip, history length, disclosure, or progress invariant disagreement fails; the smoke loop's two-epoch history must record both losses; the configuration guards must raise ValueError.
# CEP:ASSUMES: The artifact docs/weights/pvnp_campaign_model.json is committed by the wave 2 run; the smoke uses the authoritative goal record and controller of prn_core/si (the same wiring the campaign record cites); the artifact's epoch count is environment-dependent and never asserted equal to a fixed count; the smoke seeds are distinct from the run's recorded corpus seeds so the smoke corpora can never collide with the training or evaluation corpora.
# CEP:COST: Four small corpus builds (16, 16, 16, and 8 rows of label decisions), one one-chunk smoke run, six guard rejections, and one artifact read per test run.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input; the artifact text carries no secrets.

"""The P versus NP campaign training continuation tests (wave 2)."""

import json
import math
import pathlib

import pytest

from prn_core.si.goal import campaign_goal
from scripts.train_pvnp_campaign_model import ARTIFACT_NAME
from scripts.train_pvnp_campaign_model import K_EVAL_SEED
from scripts.train_pvnp_campaign_model import K_HISTORY_STRIDE
from scripts.train_pvnp_campaign_model import K_TRAIN_SEED
from scripts.train_pvnp_campaign_model import build_campaign_corpus
from scripts.train_pvnp_campaign_model import train_time_boxed
from si_agent.hypothesis_model import init_params
from si_agent.hypothesis_model import params_from_json
from si_agent.hypothesis_model import params_to_json

REPO = pathlib.Path(__file__).resolve().parents[1]
ARTIFACT_PATH = REPO / "docs" / "weights" / ARTIFACT_NAME

# The wave 1 goal artifact path (the resume source and the progress record's
# reference).
WAVE1_ARTIFACT_PATH = REPO / "docs" / "weights" / "hypothesis_model_goal.json"

# The index of the last loss-history entry (the wave 1 artifact's final loss,
# the progress record's reference value).
K_LAST_HISTORY_ENTRY: int = -1

# The non-integer chunk and stride values the guards must reject (floats that
# would break the history bookkeeping if silently truncated).
K_NON_INTEGER_CHUNK: float = 2.5
K_NON_INTEGER_STRIDE: float = 1.5

# Row count of the smoke corpora (small enough for a fast CI label pass,
# large enough to exercise the batched path).
K_SMOKE_ROWS: int = 16

# Guard-check row count (the smallest valid batch).
K_GUARD_ROWS: int = 8

# Declared feature width of the hypothesis schema.
K_FEATURE_WIDTH: int = 7

# Smoke corpus seed (deterministic; distinct from the run's recorded seeds).
K_SMOKE_SEED_A: int = 77

# Second smoke corpus seed (the determinism comparison's counterpart).
K_SMOKE_SEED_B: int = 78

# Guard corpus seed.
K_GUARD_SEED: int = 79

# Smoke model initialization seed.
K_SMOKE_MODEL_SEED: int = 20261221

# Guard model initialization seed.
K_GUARD_MODEL_SEED: int = 20261222

# The smoke's generous budget (the segment wall stops it after one chunk).
K_SMOKE_BUDGET_SECONDS: float = 60.0

# The guard-check budget and segment values (the valid side of the guards).
K_GUARD_BUDGET_SECONDS: float = 60.0

# The invalid zero budget and segment values (the guard rejections).
K_ZERO_SECONDS: float = 0.0

# Zero prior elapsed time and zero completed epochs (the fresh start state).
K_ZERO_EPOCHS: int = 0

# The smoke's near-zero segment share: the loop trains its guaranteed first
# chunk and then stops on the segment clock.
K_SMOKE_SEGMENT_SECONDS: float = 0.0001

# The smoke's chunk size (two epochs, both recorded at stride one).
K_SMOKE_CHUNK_EPOCHS: int = 2

# The smoke's stride (every epoch recorded).
K_SMOKE_STRIDE: int = 1

# The recorded wall-clock budget the artifact's provenance must carry.
K_RECORDED_BUDGET_SECONDS: float = 3600.0

# The recorded phases of the progress record.
K_RECORDED_PHASES: tuple[str, ...] = ("before", "after")

# The progress metric keys the artifact must carry per phase.
K_PROGRESS_METRIC_KEYS: tuple[str, ...] = (
    "train_mse",
    "eval_mse",
    "eval_agreement",
)

# The agreement range's lower and upper bounds (the unit interval).
K_AGREEMENT_LOW: float = 0.0
K_AGREEMENT_HIGH: float = 1.0

# The artifact schema version string.
K_ARTIFACT_SCHEMA_VERSION: str = "2.0"

# The dtype marker of the serialized parameters.
K_PARAM_DTYPE: str = "float32"

# The resumed-from artifact name the provenance must record.
K_RESUMED_FROM: str = "hypothesis_model_goal.json"

# The stopping disclosure the provenance must carry.
K_STOPPING_DISCLOSURE_MARKER: str = "environment-dependent"


# CEP:WHAT: The seeded corpus is reproducible and its labels are the goal-mode acceptance decisions of the authoritative controller: two builds with equal seeds agree bitwise, every label is exactly the accepted or rejected value, and the provenance records the generator kind, the goal name, the row count, the seed, and the label rule.
# CEP:WHY: The campaign record cites the corpus as synthetic, seeded, and goal-labeled, so the builder's determinism and its authoritative label rule are the two facts the CI keeps checked; the label value check keeps every label inside the controller's own two-value decision vocabulary.
# CEP:STATUS: complete
# CEP:FAILURE: A bitwise disagreement between equal-seed builds, a label outside the two-value vocabulary, or a missing provenance field fails the test.
# CEP:ASSUMES: The authoritative controller is deterministic in its gate inputs under the declared goal record.
# CEP:COST: Two small corpus builds (K_SMOKE_ROWS label decisions each).
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input; the controller is called for labels only.
def test_corpus_is_deterministic_and_goal_labeled():
    goal = campaign_goal()
    features_a, labels_a, provenance_a = build_campaign_corpus(
        K_SMOKE_SEED_A, K_SMOKE_ROWS, goal
    )
    features_b, labels_b, _ = build_campaign_corpus(
        K_SMOKE_SEED_A, K_SMOKE_ROWS, goal
    )
    assert features_a.shape == (K_SMOKE_ROWS, K_FEATURE_WIDTH)
    assert labels_a.shape == (K_SMOKE_ROWS,)
    assert (features_a == features_b).all()
    assert (labels_a == labels_b).all()
    assert all(label in (K_AGREEMENT_LOW, K_AGREEMENT_HIGH) for label in labels_a.tolist())
    assert provenance_a["generator"] == "synthetic-seeded"
    assert provenance_a["goal_name"] == goal.name
    assert provenance_a["row_count"] == K_SMOKE_ROWS
    assert provenance_a["seed"] == K_SMOKE_SEED_A
    assert "label_rule" in provenance_a


# CEP:WHAT: One chunk trains and every stride-th epoch's loss lands in the history: a two-epoch chunk with stride one records both losses, the returned parameters round trip exactly, the elapsed accounting is non-negative, and the chunk's checkpoint lands on the test's own temporary path so the smoke can never clobber the run's session checkpoint (the wave 2 review round's clobber finding closed by the checkpoint path parameter).
# CEP:WHY: The segment loop's guaranteed first chunk is the no-op prevention the run's segment invocations depend on, the decimation bookkeeping (the stride modulo over the chunk history) is what keeps the artifact's history length invariant checkable, and the separate checkpoint path keeps the CI smoke and any future run's session state disjoint, so the smoke exercises all three on the smallest configuration.
# CEP:STATUS: complete
# CEP:FAILURE: An epoch count, history length, or loss sign disagreement with the two-epoch chunk, a round-trip parameter mismatch, or a checkpoint written outside the declared temporary path fails the test.
# CEP:ASSUMES: The near-zero segment share stops the loop after its guaranteed first chunk; the tmp_path fixture is writable.
# CEP:COST: One corpus build plus one two-epoch chunk.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_time_boxed_smoke_records_decimated_history(tmp_path):
    goal = campaign_goal()
    features, labels, _ = build_campaign_corpus(
        K_SMOKE_SEED_B, K_SMOKE_ROWS, goal
    )
    started = init_params(K_SMOKE_MODEL_SEED)
    smoke_checkpoint = tmp_path / "smoke_checkpoint.json"
    params, history, elapsed, epochs = train_time_boxed(
        started,
        features,
        labels,
        [],
        K_ZERO_SECONDS,
        K_ZERO_EPOCHS,
        budget_seconds=K_SMOKE_BUDGET_SECONDS,
        segment_seconds=K_SMOKE_SEGMENT_SECONDS,
        chunk_epochs=K_SMOKE_CHUNK_EPOCHS,
        stride=K_SMOKE_STRIDE,
        checkpoint_path=smoke_checkpoint,
    )
    assert epochs == K_SMOKE_CHUNK_EPOCHS
    assert len(history) == K_SMOKE_CHUNK_EPOCHS
    assert all(value >= K_AGREEMENT_LOW for value in history)
    assert elapsed >= K_AGREEMENT_LOW
    # The smoke's checkpoint landed on its own temporary path.
    assert smoke_checkpoint.is_file()
    checkpoint_state = json.loads(smoke_checkpoint.read_text())
    assert checkpoint_state["epochs"] == K_SMOKE_CHUNK_EPOCHS
    # The smoke's returned parameters round trip exactly.
    round_tripped = params_from_json(params_to_json(params))
    assert (round_tripped.w1 == params.w1).all()
    assert (round_tripped.b1 == params.b1).all()
    assert (round_tripped.w2 == params.w2).all()
    assert round_tripped.b2 == params.b2


# CEP:WHAT: The budget, segment, chunk, and stride guards raise ValueError on zero values and on non-integer chunk or stride values, so a misconfigured run fails before any kernel work.
# CEP:WHY: The time-boxed runner's configuration is the run's contract with its record (a non-positive budget or segment would make the stopping meaningless, and a non-integer chunk or stride would silently truncate the history bookkeeping), so the guards are the tested failure surface on both the zero and the non-integer sides.
# CEP:STATUS: complete
# CEP:FAILURE: A guard that fails to raise ValueError fails the test.
# CEP:ASSUMES: The valid-side values (K_GUARD_BUDGET_SECONDS) pass the guards, so only the declared invalid values are asserted.
# CEP:COST: One tiny corpus build plus six guard rejections.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_time_boxed_rejects_non_positive_configuration():
    goal = campaign_goal()
    features, labels, _ = build_campaign_corpus(
        K_GUARD_SEED, K_GUARD_ROWS, goal
    )
    started = init_params(K_GUARD_MODEL_SEED)
    with pytest.raises(ValueError):
        train_time_boxed(
            started, features, labels, [], K_ZERO_SECONDS, K_ZERO_EPOCHS,
            K_ZERO_SECONDS, K_GUARD_BUDGET_SECONDS,
        )
    with pytest.raises(ValueError):
        train_time_boxed(
            started, features, labels, [], K_ZERO_SECONDS, K_ZERO_EPOCHS,
            K_GUARD_BUDGET_SECONDS, K_ZERO_SECONDS,
        )
    with pytest.raises(ValueError):
        train_time_boxed(
            started, features, labels, [], K_ZERO_SECONDS, K_ZERO_EPOCHS,
            K_GUARD_BUDGET_SECONDS, K_GUARD_BUDGET_SECONDS, chunk_epochs=0,
        )
    with pytest.raises(ValueError):
        train_time_boxed(
            started, features, labels, [], K_ZERO_SECONDS, K_ZERO_EPOCHS,
            K_GUARD_BUDGET_SECONDS, K_GUARD_BUDGET_SECONDS, stride=0,
        )
    with pytest.raises(ValueError):
        train_time_boxed(
            started, features, labels, [], K_ZERO_SECONDS, K_ZERO_EPOCHS,
            K_GUARD_BUDGET_SECONDS, K_GUARD_BUDGET_SECONDS,
            chunk_epochs=K_NON_INTEGER_CHUNK,
        )
    with pytest.raises(ValueError):
        train_time_boxed(
            started, features, labels, [], K_ZERO_SECONDS, K_ZERO_EPOCHS,
            K_GUARD_BUDGET_SECONDS, K_GUARD_BUDGET_SECONDS,
            stride=K_NON_INTEGER_STRIDE,
        )


# CEP:WHAT: The artifact helper: loads the committed artifact, skipping the artifact tests when the run has not produced it yet.
# CEP:WHY: The artifact is the run's output, not the test suite's, so its absence is a skip for the artifact invariants while the code path tests still run in CI.
# CEP:STATUS: complete
# CEP:FAILURE: Malformed artifact JSON raises through json.loads.
# CEP:ASSUMES: The artifact path is the wave 2 output path.
# CEP:COST: One file read.
# CEP:EVIDENCE: the artifact tests below.
# CEP:SECURITY: the artifact text is data only.
def _load_artifact():
    if not ARTIFACT_PATH.is_file():
        pytest.skip("the wave 2 training artifact is not present yet")
    return json.loads(ARTIFACT_PATH.read_text())


# CEP:WHAT: The artifact carries the schema version two marker and its parameters round trip exactly through the model's serializer contract (deserialize then serialize reproduces the committed document bitwise).
# CEP:WHY: The wave 2 schema is distinct from the wave 1 schema (it adds the progress record and the stopping disclosure), and the round trip is the reproducibility contract the campaign record cites for the persisted weights.
# CEP:STATUS: complete
# CEP:FAILURE: A schema or round-trip disagreement fails the test.
# CEP:ASSUMES: The artifact was written by the wave 2 run with its declared version and dtype markers.
# CEP:COST: One artifact read.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: the artifact text is data only.
def test_artifact_schema_and_round_trip():
    document = _load_artifact()
    assert document["version"] == K_ARTIFACT_SCHEMA_VERSION
    assert document["params"]["dtype"] == K_PARAM_DTYPE
    params = params_from_json(json.dumps(document["params"]))
    assert json.loads(params_to_json(params)) == document["params"]


# CEP:WHAT: The provenance records the training corpus seed and row count, the goal name, the resumed-from lineage, the recorded wall-clock budget and history stride, the environment-dependent stopping disclosure, the held-out evaluation corpus, and the environment versions.
# CEP:WHY: The campaign record's training continuation entry cites these fields, so the CI keeps them present and consistent with the script's declared constants; the stopping disclosure is the honesty statement that separates this wall-clock run's reproducibility claim from the wave 1 epoch-boxed runs.
# CEP:STATUS: complete
# CEP:FAILURE: A missing or inconsistent provenance field fails the test.
# CEP:ASSUMES: The run's constants are the imported declared seeds and budget.
# CEP:COST: One artifact read.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: the artifact text is data only.
def test_artifact_provenance_and_stopping_disclosure():
    document = _load_artifact()
    provenance = document["provenance"]
    assert provenance["seed"] == K_TRAIN_SEED
    assert provenance["row_count"] >= 1
    assert provenance["goal_name"] == campaign_goal().name
    assert provenance["resumed_from"] == K_RESUMED_FROM
    assert provenance["budget_seconds"] == K_RECORDED_BUDGET_SECONDS
    assert provenance["history_stride"] == K_HISTORY_STRIDE
    assert provenance["epochs"] >= 1
    assert provenance["elapsed_seconds"] > K_AGREEMENT_LOW
    assert K_STOPPING_DISCLOSURE_MARKER in provenance["stopping_rule"]
    assert provenance["eval_corpus"]["held_out"] is True
    assert provenance["eval_corpus"]["seed"] == K_EVAL_SEED
    assert "jax" in provenance["environment"]


# CEP:WHAT: Every history entry is one stride-th epoch: the entry count is exactly the epoch count divided by the declared stride, and every recorded loss is non-negative.
# CEP:WHY: The decimation invariant is the artifact's history honesty check: the chunk size is a multiple of the stride, so no chunk boundary drops an entry and the length check is exact.
# CEP:STATUS: complete
# CEP:FAILURE: A history length or loss sign disagreement fails the test.
# CEP:ASSUMES: The run's chunk sizes were multiples of the declared stride.
# CEP:COST: One artifact read.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: the artifact text is data only.
def test_artifact_history_length_matches_epochs_and_stride():
    document = _load_artifact()
    epochs = document["provenance"]["epochs"]
    stride = document["provenance"]["history_stride"]
    history = document["loss_history"]
    assert len(history) == epochs // stride
    assert all(value >= K_AGREEMENT_LOW for value in history)


# CEP:WHAT: The progress record carries the before and after metrics (the training corpus's mean squared error and the held-out corpus's mean squared error and label agreement), the wave 1 reference loss, and finite, ordered values: the after training loss never exceeds the before value, the agreements lie in the unit interval, and every metric is a finite non-negative float.
# CEP:WHY: The campaign owner's directive asks how much progress the training hour made, and the record's numbers are the campaign record's cited evidence, so the CI keeps them finite, in range, and ordered (the after training loss at or below the before value is the full-batch trainer's observed behavior on the corpus it trained on).
# CEP:STATUS: complete
# CEP:FAILURE: A missing progress field, a non-finite or negative metric, an out-of-range agreement, or an after training loss above the before value fails the test.
# CEP:ASSUMES: The before metrics are the wave 1 weights evaluated on the run's corpora (the run resumed from those weights), so the ordering invariant is the resumed run's own semantics.
# CEP:COST: One artifact read.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: the artifact text is data only.
def test_artifact_progress_record():
    document = _load_artifact()
    progress = document["progress"]
    for phase in K_RECORDED_PHASES:
        for key in K_PROGRESS_METRIC_KEYS:
            value = progress[phase][key]
            assert isinstance(value, float)
            assert math.isfinite(value)
            assert value >= K_AGREEMENT_LOW
    assert K_AGREEMENT_LOW <= progress["before"]["eval_agreement"] <= K_AGREEMENT_HIGH
    assert K_AGREEMENT_LOW <= progress["after"]["eval_agreement"] <= K_AGREEMENT_HIGH
    assert progress["after"]["train_mse"] <= progress["before"]["train_mse"]
    assert progress["trained_seconds"] > K_AGREEMENT_LOW
    # The wave 1 reference is the wave 1 goal artifact's own final loss, so
    # the two repositories' records stay cross-checkable in CI.
    wave1_document = json.loads(WAVE1_ARTIFACT_PATH.read_text())
    assert (
        progress["wave1_goal_final_loss"]
        == wave1_document["loss_history"][K_LAST_HISTORY_ENTRY]
    )
