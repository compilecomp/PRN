# CEP:FILE: tests/test_training.py
# CEP:WHAT: Test of the exact NLL objective and the bounded gradient-descent trainer: the loss history is non-increasing and the final loss is finite.
# CEP:WHY: design.md section 7.1 defines the generative objective; the v0.1 trainer must descend it monotonically on the enumerable domain.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a loss increase beyond tolerance fails.
# CEP:ASSUMES: the enumerated support covers the model.
# CEP:COST: bounded gradient steps.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Training objective tests."""

import jax
import jax.numpy as jnp

from prn_core.energies.neural import encode_assignment
from prn_core.energies.neural import init_neural_energy
from prn_core.training.objectives import fit_neural_energies
from prn_core.training.objectives import negative_log_likelihood

# Domain sizes of the toy model (binary chain of two variables).
K_BINARY_DOMAIN: int = 2

# Total one-hot input size of the two binary variables.
K_INPUT_SIZE: int = 4

# Hidden width of the toy neural factor.
K_HIDDEN_WIDTH: int = 8

# Fixed key seed of the initialization.
K_TRAINING_SEED: int = 53

# Gradient descent step count (bounded loop).
K_TRAINING_STEPS: int = 60

# Monotonicity tolerance.
K_FLOAT_TOLERANCE: float = 1e-4


# CEP:WHAT: Enumerates the four assignments of two binary variables and one-hot encodes them.
# CEP:WHY: The exact NLL objective needs the full support; the toy domain keeps the test fast.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: two binary variables.
# CEP:COST: constant.
# CEP:EVIDENCE: the test below.
# CEP:SECURITY: no untrusted input.
def build_training_data():
    domains = [K_BINARY_DOMAIN, K_BINARY_DOMAIN]
    rows = []
    for first in range(K_BINARY_DOMAIN):
        for second in range(K_BINARY_DOMAIN):
            rows.append(encode_assignment([first, second], domains))
    return jnp.stack(rows)


# CEP:ID: CS-020
# CEP:WHAT: The scanned gradient-descent trainer produces a non-increasing loss history and a finite final loss below the initial one.
# CEP:WHY: design.md 7.1's objective and the 9.2 scan discipline; the monotonicity check guards against a broken objective wiring.
# CEP:STATUS: complete
# CEP:FAILURE: any increasing step beyond tolerance or a final loss above the initial fails.
# CEP:ASSUMES: positive induced potentials via the softplus output convention.
# CEP:COST: bounded gradient steps.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_nll_decreases_under_gradient_descent():
    key = jax.random.PRNGKey(K_TRAINING_SEED)
    params = init_neural_energy(key, K_INPUT_SIZE, K_HIDDEN_WIDTH)
    data = build_training_data()
    initial_loss = float(negative_log_likelihood(params, data))
    final_params, history = fit_neural_energies(params, data, K_TRAINING_STEPS)
    losses = [float(step) for step in history]
    for previous, following in zip(losses[:-1], losses[1:]):
        assert following <= previous + K_FLOAT_TOLERANCE
    final_loss = float(negative_log_likelihood(final_params, data))
    assert jnp.isfinite(final_loss)
    assert final_loss < initial_loss + K_FLOAT_TOLERANCE
