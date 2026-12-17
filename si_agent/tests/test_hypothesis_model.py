# CEP:FILE: si_agent/tests/test_hypothesis_model.py
# CEP:WHAT: Tests of the JAX hypothesis scorer: bitwise-reproducible initialization under the fixed seed with the declared shapes and dtypes, deterministic bounded scoring for tuple and list inputs, the malformed-feature ValueError discipline, ranking invariance (a strictly dominating feature vector scores higher and ranks first, exact ties break by hypothesis_id ascending, and empty or malformed rankings are guarded), exact JSON serialization round trips, bitwise-reproducible training with an identical loss history, a decreasing loss history, and the batch and epoch guards.
# CEP:WHY: design.md section 82.2 requires deterministic inference and training under fixed seeds with declared precision, and section 84.3 requires ranking invariance and guard behavior on empty and malformed inputs; every determinism assertion is bitwise (raw bytes), never a tolerance.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any determinism, ranking, serialization, guard, or loss-history assertion failing.
# CEP:ASSUMES: the pinned CPU JAX backend is bitwise reproducible for identical keys and inputs; the ranking fixture trains on a monotone mean target that needs no acceptance controller (the acceptance-derived corpus is tested in test_training.py), so this file runs independently of prn_core.si.
# CEP:COST: two short trainings and one ranking-fixture training; bounded.
# CEP:EVIDENCE: CI run of si_agent/tests.
# CEP:SECURITY: no untrusted input.

"""Hypothesis scorer tests: determinism, ranking, serialization, guards."""

import json
import math

import jax
import jax.numpy as jnp
import pytest

from si_agent.hypotheses import HypothesisSpec
from si_agent.hypothesis_model import K_FEATURE_COUNT
from si_agent.hypothesis_model import K_HIDDEN_UNITS
from si_agent.hypothesis_model import K_MODEL_SEED
from si_agent.hypothesis_model import K_TRAINING_EPOCHS
from si_agent.hypothesis_model import _fit
from si_agent.hypothesis_model import init_params
from si_agent.hypothesis_model import loss
from si_agent.hypothesis_model import params_from_json
from si_agent.hypothesis_model import params_to_json
from si_agent.hypothesis_model import rank_hypotheses
from si_agent.hypothesis_model import score
from si_agent.hypothesis_model import train

# Alternative seed proving that different key material differs (the
# precedent of the learned-controller tests).
K_ALT_SEED: int = 20261218

# A declared in-range feature vector for the determinism and guard tests
# (one value per declared feature of the seven-feature schema).
K_SAMPLE_FEATURES: tuple[float, ...] = (0.1, 0.25, 0.5, 0.4, 0.75, 0.35, 0.6)

# A five-entry feature vector for the wrong-length guard.
K_SHORT_FEATURES: tuple[float, ...] = (0.1, 0.2, 0.3, 0.4, 0.5)

# An eight-entry feature vector for the wrong-length guard.
K_LONG_FEATURES: tuple[float, ...] = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)

# A feature vector with a boolean entry (bools are ints by subclassing and
# are rejected by their own check).
K_BOOLEAN_FEATURES: tuple = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, True)

# A feature vector with a non-numeric entry.
K_NONNUMERIC_FEATURES: tuple = (0.1, 0.2, "x", 0.4, 0.5, 0.6, 0.7)

# A feature vector with a non-finite entry.
K_NONFINITE_FEATURES: tuple = (0.1, 0.2, float("nan"), 0.4, 0.5, 0.6, 0.7)

# The first entry of a ranking or history.
K_FIRST: int = 0

# The last entry of a loss history.
K_LAST_ENTRY: int = -1

# Rows of the trainer-determinism fixture batch.
K_TRAINING_TEST_ROWS: int = 64

# Seed of the trainer-determinism fixture batch.
K_TRAINING_TEST_SEED: int = 99

# Epochs of the trainer-determinism fixture.
K_TRAINING_TEST_EPOCHS: int = 40

# Rows of the ranking-fixture corpus.
K_RANKING_ROWS: int = 64

# Seed of the ranking-fixture corpus.
K_RANKING_SEED: int = 4242

# Seed of the ranking-fixture model initialization.
K_RANKING_INIT_SEED: int = 1717

# Epochs of the ranking-fixture training (enough for a decisive margin on
# the monotone target; verified by the fixture's loss and the test's own
# score comparison).
K_RANKING_EPOCHS: int = 2400

# The mean axis of the ranking-fixture labels (one label per row).
K_ROW_MEAN_AXIS: int = 1

# Feature value of the strictly dominating spec.
K_DOMINATING_VALUE: float = 0.9

# Feature value of the strictly dominated spec.
K_DOMINATED_VALUE: float = 0.1

# Width of a wrong-width guard batch.
K_SHORT_WIDTH: int = 5

# Rows of the guard fixture batch.
K_GUARD_ROWS: int = 3

# A fractional argument for the seed and epoch guards (not an integer).
K_FRACTIONAL_ARGUMENT: float = 2.5

# The dtype marker of the serialized documents.
K_JSON_DTYPE: str = "float32"

# The json key order check's sorted marker.
K_SORTED_KEYS: tuple[str, ...] = ("b1", "b2", "dtype", "w1", "w2")


# CEP:WHAT: Bitwise parameter equality: every field's dtype, shape, and raw bytes must match exactly.
# CEP:WHY: design.md section 82.2's determinism contract is bitwise reproducibility, not a float tolerance, and comparing raw bytes avoids any dataclass-equality pitfall with jnp arrays.
# CEP:STATUS: complete
# CEP:FAILURE: any field mismatch returns False.
# CEP:ASSUMES: both arguments are HypothesisModelParams instances.
# CEP:COST: linear in the parameter bytes.
# CEP:EVIDENCE: the determinism tests of this file.
# CEP:SECURITY: no untrusted input.
def _params_equal(left, right) -> bool:
    for name in ("w1", "b1", "w2", "b2"):
        first = getattr(left, name)
        second = getattr(right, name)
        if first.dtype != second.dtype:
            return False
        if first.shape != second.shape:
            return False
        if first.tobytes() != second.tobytes():
            return False
    return True


# CEP:WHAT: The ranking fixture: a model trained on a seeded batch whose labels are the row means, a monotone target that makes a strictly dominating feature vector predict a strictly higher score.
# CEP:WHY: ranking invariance must be tested on a trained model, but the acceptance-derived corpus belongs to test_training.py (it needs prn_core.si); this fixture is independent of the sibling module and its target is a declared monotone function of the features.
# CEP:STATUS: complete
# CEP:FAILURE: the fixture raises through the trainer guards on malformed input.
# CEP:ASSUMES: the trained model approximates the monotone target well enough to order the wide-margin fixture specs (0.9 against 0.1 on every feature).
# CEP:COST: one training run at the declared fixture epochs.
# CEP:EVIDENCE: test_ranking_orders_dominating_spec_first.
# CEP:SECURITY: no untrusted input.
def _monotone_trained_params():
    key = jax.random.PRNGKey(K_RANKING_SEED)
    batch = jax.random.uniform(
        key,
        (K_RANKING_ROWS, K_FEATURE_COUNT),
        dtype=jnp.float32,
    )
    labels = jnp.mean(batch, axis=K_ROW_MEAN_AXIS)
    initial = init_params(K_RANKING_INIT_SEED)
    trained, _history = _fit(initial, batch, labels, K_RANKING_EPOCHS)
    return trained


# CEP:ID: CS-402
# CEP:WHAT: The initialization determinism test: two initializations under the fixed seed produce bitwise-identical parameters with the declared shapes and dtypes, a different seed differs, and boolean or fractional seeds raise ValueError.
# CEP:WHY: design.md section 82.2 requires deterministic inference under fixed seeds; the shape and dtype assertions are the Tensor Protocol evidence for the declared layout (standard.md chapter 59).
# CEP:STATUS: complete
# CEP:FAILURE: any byte difference under the same seed, any shape or dtype drift, or a malformed seed being accepted.
# CEP:ASSUMES: the pinned CPU backend is bitwise reproducible for identical keys.
# CEP:COST: three initializations.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_init_params_is_deterministic_with_declared_tensors():
    first = init_params(K_MODEL_SEED)
    second = init_params(K_MODEL_SEED)
    assert _params_equal(first, second)
    assert first.w1.shape == (K_HIDDEN_UNITS, K_FEATURE_COUNT)
    assert first.b1.shape == (K_HIDDEN_UNITS,)
    assert first.w2.shape == (K_HIDDEN_UNITS,)
    assert first.b2.shape == ()
    assert first.w1.dtype == jnp.float32
    assert first.b1.dtype == jnp.float32
    assert first.w2.dtype == jnp.float32
    assert first.b2.dtype == jnp.float32
    other = init_params(K_ALT_SEED)
    assert not _params_equal(first, other)
    with pytest.raises(ValueError):
        init_params(True)
    with pytest.raises(ValueError):
        init_params(K_FRACTIONAL_ARGUMENT)


# CEP:WHAT: The scoring determinism test: two scorings of one feature vector and the same vector as a list produce the identical Python float inside the open unit interval.
# CEP:WHY: design.md section 82.2 requires deterministic inference; the sigmoid output bounds the score into (0, 1).
# CEP:STATUS: complete
# CEP:FAILURE: any drift between the three scorings or a score outside the open interval.
# CEP:ASSUMES: the declared forward semantics.
# CEP:COST: three forward passes.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_score_is_deterministic_and_bounded():
    params = init_params(K_MODEL_SEED)
    first = score(params, K_SAMPLE_FEATURES)
    second = score(params, K_SAMPLE_FEATURES)
    from_list = score(params, list(K_SAMPLE_FEATURES))
    assert isinstance(first, float)
    assert first == second
    assert first == from_list
    assert 0.0 < first < 1.0


# CEP:ID: CS-403
# CEP:WHAT: The malformed-feature guard test: wrong lengths, boolean, non-numeric, and non-finite entries, and a non-sequence argument all raise ValueError from the score guard.
# CEP:WHY: design.md section 84.3 requires guard behavior on malformed inputs; the score must fail loudly instead of broadcasting (standard.md 59.2.1's no-silent-promotion rule).
# CEP:STATUS: complete
# CEP:FAILURE: any malformed feature vector being scored.
# CEP:ASSUMES: the declared guards of si_agent/hypothesis_model.py.
# CEP:COST: six guard evaluations.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_score_rejects_malformed_features():
    params = init_params(K_MODEL_SEED)
    for malformed in (
        K_SHORT_FEATURES,
        K_LONG_FEATURES,
        K_BOOLEAN_FEATURES,
        K_NONNUMERIC_FEATURES,
        K_NONFINITE_FEATURES,
        K_MODEL_SEED,
    ):
        with pytest.raises(ValueError):
            score(params, malformed)


# CEP:ID: CS-404
# CEP:WHAT: The ranking invariance test: on a model trained to a monotone target, the spec with the strictly dominating feature vector scores strictly higher and ranks first, and the exact ordering is the declared total order (descending score).
# CEP:WHY: design.md section 82.1 makes the model a ranking function over hypotheses and section 84.3 requires ranking invariance testing; the dominating fixture (0.9 on every feature against 0.1) makes the order unambiguous.
# CEP:STATUS: complete
# CEP:FAILURE: a non-first dominating spec or an equal-or-lower dominating score fails the test.
# CEP:ASSUMES: the trained fixture model separates the wide-margin specs (asserted, not assumed silently: the score comparison is inside the test).
# CEP:COST: one fixture training plus two scorings.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_ranking_orders_dominating_spec_first():
    trained = _monotone_trained_params()
    dominating = HypothesisSpec(
        hypothesis_id="spec-dominating",
        subsystem="prn_core.mathematics.discrete",
        description="a strictly dominating feature vector",
        features=(K_DOMINATING_VALUE,) * K_FEATURE_COUNT,
    )
    dominated = HypothesisSpec(
        hypothesis_id="spec-dominated",
        subsystem="prn_core.mathematics.discrete",
        description="a strictly dominated feature vector",
        features=(K_DOMINATED_VALUE,) * K_FEATURE_COUNT,
    )
    ranked = rank_hypotheses(trained, [dominated, dominating])
    assert ranked[K_FIRST][0].hypothesis_id == "spec-dominating"
    assert score(trained, dominating.features) > score(trained, dominated.features)


# CEP:ID: CS-405
# CEP:WHAT: The tie-break test: two specs with identical feature vectors tie exactly and the ranking breaks the tie by hypothesis_id ascending.
# CEP:WHY: design.md section 84.3 requires the deterministic total order; the declared tie-break is the id order, never the input order.
# CEP:STATUS: complete
# CEP:FAILURE: any order other than spec-a before spec-b.
# CEP:ASSUMES: identical feature vectors produce bitwise-equal scores.
# CEP:COST: one ranking of two specs.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_ranking_breaks_exact_ties_by_id_ascending():
    params = init_params(K_MODEL_SEED)
    later = HypothesisSpec(
        hypothesis_id="spec-b",
        subsystem="prn_core.mathematics.discrete",
        description="an exact tie, later id",
        features=(K_DOMINATED_VALUE,) * K_FEATURE_COUNT,
    )
    earlier = HypothesisSpec(
        hypothesis_id="spec-a",
        subsystem="prn_core.mathematics.discrete",
        description="an exact tie, earlier id",
        features=(K_DOMINATED_VALUE,) * K_FEATURE_COUNT,
    )
    ranked = rank_hypotheses(params, [later, earlier])
    assert [spec.hypothesis_id for spec, _value in ranked] == ["spec-a", "spec-b"]


# CEP:ID: CS-406
# CEP:WHAT: The ranking guard test: an empty list ranks empty, a non-list argument, a non-HypothesisSpec entry, and a short-featured spec all raise ValueError.
# CEP:WHY: design.md section 84.3 requires guard behavior on empty and malformed inputs for the ranking surface.
# CEP:STATUS: complete
# CEP:FAILURE: any malformed ranking input being accepted.
# CEP:ASSUMES: the declared guards of si_agent/hypothesis_model.py.
# CEP:COST: four guard evaluations.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_ranking_guards_empty_and_malformed_inputs():
    params = init_params(K_MODEL_SEED)
    assert rank_hypotheses(params, []) == []
    spec = HypothesisSpec(
        hypothesis_id="spec-guard",
        subsystem="prn_core.mathematics.discrete",
        description="a well-formed spec for the guard tests",
        features=K_SAMPLE_FEATURES,
    )
    with pytest.raises(ValueError):
        rank_hypotheses(params, (spec,))
    with pytest.raises(ValueError):
        rank_hypotheses(params, [K_SAMPLE_FEATURES])
    short = HypothesisSpec(
        hypothesis_id="spec-short",
        subsystem="prn_core.mathematics.discrete",
        description="a spec with five features",
        features=K_SHORT_FEATURES,
    )
    with pytest.raises(ValueError):
        rank_hypotheses(params, [short])


# CEP:ID: CS-407
# CEP:WHAT: The serialization round-trip test: params_to_json emits sorted-key JSON with the float32 dtype marker, params_from_json restores the parameters bitwise exactly, the restored document's text is identical, and malformed documents raise ValueError.
# CEP:WHY: design.md section 82.2 requires recorded parameters to reproduce exactly, and standard.md chapter 28.3 requires sorted serialization output; the round trip is asserted at the byte level, not by tolerance.
# CEP:STATUS: complete
# CEP:FAILURE: any byte difference, key-order drift, or accepted malformed document fails the test.
# CEP:ASSUMES: the document schema of si_agent/hypothesis_model.py.
# CEP:COST: two serializations and one deserialization.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_params_json_round_trip_is_exact():
    params = init_params(K_MODEL_SEED)
    text = params_to_json(params)
    restored = params_from_json(text)
    assert _params_equal(params, restored)
    assert params_to_json(restored) == text
    document = json.loads(text)
    assert tuple(document.keys()) == K_SORTED_KEYS
    assert document["dtype"] == K_JSON_DTYPE
    with pytest.raises(ValueError):
        params_from_json("{")
    with pytest.raises(ValueError):
        params_from_json(json.dumps({"dtype": K_JSON_DTYPE}))
    with pytest.raises(ValueError):
        params_from_json(K_MODEL_SEED)


# CEP:ID: CS-408
# CEP:WHAT: The training determinism test: two runs of the scan trainer over the same seed-built batch and the same initial parameters produce bitwise-identical final parameters and identical loss histories, the public train is the scan's final state, and malformed epoch counts raise ValueError.
# CEP:WHY: design.md section 82.2 requires deterministic training under fixed seeds; the assertion is bitwise on parameters and exact on the loss history.
# CEP:STATUS: complete
# CEP:FAILURE: any parameter-byte or history-entry drift between the two runs.
# CEP:ASSUMES: the pinned CPU backend's scan is deterministic for identical inputs.
# CEP:COST: two short trainings.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_fit_and_train_are_deterministic():
    key = jax.random.PRNGKey(K_TRAINING_TEST_SEED)
    batch = jax.random.uniform(
        key,
        (K_TRAINING_TEST_ROWS, K_FEATURE_COUNT),
        dtype=jnp.float32,
    )
    labels = jnp.mean(batch, axis=K_ROW_MEAN_AXIS)
    initial = init_params(K_MODEL_SEED)
    first_params, first_history = _fit(
        initial, batch, labels, K_TRAINING_TEST_EPOCHS
    )
    second_params, second_history = _fit(
        initial, batch, labels, K_TRAINING_TEST_EPOCHS
    )
    assert _params_equal(first_params, second_params)
    assert first_history.tolist() == second_history.tolist()
    trained_once = train(initial, batch, labels, K_TRAINING_TEST_EPOCHS)
    trained_again = train(initial, batch, labels, K_TRAINING_TEST_EPOCHS)
    assert _params_equal(trained_once, trained_again)
    assert _params_equal(trained_once, first_params)
    with pytest.raises(ValueError):
        train(initial, batch, labels, K_FIRST)
    with pytest.raises(ValueError):
        train(initial, batch, labels, True)
    with pytest.raises(ValueError):
        train(initial, batch, labels, K_FRACTIONAL_ARGUMENT)


# CEP:ID: CS-409
# CEP:WHAT: The loss-history test: the per-epoch post-update history has the declared epoch count, stays finite, and decreases from the first to the last entry.
# CEP:WHY: design.md section 82.2 requires the training configuration to be recorded and the trainer demonstrably descends the objective; the bounded budget is the only termination.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong history length, a non-finite entry, or a non-decreasing history.
# CEP:ASSUMES: the monotone fixture target is learnable at the fixture budget.
# CEP:COST: one short training.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_loss_history_decreases_and_stays_finite():
    key = jax.random.PRNGKey(K_TRAINING_TEST_SEED)
    batch = jax.random.uniform(
        key,
        (K_TRAINING_TEST_ROWS, K_FEATURE_COUNT),
        dtype=jnp.float32,
    )
    labels = jnp.mean(batch, axis=K_ROW_MEAN_AXIS)
    initial = init_params(K_MODEL_SEED)
    final, history = _fit(initial, batch, labels, K_TRAINING_TEST_EPOCHS)
    losses = [float(value) for value in history]
    assert len(losses) == K_TRAINING_TEST_EPOCHS
    assert all(math.isfinite(value) for value in losses)
    assert losses[K_LAST_ENTRY] < losses[K_FIRST]


# CEP:ID: CS-410
# CEP:WHAT: The batch guard test: an empty batch, a wrong-width batch, misaligned labels, and matrix labels all raise ValueError, and a valid batch yields a finite scalar loss.
# CEP:WHY: design.md section 84.3 requires guard behavior on empty and malformed inputs; an empty reduction would otherwise return NaN silently, which is never returned.
# CEP:STATUS: complete
# CEP:FAILURE: any malformed batch being accepted or a non-scalar loss being returned.
# CEP:ASSUMES: the declared guards of si_agent/hypothesis_model.py.
# CEP:COST: five loss evaluations.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_loss_guards_empty_and_malformed_batches():
    params = init_params(K_MODEL_SEED)
    key = jax.random.PRNGKey(K_TRAINING_TEST_SEED)
    batch = jax.random.uniform(
        key,
        (K_GUARD_ROWS, K_FEATURE_COUNT),
        dtype=jnp.float32,
    )
    labels = jnp.zeros((K_GUARD_ROWS,), dtype=jnp.float32)
    empty_batch = jnp.zeros((K_FIRST, K_FEATURE_COUNT), dtype=jnp.float32)
    empty_labels = jnp.zeros((K_FIRST,), dtype=jnp.float32)
    narrow_batch = jnp.zeros((K_GUARD_ROWS, K_SHORT_WIDTH), dtype=jnp.float32)
    misaligned_labels = jnp.zeros((K_GUARD_ROWS + 1,), dtype=jnp.float32)
    matrix_labels = jnp.zeros((K_GUARD_ROWS, 1), dtype=jnp.float32)
    with pytest.raises(ValueError):
        loss(params, empty_batch, empty_labels)
    with pytest.raises(ValueError):
        loss(params, narrow_batch, labels)
    with pytest.raises(ValueError):
        loss(params, batch, misaligned_labels)
    with pytest.raises(ValueError):
        loss(params, batch, matrix_labels)
    scalar = loss(params, batch, labels)
    assert scalar.ndim == K_FIRST
    assert math.isfinite(float(scalar))
