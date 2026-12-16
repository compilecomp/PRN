# CEP:FILE: tests/test_learned_controller.py
# CEP:WHAT: Tests of the learned strategy controller: deterministic initialization and proposals under explicit keys, bit-for-bit reproducibility of two full training runs under one key, the post-update loss-history convention and the explicit action-count contract, loss-history decrease over the fixed step budget, the Phase 6 learned-versus-deterministic-baseline experiment on a realizable synthetic task family, the proposal marker and action-index validity, and the ValueError discipline for invalid inputs.
# CEP:WHY: design.md section 56 (Phase 6) requires mathematical strategy learning evaluated against deterministic strategy baselines, section 16 permits a learned controller only as a supplement evaluated against the deterministic one, and section 31 requires its predictions to be proposals and never guarantees, so determinism, the comparison, and the marker are all tested directly.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any determinism, loss-decrease, baseline-comparison, marker, or ValueError assertion failing.
# CEP:ASSUMES: the fixed-key synthetic task family is realizable (the optimal action is a threshold function of the feature sum), so the trained controller beats the always-single-action deterministic baseline on the held-out batch.
# CEP:COST: one cached training run at the declared step budget plus cheap eager checks and initializations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input; deterministic given the fixed keys.

"""Learned strategy controller tests: determinism, training, and the Phase 6
deterministic-baseline comparison."""

import functools

import jax
import jax.numpy as jnp
import pytest

from prn_core.control.learned import evaluate_against_baseline
from prn_core.control.learned import init_learned_controller
from prn_core.control.learned import K_PROPOSAL_KIND
from prn_core.control.learned import learned_controller_nll
from prn_core.control.learned import learned_strategy_proposal
from prn_core.control.learned import train_learned_controller

# Master seed of the learned-controller experiment: one split of this seed
# yields every key used below.
K_MASTER_SEED: int = 11

# Alternative master seed proving that different key material differs.
K_ALT_SEED: int = 12

# Feature dimension of the synthetic task family.
K_FEATURE_DIMENSION: int = 4

# Action count of the synthetic task family (below and above threshold).
K_ACTION_COUNT: int = 2

# Training rows of the synthetic task family.
K_TRAIN_EXAMPLES: int = 128

# Held-out rows of the synthetic task family.
K_HELDOUT_EXAMPLES: int = 64

# Half-width of the uniform feature range.
K_FEATURE_RANGE: float = 2.0

# Feature-sum threshold separating the two optimal actions.
K_SUM_THRESHOLD: float = 0.0

# Optimal action when the feature sum is below the threshold.
K_ACTION_BELOW_THRESHOLD: int = 0

# Optimal action when the feature sum is at or above the threshold.
K_ACTION_ABOVE_THRESHOLD: int = 1

# Feature axis the label rule sums over.
K_SUM_AXIS: int = 1

# Training step budget of the experiment (the documented termination).
K_TRAIN_STEPS: int = 300

# Key count of the master split (training data, held-out data, initialization).
K_KEY_SPLIT_COUNT: int = 3

# The action the fixed deterministic baseline always picks, so it is wrong
# on every above-threshold row of the family.
K_BASELINE_ACTION: int = 0

# Required margin between the initial and final loss-history entries.
K_DECREASE_MARGIN: float = 0.1

# Index of the initial loss-history entry (the loss before any update).
K_FIRST_LOSS: int = 0

# Index of the final loss-history entry.
K_LAST_LOSS: int = -1

# Cache depth of the shared experiment fixture.
K_CACHE_SIZE: int = 1

# Entry value of the hand-built proposal feature vector.
K_SAMPLE_ENTRY: float = 1.5

# Row index used for single-row accesses and mutations.
K_ROW_INDEX: int = 0

# A negative action label for the invalid-input coverage.
K_NEGATIVE_LABEL: int = -1

# Slice bound that drops the last row for the mismatch coverage.
K_DROP_LAST_ROW: int = -1

# A non-positive step count for the invalid-input coverage.
K_ZERO_STEPS: int = 0

# A non-positive feature dimension for the invalid-input coverage.
K_ZERO_DIMENSION: int = 0

# A non-integer feature dimension for the invalid-input coverage.
K_FLOAT_DIMENSION: float = 2.5

# Row count of the small batch of the reproducibility, action-count, and
# loss-history probes.
K_SMALL_BATCH_EXAMPLES: int = 8

# Step budget of the short training runs of the reproducibility, action-count,
# and loss-history probes.
K_SHORT_TRAIN_STEPS: int = 5

# An explicit action count one above the batch-inferred head width.
K_EXPLICIT_ACTION_COUNT: int = 3

# An explicit action count below the batch's highest label plus one for the
# rejection coverage.
K_UNDERSIZED_ACTION_COUNT: int = 1

# A slice bound that empties a batch for the empty-batch coverage.
K_EMPTY_SLICE: int = 0

# A non-integer step count for the invalid-input coverage.
K_FLOAT_STEPS: float = 2.5


# CEP:ID: CS-162
# CEP:WHAT: Builds one deterministic synthetic task batch: uniform features in the declared range and the threshold-rule optimal labels.
# CEP:WHY: The Phase 6 comparison needs a task family where the optimal action is a function of the features (a threshold on the feature sum), which the fixed deterministic baseline cannot represent because it always picks one action.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the key.
# CEP:ASSUMES: the label rule is realizable by the strategy MLP (a halfspace), so the trained controller can beat the baseline.
# CEP:COST: one uniform draw plus one reduction.
# CEP:EVIDENCE: tests/test_learned_controller.py::test_learned_beats_deterministic_baseline.
# CEP:SECURITY: randomness only through the explicit key.
def make_task_batch(key, count):
    features = jax.random.uniform(
        key,
        (count, K_FEATURE_DIMENSION),
        minval=-K_FEATURE_RANGE,
        maxval=K_FEATURE_RANGE,
    )
    feature_sums = jnp.sum(features, axis=K_SUM_AXIS)
    targets = jnp.where(
        feature_sums < K_SUM_THRESHOLD,
        K_ACTION_BELOW_THRESHOLD,
        K_ACTION_ABOVE_THRESHOLD,
    )
    return features, targets.astype(jnp.int32)


# CEP:ID: CS-168
# CEP:WHAT: The shared deterministic experiment fixture: trains the controller on the generated batch and evaluates it against the fixed baseline on the held-out batch, all from the master seed.
# CEP:WHY: The design.md section 49 experiment-record discipline and the test_amortized precedent keep one cached artifact per session carrying every number the tests gate on; the fixed seed makes the comparison bit-for-bit reproducible.
# CEP:STATUS: complete
# CEP:FAILURE: propagates training and evaluation failures.
# CEP:ASSUMES: the master seed is the canonical experiment key.
# CEP:COST: one training run at the declared step budget.
# CEP:EVIDENCE: tests/test_learned_controller.py.
# CEP:SECURITY: randomness only through the explicit keys.
@functools.lru_cache(maxsize=K_CACHE_SIZE)
def trained_experiment():
    master_key = jax.random.PRNGKey(K_MASTER_SEED)
    train_key, heldout_key, init_key = jax.random.split(
        master_key,
        K_KEY_SPLIT_COUNT,
    )
    train_features, train_targets = make_task_batch(train_key, K_TRAIN_EXAMPLES)
    heldout_features, heldout_targets = make_task_batch(
        heldout_key,
        K_HELDOUT_EXAMPLES,
    )
    parameters, loss_history = train_learned_controller(
        init_key,
        train_features,
        train_targets,
        K_TRAIN_STEPS,
    )
    baseline_choices = jnp.full(
        (K_HELDOUT_EXAMPLES,),
        K_BASELINE_ACTION,
        dtype=jnp.int32,
    )
    comparison = evaluate_against_baseline(
        parameters,
        heldout_features,
        baseline_choices,
        heldout_targets,
    )
    return parameters, loss_history, comparison


# CEP:ID: CS-167
# CEP:WHAT: The same key produces identical learned parameters, tree-equal over every leaf.
# CEP:WHY: Deterministic initialization under an explicit key is the design.md section 38 baseline guarantee before any trained controller is trusted.
# CEP:STATUS: complete
# CEP:FAILURE: any leaf pair differing at all.
# CEP:ASSUMES: same key material and dimensions.
# CEP:COST: two initializations.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_same_key_identical_parameters():
    key = jax.random.PRNGKey(K_MASTER_SEED)
    parameters_a = init_learned_controller(
        key,
        K_FEATURE_DIMENSION,
        K_ACTION_COUNT,
    )
    parameters_b = init_learned_controller(
        key,
        K_FEATURE_DIMENSION,
        K_ACTION_COUNT,
    )
    leaves_a = jax.tree_util.tree_leaves(parameters_a)
    leaves_b = jax.tree_util.tree_leaves(parameters_b)
    assert all(
        bool(jnp.array_equal(leaf_a, leaf_b))
        for leaf_a, leaf_b in zip(leaves_a, leaves_b)
    )


# CEP:ID: CS-163
# CEP:WHAT: A different key produces different learned parameters, with at least one leaf differing.
# CEP:WHY: Key sensitivity is the other half of the design.md section 38 explicit-key discipline: the initialization must depend on the key material.
# CEP:STATUS: complete
# CEP:FAILURE: every leaf pair equal between the two keys.
# CEP:ASSUMES: the two seeds are different key material.
# CEP:COST: two initializations.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_different_key_different_parameters():
    key_a = jax.random.PRNGKey(K_MASTER_SEED)
    key_b = jax.random.PRNGKey(K_ALT_SEED)
    parameters_a = init_learned_controller(
        key_a,
        K_FEATURE_DIMENSION,
        K_ACTION_COUNT,
    )
    parameters_b = init_learned_controller(
        key_b,
        K_FEATURE_DIMENSION,
        K_ACTION_COUNT,
    )
    leaves_a = jax.tree_util.tree_leaves(parameters_a)
    leaves_b = jax.tree_util.tree_leaves(parameters_b)
    assert any(
        not bool(jnp.array_equal(leaf_a, leaf_b))
        for leaf_a, leaf_b in zip(leaves_a, leaves_b)
    )


# CEP:ID: CS-166
# CEP:WHAT: The same parameters and the same feature vector produce the identical proposal, same action and same kind.
# CEP:WHY: Proposals are deterministic functions of the parameters and features per the design.md section 38 purity rule; argmax breaks ties toward the low index so the mapping is total.
# CEP:STATUS: complete
# CEP:FAILURE: a differing action or kind between the two calls.
# CEP:ASSUMES: no hidden state anywhere in the proposal path.
# CEP:COST: two forward passes.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_same_features_same_proposal_action():
    key = jax.random.PRNGKey(K_MASTER_SEED)
    parameters = init_learned_controller(
        key,
        K_FEATURE_DIMENSION,
        K_ACTION_COUNT,
    )
    feature_vector = jnp.asarray(
        [K_SAMPLE_ENTRY] * K_FEATURE_DIMENSION,
        dtype=jnp.float32,
    )
    proposal_a = learned_strategy_proposal(parameters, feature_vector)
    proposal_b = learned_strategy_proposal(parameters, feature_vector)
    assert proposal_a.action == proposal_b.action
    assert proposal_a.kind == proposal_b.kind


# CEP:WHAT: Two full training runs from the same explicit key on the same batch produce bit-for-bit identical parameters, equal over every parameter leaf, and bit-for-bit identical full loss histories.
# CEP:WHY: design.md section 38 forbids hidden random state, and mirroring the amortized reproducibility test, bit-for-bit equality of two independent full training runs is the strongest evidence that the explicit key and the scan are the only state anywhere in the pipeline.
# CEP:STATUS: complete
# CEP:FAILURE: any parameter leaf pair or any loss-history entry differing at all.
# CEP:ASSUMES: no hidden state anywhere in the training pipeline.
# CEP:COST: two short training runs on the small batch.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_explicit_key_reproducibility():
    key = jax.random.PRNGKey(K_MASTER_SEED)
    features, targets = make_task_batch(key, K_SMALL_BATCH_EXAMPLES)
    parameters_a, history_a = train_learned_controller(
        key,
        features,
        targets,
        K_SHORT_TRAIN_STEPS,
    )
    parameters_b, history_b = train_learned_controller(
        key,
        features,
        targets,
        K_SHORT_TRAIN_STEPS,
    )
    leaves_a = jax.tree_util.tree_leaves(parameters_a)
    leaves_b = jax.tree_util.tree_leaves(parameters_b)
    assert all(
        bool(jnp.array_equal(leaf_a, leaf_b))
        for leaf_a, leaf_b in zip(leaves_a, leaves_b)
    )
    assert bool(jnp.array_equal(history_a, history_b))


# CEP:WHAT: Training returns the full-length loss history whose final entry is below the initial entry by more than the declared margin.
# CEP:WHY: Design.md Phase 6 training must demonstrably descend the objective; the full length proves the bounded step budget is the only termination, with no early stopping.
# CEP:STATUS: complete
# CEP:FAILURE: a short history, or a final entry above the initial entry minus the margin.
# CEP:ASSUMES: the shared deterministic experiment.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_training_loss_history_decreases():
    _, loss_history, _ = trained_experiment()
    history = jnp.asarray(loss_history)
    assert history.shape[0] == K_TRAIN_STEPS
    assert (
        float(history[K_LAST_LOSS])
        < float(history[K_FIRST_LOSS]) - K_DECREASE_MARGIN
    )


# CEP:WHAT: The loss history carries exactly one entry per step and its final entry equals the loss of the returned final parameters, the post-update convention of the scan body.
# CEP:WHY: The scan body records the loss after each gradient update, so the last history entry must be the loss of the final parameters and not of the initial or previous ones; pinning the convention is a regression test against any pre-update recording drift.
# CEP:STATUS: complete
# CEP:FAILURE: a history length other than the step count, or a final entry that differs from the final parameters' loss, fails.
# CEP:ASSUMES: the short deterministic run of the master-seed small batch.
# CEP:COST: one short training run plus one loss evaluation.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_loss_history_records_post_update_loss():
    key = jax.random.PRNGKey(K_MASTER_SEED)
    features, targets = make_task_batch(key, K_SMALL_BATCH_EXAMPLES)
    parameters, loss_history = train_learned_controller(
        key,
        features,
        targets,
        K_SHORT_TRAIN_STEPS,
    )
    history = jnp.asarray(loss_history)
    assert history.shape[0] == K_SHORT_TRAIN_STEPS
    final_loss = learned_controller_nll(parameters, features, targets)
    assert float(history[K_LAST_LOSS]) == float(final_loss)


# CEP:WHAT: An explicit action count one above the batch-inferred head width is honored (the output head of the returned parameters carries exactly that many actions), while an action count below the batch's highest label plus one and a boolean action count are rejected with ValueError.
# CEP:WHY: The documented caller contract takes the head width from the explicit action_count argument when the batch never exhibits the family's highest action, so the argument must both widen the head and enforce the batch-label lower bound loudly, and a boolean must not pass as a count because bools are ints by subclassing.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong output-head width, or a missing raise on the undersized or boolean action count, fails.
# CEP:ASSUMES: the small batch's highest label is one below the inferred head width of two.
# CEP:COST: one short training run plus two rejected calls.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_explicit_action_count_argument():
    key = jax.random.PRNGKey(K_MASTER_SEED)
    features, targets = make_task_batch(key, K_SMALL_BATCH_EXAMPLES)
    parameters, _ = train_learned_controller(
        key,
        features,
        targets,
        K_SHORT_TRAIN_STEPS,
        action_count=K_EXPLICIT_ACTION_COUNT,
    )
    assert parameters.output_weights.shape[0] == K_EXPLICIT_ACTION_COUNT
    assert parameters.output_biases.shape[0] == K_EXPLICIT_ACTION_COUNT
    with pytest.raises(ValueError):
        train_learned_controller(
            key,
            features,
            targets,
            K_SHORT_TRAIN_STEPS,
            action_count=K_UNDERSIZED_ACTION_COUNT,
        )
    with pytest.raises(ValueError):
        train_learned_controller(
            key,
            features,
            targets,
            K_SHORT_TRAIN_STEPS,
            action_count=True,
        )


# CEP:ID: CS-164
# CEP:WHAT: The Phase 6 comparison: on the held-out batch the trained controller's correct count exceeds the fixed deterministic baseline's correct count, with the baseline right on only part of the family.
# CEP:WHY: Design.md section 56 (Phase 6) requires the learned controller to be evaluated against deterministic strategy baselines before supplementing them (sections 16 and 31); the realizable threshold rule makes the win robust rather than lucky.
# CEP:STATUS: complete
# CEP:FAILURE: the learned count failing to exceed the baseline count, or the baseline covering the whole family, which would make the comparison vacuous.
# CEP:ASSUMES: the shared deterministic experiment; the always-single-action baseline is the deterministic stand-in for the fixed rule table of prn_core/control/controller.py.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_learned_beats_deterministic_baseline():
    _, _, comparison = trained_experiment()
    assert comparison.total == K_HELDOUT_EXAMPLES
    assert (
        K_ACTION_BELOW_THRESHOLD
        < comparison.baseline_correct
        < comparison.total
    )
    assert comparison.learned_correct > comparison.baseline_correct
    assert (
        K_ACTION_BELOW_THRESHOLD
        <= comparison.learned_agreements
        <= comparison.total
    )


# CEP:ID: CS-165
# CEP:WHAT: The proposal marker and action validity: the kind field equals the module's proposal constant and the action is a valid index of the action set.
# CEP:WHY: Design.md section 31 requires every learned prediction to carry the proposal marker explicitly; a proposal outside the action index range would be an unusable action index.
# CEP:STATUS: complete
# CEP:FAILURE: a kind other than the proposal constant, or an action index outside the declared range.
# CEP:ASSUMES: the shared deterministic experiment.
# CEP:COST: one forward pass.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_proposal_marker_and_valid_actions():
    parameters, _, _ = trained_experiment()
    feature_vector = jnp.asarray(
        [K_SAMPLE_ENTRY] * K_FEATURE_DIMENSION,
        dtype=jnp.float32,
    )
    proposal = learned_strategy_proposal(parameters, feature_vector)
    assert proposal.kind == K_PROPOSAL_KIND
    assert K_ACTION_BELOW_THRESHOLD <= proposal.action < K_ACTION_COUNT


# CEP:ID: CS-177
# CEP:WHAT: The ValueError discipline: non-positive, boolean, or non-integer dimensions and step counts, empty batches, rank and row-count mismatches, non-integer or negative labels, out-of-range optimal choices, and misaligned evaluation vectors all raise ValueError.
# CEP:WHY: The repository's failure discipline requires invalid shapes, dimensions, and label values to surface as explicit errors rather than silent broadcasts, and the empty batches and boolean or non-integer counts are exactly the inputs whose silent handling would produce NaN reductions or subclassed-bool coercion.
# CEP:STATUS: complete
# CEP:FAILURE: any invalid input passing silently instead of raising ValueError.
# CEP:ASSUMES: the fixed synthetic batch of the master seed.
# CEP:COST: eager validation paths only; no training runs.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_invalid_inputs_raise_value_error():
    key = jax.random.PRNGKey(K_MASTER_SEED)
    features, targets = make_task_batch(key, K_TRAIN_EXAMPLES)
    parameters = init_learned_controller(
        key,
        K_FEATURE_DIMENSION,
        K_ACTION_COUNT,
    )
    with pytest.raises(ValueError):
        init_learned_controller(key, K_ZERO_DIMENSION, K_ACTION_COUNT)
    with pytest.raises(ValueError):
        init_learned_controller(key, K_FEATURE_DIMENSION, K_ZERO_DIMENSION)
    with pytest.raises(ValueError):
        init_learned_controller(key, K_FLOAT_DIMENSION, K_ACTION_COUNT)
    with pytest.raises(ValueError):
        init_learned_controller(key, True, K_ACTION_COUNT)
    with pytest.raises(ValueError):
        train_learned_controller(key, features, targets, K_ZERO_STEPS)
    with pytest.raises(ValueError):
        train_learned_controller(key, features, targets, True)
    with pytest.raises(ValueError):
        train_learned_controller(key, features, targets, K_FLOAT_STEPS)
    with pytest.raises(ValueError):
        train_learned_controller(
            key,
            features,
            targets[:K_DROP_LAST_ROW],
            K_TRAIN_STEPS,
        )
    with pytest.raises(ValueError):
        train_learned_controller(
            key,
            features[:K_EMPTY_SLICE],
            targets[:K_EMPTY_SLICE],
            K_TRAIN_STEPS,
        )
    with pytest.raises(ValueError):
        train_learned_controller(
            key,
            features,
            targets.at[K_ROW_INDEX].set(K_NEGATIVE_LABEL),
            K_TRAIN_STEPS,
        )
    with pytest.raises(ValueError):
        train_learned_controller(
            key,
            features,
            targets.astype(jnp.float32),
            K_TRAIN_STEPS,
        )
    with pytest.raises(ValueError):
        learned_controller_nll(parameters, features[K_ROW_INDEX], targets)
    with pytest.raises(ValueError):
        learned_controller_nll(parameters, features, targets[:K_DROP_LAST_ROW])
    with pytest.raises(ValueError):
        learned_controller_nll(
            parameters,
            features[:K_EMPTY_SLICE],
            targets[:K_EMPTY_SLICE],
        )
    with pytest.raises(ValueError):
        evaluate_against_baseline(
            parameters,
            features,
            targets[:K_DROP_LAST_ROW],
            targets,
        )
    with pytest.raises(ValueError):
        evaluate_against_baseline(
            parameters,
            features,
            targets,
            targets + K_ACTION_COUNT,
        )
    with pytest.raises(ValueError):
        evaluate_against_baseline(
            parameters,
            features[:K_EMPTY_SLICE],
            targets[:K_EMPTY_SLICE],
            targets[:K_EMPTY_SLICE],
        )
