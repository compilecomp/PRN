# CEP:FILE: prn_core/sbi/neural.py
# CEP:WHAT: The neural SBI layer of design.md section 69 in the repository's small-MLP idiom: forward-simulated (theta, x) pair datasets from the declared grid simulator, the shared manual-Adam trainer in a fixed-seed jax.lax.scan loop, and the three estimators NPE (a conditional density estimator over the discretized parameter grid with a softmax head), NLE (a likelihood estimator over the observation grid), and NRE (a binary classifier over matched and unmatched (theta, x) pairs whose logits give the density ratio), each returning a section 39 result with the unsupported status when no simulator is declared.
# CEP:WHY: design.md section 69.2 requires Neural Posterior Estimation, Neural Likelihood Estimation, and Neural Ratio Estimation next to ABC; the estimators follow the recognition-network idiom of prn_core/inference/amortized.py and the neural-factor idiom of prn_core/energies/neural.py (explicit PRNG keys, pure functions, fan-in-scaled normal initialization, tanh hidden layers, linear heads, manual Adam in lax.scan), and design.md section 69.3 requires the approximation information and the unsupported status on every result.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table yields the unsupported status with a none value rather than an error; an observed or declared value that is not a grid value raises ValueError; training stops after the declared step budget and returns the final parameters and loss history; the neural value is knowingly unguaranteed by the certificate subsystem because no certified bound exists for it.
# CEP:ASSUMES: the simulator table is row-stochastic over the observation grid and the prior masses are normalized; every declared value lies on its grid; randomness only through the explicit jax PRNG key.
# CEP:COST: one categorical draw per simulated pair plus the declared number of jitted Adam steps per fit.
# CEP:EVIDENCE: tests/test_sbi.py (fixed-seed argmax recovery and objective decrease on the deterministic identity simulator, and the unsupported paths).
# CEP:SECURITY: randomness only through the explicit key.

"""NPE, NLE, and NRE over grid simulators in the small-MLP idiom (design.md section 69)."""

from typing import NamedTuple

import jax
import jax.numpy as jnp

from prn_core.certificates.records import Unguaranteed
from prn_core.certificates.records import unguaranteed_status
from prn_core.distributions.categorical import categorical_log_probabilities
from prn_core.sbi.abc import K_REASON_NO_SIMULATOR
from prn_core.sbi.abc import K_STATUS_SUPPORTED
from prn_core.sbi.abc import K_STATUS_UNSUPPORTED
from prn_core.sbi.abc import SimulatorSpec
from prn_core.sbi.abc import grid_index

# Hidden width of the small MLP (matches the recognition-network scale of the v0.1 scope).
K_HIDDEN_WIDTH: int = 16

# Default training pair count of one estimator fit.
K_PAIR_COUNT: int = 256

# Default training step budget of one estimator fit.
K_TRAIN_STEPS: int = 300

# Adam optimizer constants of the neural SBI trainer.
K_ADAM_LEARNING_RATE: float = 0.01
K_ADAM_BETA_ONE: float = 0.9
K_ADAM_BETA_TWO: float = 0.999
K_ADAM_EPSILON: float = 1e-8

# Zero step index of the Adam carry.
K_INITIAL_STEP: int = 0

# Unit step increment of the Adam step counter.
K_STEP_ONE: int = 1

# Exponent of the squared-gradient term of Adam.
K_SQUARE: int = 2

# Layer count of the small MLP (input, hidden, head).
K_LAYER_COUNT: int = 2

# Index of the last loss-history entry (the final-step loss).
K_HISTORY_LAST: int = -1

# Pair factor of NRE: one matched and one unmatched pair per declared pair slot.
K_NRE_PAIR_FACTOR: int = 2

# Key count of the NRE entry point (matched, unmatched, init).
K_NRE_KEY_COUNT: int = 3

# Key count of the unmatched pair draws (target, confounder, observation), one child
# key per draw so no two correlated draws share a key.
K_NRE_UNMATCHED_KEY_COUNT: int = 3

# Single-logit output width of the NRE binary classifier head.
K_BINARY_LOGIT_WIDTH: int = 1

# Last-axis index of the batched reductions.
K_LAST_AXIS: int = -1

# Reason recorded for the assurance record of a neural value.
K_REASON_NEURAL_VALUE: str = "a neural estimator has no certified bound and no measurement variance to report"

# Method name of neural posterior estimation.
K_METHOD_NPE: str = "npe"

# Method name of neural likelihood estimation.
K_METHOD_NLE: str = "nle"

# Method name of neural ratio estimation.
K_METHOD_NRE: str = "nre"


class NeuralSbiParameters(NamedTuple):
    # CEP:WHAT: The parameter PyTree of the neural SBI estimators: per-layer weight matrices and bias vectors.
    # CEP:WHY: A NamedTuple of plain lists stays a flat PyTree so jit, vmap, and grad treat the network functionally with no hidden state, per the design.md section 38 execution rules and the shared idiom of prn_core/inference/amortized.py.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: shapes follow the declared input and output widths.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_sbi.py.
    # CEP:SECURITY: no untrusted input.
    weights: list
    biases: list


class NeuralSbiResult(NamedTuple):
    # CEP:WHAT: One neural SBI result: the status, the method, the value (the NPE posterior over the parameter grid, the NLE likelihood over the observation grid, or the NRE ratio posterior), the loss history and final loss of the fit, the pair and step counts, the interpretation, and the assurance record from the certificate subsystem.
    # CEP:WHY: design.md section 39 requires every result to carry the approximation method, its budget, and its approximation information, and design.md section 69.3 requires the unsupported status when no simulator is declared; the record keeps the value inseparable from its status, budget, and assurance.
    # CEP:STATUS: complete
    # CEP:FAILURE: the unsupported status carries a none value and a none loss history with a not-a-number final loss, the explicit refusal rather than a silent default.
    # CEP:ASSUMES: the status is one of the two shared constants of prn_core/sbi/abc.py; the assurance record comes from the certificate subsystem vocabulary.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_sbi.py.
    # CEP:SECURITY: no untrusted input.
    status: str
    method: str
    value: object
    loss_history: object
    final_loss: float
    pair_count: int
    steps: int
    interpretation: str
    assurance: object


# CEP:WHAT: Initializes the neural SBI parameters from an explicit PRNG key: fan-in-scaled normal weights per layer and zero biases.
# CEP:WHY: design.md section 38 requires explicit random keys and pure functions; the initialization idiom is the one shared with prn_core/inference/amortized.py and prn_core/energies/neural.py.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the key.
# CEP:ASSUMES: the key is a valid jax.random.PRNGKey; the widths are declared positive integers.
# CEP:COST: K_LAYER_COUNT random draws.
# CEP:EVIDENCE: tests/test_sbi.py.
# CEP:SECURITY: randomness only through the explicit key.
def init_neural_sbi(key, input_width, output_width):
    layer_keys = jax.random.split(key, K_LAYER_COUNT)
    weights, biases = [], []
    layer_sizes = (input_width, K_HIDDEN_WIDTH, output_width)
    for layer_index in range(K_LAYER_COUNT):
        fan_in = layer_sizes[layer_index]
        fan_out = layer_sizes[layer_index + 1]
        scale = 1.0 / jnp.sqrt(fan_in)
        weights.append(
            jax.random.normal(layer_keys[layer_index], shape=(fan_out, fan_in)) * scale
        )
        biases.append(jnp.zeros((fan_out,), dtype=jnp.float32))
    return NeuralSbiParameters(weights=weights, biases=biases)


# CEP:WHAT: The logits of the small MLP: one tanh hidden layer over the input and a linear head.
# CEP:WHY: The hidden nonlinearity and linear head match the v0.1 neural-factor and recognition-network convention so the SBI estimators share the repository's network idiom; a softmax or logit interpretation of the head belongs to the callers.
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure feed-forward evaluation.
# CEP:ASSUMES: parameters match the declared input width.
# CEP:COST: two matrix-vector products.
# CEP:EVIDENCE: tests/test_sbi.py.
# CEP:SECURITY: no untrusted input.
def neural_logits(parameters, inputs):
    hidden = jnp.tanh(
        parameters.weights[0] @ inputs + parameters.biases[0]
    )
    return parameters.weights[K_LAYER_COUNT - 1] @ hidden + parameters.biases[
        K_LAYER_COUNT - 1
    ]


# CEP:ID: CS-333
# CEP:WHAT: Forward-simulates (theta, x) pairs from the declared simulator: parameter indices drawn from the prior masses and observation indices drawn from the simulator table rows.
# CEP:WHY: design.md section 69.1 defines the SBI setting as a simulator generating observations from a parameter; the pair dataset is the only interface the three neural estimators see of the simulator (they never read the table's likelihood values as likelihoods), so the estimators remain honestly likelihood-free; the draws are categorical over the declared masses and rows, deterministic under the explicit key.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table raises ValueError; this helper serves only declared simulators.
# CEP:ASSUMES: the prior masses are normalized and the table row-stochastic; randomness only through the explicit key.
# CEP:COST: one categorical draw per pair.
# CEP:EVIDENCE: tests/test_sbi.py (the deterministic pair fixture of the identity simulator).
# CEP:SECURITY: randomness only through the explicit key.
def simulate_pairs(spec, key, count):
    if spec.likelihood_table is None:
        raise ValueError(K_REASON_NO_SIMULATOR)
    parameter_count = spec.prior_masses.shape[0]
    key_parameter, key_observation = jax.random.split(key)
    parameter_logits = jnp.broadcast_to(
        jnp.log(spec.prior_masses[jnp.newaxis, :]), (count, parameter_count)
    )
    parameter_indices = jax.random.categorical(key_parameter, parameter_logits)
    table_rows = spec.likelihood_table[parameter_indices]
    observation_indices = jax.random.categorical(
        key_observation, jnp.log(table_rows)
    )
    return parameter_indices, observation_indices


# CEP:WHAT: One manual Adam update of the neural SBI parameters on the declared batch loss, returning the updated carry and the post-update loss.
# CEP:WHY: The optimizer is implemented in raw jax.numpy with no optax dependency, matching prn_core/inference/amortized.py exactly; the bias-corrected moments keep small-batch training stable and the whole step stays a pure function per design.md section 38.
# CEP:STATUS: complete
# CEP:FAILURE: NaN gradients propagate to NaN parameters.
# CEP:ASSUMES: the carry pytree matches the parameter pytree; the batch loss is a pure function of the parameters.
# CEP:COST: one gradient evaluation plus elementwise tree maps.
# CEP:EVIDENCE: tests/test_sbi.py::test_npe_argmax_and_objective.
# CEP:SECURITY: no untrusted input.
def _adam_step(carry, batch_loss):
    parameters, first_moment, second_moment, step = carry
    gradient = jax.grad(batch_loss)(parameters)
    next_step = step + K_STEP_ONE
    updated_moments = jax.tree_util.tree_map(
        lambda moment, direction: K_ADAM_BETA_ONE * moment
        + (1 - K_ADAM_BETA_ONE) * direction,
        first_moment,
        gradient,
    )
    updated_velocities = jax.tree_util.tree_map(
        lambda velocity, direction: K_ADAM_BETA_TWO * velocity
        + (1 - K_ADAM_BETA_TWO) * direction**K_SQUARE,
        second_moment,
        gradient,
    )
    moment_bias = 1 - K_ADAM_BETA_ONE**next_step
    velocity_bias = 1 - K_ADAM_BETA_TWO**next_step
    corrected_moments = jax.tree_util.tree_map(
        lambda moment: moment / moment_bias, updated_moments
    )
    corrected_velocities = jax.tree_util.tree_map(
        lambda velocity: velocity / velocity_bias, updated_velocities
    )
    updated_parameters = jax.tree_util.tree_map(
        lambda parameter, moment, velocity: parameter
        - K_ADAM_LEARNING_RATE * moment / (jnp.sqrt(velocity) + K_ADAM_EPSILON),
        parameters,
        corrected_moments,
        corrected_velocities,
    )
    loss = batch_loss(updated_parameters)
    return (updated_parameters, updated_moments, updated_velocities, next_step), loss


# CEP:ID: CS-334
# CEP:WHAT: The shared fixed-seed training loop: initializes the parameters from the declared key, runs the jitted Adam step inside jax.lax.scan for the declared step count, and returns the final parameters with the per-step loss history.
# CEP:WHY: design.md section 38 mandates lax.scan for iterative computation and jit for stable kernels, and the CEP&CC standard bounds every loop; sharing one trainer across NPE, NLE, NRE, and the sequential rounds keeps the training semantics identical everywhere and deterministic under the explicit key.
# CEP:STATUS: complete
# CEP:FAILURE: stops after the fixed budget with the final parameters (bounded, documented).
# CEP:ASSUMES: the batch loss is a pure closure over the dataset; the widths are declared integers.
# CEP:COST: the declared number of jitted Adam steps.
# CEP:EVIDENCE: tests/test_sbi.py::test_npe_argmax_and_objective.
# CEP:SECURITY: randomness only through the explicit key.
def train_neural_sbi(key, input_width, output_width, batch_loss, steps):
    parameters = init_neural_sbi(key, input_width, output_width)
    zero_moments = jax.tree_util.tree_map(jnp.zeros_like, parameters)
    initial_carry = (
        parameters,
        zero_moments,
        zero_moments,
        jnp.asarray(K_INITIAL_STEP, dtype=jnp.int32),
    )
    compiled_step = jax.jit(lambda carry: _adam_step(carry, batch_loss))

    def scan_body(carry, _):
        return compiled_step(carry)

    scanned, history = jax.lax.scan(scan_body, initial_carry, xs=None, length=steps)
    return scanned[0], history


# CEP:WHAT: The unsupported result shared by the three estimators when no simulator is declared.
# CEP:WHY: design.md section 69.3 requires the unsupported status on SBI results when the simulator is missing; one constructor keeps the refusal identical across NPE, NLE, and NRE.
# CEP:STATUS: complete
# CEP:FAILURE: the refusal is the failure path; it is explicit and carries no value.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_sbi.py::test_missing_simulator_is_unsupported.
# CEP:SECURITY: no untrusted input.
def _unsupported_result(method):
    return NeuralSbiResult(
        status=K_STATUS_UNSUPPORTED,
        method=method,
        value=None,
        loss_history=None,
        final_loss=float("nan"),
        pair_count=0,
        steps=0,
        interpretation=K_REASON_NO_SIMULATOR,
        assurance=unguaranteed_status(Unguaranteed(conditions=(K_REASON_NO_SIMULATOR,))),
    )


# CEP:WHAT: The mean cross-entropy of the batched softmax head against one-hot targets: minus the mean target-weighted log probability of the head logits.
# CEP:WHY: NPE, NLE, and the sequential rounds share exactly this objective on their one-hot pair datasets; one named loss keeps the training semantics identical across every caller and lets the nested trainer closures stay single-statement.
# CEP:STATUS: complete
# CEP:FAILURE: NaN logits propagate to a NaN loss.
# CEP:ASSUMES: inputs and targets are aligned one-hot batches of the same width as the head.
# CEP:COST: one vmapped network evaluation plus reductions.
# CEP:EVIDENCE: tests/test_sbi.py::test_npe_argmax_and_objective.
# CEP:SECURITY: no untrusted input.
def cross_entropy_loss(parameters, inputs, targets):
    logits = jax.vmap(lambda row: neural_logits(parameters, row))(inputs)
    log_probabilities = jax.vmap(categorical_log_probabilities)(logits)
    return -jnp.mean(jnp.sum(targets * log_probabilities, axis=K_LAST_AXIS))


# CEP:WHAT: The mean binary cross-entropy of the single-logit classifier against the matched and unmatched labels.
# CEP:WHY: NRE trains its classifier with exactly this objective; one named loss keeps the contrastive training semantics in one place and lets the nested trainer closure stay single-statement.
# CEP:STATUS: complete
# CEP:FAILURE: NaN logits propagate to a NaN loss.
# CEP:ASSUMES: inputs are aligned one-hot pairs and labels aligned zeros and ones.
# CEP:COST: one vmapped network evaluation plus reductions.
# CEP:EVIDENCE: tests/test_sbi.py::test_nre_argmax_and_objective.
# CEP:SECURITY: no untrusted input.
def binary_cross_entropy_loss(parameters, inputs, labels):
    logits = jax.vmap(lambda row: neural_logits(parameters, row))(inputs)
    scores = logits[:, 0]
    return jnp.mean(
        labels * jnp.logaddexp(0.0, -scores)
        + (1 - labels) * jnp.logaddexp(0.0, scores)
    )


# CEP:ID: CS-335
# CEP:WHAT: Neural Posterior Estimation: trains the conditional density estimator over the discretized parameter grid (a softmax head over the grid cells conditioned on the one-hot encoded observation) on forward-simulated (theta, x) pairs with the cross-entropy objective, and returns the estimated posterior over the parameter grid at the observed value.
# CEP:WHY: design.md section 69.2 lists NPE as the amortized SBI capability for repeated fast inference on simulators without a likelihood; the softmax-over-grid head is the repository's small-MLP categorical idiom (the same head as the recognition network of prn_core/inference/amortized.py), the training pairs come only through forward simulation, and the result carries its approximation budget and an unguaranteed assurance record per the section 39 conventions.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table yields the unsupported status; an observed value that is not a grid value raises ValueError; the fit quality is bounded by the declared step budget and reported through the loss history.
# CEP:ASSUMES: the prior masses are normalized, the table row-stochastic, and the observed value is an observation-grid value.
# CEP:COST: one pair simulation plus the declared number of jitted Adam steps.
# CEP:EVIDENCE: tests/test_sbi.py::test_npe_argmax_and_objective.
# CEP:SECURITY: randomness only through the explicit key.
def neural_posterior_estimation(
    spec, observed_value, key, steps=K_TRAIN_STEPS, pair_count=K_PAIR_COUNT
):
    if spec.likelihood_table is None:
        return _unsupported_result(K_METHOD_NPE)
    observation_count = spec.observation_grid.shape[0]
    parameter_count = spec.prior_masses.shape[0]
    key_data, key_init = jax.random.split(key)
    parameter_indices, observation_indices = simulate_pairs(spec, key_data, pair_count)
    inputs = jnp.eye(observation_count, dtype=jnp.float32)[observation_indices]
    targets = jnp.eye(parameter_count, dtype=jnp.float32)[parameter_indices]

    def batch_loss(parameters):
        return cross_entropy_loss(parameters, inputs, targets)

    parameters, history = train_neural_sbi(
        key_init, observation_count, parameter_count, batch_loss, steps
    )
    observed_index = grid_index(spec.observation_grid, observed_value)
    observed_one_hot = jnp.eye(observation_count, dtype=jnp.float32)[observed_index]
    value = jnp.exp(
        categorical_log_probabilities(neural_logits(parameters, observed_one_hot))
    )
    return NeuralSbiResult(
        status=K_STATUS_SUPPORTED,
        method=K_METHOD_NPE,
        value=value,
        loss_history=history,
        final_loss=float(history[K_HISTORY_LAST]),
        pair_count=pair_count,
        steps=steps,
        interpretation=(
            "the NPE posterior over the parameter grid at the observed value, from a "
            "softmax-over-grid conditional density estimator trained on forward-simulated pairs"
        ),
        assurance=unguaranteed_status(
            Unguaranteed(conditions=(K_REASON_NEURAL_VALUE,))
        ),
    )


# CEP:ID: CS-336
# CEP:WHAT: Neural Likelihood Estimation: trains the likelihood estimator over the observation grid (a softmax head over the observation cells conditioned on the one-hot encoded parameter) on forward-simulated (theta, x) pairs with the cross-entropy objective, and returns the estimated likelihood over the observation grid at the declared parameter value.
# CEP:WHY: design.md section 69.2 lists NLE as the SBI capability that recovers a surrogate likelihood for simulators whose true likelihood cannot be evaluated; the head mirrors the NPE head with the roles of parameter and observation exchanged, and the result carries its approximation budget and an unguaranteed assurance record per the section 39 conventions.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table yields the unsupported status; a declared parameter value that is not a grid value raises ValueError; the fit quality is bounded by the declared step budget and reported through the loss history.
# CEP:ASSUMES: the prior masses are normalized, the table row-stochastic, and the parameter value is a parameter-grid value.
# CEP:COST: one pair simulation plus the declared number of jitted Adam steps.
# CEP:EVIDENCE: tests/test_sbi.py::test_nle_argmax_and_objective.
# CEP:SECURITY: randomness only through the explicit key.
def neural_likelihood_estimation(
    spec, parameter_value, key, steps=K_TRAIN_STEPS, pair_count=K_PAIR_COUNT
):
    if spec.likelihood_table is None:
        return _unsupported_result(K_METHOD_NLE)
    observation_count = spec.observation_grid.shape[0]
    parameter_count = spec.prior_masses.shape[0]
    key_data, key_init = jax.random.split(key)
    parameter_indices, observation_indices = simulate_pairs(spec, key_data, pair_count)
    inputs = jnp.eye(parameter_count, dtype=jnp.float32)[parameter_indices]
    targets = jnp.eye(observation_count, dtype=jnp.float32)[observation_indices]

    def batch_loss(parameters):
        return cross_entropy_loss(parameters, inputs, targets)

    parameters, history = train_neural_sbi(
        key_init, parameter_count, observation_count, batch_loss, steps
    )
    parameter_index = grid_index(spec.parameter_grid, parameter_value)
    parameter_one_hot = jnp.eye(parameter_count, dtype=jnp.float32)[parameter_index]
    value = jnp.exp(
        categorical_log_probabilities(neural_logits(parameters, parameter_one_hot))
    )
    return NeuralSbiResult(
        status=K_STATUS_SUPPORTED,
        method=K_METHOD_NLE,
        value=value,
        loss_history=history,
        final_loss=float(history[K_HISTORY_LAST]),
        pair_count=pair_count,
        steps=steps,
        interpretation=(
            "the NLE likelihood over the observation grid at the declared parameter, "
            "from a softmax-over-grid likelihood estimator trained on forward-simulated pairs"
        ),
        assurance=unguaranteed_status(
            Unguaranteed(conditions=(K_REASON_NEURAL_VALUE,))
        ),
    )


# CEP:ID: CS-337
# CEP:WHAT: Neural Ratio Estimation: trains a binary classifier over (theta, x) pairs on matched pairs (theta with its own simulated observation, labeled one) and unmatched pairs (theta with a confounding parameter's simulated observation, labeled zero) with the binary cross-entropy objective, and returns the ratio-based posterior over the parameter grid at the observed value (the prior reweighted by the classifier likelihood and normalized).
# CEP:WHY: design.md section 69.2 lists NRE as the SBI capability that estimates the likelihood-to-prior ratio by classification, which avoids density estimation altogether; the matched and unmatched pair construction is the finite-grid form of the contrastive pair dataset, the unmatched side draws its target parameter, its confounding parameter, and the confounder's simulated observation from three explicit child keys (one key per draw, so no two correlated draws share a key and the contrastive dataset stays honestly random), the classifier logits approximate the log density ratio, and the result carries its approximation budget and an unguaranteed assurance record per the section 39 conventions.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table yields the unsupported status; an observed value that is not a grid value raises ValueError; the fit quality is bounded by the declared step budget and reported through the loss history.
# CEP:ASSUMES: the prior masses are normalized, the table row-stochastic, and the observed value an observation-grid value; each draw of the unmatched side consumes its own child key.
# CEP:COST: two pair simulations plus the declared number of jitted Adam steps.
# CEP:EVIDENCE: tests/test_sbi.py::test_nre_argmax_and_objective.
# CEP:SECURITY: randomness only through the explicit key.
def neural_ratio_estimation(
    spec, observed_value, key, steps=K_TRAIN_STEPS, pair_count=K_PAIR_COUNT
):
    if spec.likelihood_table is None:
        return _unsupported_result(K_METHOD_NRE)
    observation_count = spec.observation_grid.shape[0]
    parameter_count = spec.prior_masses.shape[0]
    key_matched, key_unmatched, key_init = jax.random.split(key, K_NRE_KEY_COUNT)
    key_target, key_confounder, key_observation = jax.random.split(
        key_unmatched, K_NRE_UNMATCHED_KEY_COUNT
    )
    matched_theta, matched_x = simulate_pairs(spec, key_matched, pair_count)
    unmatched_theta, unmatched_confounder = _draw_unmatched(
        spec, key_target, key_confounder, pair_count
    )
    unmatched_x = jax.random.categorical(
        key_observation,
        jnp.log(spec.likelihood_table[unmatched_confounder]),
    )
    inputs = jnp.concatenate(
        (
            jnp.eye(parameter_count, dtype=jnp.float32)[
                jnp.concatenate((matched_theta, unmatched_theta))
            ],
            jnp.eye(observation_count, dtype=jnp.float32)[
                jnp.concatenate((matched_x, unmatched_x))
            ],
        ),
        axis=1,
    )
    labels = jnp.concatenate(
        (
            jnp.ones(pair_count, dtype=jnp.float32),
            jnp.zeros(pair_count, dtype=jnp.float32),
        )
    )

    def batch_loss(parameters):
        return binary_cross_entropy_loss(parameters, inputs, labels)

    input_width = parameter_count + observation_count
    parameters, history = train_neural_sbi(
        key_init, input_width, K_BINARY_LOGIT_WIDTH, batch_loss, steps
    )
    observed_index = grid_index(spec.observation_grid, observed_value)
    observed_one_hot = jnp.eye(observation_count, dtype=jnp.float32)[observed_index]
    grid_inputs = jnp.concatenate(
        (
            jnp.eye(parameter_count, dtype=jnp.float32),
            jnp.broadcast_to(observed_one_hot, (parameter_count, observation_count)),
        ),
        axis=1,
    )
    grid_logits = jax.vmap(lambda row: neural_logits(parameters, row))(grid_inputs)
    scores = grid_logits[:, 0]
    unnormalized = spec.prior_masses * jnp.exp(scores - jnp.max(scores))
    value = unnormalized / jnp.sum(unnormalized)
    return NeuralSbiResult(
        status=K_STATUS_SUPPORTED,
        method=K_METHOD_NRE,
        value=value,
        loss_history=history,
        final_loss=float(history[K_HISTORY_LAST]),
        pair_count=pair_count * K_NRE_PAIR_FACTOR,
        steps=steps,
        interpretation=(
            "the NRE ratio-based posterior over the parameter grid (the prior reweighted "
            "by the matched-versus-unmatched classifier likelihood and normalized), from "
            "a binary classifier over (theta, x) pairs"
        ),
        assurance=unguaranteed_status(
            Unguaranteed(conditions=(K_REASON_NEURAL_VALUE,))
        ),
    )


# CEP:WHAT: Draws the unmatched pair side: the target parameter indices from the declared target key and the confounding parameter indices from the declared confounder key, both from the prior.
# CEP:WHY: The unmatched pair of NRE contrasts a parameter with an observation simulated from a different, independently drawn parameter; both draws come from the prior so the contrastive dataset stays likelihood-free, and each draw consumes its own explicit child key so the two draws stay independent rather than correlated through a shared key.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table raises ValueError; this helper serves only declared simulators.
# CEP:ASSUMES: the prior masses are normalized; randomness only through the two declared keys.
# CEP:COST: two categorical draws per pair.
# CEP:EVIDENCE: tests/test_sbi.py::test_nre_argmax_and_objective.
# CEP:SECURITY: randomness only through the explicit keys.
def _draw_unmatched(spec, key_target, key_confounder, count):
    if spec.likelihood_table is None:
        raise ValueError(K_REASON_NO_SIMULATOR)
    parameter_count = spec.prior_masses.shape[0]
    target_logits = jnp.broadcast_to(
        jnp.log(spec.prior_masses[jnp.newaxis, :]), (count, parameter_count)
    )
    confounder_logits = jnp.broadcast_to(
        jnp.log(spec.prior_masses[jnp.newaxis, :]), (count, parameter_count)
    )
    target = jax.random.categorical(key_target, target_logits)
    confounder = jax.random.categorical(key_confounder, confounder_logits)
    return target, confounder
