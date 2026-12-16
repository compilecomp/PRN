# CEP:FILE: prn_core/energies/analytic.py
# CEP:WHAT: Analytic energy factors for the discrete core: unary priors, pairwise conditional probability tables, and their conversion to the energy convention E = -log psi.
# CEP:WHY: design.md section 2 defines factors as energy functions with p proportional to exp(-E); analytic factors are the known mathematical relationships of the v0.1 scope and the bridge from CPTs to energies is minus the log.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: log of zero potential yields -inf energy (a forbidden state with zero probability, exactly the design.md semantics for constraints).
# CEP:ASSUMES: potentials are positive where the state is allowed.
# CEP:COST: elementwise.
# CEP:EVIDENCE: tests/test_regression_abc.py, tests/test_energies.py.
# CEP:SECURITY: no untrusted input.

"""Analytic factor construction (priors and CPTs) and the energy convention."""

import jax.numpy as jnp


# CEP:WHAT: A unary factor table from a prior probability vector.
# CEP:WHY: The A variable of the design.md regression is exactly a unary prior; construction from a probability vector keeps the test values exact rationals as far as float32 permits.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: non-negative entries summing to one.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_regression_abc.py.
# CEP:SECURITY: no untrusted input.
def unary_prior(prior_probabilities):
    return jnp.asarray(prior_probabilities, dtype=jnp.float32)


# CEP:WHAT: A pairwise factor table from a conditional probability table P(child | parent).
# CEP:WHY: The B and C factors of the design.md chain regression are CPTs; axis 0 is the parent value and axis 1 the child value by the message-passing convention.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: rows are non-negative and sum to one.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_regression_abc.py.
# CEP:SECURITY: no untrusted input.
def pairwise_cpt(conditional_probabilities):
    return jnp.asarray(conditional_probabilities, dtype=jnp.float32)


# CEP:WHAT: Converts a potential table to the energy convention E = -log(psi).
# CEP:WHY: design.md section 2 relates energies and potentials by p proportional to exp(-E); this is the one-line bridge the hybrid factors compose with.
# CEP:STATUS: complete
# CEP:FAILURE: zero entries produce inf energies (forbidden states), which is the documented design semantics for constraints.
# CEP:ASSUMES: positive entries where states are allowed.
# CEP:COST: elementwise log.
# CEP:EVIDENCE: tests/test_energies.py::test_energy_potential_roundtrip.
# CEP:SECURITY: no untrusted input.
def table_to_energy(potential_table):
    return -jnp.log(potential_table)
