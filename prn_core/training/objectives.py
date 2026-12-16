# CEP:FILE: prn_core/training/objectives.py
# CEP:WHAT: Training objectives for the PRN v0.1 scope: the exact negative log-likelihood of a neural energy model over enumerated assignments and a bounded gradient-descent trainer for it.
# CEP:WHY: design.md section 7.1 defines L_gen = -E[log p_theta(x)] with p = exp(-E)/Z; on the enumerable v0.1 domain the partition is exact so this is the exact reference objective of the design, and section 9.2 mandates lax.scan for iterative optimization with pure functions.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: log of zero potentials yields inf losses (forbidden states); callers keep potentials positive via the softplus energy convention.
# CEP:ASSUMES: enumerated assignments are finite-sized arrays covering the model support.
# CEP:COST: one energy evaluation per assignment plus reductions; differentiable via jax.grad.
# CEP:EVIDENCE: tests/test_training.py (gradient descent reduces the loss on the regression chain).
# CEP:SECURITY: no untrusted input.

"""Training objectives: exact NLL for enumerable discrete models."""

import jax
import jax.numpy as jnp
from prn_core.energies.neural import NeuralEnergyParams
from prn_core.energies.neural import neural_energies

# Learning rate for the v0.1 trainer (named constant per the CEP&CC magic-number ban).
K_LEARNING_RATE: float = 0.05


# CEP:WHAT: The mean negative log-likelihood under the Gibbs model defined by the neural energy: NLL = -mean(log(exp(-E)/Z)) with Z the exact partition over the enumerated support.
# CEP:WHY: design.md 7.1 defines the generative objective with the exact likelihood as the reference definition; on the enumerable domain the partition function is computed exactly so no estimator is declared.
# CEP:STATUS: complete
# CEP:FAILURE: inf energies produce inf loss (documented forbidden-state semantics).
# CEP:ASSUMES: encoded_assignments covers the full support of the model.
# CEP:COST: energies over all assignments plus one reduction.
# CEP:EVIDENCE: tests/test_training.py::test_nll_decreases_under_gradient_descent.
# CEP:SECURITY: no untrusted input.
def negative_log_likelihood(params: NeuralEnergyParams, encoded_assignments):
    energies = neural_energies(params, encoded_assignments)
    weights = jnp.exp(-energies)
    partition = jnp.sum(weights)
    normalized = weights / partition
    return -jnp.mean(jnp.log(normalized))


# CEP:ID: CS-013
# CEP:WHAT: Full-batch gradient descent on the exact NLL objective using jax.grad and lax.scan with a fixed bounded step count.
# CEP:WHY: The design.md 9.2 execution rules require lax.scan for iterative optimization and pure functions; the bounded step count honors the CEP&CC 41.2 ban on unbounded loops.
# CEP:STATUS: complete
# CEP:FAILURE: Stops after the fixed step budget with the final parameters (bounded, documented failure path).
# CEP:ASSUMES: encoded_assignments covers the support.
# CEP:COST: steps gradient evaluations, scanned.
# CEP:EVIDENCE: tests/test_training.py::test_nll_decreases_under_gradient_descent.
# CEP:SECURITY: no untrusted input.
def fit_neural_energies(params: NeuralEnergyParams, encoded_assignments, steps):

    def loss(current_params):
        return negative_log_likelihood(current_params, encoded_assignments)

    def scan_body(current_params, _):
        gradient = jax.grad(loss)(current_params)
        stepped = jax.tree_util.tree_map(
            lambda parameter, direction: parameter
            - K_LEARNING_RATE * direction,
            current_params,
            gradient,
        )
        return stepped, loss(current_params)

    final, history = jax.lax.scan(scan_body, params, xs=None, length=steps)
    return final, history
