# CEP:FILE: tests/test_energies.py
# CEP:WHAT: Tests of the energy factor family: one-hot encoding shapes, neural energy finiteness and key reproducibility, softplus positivity, the hybrid composition, and the energy/potential roundtrip.
# CEP:WHY: design.md sections 2 and 3 define the energy convention and hybrid factors; section 9.2 requires explicit-key reproducibility; these tests cover the v0.1 energy scope.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any non-finite energy or non-reproducible draw fails.
# CEP:ASSUMES: float32 tolerance is a named constant.
# CEP:COST: constant-size kernels.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: randomness only through explicit keys.

"""Energy factor family tests."""

import jax
import jax.numpy as jnp
import numpy as np

from prn_core.energies.analytic import table_to_energy
from prn_core.energies.hybrid import hybrid_energy
from prn_core.energies.neural import NeuralEnergyParams
from prn_core.energies.neural import encode_assignment
from prn_core.energies.neural import init_neural_energy
from prn_core.energies.neural import neural_energy
from prn_core.energies.neural import softplus

# Fixture constants (named per the CEP&CC magic-number ban).
K_NEG5: float = -5.0
K_POS5: float = 5.0
K_POS50: float = 50.0
K_PSI_02: float = 0.2
K_PSI_05: float = 0.5
K_PSI_17: float = 1.7
K_ANALYTIC_POT: float = 0.6
K_HYBRID_WEIGHT: float = 0.25


# Domain sizes of the encoding test.
K_DOMAIN_A: int = 3
K_DOMAIN_B: int = 2

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Fixed key seed for neural parameter initialization.
K_NEURAL_KEY_SEED: int = 31

# Input dimension of the tiny neural factor (sum of the two domain sizes).
K_INPUT_SIZE: int = 5

# Default hidden width used by the init under test.
K_HIDDEN_WIDTH: int = 8


# CEP:WHAT: encode_assignment produces a one-hot concatenation of length equal to the domain sum.
# CEP:WHY: The static input dimension of the neural factor is the domain sum (design.md 9.2 static shape discipline).
# CEP:STATUS: complete
# CEP:FAILURE: wrong length or wrong active entries fail.
# CEP:ASSUMES: in-range assignment values.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_encoding_shapes():
    encoded = encode_assignment([1, 0], [K_DOMAIN_A, K_DOMAIN_B])
    assert encoded.shape == (K_INPUT_SIZE,)
    assert jnp.allclose(
        encoded, jnp.asarray([0, 1, 0, 1, 0], dtype=jnp.float32)
    )


# CEP:WHAT: softplus is positive and finite across a range including the threshold.
# CEP:WHY: The design.md sigma parameterization requires strictly positive outputs; the threshold branch must stay stable.
# CEP:STATUS: complete
# CEP:FAILURE: non-positive or non-finite output fails.
# CEP:ASSUMES: finite inputs.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_softplus_positive():
    values = jnp.asarray([K_NEG5, 0.0, K_POS5, K_POS50], dtype=jnp.float32)
    outputs = softplus(values)
    assert jnp.all(outputs > 0.0)
    assert jnp.all(jnp.isfinite(outputs))


# CEP:WHAT: The neural energy is a positive finite scalar for a valid encoded assignment.
# CEP:WHY: Bounded-below energies keep finite-domain induced potentials normalizable (the design.md section 3 coercivity discussion for finite domains).
# CEP:STATUS: complete
# CEP:FAILURE: non-finite or non-positive energy fails.
# CEP:ASSUMES: initialized params.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_neural_energy_shapes_and_finiteness():
    key = jax.random.PRNGKey(K_NEURAL_KEY_SEED)
    params = init_neural_energy(key, K_INPUT_SIZE, K_HIDDEN_WIDTH)
    encoded = encode_assignment([2, 1], [K_DOMAIN_A, K_DOMAIN_B])
    energy = neural_energy(params, encoded)
    assert energy.shape == ()
    assert float(energy) > 0.0
    assert jnp.isfinite(energy)


# CEP:WHAT: The same initialization key yields identical parameters and energies.
# CEP:WHY: The design.md 9.2 explicit-key rule: no hidden randomness; reproducible initialization.
# CEP:STATUS: complete
# CEP:FAILURE: any drift between same-key draws fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: randomness only through the key.
def test_neural_energy_reproducible():
    key = jax.random.PRNGKey(K_NEURAL_KEY_SEED)
    first = init_neural_energy(key, K_INPUT_SIZE, K_HIDDEN_WIDTH)
    second = init_neural_energy(key, K_INPUT_SIZE, K_HIDDEN_WIDTH)
    encoded = encode_assignment([0, 1], [K_DOMAIN_A, K_DOMAIN_B])
    assert float(neural_energy(first, encoded)) == float(
        neural_energy(second, encoded)
    )


# CEP:WHAT: exp(-table_to_energy(psi)) equals psi for positive tables.
# CEP:WHY: The design.md section 2 energy/potential relation E = -log psi must roundtrip exactly on positive entries.
# CEP:STATUS: complete
# CEP:FAILURE: any drift fails.
# CEP:ASSUMES: positive entries.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_energy_potential_roundtrip():
    potential = jnp.asarray([K_PSI_02, K_PSI_05, K_PSI_17], dtype=jnp.float32)
    roundtripped = jnp.exp(-table_to_energy(potential))
    assert jnp.allclose(roundtripped, potential, atol=K_FLOAT_TOLERANCE)


# CEP:ID: CS-016
# CEP:WHAT: The hybrid energy equals the analytic energy plus the mixing weight times the neural energy.
# CEP:WHY: design.md section 3 defines hybrid factors as E = E_analytic + lambda E_neural; the composition must be exactly additive.
# CEP:STATUS: complete
# CEP:FAILURE: any drift from the additive identity fails.
# CEP:ASSUMES: positive analytic potential.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_hybrid_adds_components():
    key = jax.random.PRNGKey(K_NEURAL_KEY_SEED)
    params = init_neural_energy(key, K_INPUT_SIZE, K_HIDDEN_WIDTH)
    encoded = encode_assignment([1, 0], [K_DOMAIN_A, K_DOMAIN_B])
    analytic_potential = K_ANALYTIC_POT
    mixing_weight = K_HYBRID_WEIGHT
    expected = -np.log(analytic_potential) + mixing_weight * float(
        neural_energy(params, encoded)
    )
    observed = float(
        hybrid_energy(analytic_potential, params, encoded, mixing_weight)
    )
    assert abs(observed - expected) < K_FLOAT_TOLERANCE
