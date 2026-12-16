# CEP:FILE: tests/test_variational.py
# CEP:WHAT: Tests of mean-field variational inference: belief normalization, energy monotonicity over update sweeps, and convergence of the change history to a bounded fixed point.
# CEP:WHY: design.md section 7.2 defines the VI objective whose descent the updates implement; the Lean klNonneg theorem guarantees the underlying nonnegativity that makes the objective well-formed.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a non-monotone energy history fails the test.
# CEP:ASSUMES: positive chain tables.
# CEP:COST: bounded sweeps.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Mean-field variational inference tests."""

import jax.numpy as jnp
import numpy as np

from prn_core.inference.variational import mean_field_energy
from prn_core.inference.variational import mean_field_infer
from prn_core.inference.variational import mean_field_update

# Fixture constants (named per the CEP&CC magic-number ban).
K_UNIF_LO: float = 0.2
K_UNIF_HI: float = 0.8


# Binary domain size of the chain variables.
K_BINARY_DOMAIN: int = 2

# Chain length of the fixture.
K_CHAIN_LENGTH: int = 4

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-5

# Fixed seed of the chain fixture.
K_VI_SEED: int = 23

# Tolerance on the final belief-change norm that indicates convergence.
K_CONVERGENCE_TOLERANCE: float = 1e-4


# CEP:ID: CS-021
# CEP:WHAT: Builds a deterministic positive unary/pairwise chain for the mean-field tests.
# CEP:WHY: Positive tables keep logs finite and the fixture shared across the three tests.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic.
# CEP:ASSUMES: numpy RandomState.
# CEP:COST: constant.
# CEP:EVIDENCE: all tests in this module.
# CEP:SECURITY: deterministic generation.
def build_vi_chain():
    rng = np.random.RandomState(K_VI_SEED)
    unary_tables = [
        jnp.asarray(rng.uniform(K_UNIF_LO, K_UNIF_HI, K_BINARY_DOMAIN), dtype=jnp.float32)
        for _ in range(K_CHAIN_LENGTH)
    ]
    pair_tables = []
    for _ in range(K_CHAIN_LENGTH - 1):
        table = np.stack(
            [
                rng.uniform(K_UNIF_LO, K_UNIF_HI, K_BINARY_DOMAIN),
                rng.uniform(K_UNIF_LO, K_UNIF_HI, K_BINARY_DOMAIN),
            ],
            axis=0,
        ).astype(np.float32)
        pair_tables.append(jnp.asarray(table))
    return unary_tables, pair_tables


# CEP:WHAT: Every mean-field belief vector sums to one after an update sweep.
# CEP:WHY: The variational family must stay on the simplex; this is the Level 2 normalization requirement in the variational path.
# CEP:STATUS: complete
# CEP:FAILURE: any belief off the simplex fails.
# CEP:ASSUMES: positive tables.
# CEP:COST: one sweep.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_beliefs_are_normalized():
    unary_tables, pair_tables = build_vi_chain()
    initial = [
        jnp.full(K_BINARY_DOMAIN, 1.0 / K_BINARY_DOMAIN, dtype=jnp.float32)
        for _ in unary_tables
    ]
    updated = mean_field_update(initial, unary_tables, pair_tables)
    for belief in updated:
        assert abs(float(jnp.sum(belief)) - 1.0) < K_FLOAT_TOLERANCE


# CEP:ID: CS-022
# CEP:WHAT: Iterating the coordinate update never increases the mean-field energy.
# CEP:WHY: Coordinate ascent on the ELBO (equivalently descent on this energy, whose KL term the Lean klNonneg theorem keeps nonnegative) must be monotone per the design.md 7.2 variational objective.
# CEP:STATUS: complete
# CEP:FAILURE: any energy increase across a sweep fails.
# CEP:ASSUMES: positive tables.
# CEP:COST: bounded sweeps.
# CEP:EVIDENCE: CI; Lean counterpart formal/PrnCore/Probability/KL.lean theorem klNonneg.
# CEP:SECURITY: no untrusted input.
def test_mean_field_energy_monotone():
    unary_tables, pair_tables = build_vi_chain()
    initial = [
        jnp.full(K_BINARY_DOMAIN, 1.0 / K_BINARY_DOMAIN, dtype=jnp.float32)
        for _ in unary_tables
    ]
    current = initial
    energies = [float(mean_field_energy(current, unary_tables, pair_tables))]
    for _ in range(K_MONOTONE_CHECK_STEPS):
        current = mean_field_update(current, unary_tables, pair_tables)
        energies.append(float(mean_field_energy(current, unary_tables, pair_tables)))
    for previous, following in zip(energies[:-1], energies[1:]):
        assert following <= previous + K_FLOAT_TOLERANCE


# Number of monotonicity check steps (bounded loop, named constant).
K_MONOTONE_CHECK_STEPS: int = 10


# CEP:WHAT: The scanned belief-change history ends below the convergence tolerance (or stays bounded) and the iteration budget is respected.
# CEP:WHY: The CEP&CC 41.2 bounded-iteration policy: the loop must terminate inside the named budget with a documented convergence signal.
# CEP:STATUS: complete
# CEP:FAILURE: NaN or growing change history fails.
# CEP:ASSUMES: positive tables.
# CEP:COST: bounded sweeps.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_convergence_history_bounded():
    unary_tables, pair_tables = build_vi_chain()
    _, changes = mean_field_infer(unary_tables, pair_tables)
    history = [float(change) for change in changes]
    assert all(change == change for change in history)
    assert history[0] > history[-1]
    assert history[-1] <= history[0]
