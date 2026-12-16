# CEP:FILE: prn_core/control/learned.py
# CEP:WHAT: The learned mathematical strategy controller of design.md Phase 6: a one-hidden-layer MLP over problem features that proposes strategy actions with an explicit proposal marker, a full-batch gradient-descent trainer inside jax.lax.scan with a bounded step budget, and the deterministic-baseline comparison that reports learned and baseline correctness and their agreement without collapsing them into one score.
# CEP:WHY: design.md section 56 (Phase 6) requires mathematical strategy learning compared against deterministic strategy baselines, section 16 permits a learned strategy controller only when it is evaluated against the deterministic one of prn_core/control/controller.py, and section 31 requires the learned controller's predictions to be proposals and never mathematical guarantees, so every proposal carries the kind marker and the evaluation reports both controllers' counts.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: invalid or boolean dimensions, mismatched shapes, empty batches, non-integer labels, negative or out-of-range labels, a non-integer or non-positive step count, or an explicit action count below the batch's highest label raise ValueError; training terminates only at the fixed step budget and returns the final parameters with the post-update loss history (bounded and documented, never silent); a mislabeling proposal surfaces as a wrong count in the baseline comparison rather than as silence.
# CEP:ASSUMES: problem features and target labels are honest; the output head width is the explicit action_count argument or the batch's highest label plus one (the documented caller contract); every consumer reads the kind marker before trusting an action (the marker is the design.md section 31 enforcement).
# CEP:COST: initialization is two normal draws; one proposal or one batch NLL is one MLP forward pass over the rows; training is the declared step count of full-batch gradient steps inside one jax.lax.scan; evaluation is one vmapped forward pass plus three count reductions.
# CEP:EVIDENCE: tests/test_learned_controller.py.
# CEP:SECURITY: no untrusted input; deterministic given the caller's key.

"""The learned mathematical strategy controller (design.md Phase 6, section 31).

This module supplements the deterministic controller of
prn_core/control/controller.py: its select_math_strategy rule table is the
deterministic baseline, and a learned controller may replace or supplement it
only after benchmark evidence (design.md sections 16, 31, and 56). The
learned controller maps a problem feature vector to strategy action logits
and emits StrategyProposal values whose kind field is the proposal marker:
a prediction, never a mathematical guarantee (design.md section 31). Its
evaluation entry point reports the learned controller's correct count, the
deterministic baseline's correct count, and their agreement count side by
side, which is exactly the Phase 6 comparison.
"""

from typing import NamedTuple

import jax
import jax.numpy as jnp

from prn_core.distributions.categorical import categorical_log_probabilities

# Width of the single tanh hidden layer of the strategy network.
K_HIDDEN_WIDTH: int = 16

# Scale of the initializer's normal draws for both weight matrices.
K_INIT_SCALE: float = 0.1

# Learning rate of the full-batch gradient-descent trainer.
K_LEARNING_RATE: float = 0.1

# The kind marker of every learned strategy proposal: design.md section 31
# requires controller predictions to be proposals, never guarantees, and this
# constant is the single marker vocabulary the consumers must read.
K_PROPOSAL_KIND: str = "proposal"

# Key count of the initializer's key split (hidden layer, output layer).
K_LAYER_KEY_COUNT: int = 2

# Index of the split key that draws the hidden-layer weights.
K_HIDDEN_KEY_INDEX: int = 0

# Index of the split key that draws the output-layer weights.
K_OUTPUT_KEY_INDEX: int = 1

# Expected ndim of a feature batch (rows of feature vectors).
K_FEATURE_BATCH_NDIM: int = 2

# Expected ndim of a target or choice vector (one entry per batch row).
K_CHOICE_VECTOR_NDIM: int = 1

# Probability axis of the batched log-probability table.
K_PROBABILITY_AXIS: int = 1

# Argmax axis of the batched logits (the action axis, last).
K_LOGIT_AXIS: int = -1


class LearnedStrategyParameters(NamedTuple):
    # CEP:WHAT: The parameter PyTree of the learned strategy controller: the hidden and output weight matrices and bias vectors of the one-hidden-layer MLP.
    # CEP:WHY: A flat NamedTuple stays an immutable PyTree so jax.grad, jit, and lax.scan treat the controller functionally with no hidden state, per the design.md section 38 execution rules.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: shapes follow hidden width by feature dimension, hidden width, action count by hidden width, and action count.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_learned_controller.py.
    # CEP:SECURITY: no untrusted input.
    hidden_weights: jax.Array
    hidden_biases: jax.Array
    output_weights: jax.Array
    output_biases: jax.Array


class StrategyProposal(NamedTuple):
    # CEP:WHAT: One learned-controller output: the proposed action index and the kind marker that marks the prediction as a proposal.
    # CEP:WHY: design.md section 31 requires the learned controller's predictions to be proposals, never mathematical guarantees, so the marker travels with every proposal instead of living in documentation.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the action index is a valid index of the output head.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_learned_controller.py::test_proposal_marker_and_valid_actions.
    # CEP:SECURITY: no untrusted input.
    action: int
    kind: str


class BaselineComparison(NamedTuple):
    # CEP:WHAT: The Phase 6 comparison record: the evaluation batch size, the learned controller's correct count, the deterministic baseline's correct count, and the count of rows where the two controllers agree.
    # CEP:WHY: design.md section 56 (Phase 6) requires the learned controller to be evaluated against deterministic strategy baselines, and design.md section 31 forbids collapsing the evidence; the four counts stay separate fields, never one score.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the counts come from evaluate_against_baseline over one fixed batch.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_learned_controller.py::test_learned_beats_deterministic_baseline.
    # CEP:SECURITY: no untrusted input.
    total: int
    learned_correct: int
    baseline_correct: int
    learned_agreements: int


# CEP:ID: CS-131
# CEP:WHAT: Initializes the learned strategy parameters from an explicit jax.random key: normal draws at the named init scale for both weight matrices and zero biases, after validating positive integer dimensions.
# CEP:WHY: design.md section 38 requires explicit random keys and immutable parameter state; the named scale keeps the initialization strength inspectable and the split order fixes which key draws which layer.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when a dimension is not a positive integer; never returns silently on bad input.
# CEP:ASSUMES: the key is a valid jax.random key; the dimensions come from the caller's problem family.
# CEP:COST: two normal draws; deterministic given the key.
# CEP:EVIDENCE: tests/test_learned_controller.py::test_same_key_identical_parameters and the invalid-input test.
# CEP:SECURITY: randomness only through the explicit key.
def init_learned_controller(key, feature_dimension, action_count):
    if (
        not isinstance(feature_dimension, int)
        or not isinstance(action_count, int)
        or isinstance(feature_dimension, bool)
        or isinstance(action_count, bool)
        or feature_dimension < 1
        or action_count < 1
    ):
        raise ValueError(
            "feature_dimension and action_count must be positive integers"
            " (bools are rejected)"
        )
    layer_keys = jax.random.split(key, K_LAYER_KEY_COUNT)
    hidden_weights = (
        jax.random.normal(
            layer_keys[K_HIDDEN_KEY_INDEX],
            (K_HIDDEN_WIDTH, feature_dimension),
        )
        * K_INIT_SCALE
    )
    output_weights = (
        jax.random.normal(
            layer_keys[K_OUTPUT_KEY_INDEX],
            (action_count, K_HIDDEN_WIDTH),
        )
        * K_INIT_SCALE
    )
    hidden_biases = jnp.zeros((K_HIDDEN_WIDTH,), dtype=jnp.float32)
    output_biases = jnp.zeros((action_count,), dtype=jnp.float32)
    return LearnedStrategyParameters(
        hidden_weights=hidden_weights,
        hidden_biases=hidden_biases,
        output_weights=output_weights,
        output_biases=output_biases,
    )


# CEP:WHAT: The pure forward pass of the strategy MLP: a tanh hidden layer over the feature vector and a linear output head of action logits.
# CEP:WHY: design.md section 38 requires mathematical operations as pure functions; the logits are the shared trunk of proposals, training, and evaluation.
# CEP:STATUS: complete
# CEP:FAILURE: a width mismatch between the parameters and the feature vector raises from the matrix product.
# CEP:ASSUMES: the parameter PyTree and the feature vector widths agree.
# CEP:COST: one matrix-vector product per layer.
# CEP:EVIDENCE: tests/test_learned_controller.py.
# CEP:SECURITY: no untrusted input; deterministic.
def learned_strategy_logits(parameters, feature_vector):
    hidden_activations = jnp.tanh(
        parameters.hidden_weights @ feature_vector + parameters.hidden_biases
    )
    return (
        parameters.output_weights @ hidden_activations + parameters.output_biases
    )


# CEP:WHAT: One learned strategy proposal: the argmax action of the logits with the design.md section 31 proposal marker attached.
# CEP:WHY: The proposal is the learned controller's public prediction unit; the kind field marks it as a proposal and never a guarantee, so consumers cannot consume the action without seeing the marker.
# CEP:STATUS: complete
# CEP:FAILURE: none; a deterministic function of the parameters and the features.
# CEP:ASSUMES: finite logits; the argmax index is valid for the output head; the pinned CPU backend breaks argmax ties toward the lowest index, which keeps the deterministic mapping total.
# CEP:COST: one forward pass plus one argmax.
# CEP:EVIDENCE: tests/test_learned_controller.py::test_proposal_marker_and_valid_actions.
# CEP:SECURITY: no untrusted input; deterministic.
def learned_strategy_proposal(parameters, feature_vector):
    logits = learned_strategy_logits(parameters, feature_vector)
    action = int(jnp.argmax(logits))
    return StrategyProposal(action=action, kind=K_PROPOSAL_KIND)


# CEP:ID: CS-132
# CEP:WHAT: The mean cross-entropy of the strategy logits against target action indices over one batch, with static shape and label-dtype validation at the entry.
# CEP:WHY: Cross-entropy against recorded optimal actions is the design.md Phase 6 training objective; the static shape and dtype checks give invalid batches an explicit ValueError instead of a silent broadcast. The label-range contract (targets inside the output head) is an eager-caller duty: under jax.grad and lax.scan the target values become abstract jaxpr inputs that cannot be inspected without breaking tracing, so train_learned_controller and evaluate_against_baseline enforce the range eagerly on the identical batch before any kernel is traced.
# CEP:STATUS: complete
# CEP:FAILURE: a feature batch that is not a matrix, a target vector of the wrong rank, a row-count mismatch, an empty batch, or non-integer targets raises ValueError (an empty reduction would otherwise silently produce NaN, which is never returned); out-of-range labels are rejected eagerly by the public callers (the trainer's head width is the batch maximum plus one by construction and evaluate_against_baseline range-checks both vectors) because the traced kernel cannot inspect values; non-finite logits propagate as NaN loss.
# CEP:ASSUMES: target entries are integer action labels of the output head, an eager-caller contract enforced by train_learned_controller and evaluate_against_baseline.
# CEP:COST: one vmapped forward pass plus one softmax reduction.
# CEP:EVIDENCE: tests/test_learned_controller.py (the training and invalid-input tests).
# CEP:SECURITY: no untrusted input.
def learned_controller_nll(parameters, feature_batch, target_indices):
    features = jnp.asarray(feature_batch)
    targets = jnp.asarray(target_indices)
    if (
        features.ndim != K_FEATURE_BATCH_NDIM
        or targets.ndim != K_CHOICE_VECTOR_NDIM
    ):
        raise ValueError(
            "feature_batch must be a matrix and target_indices a vector"
        )
    if features.shape[0] != targets.shape[0]:
        raise ValueError(
            "feature_batch and target_indices must have the same row count"
        )
    if features.shape[0] < 1:
        raise ValueError("the batch must contain at least one row")
    if not jnp.issubdtype(targets.dtype, jnp.integer):
        raise ValueError("target_indices must hold integer action labels")
    logits_batch = jax.vmap(
        learned_strategy_logits,
        in_axes=(None, 0),
    )(parameters, features)
    log_probabilities = categorical_log_probabilities(logits_batch)
    picked_log_probability = jnp.take_along_axis(
        log_probabilities,
        targets[:, jnp.newaxis],
        axis=K_PROBABILITY_AXIS,
    )
    return -jnp.mean(picked_log_probability)


# CEP:ID: CS-130
# CEP:WHAT: One full-batch gradient-descent update of the strategy parameters on the training batch at the named learning rate.
# CEP:WHY: The update is the scan body's kernel; a pure jax.grad plus a tree map honors the design.md section 38 no-mutation rule inside traced code.
# CEP:STATUS: complete
# CEP:FAILURE: NaN gradients from a non-finite batch propagate to NaN parameters.
# CEP:ASSUMES: the batch shapes satisfy learned_controller_nll.
# CEP:COST: one forward-backward pass plus an elementwise tree map.
# CEP:EVIDENCE: tests/test_learned_controller.py::test_training_loss_history_decreases.
# CEP:SECURITY: no untrusted input.
def _gradient_step(parameters, feature_batch, target_indices):
    gradient = jax.grad(learned_controller_nll)(
        parameters, feature_batch, target_indices
    )
    return jax.tree_util.tree_map(
        lambda parameter, direction: parameter - K_LEARNING_RATE * direction,
        parameters,
        gradient,
    )


# CEP:ID: CS-133
# CEP:WHAT: Trains the learned strategy controller from one explicit key: validates the batch, takes the output head width from the explicit action_count argument or infers it from the target maximum, initializes, and runs the fixed step count of full-batch gradient steps inside jax.lax.scan, returning the final parameters and the post-update loss history.
# CEP:WHY: design.md section 38 mandates lax.scan for iterative computation and explicit keys for initialization; the bounded step budget is the documented termination (no early stopping, no unbounded loop), and the history makes the descent inspectable.
# CEP:STATUS: complete
# CEP:FAILURE: a non-matrix feature batch, a rank-mismatched target vector, a row-count mismatch, an empty batch, non-integer labels, a negative label, a non-integer or non-positive step count (bools rejected), or an explicit action_count below the batch's highest label plus one raises ValueError; the training itself always returns at the budget.
# CEP:ASSUMES: target labels are non-negative integer action indices, enforced by the checks above; the head width is the explicit action_count argument when given and otherwise the batch maximum plus one (the documented caller contract: a batch that never exhibits the family's highest action needs the explicit argument).
# CEP:COST: one initialization plus the declared step count of jitted gradient steps inside one scan.
# CEP:EVIDENCE: tests/test_learned_controller.py (the training and invalid-input tests).
# CEP:SECURITY: randomness only through the explicit key.
def train_learned_controller(key, feature_batch, target_indices, steps, action_count=None):
    if not isinstance(steps, int) or isinstance(steps, bool) or steps < 1:
        raise ValueError("steps must be a positive integer step count (bools are rejected)")
    if action_count is not None and (
        not isinstance(action_count, int)
        or isinstance(action_count, bool)
        or action_count < 1
    ):
        raise ValueError(
            "action_count must be a positive integer action count (bools are rejected)"
        )
    features = jnp.asarray(feature_batch)
    targets = jnp.asarray(target_indices)
    if (
        features.ndim != K_FEATURE_BATCH_NDIM
        or targets.ndim != K_CHOICE_VECTOR_NDIM
    ):
        raise ValueError(
            "feature_batch must be a matrix and target_indices a vector"
        )
    if features.shape[0] != targets.shape[0]:
        raise ValueError(
            "feature_batch and target_indices must have the same row count"
        )
    if features.shape[0] < 1:
        raise ValueError("the training batch must contain at least one row")
    if not jnp.issubdtype(targets.dtype, jnp.integer):
        raise ValueError("target_indices must hold integer action labels")
    if int(jnp.min(targets)) < 0:
        raise ValueError("target_indices entries must be non-negative")
    inferred_action_count = int(jnp.max(targets)) + 1
    if action_count is None:
        action_count = inferred_action_count
    elif action_count < inferred_action_count:
        raise ValueError(
            "action_count must be at least the batch's highest label plus one:"
            f" {inferred_action_count}"
        )
    feature_dimension = int(features.shape[1])
    parameters = init_learned_controller(key, feature_dimension, action_count)
    compiled_step = jax.jit(_gradient_step)

    # CEP:WHAT: One scan body of the training loop: applies the compiled gradient step and returns the updated parameters with the post-update loss.
    # CEP:WHY: design.md section 38 mandates jax.lax.scan for iterative computation, so the scan body pairs the new parameter carry with the loss after the update, making the history record every step.
    # CEP:STATUS: complete
    # CEP:FAILURE: NaN gradients from a non-finite batch propagate to NaN parameters and are visible in the loss history rather than hidden.
    # CEP:ASSUMES: the batch shapes satisfy learned_controller_nll.
    # CEP:COST: one jitted gradient step plus one loss evaluation per scan step.
    # CEP:EVIDENCE: tests/test_learned_controller.py::test_training_loss_history_decreases.
    def scan_body(carry, _):
        updated = compiled_step(carry, features, targets)
        return (
            updated,
            learned_controller_nll(updated, features, targets),
        )

    final_parameters, loss_history = jax.lax.scan(
        scan_body,
        parameters,
        xs=None,
        length=steps,
    )
    return final_parameters, loss_history


# CEP:ID: CS-173
# CEP:WHAT: The Phase 6 deterministic-baseline comparison: predicts the learned action per row and reports the batch size, the learned and baseline correct counts, and the agreement count as separate fields.
# CEP:WHY: design.md section 56 (Phase 6) requires the learned controller to be evaluated against deterministic strategy baselines, and section 31 forbids collapsing the evidence into one score, so both correctness counts and the agreement count are reported side by side.
# CEP:STATUS: complete
# CEP:FAILURE: a non-matrix feature batch, rank-mismatched choice vectors, row-count mismatches, an empty evaluation batch, or choice entries outside the action index range raise ValueError (the range reductions would otherwise fail on an empty batch with an opaque error rather than the contract message).
# CEP:ASSUMES: optimal_choices is the ground-truth best action per row and baseline_choices is what the deterministic baseline picked; the counts are honest evidence about this batch, never a guarantee of future behavior.
# CEP:COST: one vmapped forward pass plus three count reductions.
# CEP:EVIDENCE: tests/test_learned_controller.py::test_learned_beats_deterministic_baseline.
# CEP:SECURITY: no untrusted input; deterministic given the parameters.
def evaluate_against_baseline(parameters, feature_batch, baseline_choices, optimal_choices):
    features = jnp.asarray(feature_batch)
    baseline = jnp.asarray(baseline_choices)
    optimal = jnp.asarray(optimal_choices)
    if features.ndim != K_FEATURE_BATCH_NDIM:
        raise ValueError("feature_batch must be a matrix of feature rows")
    if (
        baseline.ndim != K_CHOICE_VECTOR_NDIM
        or optimal.ndim != K_CHOICE_VECTOR_NDIM
    ):
        raise ValueError(
            "baseline_choices and optimal_choices must be action vectors"
        )
    if (
        baseline.shape[0] != features.shape[0]
        or optimal.shape[0] != features.shape[0]
    ):
        raise ValueError(
            "baseline_choices and optimal_choices must align with the feature rows"
        )
    if features.shape[0] < 1:
        raise ValueError("the evaluation batch must contain at least one row")
    action_count = int(parameters.output_weights.shape[0])
    if int(jnp.min(optimal)) < 0 or int(jnp.max(optimal)) >= action_count:
        raise ValueError("optimal_choices entries must be valid action indices")
    if int(jnp.min(baseline)) < 0 or int(jnp.max(baseline)) >= action_count:
        raise ValueError("baseline_choices entries must be valid action indices")
    logits_batch = jax.vmap(
        learned_strategy_logits,
        in_axes=(None, 0),
    )(parameters, features)
    learned_actions = jnp.argmax(logits_batch, axis=K_LOGIT_AXIS)
    total = int(features.shape[0])
    learned_correct = int(jnp.sum(learned_actions == optimal))
    baseline_correct = int(jnp.sum(baseline == optimal))
    learned_agreements = int(jnp.sum(learned_actions == baseline))
    return BaselineComparison(
        total=total,
        learned_correct=learned_correct,
        baseline_correct=baseline_correct,
        learned_agreements=learned_agreements,
    )
