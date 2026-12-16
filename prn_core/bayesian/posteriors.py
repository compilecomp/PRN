# CEP:FILE: prn_core/bayesian/posteriors.py
# CEP:WHAT: Mean-field Bayesian parameter posteriors over neural factor parameters: the (mu, rho) parameterization with sigma = softplus(rho) + epsilon, explicit-key reparameterized sampling, and posterior averaging over parameter samples.
# CEP:WHY: design.md section 4 specifies the mean-field Gaussian q(theta) with sigma = softplus(rho) + epsilon as the first posterior approximation for Bayesian neural parameters, in the v0.1 scope.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: no failure path; all draws are pure functions of the explicit key.
# CEP:ASSUMES: mu and rho are PyTrees of identical structure (one entry per parameter leaf).
# CEP:COST: one standard-normal draw per leaf per sample; vmappable over samples.
# CEP:EVIDENCE: tests/test_bayesian.py.
# CEP:SECURITY: randomness only through explicit PRNG keys.

"""Mean-field Gaussian posteriors over neural energy parameters."""

from typing import NamedTuple

import jax
import jax.numpy as jnp
from prn_core.energies.neural import softplus

# Numerical stability floor on the standard deviation, per the design.md parameterization sigma = softplus(rho) + epsilon.
K_SIGMA_EPSILON: float = 1e-4


class MeanFieldGaussian(NamedTuple):
    # CEP:WHAT: The mean-field Gaussian posterior state: per-leaf means mu and pre-softplus deviations rho.
    # CEP:WHY: design.md section 4 defines the parameterization; a NamedTuple of PyTrees keeps the posterior a first-class functional state for scan-based training.
    # CEP:STATUS: complete
    # CEP:FAILURE: none.
    # CEP:ASSUMES: identical leaf structures.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_bayesian.py::test_sample_statistics.
    # CEP:SECURITY: no untrusted input.
    mu: list
    rho: list


# CEP:WHAT: The elementwise sigma = softplus(rho) + epsilon of a mean-field posterior.
# CEP:WHY: The design.md parameterization requires the epsilon floor for strict positivity; the Lean posterior normalization theorems require positive mass analogues here.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: finite rho leaves.
# CEP:COST: elementwise.
# CEP:EVIDENCE: tests/test_bayesian.py::test_sigmas_positive.
# CEP:SECURITY: no untrusted input.
def standard_deviations(posterior: MeanFieldGaussian):
    return [softplus(rho) + K_SIGMA_EPSILON for rho in posterior.rho]


# CEP:WHAT: Draws one parameter sample theta = mu + sigma * z with z standard normal, per leaf, from an explicit key split once per leaf so every leaf receives an independent noise stream.
# CEP:WHY: The reparameterized sample keeps the draw differentiable for the ELBO objective of prn_core.training.objectives and satisfies the design.md 9.2 explicit-key rule; splitting the key per leaf is required for correctness: reusing one key for every leaf makes the leaf noises prefixes of a single stream (correlated across leaves), which biased the Bayesian-suite posterior-predictive cross-check by a measurable systematic amount before the fix.
# CEP:STATUS: complete
# CEP:FAILURE: deterministic given the key; no failure path.
# CEP:ASSUMES: leaf shapes align between mu and rho.
# CEP:COST: one key split plus one draw per leaf.
# CEP:EVIDENCE: tests/test_bayesian.py::test_sample_reproducible and the Bayesian suite's posterior-prediction row agreement with the independent Monte Carlo.
# CEP:SECURITY: randomness only through the key.
def sample_posterior(key, posterior: MeanFieldGaussian):
    sigmas = standard_deviations(posterior)
    keys = jax.random.split(key, len(posterior.mu))
    noises = [
        jax.random.normal(leaf_key, shape=mu_leaf.shape)
        for leaf_key, mu_leaf in zip(keys, posterior.mu)
    ]
    return [
        mu_leaf + sigma_leaf * noise_leaf
        for mu_leaf, sigma_leaf, noise_leaf in zip(posterior.mu, sigmas, noises)
    ]


# CEP:WHAT: Monte-Carlo average of a per-parameter energy function over posterior samples, vmapped over samples.
# CEP:WHY: The Bayesian predictive of design.md section 4 integrates parameter uncertainty; the sample average is the declared estimator for the v0.1 scope and the array analogue of the Lean posteriorPredictive normalization theorem (sum over parameters).
# CEP:STATUS: complete
# CEP:FAILURE: Monte-Carlo variance is caller-controlled via count; no silent fallback.
# CEP:ASSUMES: energy_fn is a pure function of a parameter sample and inputs.
# CEP:COST: count evaluations.
# CEP:EVIDENCE: tests/test_bayesian.py::test_average_energies_finite.
# CEP:SECURITY: randomness only through the key.
def average_energies(key, posterior: MeanFieldGaussian, energy_fn, inputs, count):
    keys = jax.random.split(key, count)

    def one_energy(sample_key):
        sample = sample_posterior(sample_key, posterior)
        return energy_fn(sample, inputs)

    per_sample = jax.vmap(one_energy)(keys)
    return jnp.mean(per_sample, axis=0)
