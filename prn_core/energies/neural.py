# CEP:FILE: prn_core/energies/neural.py
# CEP:WHAT: Neural energy factors for the discrete core: an explicit-parameter MLP energy over one-hot assignment encodings, its initialization, and its sample energies.
# CEP:WHY: design.md section 17 includes neural energy factors in the v0.1 scope; section 9.2 requires pure functions with explicit PRNG keys, so the parameters are a plain PyTree list created from a key and the energy is a pure function of parameters and assignment.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: no failure path; the energy is a pure feed-forward evaluation.
# CEP:ASSUMES: hidden widths are fixed at initialization (static shape discipline of design.md 9.2).
# CEP:COST: one matrix-vector product per layer per assignment; vmapped over assignments.
# CEP:EVIDENCE: tests/test_energies.py::test_neural_energy_shapes_and_finiteness.
# CEP:SECURITY: no untrusted input.

"""Neural energy factors (pure-function MLP over one-hot assignment codes)."""

from typing import NamedTuple

import jax
import jax.numpy as jnp

# Default hidden layer width for the v0.1 neural factor (small by design: the scope is correctness plumbing, not capacity).
K_NEURAL_HIDDEN_WIDTH: int = 8

# Softplus threshold used for activations; values above it pass through linearly, matching the design.md sigma parameterization.
K_SOFTPLUS_THRESHOLD: float = 20.0


class NeuralEnergyParams(NamedTuple):
    # CEP:WHAT: The parameter PyTree of a neural energy factor: per-layer weights and biases.
    # CEP:WHY: A NamedTuple of lists stays a plain PyTree so jit/vmap/grad treat it functionally with no hidden state, per design.md 9.2.
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: shapes are consistent with the input dimension they were initialized for.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_energies.py.
    # CEP:SECURITY: no untrusted input.
    weights: list
    biases: list


# CEP:ID: CS-003
# CEP:WHAT: Initializes the neural energy parameters from an explicit PRNG key: one hidden layer and a scalar output head.
# CEP:WHY: design.md 9.2 requires explicit PRNG keys for all random operations; a fixed architecture keeps shapes static per graph size.
# CEP:STATUS: complete
# CEP:FAILURE: never fails; deterministic given the key.
# CEP:ASSUMES: input_size equals the total domain sum of the encoded assignment.
# CEP:COST: constant-time draws.
# CEP:EVIDENCE: tests/test_energies.py::test_neural_energy_reproducible.
# CEP:SECURITY: randomness only through the explicit key.
def init_neural_energy(key, input_size, hidden_width=K_NEURAL_HIDDEN_WIDTH):
    key_hidden, key_out = jax.random.split(key)
    hidden_weight = jax.random.normal(
        key_hidden, shape=(hidden_width, input_size)
    ) * (1.0 / jnp.sqrt(input_size))
    hidden_bias = jnp.zeros((hidden_width,), dtype=jnp.float32)
    out_weight = jax.random.normal(key_out, shape=(1, hidden_width)) * (
        1.0 / jnp.sqrt(hidden_width)
    )
    out_bias = jnp.zeros((1,), dtype=jnp.float32)
    return NeuralEnergyParams(
        weights=[hidden_weight, out_weight], biases=[hidden_bias, out_bias]
    )


# CEP:WHAT: Numerically stable softplus activation.
# CEP:WHY: The design.md Bayesian parameterization sigma = softplus(rho) + epsilon uses softplus; the threshold form avoids overflow for large inputs.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: finite inputs.
# CEP:COST: elementwise.
# CEP:EVIDENCE: tests/test_energies.py::test_softplus_positive.
# CEP:SECURITY: no untrusted input.
def softplus(values):
    return jnp.where(
        values > K_SOFTPLUS_THRESHOLD,
        values,
        jnp.log1p(jnp.exp(values)),
    )


# CEP:WHAT: One-hot concatenation of an assignment over positional domain sizes.
# CEP:WHY: Neural factors consume vector encodings; one-hot is the canonical discrete encoding and keeps the input dimension static per domain sizes.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: assignment values are in range per domain.
# CEP:COST: linear in the domain sum.
# CEP:EVIDENCE: tests/test_energies.py::test_encoding_shapes.
# CEP:SECURITY: no untrusted input.
def encode_assignment(assignment, domains):
    segments = [
        jnp.asarray(
            jnp.arange(int(domain)) == int(value), dtype=jnp.float32
        )
        for value, domain in zip(assignment, domains)
    ]
    return jnp.concatenate(segments)


# CEP:WHAT: The scalar energy of one encoded assignment: hidden softplus layer, linear output head, positive output.
# CEP:WHY: The energy convention of design.md section 2 requires E : states -> R; the final softplus keeps the neural energy bounded below so the induced potential stays normalizable on finite domains.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: encoded_assignment matches the initialized input size.
# CEP:COST: two matrix-vector products.
# CEP:EVIDENCE: tests/test_energies.py::test_neural_energy_shapes_and_finiteness.
# CEP:SECURITY: no untrusted input.
def neural_energy(params: NeuralEnergyParams, encoded_assignment):
    hidden = softplus(params.weights[0] @ encoded_assignment + params.biases[0])
    return softplus(params.weights[1] @ hidden + params.biases[1])[0]


# CEP:WHAT: Batched neural energies via vmap over encoded assignments.
# CEP:WHY: design.md 9.2 mandates jax.vmap for independent factor and sample computations; the batched form is the one training objectives consume.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: all rows share the initialized input size.
# CEP:COST: vmapped matrix-vector products.
# CEP:EVIDENCE: tests/test_energies.py::test_neural_energy_shapes_and_finiteness.
# CEP:SECURITY: no untrusted input.
def neural_energies(params: NeuralEnergyParams, encoded_assignments):
    return jax.vmap(lambda row: neural_energy(params, row))(encoded_assignments)
