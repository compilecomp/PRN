# CEP:FILE: si_agent/hypothesis_model.py
# CEP:WHAT: The JAX hypothesis scorer of design.md section 82: a one-hidden-layer tanh network with a single sigmoid output over the seven declared hypothesis features, deterministic seeded initialization, a pure forward pass, ranking under a documented total order, the mean-squared-error loss, the fixed-epoch full-batch gradient-descent trainer inside jax.lax.scan, and exact float32 JSON serialization.
# CEP:WHY: design.md section 82.1 defines the learned hypothesis model as a scoring function that ranks identified improvement opportunities and never decides acceptance, section 82.2 requires deterministic inference and training under fixed seeds with declared precision, and sections 84.2 and 84.3 place the scorer in si_agent/hypothesis_model.py with tests for training and inference determinism, ranking invariance, and guard behavior on empty and malformed inputs.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: score and rank_hypotheses raise ValueError for a feature vector whose length is not seven, for a non-sequence argument, for non-numeric or boolean entries, and for non-finite entries; loss, the trainer, and the scan raise ValueError for a batch that is not an (n, 7) matrix aligned with an (n,) label vector, for an empty batch, for a wrong feature width, and for a non-integer or non-positive epoch count (bools rejected); params_from_json raises ValueError for malformed documents; training terminates only at the fixed epoch budget and records the post-update loss history (bounded, documented, never silent).
# CEP:ASSUMES: features are seven floats in the inclusive unit interval (the declared schema of si_agent/hypotheses.py, including the two goal-directed expected gains); the pinned CPU JAX backend makes identical keys and inputs bitwise reproducible; the scorer is a proposal component outside the trusted computing base (design.md Part XX preamble), so its scores are ranking proposals, never correctness evidence.
# CEP:COST: initialization is four keyed draws; one score is one forward pass over one row; one loss is one batched forward pass plus one reduction; training is the declared epoch count of full-batch gradient steps inside one jax.lax.scan.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py.
# CEP:SECURITY: no untrusted input; randomness only through the explicit seed.

"""The learned hypothesis scorer (design.md section 82, JAX)."""

import json
import math
from dataclasses import dataclass

import jax
import jax.numpy as jnp

from si_agent.hypotheses import HypothesisSpec

# Deterministic master seed of the hypothesis model initialization.
K_MODEL_SEED: int = 20261217

# Width of the tanh hidden layer.
K_HIDDEN_UNITS: int = 8

# Declared feature count of the schema in si_agent/hypotheses.py (the seven
# declared feature names of K_FEATURE_NAMES).
K_FEATURE_COUNT: int = 7

# Learning rate of the full-batch gradient-descent trainer.
K_LEARNING_RATE: float = 0.1

# Fixed epoch budget of the trainer (a bounded loop with no early stopping).
K_TRAINING_EPOCHS: int = 300

# Scale of the initializer's normal draws (the precedent constant of
# prn_core/control/learned.py).
K_INIT_SCALE: float = 0.1

# Key count of the initializer's key split (hidden layer, output layer).
K_LAYER_KEY_COUNT: int = 2

# Index of the split key that draws the hidden-layer weights.
K_HIDDEN_KEY_INDEX: int = 0

# Index of the split key that draws the output weights.
K_OUTPUT_KEY_INDEX: int = 1

# Expected ndim of a feature batch (rows of feature vectors).
K_FEATURE_BATCH_NDIM: int = 2

# Expected ndim of a label vector (one entry per row).
K_LABEL_VECTOR_NDIM: int = 1

# The width axis of a feature batch.
K_FEATURE_AXIS: int = 1

# The single row of a one-row batch.
K_FIRST_ROW: int = 0

# The dtype marker recorded in serialized parameter documents.
K_JSON_DTYPE: str = "float32"


@dataclass(frozen=True)
class HypothesisModelParams:
    # CEP:WHAT: The parameter record of the hypothesis scorer: the hidden weights, the hidden biases, the output weights, and the scalar output bias.
    # CEP:WHY: design.md section 38 execution rules require immutable parameter state held as explicit arrays; the frozen dataclass is registered as a JAX pytree so jax.grad, tree map, and lax.scan treat the parameters functionally with no hidden state.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only; instances are compared through explicit array comparison, never through dataclass equality.
    # CEP:ASSUMES: shapes and dtypes follow the declared contract.
    # CEP:COST: data only.
    # CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py (shape and dtype assertions).
    # CEP:SECURITY: no untrusted input.
    # CEP:TENSOR: w1 float32 (8, 7) row-major; b1 float32 (8,); w2 float32 (8,); b2 float32 ().
    w1: jnp.ndarray
    b1: jnp.ndarray
    w2: jnp.ndarray
    b2: jnp.ndarray


# The parameter dataclass is a JAX pytree: its fields are the leaves, so the
# frozen record works directly inside jax.grad, tree map, and lax.scan.
jax.tree_util.register_dataclass(HypothesisModelParams)


# CEP:WHAT: Validates one feature vector against the declared schema: a tuple or list of exactly seven finite real numbers with bools rejected, returned as a list of Python floats.
# CEP:WHY: design.md section 84.3 requires guard behavior on malformed inputs, and the score and the gate-input mapping of si_agent/training.py share this one guard so a malformed feature vector fails identically at both consumers instead of broadcasting silently anywhere.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the features are not a tuple or list, when the length differs from seven, when an entry is not a number (bools rejected), or when an entry is non-finite.
# CEP:ASSUMES: the caller passes a candidate feature vector of any shape; clamping into the unit interval is the producer's declared duty (extract_features or the bank), not this guard's.
# CEP:COST: linear in the declared feature count.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py (the score guard tests).
# CEP:SECURITY: no untrusted input.
def _validated_feature_values(features) -> list[float]:
    if not isinstance(features, (tuple, list)):
        raise ValueError(
            "features must be a tuple or list of seven floats (the declared"
            " feature schema)"
        )
    if len(features) != K_FEATURE_COUNT:
        raise ValueError(
            f"features must have exactly {K_FEATURE_COUNT} entries, got"
            f" {len(features)}"
        )
    values = []
    for entry in features:
        if isinstance(entry, bool) or not isinstance(entry, (int, float)):
            raise ValueError(f"feature entries must be numbers (bools rejected): {entry!r}")
        if not math.isfinite(entry):
            raise ValueError(f"feature entries must be finite: {entry!r}")
        values.append(float(entry))
    return values


# CEP:ID: CS-386
# CEP:WHAT: Initializes the scorer parameters from an explicit integer seed: one PRNGKey split into a hidden-layer key and an output key, normal draws at the named init scale for the two weight vectors, and zero biases, all float32 with the declared shapes.
# CEP:WHY: design.md section 82.2 requires deterministic inference and training under fixed seeds; the split order fixes which key draws which layer and the named scale keeps the initialization strength inspectable (the precedent of prn_core/control/learned.py).
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the seed is not an integer (bools rejected); never draws without the explicit key.
# CEP:ASSUMES: the caller passes an integer seed; the pinned CPU backend makes the draws bitwise reproducible for equal seeds.
# CEP:COST: four keyed draws; deterministic given the seed.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py::test_init_params_is_deterministic.
# CEP:SECURITY: randomness only through the explicit seed.
def init_params(seed: int = K_MODEL_SEED) -> HypothesisModelParams:
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer (bools are rejected)")
    key = jax.random.PRNGKey(seed)
    layer_keys = jax.random.split(key, K_LAYER_KEY_COUNT)
    # CEP:TENSOR: w1 float32 (8, 7) row-major; w2 float32 (8,); biases zero.
    w1 = (
        jax.random.normal(
            layer_keys[K_HIDDEN_KEY_INDEX],
            (K_HIDDEN_UNITS, K_FEATURE_COUNT),
            dtype=jnp.float32,
        )
        * K_INIT_SCALE
    )
    w2 = (
        jax.random.normal(
            layer_keys[K_OUTPUT_KEY_INDEX],
            (K_HIDDEN_UNITS,),
            dtype=jnp.float32,
        )
        * K_INIT_SCALE
    )
    b1 = jnp.zeros((K_HIDDEN_UNITS,), dtype=jnp.float32)
    b2 = jnp.zeros((), dtype=jnp.float32)
    return HypothesisModelParams(w1=w1, b1=b1, w2=w2, b2=b2)


# CEP:WHAT: The pure batched forward pass of the scorer: a tanh hidden layer over each feature row and a single sigmoid output per row.
# CEP:WHY: design.md section 38 requires mathematical operations as pure functions; this kernel is the one forward definition shared by score, loss, the gradient step, and the scan body, so there is exactly one forward semantics to verify.
# CEP:STATUS: complete
# CEP:FAILURE: a width mismatch between the parameters and the batch raises from the matrix product.
# CEP:ASSUMES: the parameter shapes and the batch width agree.
# CEP:COST: one matrix-vector product per layer per row.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py.
# CEP:SECURITY: no untrusted input; deterministic.
# CEP:TENSOR: batch float32 (n, 7) row-major; hidden float32 (n, 8); returns float32 (n,).
def _forward(params: HypothesisModelParams, batch):
    hidden = jnp.tanh(batch @ jnp.transpose(params.w1) + params.b1)
    return jax.nn.sigmoid(hidden @ params.w2 + params.b2)


# CEP:ID: CS-387
# CEP:WHAT: Scores one feature vector: validates the seven-entry schema, casts the values to an explicit float32 (1, 7) array, runs the forward pass, and returns the single score as a Python float.
# CEP:WHY: design.md section 82.1 makes the scorer a ranking function over hypotheses, so one hypothesis scores through one forward pass; the explicit length, type, and finiteness guards give malformed inputs a ValueError instead of a silent broadcast, and the explicit float32 cast honors the Tensor Protocol's no-hidden-promotion rule (standard.md 59.2.1).
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a non-sequence argument, a wrong length, a non-numeric or boolean entry, or a non-finite entry; never returns NaN silently.
# CEP:ASSUMES: the feature values lie within or beyond the unit interval (clamping into the bounds is the producer's declared duty).
# CEP:COST: one forward pass over one row; deterministic given the parameters.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py (the determinism and guard tests).
# CEP:SECURITY: no untrusted input; deterministic.
def score(params: HypothesisModelParams, features) -> float:
    values = _validated_feature_values(features)
    # CEP:TENSOR: one float32 (1, 7) row-major batch, cast explicitly.
    batch = jnp.asarray([values], dtype=jnp.float32)
    predictions = _forward(params, batch)
    return float(predictions[K_FIRST_ROW])


# CEP:ID: CS-388
# CEP:WHAT: Ranks hypothesis specs by the scorer: descending score, ties broken by hypothesis_id ascending, giving a deterministic total order over the returned pairs.
# CEP:WHY: design.md section 82.1 requires the model to select which hypothesis is developed first, so the ranking is a total order on (score, hypothesis_id) that never depends on input order, hash order, or sort stability alone.
# CEP:STATUS: complete
# CEP:FAILURE: an empty list returns an empty ranking; a non-list argument and a non-HypothesisSpec entry raise ValueError; malformed features raise through the score guard.
# CEP:ASSUMES: hypothesis_id strings are unique within one call (the bank guarantees uniqueness); equal scores are exact ties because equal feature vectors produce bitwise-equal scores.
# CEP:COST: one forward pass per spec plus one sort.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py (the ranking-order and tie tests).
# CEP:SECURITY: no untrusted input; deterministic.
def rank_hypotheses(
    params: HypothesisModelParams, specs: list[HypothesisSpec]
) -> list[tuple[HypothesisSpec, float]]:
    if not isinstance(specs, list):
        raise ValueError("rank_hypotheses requires a list of HypothesisSpec entries")
    scored = []
    for spec in specs:
        if not isinstance(spec, HypothesisSpec):
            raise ValueError("rank_hypotheses requires HypothesisSpec entries")
        scored.append((spec, score(params, spec.features)))
    ordered = sorted(scored, key=lambda pair: (-pair[1], pair[0].hypothesis_id))
    return ordered


# CEP:WHAT: Validates and casts one training batch: the features to a float32 (n, 7) matrix and the labels to a float32 (n,) vector, with shape, alignment, and non-emptiness guards.
# CEP:WHY: standard.md 59.2.1 bans implicit dtype promotions and silent broadcasts in the machine learning layer, so both arrays are cast explicitly and every shape mismatch raises before any kernel runs.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a non-matrix feature batch, a non-vector label vector, a row-count mismatch, an empty batch, and a wrong feature width.
# CEP:ASSUMES: the entries are float-castable scalars.
# CEP:COST: linear in the batch bytes; no kernel work.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py (the guard tests).
# CEP:SECURITY: no untrusted input.
def _validated_batch(features_batch, labels):
    features = jnp.asarray(features_batch, dtype=jnp.float32)
    labels_vector = jnp.asarray(labels, dtype=jnp.float32)
    if features.ndim != K_FEATURE_BATCH_NDIM or labels_vector.ndim != K_LABEL_VECTOR_NDIM:
        raise ValueError(
            "features_batch must be an (n, 7) matrix and labels an (n,)"
            " vector"
        )
    if features.shape[K_FIRST_ROW] != labels_vector.shape[K_FIRST_ROW]:
        raise ValueError("features_batch and labels must have the same row count")
    if features.shape[K_FIRST_ROW] < 1:
        raise ValueError("the batch must contain at least one row")
    if features.shape[K_FEATURE_AXIS] != K_FEATURE_COUNT:
        raise ValueError(
            f"every feature row must have {K_FEATURE_COUNT} entries, got"
            f" {features.shape[K_FEATURE_AXIS]}"
        )
    return features, labels_vector


# CEP:ID: CS-389
# CEP:WHAT: The mean squared error of the batched scores against the labels, with the batch validated and cast to float32 at the entry.
# CEP:WHY: design.md section 82.2 requires the training configuration to be declared; the mean squared error against the acceptance-derived labels is the declared objective, and the static shape checks give invalid batches an explicit ValueError instead of a silent broadcast.
# CEP:STATUS: complete
# CEP:FAILURE: a non-matrix feature batch, a non-vector label vector, a row-count mismatch, an empty batch, or a wrong feature width raises ValueError; non-finite parameters propagate as NaN loss and are visible, never silent.
# CEP:ASSUMES: the labels are float-castable scalars aligned with the rows.
# CEP:COST: one batched forward pass plus one reduction.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py (the guard and decrease tests).
# CEP:SECURITY: no untrusted input.
# CEP:TENSOR: features float32 (n, 7); labels float32 (n,); returns a float32 scalar.
def loss(params: HypothesisModelParams, features_batch, labels) -> jnp.ndarray:
    features, labels_vector = _validated_batch(features_batch, labels)
    return _mse(params, features, labels_vector)


# CEP:WHAT: The pure mean-squared-error kernel over an already-validated batch: the mean of the squared score-label differences.
# CEP:WHY: the kernel stays free of validation so jax.grad and the scan body trace one pure mathematical function per step (the design.md section 38 pure-function rule); the public loss carries the guards.
# CEP:STATUS: complete
# CEP:FAILURE: an empty batch would reduce to NaN, which _validated_batch forbids before this kernel runs.
# CEP:ASSUMES: the batch satisfies _validated_batch.
# CEP:COST: one batched forward pass plus one reduction.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py.
# CEP:SECURITY: no untrusted input; deterministic.
def _mse(params: HypothesisModelParams, features, labels):
    predictions = _forward(params, features)
    differences = predictions - labels
    return jnp.mean(differences * differences)


# CEP:WHAT: One full-batch gradient-descent update of the scorer parameters on the training batch at the named learning rate.
# CEP:WHY: the update is the scan body's kernel; a pure jax.grad plus a tree map honors the design.md section 38 no-mutation rule inside traced code (the precedent of prn_core/control/learned.py).
# CEP:STATUS: complete
# CEP:FAILURE: NaN gradients from a non-finite batch propagate to NaN parameters and surface in the loss history rather than being hidden.
# CEP:ASSUMES: the batch satisfies _validated_batch.
# CEP:COST: one forward-backward pass plus an elementwise tree map.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py (the trainer-determinism tests).
# CEP:SECURITY: no untrusted input.
def _gradient_step(params: HypothesisModelParams, features, labels):
    gradient = jax.grad(_mse)(params, features, labels)
    return jax.tree_util.tree_map(
        lambda parameter, direction: parameter - K_LEARNING_RATE * direction,
        params,
        gradient,
    )


# CEP:ID: CS-390
# CEP:WHAT: Trains the scorer inside one jax.lax.scan for a declared epoch count: each scan step applies one full-batch gradient update and records the post-update loss, so the returned history has one entry per epoch and the training always terminates at the fixed budget.
# CEP:WHY: design.md section 38 mandates lax.scan for iterative computation and the bounded epoch budget is the documented termination (no early stopping, no unbounded loop); the post-update loss history convention is the precedent of prn_core/control/learned.py and prn_core/training/objectives.py; si_agent/training.py consumes this scan to report the per-epoch history that the public train drops.
# CEP:STATUS: complete
# CEP:FAILURE: an invalid batch raises through _validated_batch and a non-integer, boolean, or non-positive epoch count raises ValueError before any kernel runs; the training itself always returns at the budget.
# CEP:ASSUMES: the batch satisfies the declared guards; the scan carry is the registered parameter pytree.
# CEP:COST: the declared epoch count of full-batch gradient steps inside one scan; deterministic for equal inputs.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py (the training determinism and loss-history tests).
# CEP:SECURITY: no untrusted input; deterministic.
# CEP:TENSOR: features float32 (n, 7); labels float32 (n,); history float32 (epochs,).
def _fit(params: HypothesisModelParams, features_batch, labels, epochs: int):
    features, labels_vector = _validated_batch(features_batch, labels)
    if not isinstance(epochs, int) or isinstance(epochs, bool) or epochs < 1:
        raise ValueError(
            "epochs must be a positive integer epoch count (bools are rejected)"
        )

    # CEP:WHAT: One scan body of the trainer: applies the gradient step and returns the updated parameters with the post-update loss.
    # CEP:WHY: design.md section 38 mandates jax.lax.scan for iterative computation, so the body pairs the new parameter carry with the loss after the update, making the history record every epoch.
    # CEP:STATUS: complete
    # CEP:FAILURE: NaN gradients propagate to NaN parameters and are visible in the history.
    # CEP:ASSUMES: the batch satisfies _validated_batch.
    # CEP:COST: one gradient step plus one loss evaluation per epoch.
    # CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py::test_fit_and_train_are_deterministic.
    # CEP:SECURITY: no untrusted input.
    def scan_body(carry, _):
        updated = _gradient_step(carry, features, labels_vector)
        return updated, _mse(updated, features, labels_vector)

    final_params, loss_history = jax.lax.scan(
        scan_body,
        params,
        xs=None,
        length=epochs,
    )
    return final_params, loss_history


# CEP:ID: CS-391
# CEP:WHAT: The public trainer: the fixed epoch budget of full-batch gradient descent on the validated batch, returning the final parameters.
# CEP:WHY: design.md section 82.1 defines the model's use (rank hypotheses) and section 82.2 requires deterministic training under the declared configuration; this is the contract surface the cycle runner consumes.
# CEP:STATUS: complete
# CEP:FAILURE: surfaces the batch and epoch guards of _fit unchanged.
# CEP:ASSUMES: the per-epoch loss history is available through the scan (_fit) that this function runs; callers that need the history call _fit or si_agent.training.train_model.
# CEP:COST: the declared epoch count of full-batch gradient steps.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py::test_fit_and_train_are_deterministic.
# CEP:SECURITY: no untrusted input; deterministic.
def train(
    params: HypothesisModelParams,
    features_batch,
    labels,
    epochs: int = K_TRAINING_EPOCHS,
) -> HypothesisModelParams:
    final_params, _loss_history = _fit(params, features_batch, labels, epochs)
    return final_params


# CEP:ID: CS-392
# CEP:WHAT: Serializes the parameters to JSON text with sorted keys: every float32 array entry serialized as a Python float, plus the dtype marker.
# CEP:WHY: design.md section 82.2 requires the model's parameters to be recorded with every use, and standard.md chapter 28.3 requires sorted serialization output; Python floats represent float32 values exactly, so the text is a lossless record.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a non-HypothesisModelParams argument; json.dumps itself is deterministic.
# CEP:ASSUMES: the parameters carry the declared shapes and dtypes.
# CEP:COST: linear in the parameter bytes; no randomness.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py::test_params_json_round_trip_is_exact.
# CEP:SECURITY: no untrusted input; the text carries no secrets.
def params_to_json(params: HypothesisModelParams) -> str:
    if not isinstance(params, HypothesisModelParams):
        raise ValueError("params_to_json requires a HypothesisModelParams instance")
    document = {
        "dtype": K_JSON_DTYPE,
        "w1": [[float(value) for value in row] for row in params.w1.tolist()],
        "b1": [float(value) for value in params.b1.tolist()],
        "w2": [float(value) for value in params.w2.tolist()],
        "b2": float(params.b2.item()),
    }
    return json.dumps(document, sort_keys=True)


# CEP:ID: CS-393
# CEP:WHAT: Deserializes the parameters from the JSON text of params_to_json: validates the document keys and dtype marker, casts every entry back to explicit float32 arrays, and checks the declared shapes, so the round trip is bitwise exact.
# CEP:WHY: design.md section 82.2 requires recorded parameters to be reproducible exactly; the explicit float32 casts and the shape checks reject malformed documents loudly instead of reconstructing a silently different model.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for a non-string argument, for invalid JSON text, for a document that is not an object with exactly the expected keys, for a wrong dtype marker, for non-list w1, b1, or w2 entries, for a non-scalar b2, and for any shape mismatch against the declared contract.
# CEP:ASSUMES: the text came from params_to_json or follows its schema; Python float to float32 conversion is exact for values that originated as float32.
# CEP:COST: linear in the parameter entries; no randomness.
# CEP:EVIDENCE: si_agent/tests/test_hypothesis_model.py::test_params_json_round_trip_is_exact.
# CEP:SECURITY: no untrusted input beyond the text itself; the document is data only.
def params_from_json(text: str) -> HypothesisModelParams:
    if not isinstance(text, str):
        raise ValueError("params_from_json requires the JSON text of params_to_json")
    try:
        document = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError("params_from_json requires valid JSON text") from error
    if not isinstance(document, dict):
        raise ValueError("the parameter document must be a JSON object")
    expected_keys = {"b1", "b2", "dtype", "w1", "w2"}
    if set(document.keys()) != expected_keys:
        raise ValueError(
            "the parameter document must carry exactly the keys"
            f" {sorted(expected_keys)}, got {sorted(document.keys())}"
        )
    if document["dtype"] != K_JSON_DTYPE:
        raise ValueError("only float32 parameter documents are supported")
    for name in ("w1", "b1", "w2"):
        if not isinstance(document[name], list):
            raise ValueError(f"the '{name}' entry must be a JSON array")
    if isinstance(document["b2"], bool) or not isinstance(document["b2"], (int, float)):
        raise ValueError("the 'b2' entry must be a JSON number")
    w1 = jnp.asarray(document["w1"], dtype=jnp.float32)
    b1 = jnp.asarray(document["b1"], dtype=jnp.float32)
    w2 = jnp.asarray(document["w2"], dtype=jnp.float32)
    b2 = jnp.asarray(document["b2"], dtype=jnp.float32)
    if w1.shape != (K_HIDDEN_UNITS, K_FEATURE_COUNT):
        raise ValueError(
            f"w1 must have shape ({K_HIDDEN_UNITS}, {K_FEATURE_COUNT}), got"
            f" {w1.shape}"
        )
    if b1.shape != (K_HIDDEN_UNITS,):
        raise ValueError(f"b1 must have shape ({K_HIDDEN_UNITS},), got {b1.shape}")
    if w2.shape != (K_HIDDEN_UNITS,):
        raise ValueError(f"w2 must have shape ({K_HIDDEN_UNITS},), got {w2.shape}")
    if b2.ndim != 0:
        raise ValueError(f"b2 must be a scalar, got shape {b2.shape}")
    return HypothesisModelParams(w1=w1, b1=b1, w2=w2, b2=b2)
