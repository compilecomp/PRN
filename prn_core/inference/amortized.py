# CEP:FILE: prn_core/inference/amortized.py
# CEP:WHAT: Amortized inference for the discrete core: a raw-JAX MLP recognition network over evidence indicator vectors, exact-inference teacher targets generated from the design.md section 16 chain, a manual Adam trainer in pure jax.numpy, and held-out KL evaluation of the amortized posterior against the exact posterior.
# CEP:WHY: design.md section 8.1 lists amortized inference among the supported inference operators (repeated fast inference) and the section 32 training schedule item 4 mandates training amortized inference networks using exact posterior targets where available; this module is the Phase 3 (section 53) amortized-inference deliverable and its measured KL(amortized || exact) is the first evidence base for the design.md section 62 research question 1 (amortized inference versus learned message passing: whether an evidence-conditioned inference network reaches most of the posterior quality of explicit message passing on a small chain, evaluated here against the exact teacher rather than a learned message passer).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: teacher generation surfaces zero-mass evidence as NaN targets (the exact conditioning precondition of design.md section 10 is violated; the declared evidence configurations all have positive mass); training stops after the fixed step budget and returns the final parameters and loss history (bounded failure path, never silent).
# CEP:ASSUMES: the fixed design.md section 16 chain (binary A, B, C) as the teacher model; the latent is the root variable A and the evidence variables are B and C with declared observed/missing configurations; explicit PRNG keys per design.md section 38 JAX execution rules.
# CEP:COST: teacher generation enumerates 8 assignments per configuration; training is K_TRAIN_STEPS full-batch Adam steps over 7 training rows; evaluation is linear in the 2 held-out rows.
# CEP:EVIDENCE: tests/test_amortized.py (deterministic init, NLL reduction factor, held-out KL bound, bit-for-bit key reproducibility, monotone loss tail) run with jax.random.PRNGKey(K_AMORTIZED_SEED).
# CEP:SECURITY: no untrusted input.

"""Amortized inference with exact-inference teacher targets (Phase 3)."""

from typing import NamedTuple

import jax
import jax.numpy as jnp

from prn_core.distributions.categorical import categorical_log_probabilities
from prn_core.distributions.categorical import marginalize_last_axis
from prn_core.evaluation.metrics import kl_divergence
from prn_core.inference.exact import exact_conditional
from prn_core.models.prn import build_model

# Fixture constants (named per the CEP&CC magic-number ban).
# Binary domain size of the chain variables.
K_BINARY_DOMAIN: int = 2

# Chain length of the teacher model (A, B, C).
K_CHAIN_LENGTH: int = 3

# Design.md section 16 CPT values of the teacher chain.
K_P_A_ONE: float = 0.4
K_P_B_ONE_GIVEN_A_ONE: float = 0.8
K_P_B_ONE_GIVEN_A_ZERO: float = 0.2
K_P_C_ONE_GIVEN_B_ONE: float = 0.9
K_P_C_ONE_GIVEN_B_ZERO: float = 0.1

# Positional variable roles of the teacher chain: A latent root, B and C evidence.
K_LATENT_VARIABLE: int = 0
K_EVIDENCE_VARIABLE_B: int = 1
K_EVIDENCE_VARIABLE_C: int = 2

# Evidence configuration code for an unobserved variable.
K_EVIDENCE_MISSING: int = -1

# Observed/missing flag values of the evidence encoding.
K_FLAG_OBSERVED: float = 1.0
K_FLAG_MISSING: float = 0.0

# Declared training split: the two complete-evidence configurations with
# mixed evidence directions plus the four partial-evidence configurations and
# the no-evidence configuration (7 rows, deterministic).
K_TRAIN_CONFIGS: tuple = (
    (0, 1),
    (1, 0),
    (K_EVIDENCE_MISSING, 0),
    (K_EVIDENCE_MISSING, 1),
    (0, K_EVIDENCE_MISSING),
    (1, K_EVIDENCE_MISSING),
    (K_EVIDENCE_MISSING, K_EVIDENCE_MISSING),
)

# Declared held-out split: the two like-valued complete-evidence
# configurations (2 rows, disjoint from the training split); their posteriors
# equal the mixed-direction posteriors on this chain (C is a child of B), so
# the held-out KL measures the recognition network's evidence generalization.
K_HELDOUT_CONFIGS: tuple = (
    (0, 0),
    (1, 1),
)

# Recognition-network architecture constants: evidence encoding width, hidden
# tanh width, and the categorical head size (the latent state count).
K_EVIDENCE_ENCODING_DIM: int = 6
K_HIDDEN_WIDTH: int = 16
K_LATENT_STATES: int = 2

# Layer sizes of the recognition network (input encoding, hidden, hidden, head).
K_LAYER_SIZES: tuple = (
    K_EVIDENCE_ENCODING_DIM,
    K_HIDDEN_WIDTH,
    K_HIDDEN_WIDTH,
    K_LATENT_STATES,
)

# Weight-matrix count of the recognition network.
K_LAYER_COUNT: int = 3

# Master seed of the amortized-inference pipeline: every entry point takes an
# explicit jax.random.PRNGKey; tests and experiments construct it from this
# constant so runs are bit-for-bit reproducible.
K_AMORTIZED_SEED: int = 7

# Adam optimizer constants of the amortized trainer.
K_ADAM_LEARNING_RATE: float = 0.01
K_ADAM_BETA_ONE: float = 0.9
K_ADAM_BETA_TWO: float = 0.999
K_ADAM_EPSILON: float = 1e-8

# Training step budget (declared constant; the loop is bounded per CEP&CC).
K_TRAIN_STEPS: int = 600

# Zero step index of the Adam carry (the scan state starts before the first update).
K_INITIAL_STEP: int = 0

# Unit step increment of the Adam step counter.
K_STEP_ONE: int = 1

# Exponent of the squared-gradient term of Adam.
K_SQUARE: int = 2

# Probability axis of the batched log-probability table.
K_PROBABILITY_AXIS: int = 1

# Index of the last loss-history entry (the final-step loss).
K_HISTORY_LAST: int = -1


class AmortizedParameters(NamedTuple):
    # CEP:WHAT: The parameter PyTree of the recognition network: per-layer weight matrices and bias vectors.
    # CEP:WHY: A NamedTuple of plain lists stays a flat PyTree so jit, vmap, and grad treat the network functionally with no hidden state, per the design.md section 38 execution rules.
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: shapes follow K_LAYER_SIZES.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_amortized.py.
    # CEP:SECURITY: no untrusted input.
    weights: list
    biases: list


class AmortizedRun(NamedTuple):
    # CEP:WHAT: The full record of one amortized training run: final parameters, loss history, teacher NLL before and after training, and the held-out KL statistics.
    # CEP:WHY: design.md section 49 (experiment records) requires seeds, configuration, and results in one artifact; the record carries every number the tests gate on.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a run with a zero-mass evidence row carries NaN statistics.
    # CEP:ASSUMES: the run came from run_amortized_training.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_amortized.py.
    # CEP:SECURITY: no untrusted input.
    parameters: AmortizedParameters
    loss_history: jnp.ndarray
    initial_teacher_nll: float
    final_teacher_nll: float
    heldout_mean_kl: float
    heldout_worst_kl: float


# CEP:WHAT: Builds the exact-inference teacher model: the design.md section 16 chain with the declared CPT constants, through the validation airlock.
# CEP:WHY: The teacher targets must come from the existing exact inference path (design.md section 32 item 4), so the chain is constructed through the same build_model facade every other test uses.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError if the graph fails the validation airlock (it cannot: the declared CPTs are valid).
# CEP:ASSUMES: the design.md section 16 CPT constants.
# CEP:COST: constant-time construction.
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: no untrusted input.
def build_teacher_chain():
    prior_a = jnp.asarray([1 - K_P_A_ONE, K_P_A_ONE], dtype=jnp.float32)
    cpt_b = jnp.asarray([[1 - K_P_B_ONE_GIVEN_A_ZERO, K_P_B_ONE_GIVEN_A_ZERO], [1 - K_P_B_ONE_GIVEN_A_ONE, K_P_B_ONE_GIVEN_A_ONE]], dtype=jnp.float32)
    cpt_c = jnp.asarray([[1 - K_P_C_ONE_GIVEN_B_ZERO, K_P_C_ONE_GIVEN_B_ZERO], [1 - K_P_C_ONE_GIVEN_B_ONE, K_P_C_ONE_GIVEN_B_ONE]], dtype=jnp.float32)
    factors = [([K_LATENT_VARIABLE], prior_a), ([K_LATENT_VARIABLE, K_EVIDENCE_VARIABLE_B], cpt_b), ([K_EVIDENCE_VARIABLE_B, K_EVIDENCE_VARIABLE_C], cpt_c)]
    return build_model([K_BINARY_DOMAIN] * K_CHAIN_LENGTH, factors)


# CEP:WHAT: Converts an evidence configuration tuple into the evidence dict consumed by exact inference.
# CEP:WHY: The configuration code K_EVIDENCE_MISSING marks unobserved variables; the dict form is the exact_conditional interface.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: two evidence variables at the declared positional indices.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: no untrusted input.
def evidence_from_config(evidence_config):
    evidence = {}
    for variable, code in zip(
        (K_EVIDENCE_VARIABLE_B, K_EVIDENCE_VARIABLE_C), evidence_config
    ):
        if code != K_EVIDENCE_MISSING:
            evidence[variable] = code
    return evidence


# CEP:WHAT: The exact posterior marginal of the latent root variable under the evidence dict, computed by the existing exact-inference kernel and marginalization.
# CEP:WHY: This is the teacher target of design.md section 32 item 4: exact posterior marginals produced by the exact path, never by the amortized network itself.
# CEP:STATUS: complete
# CEP:FAILURE: zero-mass evidence yields NaN entries (declared configurations all have positive mass).
# CEP:ASSUMES: validated graph and in-range evidence values.
# CEP:COST: one conditional enumeration plus marginalizations.
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: no untrusted input.
def exact_root_posterior(graph, evidence):
    conditional = exact_conditional(graph, evidence)
    marginal = conditional
    while marginal.ndim > 1:
        marginal = marginalize_last_axis(marginal)
    return marginal


# CEP:WHAT: The one-hot observation indicator of one evidence variable, or the all-zero vector when the variable is unobserved.
# CEP:WHY: One-hot evidence indicators are the canonical discrete encoding of design.md section 6 message families; zeros plus the missing flag encode missingness without a third symbol.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: binary evidence domains.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: no untrusted input.
def observation_indicator(value, observed):
    if not observed:
        return jnp.zeros((K_BINARY_DOMAIN,), dtype=jnp.float32)
    states = jnp.arange(K_BINARY_DOMAIN)
    return jnp.asarray(states == value, dtype=jnp.float32)


# CEP:WHAT: Encodes one evidence configuration as the recognition-network input: per evidence variable the observation indicator and the observed flag.
# CEP:WHY: The evidence indicator vector is the amortized operator's input interface (design.md section 8.1); flags keep missingness representable at a static width.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: two binary evidence variables (width K_EVIDENCE_ENCODING_DIM).
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: no untrusted input.
def encode_evidence(evidence_config):
    segments = []
    for variable, code in zip(
        (K_EVIDENCE_VARIABLE_B, K_EVIDENCE_VARIABLE_C), evidence_config
    ):
        observed = code != K_EVIDENCE_MISSING
        segments.append(observation_indicator(code, observed))
        flag = K_FLAG_OBSERVED if observed else K_FLAG_MISSING
        segments.append(jnp.asarray([flag], dtype=jnp.float32))
    return jnp.concatenate(segments)


# CEP:ID: CS-113
# CEP:WHAT: Builds the deterministic teacher dataset: encoded evidence rows and exact posterior targets for the declared training and held-out splits of the section 16 chain.
# CEP:WHY: design.md section 32 item 4 requires (evidence, exact posterior) pairs generated from exact inference; the split is declared as module constants so the dataset is fully deterministic (fixed seeds and fixed sizes).
# CEP:STATUS: complete
# CEP:FAILURE: a zero-mass evidence configuration surfaces as NaN target rows (none of the declared configurations has zero mass).
# CEP:ASSUMES: the teacher chain of build_teacher_chain.
# CEP:COST: one exact conditional enumeration per configuration (9 total).
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: no untrusted input.
def build_teacher_dataset(graph):
    train_evidence, train_targets = [], []
    for config in K_TRAIN_CONFIGS:
        evidence = evidence_from_config(config)
        train_evidence.append(encode_evidence(config))
        train_targets.append(exact_root_posterior(graph, evidence))
    heldout_evidence, heldout_targets = [], []
    for config in K_HELDOUT_CONFIGS:
        evidence = evidence_from_config(config)
        heldout_evidence.append(encode_evidence(config))
        heldout_targets.append(exact_root_posterior(graph, evidence))
    return (jnp.stack(train_evidence), jnp.stack(train_targets), jnp.stack(heldout_evidence), jnp.stack(heldout_targets))


# CEP:WHAT: Initializes the recognition-network parameters from an explicit PRNG key: fan-in-scaled normal weights per layer and zero biases.
# CEP:WHY: design.md section 38 requires explicit random keys and pure functions; the layer sizes come from the K_LAYER_SIZES constant so the architecture is static.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the key.
# CEP:ASSUMES: the key is a valid jax.random.PRNGKey.
# CEP:COST: K_LAYER_COUNT random draws.
# CEP:EVIDENCE: tests/test_amortized.py::test_deterministic_init.
# CEP:SECURITY: randomness only through the explicit key.
def init_amortized_parameters(key):
    layer_keys = jax.random.split(key, K_LAYER_COUNT)
    weights, biases = [], []
    for layer_index in range(K_LAYER_COUNT):
        fan_in = K_LAYER_SIZES[layer_index]
        fan_out = K_LAYER_SIZES[layer_index + 1]
        scale = 1.0 / jnp.sqrt(fan_in)
        weights.append(jax.random.normal(layer_keys[layer_index], shape=(fan_out, fan_in)) * scale)
        biases.append(jnp.zeros((fan_out,), dtype=jnp.float32))
    return AmortizedParameters(weights=weights, biases=biases)


# CEP:WHAT: The logits of the recognition network: tanh hidden layers over the evidence encoding and a linear categorical head.
# CEP:WHY: The hidden nonlinearity and linear head match the v0.1 neural-factor convention (prn_core/energies/neural.py) so the inference operator shares the repository's network idiom.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: parameters follow K_LAYER_SIZES and the input width matches.
# CEP:COST: one matrix-vector product per layer.
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: no untrusted input.
def amortized_logits(parameters, evidence_vector):
    activations = evidence_vector
    hidden_layer_count = K_LAYER_COUNT - 1
    for layer_index in range(hidden_layer_count):
        activations = jnp.tanh(parameters.weights[layer_index] @ activations + parameters.biases[layer_index])
    output_index = K_LAYER_COUNT - 1
    return parameters.weights[output_index] @ activations + parameters.biases[output_index]


# CEP:WHAT: The amortized posterior: categorical probabilities over the latent states from the recognition network via log-softmax.
# CEP:WHY: design.md section 8.1's amortized operator must output a distribution; log-softmax normalization reuses the categorical family kernel of the discrete core (prn_core/distributions/categorical.py).
# CEP:STATUS: complete
# CEP:FAILURE: none; pure function of parameters and evidence.
# CEP:ASSUMES: finite logits.
# CEP:COST: one network evaluation plus one softmax.
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: no untrusted input.
def amortized_posterior(parameters, evidence_vector):
    logits = amortized_logits(parameters, evidence_vector)
    return jnp.exp(categorical_log_probabilities(logits))


# CEP:WHAT: The exact-teacher negative log-likelihood of the amortized network: minus the mean target-weighted log probability over the batch.
# CEP:WHY: The teacher loss is the cross-entropy between the exact posterior (teacher) and the amortized posterior, the supervised surrogate for the design.md section 30 inference-network objective.
# CEP:STATUS: complete
# CEP:FAILURE: NaN targets (zero-mass evidence) propagate to NaN loss.
# CEP:ASSUMES: target rows are normalized.
# CEP:COST: one vmapped network evaluation plus reductions.
# CEP:EVIDENCE: tests/test_amortized.py::test_training_reduces_teacher_nll.
# CEP:SECURITY: no untrusted input.
def teacher_nll(parameters, evidence_batch, target_batch):
    log_probabilities = jax.vmap(
        lambda row: categorical_log_probabilities(
            amortized_logits(parameters, row)
        )
    )(evidence_batch)
    return -jnp.mean(
        jnp.sum(target_batch * log_probabilities, axis=K_PROBABILITY_AXIS)
    )


# CEP:ID: CS-114
# CEP:WHAT: One manual Adam update of the recognition-network parameters on the teacher batch, returning the updated carry and the post-update loss.
# CEP:WHY: The optimizer is implemented in raw jax.numpy with no optax dependency (the repository pins only jax, numpy, scipy); Adam's bias-corrected moments keep the small-batch training stable and the whole step stays a pure function per design.md section 38.
# CEP:STATUS: complete
# CEP:FAILURE: NaN gradients (forbidden states) propagate to NaN parameters.
# CEP:ASSUMES: the carry pytree matches the parameter pytree; the step counter starts at K_INITIAL_STEP.
# CEP:COST: one gradient evaluation plus elementwise tree maps.
# CEP:EVIDENCE: tests/test_amortized.py::test_training_reduces_teacher_nll.
# CEP:SECURITY: no untrusted input.
def adam_step(carry, batches):
    parameters, first_moment, second_moment, step = carry
    evidence_batch, target_batch = batches
    gradient = jax.grad(teacher_nll)(parameters, evidence_batch, target_batch)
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
        - K_ADAM_LEARNING_RATE
        * moment
        / (jnp.sqrt(velocity) + K_ADAM_EPSILON),
        parameters,
        corrected_moments,
        corrected_velocities,
    )
    loss = teacher_nll(updated_parameters, evidence_batch, target_batch)
    return (updated_parameters, updated_moments, updated_velocities, next_step), loss


# CEP:WHAT: Trains the recognition network for the declared step count with the jitted Adam step inside jax.lax.scan, returning the final parameters and the per-step loss history.
# CEP:WHY: design.md section 38 mandates lax.scan for iterative computation and jit for stable kernels; the bounded step count honors the unbounded-loop prohibition of the CEP&CC standard.
# CEP:STATUS: complete
# CEP:FAILURE: stops after the fixed budget with the final parameters (bounded, documented).
# CEP:ASSUMES: the batches cover the teacher dataset.
# CEP:COST: K_TRAIN_STEPS jitted Adam steps.
# CEP:EVIDENCE: tests/test_amortized.py::test_loss_history_monotone_tail.
# CEP:SECURITY: no untrusted input.
def train_amortized(parameters, evidence_batch, target_batch, steps):
    zero_moments = jax.tree_util.tree_map(jnp.zeros_like, parameters)
    compiled_step = jax.jit(adam_step)
    initial_carry = (parameters, zero_moments, zero_moments, jnp.asarray(K_INITIAL_STEP, dtype=jnp.int32))

    def scan_body(carry, _):
        return compiled_step(carry, (evidence_batch, target_batch))

    scanned, history = jax.lax.scan(scan_body, initial_carry, xs=None, length=steps)
    return scanned[0], history


# CEP:WHAT: Evaluates the amortized network on held-out evidence rows: per-row KL(amortized || exact) plus the mean and worst values.
# CEP:WHY: design.md section 44 lists KL as the primary inference-accuracy metric and requires worst-case reporting; the direction KL(amortized || exact) measures how much the approximation distorts the exact posterior.
# CEP:STATUS: complete
# CEP:FAILURE: inf when an exact target mass is zero under positive amortized mass (absolute-continuity violation; the declared targets are strictly positive).
# CEP:ASSUMES: held-out target rows are normalized and strictly positive.
# CEP:COST: one vmapped prediction plus elementwise KL.
# CEP:EVIDENCE: tests/test_amortized.py::test_heldout_kl_bounded.
# CEP:SECURITY: no untrusted input.
def evaluate_heldout_kl(parameters, holdout_evidence, holdout_targets):
    posteriors = jax.vmap(
        lambda row: amortized_posterior(parameters, row)
    )(holdout_evidence)
    divergences = jax.vmap(kl_divergence)(posteriors, holdout_targets)
    return jnp.mean(divergences), jnp.max(divergences)


# CEP:WHAT: Runs the full amortized-inference pipeline for one key: builds the teacher chain, generates the teacher dataset, initializes, trains for the declared budget, and evaluates the held-out KL statistics.
# CEP:WHY: The single entry point gives tests and experiments one deterministic artifact carrying every gate number (initial/final teacher NLL, loss history, held-out mean and worst KL) per the design.md section 49 experiment-record discipline.
# CEP:STATUS: complete
# CEP:FAILURE: propagates teacher-generation failures; the training itself is bounded and always returns.
# CEP:ASSUMES: an explicit jax.random.PRNGKey.
# CEP:COST: teacher generation plus K_TRAIN_STEPS training steps.
# CEP:EVIDENCE: tests/test_amortized.py.
# CEP:SECURITY: randomness only through the explicit key.
def run_amortized_training(key):
    graph = build_teacher_chain()
    train_evidence, train_targets, holdout_evidence, holdout_targets = build_teacher_dataset(graph)
    parameters = init_amortized_parameters(key)
    initial_nll = float(teacher_nll(parameters, train_evidence, train_targets))
    final_parameters, history = train_amortized(parameters, train_evidence, train_targets, K_TRAIN_STEPS)
    mean_kl, worst_kl = evaluate_heldout_kl(final_parameters, holdout_evidence, holdout_targets)
    return AmortizedRun(parameters=final_parameters, loss_history=history, initial_teacher_nll=initial_nll, final_teacher_nll=float(history[K_HISTORY_LAST]), heldout_mean_kl=float(mean_kl), heldout_worst_kl=float(worst_kl))
