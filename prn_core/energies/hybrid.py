# CEP:FILE: prn_core/energies/hybrid.py
# CEP:WHAT: Hybrid energy factors: the composition E = E_analytic + lambda * E_neural of design.md section 3, with the learned residual mixed into an analytic base.
# CEP:WHY: design.md section 3 defines hybrid factors as E_k = E_analytic + lambda E_neural and places them in the v0.1 scope; the mixing weight lambda is a named, explicit parameter.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: no failure path beyond the component conventions (analytic potentials positive where allowed, neural energy bounded below by the softplus output).
# CEP:ASSUMES: analytic and neural energies are over the same assignment encoding.
# CEP:COST: sum of the component costs.
# CEP:EVIDENCE: tests/test_energies.py::test_hybrid_adds_components.
# CEP:SECURITY: no untrusted input.

"""Hybrid analytic-plus-neural energy factors."""

import jax.numpy as jnp
from prn_core.energies.neural import NeuralEnergyParams
from prn_core.energies.neural import neural_energy

# Default hybrid mixing weight for the v0.1 residual path (a documented configuration constant, tunable by callers).
K_HYBRID_DEFAULT_LAMBDA: float = 0.1


def hybrid_energy(
    analytic_potential,
    params: NeuralEnergyParams,
    encoded_assignment,
    mixing_weight=K_HYBRID_DEFAULT_LAMBDA,
):
    # CEP:WHAT: The hybrid energy E = -log(analytic potential) + lambda * neural energy for one encoded assignment.
    # CEP:WHY: design.md section 3 defines exactly this composition; the mixing weight is a named parameter so no magic number enters the kernel.
    # CEP:STATUS: complete
    # CEP:FAILURE: zero analytic potentials yield inf base energies (forbidden states), the documented constraint semantics.
    # CEP:ASSUMES: analytic_potential is the table entry for this assignment.
    # CEP:COST: one log plus the neural forward pass.
    # CEP:EVIDENCE: tests/test_energies.py::test_hybrid_adds_components.
    # CEP:SECURITY: no untrusted input.
    analytic_energy = -jnp.log(analytic_potential)
    return analytic_energy + mixing_weight * neural_energy(params, encoded_assignment)
