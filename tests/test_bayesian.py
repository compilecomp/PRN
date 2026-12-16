# CEP:FILE: tests/test_bayesian.py
# CEP:WHAT: Tests of the mean-field Gaussian posterior over neural parameters: strict positivity of sigmas, sample reproducibility under the same key, and finiteness of Monte-Carlo averaged energies.
# CEP:WHY: design.md section 4 defines the sigma = softplus(rho) + epsilon parameterization and the sample-averaged predictive energy; section 9.2 requires explicit-key reproducibility.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any non-positive sigma, non-reproducible draw, or non-finite average fails.
# CEP:ASSUMES: float32 tolerance is a named constant.
# CEP:COST: constant-size kernels.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: randomness only through explicit keys.

"""Mean-field Bayesian posterior tests."""

import jax
import jax.numpy as jnp

from prn_core.bayesian.posteriors import MeanFieldGaussian
from prn_core.bayesian.posteriors import average_energies
from prn_core.bayesian.posteriors import sample_posterior
from prn_core.bayesian.posteriors import standard_deviations

# Leaf shape of the test posterior.
K_LEAF_SHAPE: tuple = (3,)

# Number of posterior samples in the Monte-Carlo average.
K_SAMPLE_COUNT: int = 8

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Fixed key seeds.
K_POSTERIOR_SEED: int = 41


# CEP:WHAT: Builds a small two-leaf mean-field posterior with positive mu and zero rho.
# CEP:WHY: The fixture is shared by the sigma, sampling, and averaging tests.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: all tests in this module.
# CEP:SECURITY: no untrusted input.
def build_posterior():
    mu = [jnp.ones(K_LEAF_SHAPE), jnp.zeros(K_LEAF_SHAPE)]
    rho = [jnp.zeros(K_LEAF_SHAPE), jnp.zeros(K_LEAF_SHAPE)]
    return MeanFieldGaussian(mu=mu, rho=rho)


# CEP:WHAT: standard_deviations returns strictly positive leaves (softplus plus epsilon).
# CEP:WHY: The design.md section 4 positivity requirement on sigma.
# CEP:STATUS: complete
# CEP:FAILURE: any non-positive entry fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_sigmas_positive():
    sigmas = standard_deviations(build_posterior())
    for sigma in sigmas:
        assert jnp.all(sigma > 0.0)


# CEP:ID: CS-014
# CEP:WHAT: Two posterior draws with the same key are identical; a different key differs.
# CEP:WHY: The explicit-key determinism mandate of design.md 9.2.
# CEP:STATUS: complete
# CEP:FAILURE: same-key drift or different-key equality fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: randomness only through the key.
def test_sample_reproducible():
    posterior = build_posterior()
    key = jax.random.PRNGKey(K_POSTERIOR_SEED)
    first = sample_posterior(key, posterior)
    second = sample_posterior(key, posterior)
    other_key = jax.random.PRNGKey(K_POSTERIOR_SEED + 1)
    third = sample_posterior(other_key, posterior)
    for first_leaf, second_leaf in zip(first, second):
        assert jnp.allclose(first_leaf, second_leaf, atol=K_FLOAT_TOLERANCE)
    differs = any(
        not jnp.allclose(first_leaf, third_leaf, atol=K_FLOAT_TOLERANCE)
        for first_leaf, third_leaf in zip(first, third)
    )
    assert differs


# CEP:WHAT: The Monte-Carlo averaged energy over posterior samples is finite for a trivial energy function.
# CEP:WHY: The design.md section 4 predictive integrates parameter uncertainty; the averaged energy is its v0.1 estimator and must stay finite on a bounded posterior.
# CEP:STATUS: complete
# CEP:FAILURE: non-finite average fails.
# CEP:ASSUMES: bounded posterior.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: randomness only through the key.
def test_average_energies_finite():
    posterior = build_posterior()

    def energy_fn(sample, _inputs):
        leaves = [jnp.sum(leaf) for leaf in sample]
        return jnp.sum(jnp.asarray(leaves))

    key = jax.random.PRNGKey(K_POSTERIOR_SEED)
    averaged = average_energies(key, posterior, energy_fn, None, K_SAMPLE_COUNT)
    assert jnp.isfinite(averaged)
