# CEP:FILE: tests/test_gaussian.py
# CEP:WHAT: Tests of the Gaussian distribution kernels: two-node chain marginals against a hand-computed closed form, the normal log density against a hand value, the mixture posterior against hand fractions with its sum-to-one check, determinism of the chain and mixture kernels on repeated identical inputs, the scale-mixture moments against a nonzero-mean hand value (pinning the mean-spread term), and the declared loud inf path of a zero-variance prior.
# CEP:WHY: design.md section 45 makes the Gaussian family the backbone of the PRN-Continuous suite; the hand closed forms are computed independently of any prn_core code (design.md section 46.2 evidence discipline) and the determinism tests are the numerical regression of the CEP&CC chapter 28 determinism policy.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any deviation beyond the hand tolerance or any drift between repeated identical calls fails.
# CEP:ASSUMES: the hand tolerance is a named constant (float32 kernels).
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Gaussian kernel tests: hand closed forms and determinism."""

import jax.numpy as jnp

from prn_core.distributions.gaussian import chain_gaussian_marginals
from prn_core.distributions.gaussian import mixture_component_posterior
from prn_core.distributions.gaussian import normal_log_density
from prn_core.distributions.gaussian import pairwise_information_potential
from prn_core.distributions.gaussian import scale_mixture_moments
from prn_core.distributions.gaussian import unary_information_potential

# Hand-closed-form fixture of the two-node chain: priors N(1, 1) and N(2, 1)
# with one edge of transition variance 1. The joint precision is [[2, -1],
# [-1, 2]] with information vector [1, 2]; its determinant is 3, so the joint
# covariance is [[2, 1], [1, 2]] / 3 and the exact marginal means are 4/3 and
# 5/3 with both marginal variances 2/3.
K_HAND_MEAN_FIRST: float = 1.0
K_HAND_MEAN_SECOND: float = 2.0
K_HAND_VARIANCE: float = 1.0
K_HAND_TRANSITION_VARIANCE: float = 1.0
K_HAND_POSTERIOR_MEAN_FIRST: float = 4.0 / 3.0
K_HAND_POSTERIOR_MEAN_SECOND: float = 5.0 / 3.0
K_HAND_POSTERIOR_VARIANCE: float = 2.0 / 3.0

# Hand value of the normal log density at x 0.3 under N(1, 0.25): minus half
# of log(2 pi times 0.25) minus the squared deviation 0.49 over 0.5.
K_HAND_DENSITY_POINT: float = 0.3
K_HAND_DENSITY_MEAN: float = 1.0
K_HAND_DENSITY_VARIANCE: float = 0.25
K_HAND_LOG_DENSITY: float = -1.2057913526447273

# Hand mixture fixture: weights 0.6 and 0.4 over densities 0.5 and 2.0, so
# the posterior is proportional to (0.3, 0.8), which is exactly (3/11, 8/11).
K_HAND_MIXTURE_WEIGHTS: tuple = (0.6, 0.4)
K_HAND_LOG_COMPONENT_DENSITIES: tuple = (-0.6931471805599453, 0.6931471805599453)
K_HAND_POSTERIOR_FIRST: float = 3.0 / 11.0
K_HAND_POSTERIOR_SECOND: float = 8.0 / 11.0

# Comparison tolerance of the hand values against the float32 kernels.
K_HAND_TOLERANCE: float = 1e-5


# CEP:ID: CS-206
# CEP:WHAT: The two-node chain marginals match the hand-computed closed form (means 4/3 and 5/3, both variances 2/3).
# CEP:WHY: The closed form is derived by direct inversion of the 2x2 joint information form, so agreement certifies the unary, pairwise, combine, marginalize, and both sweep kernels together without any prn_core reference path (design.md section 46.2).
# CEP:STATUS: complete
# CEP:FAILURE: any mean or variance beyond the hand tolerance fails.
# CEP:ASSUMES: the hand constants above.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_chain_marginals_match_two_node_closed_form():
    unary = [
        unary_information_potential(K_HAND_MEAN_FIRST, K_HAND_VARIANCE),
        unary_information_potential(K_HAND_MEAN_SECOND, K_HAND_VARIANCE),
    ]
    pairwise = [
        pairwise_information_potential(K_HAND_TRANSITION_VARIANCE)
    ]
    means, variances = chain_gaussian_marginals(unary, pairwise)
    assert abs(float(means[0]) - K_HAND_POSTERIOR_MEAN_FIRST) < K_HAND_TOLERANCE
    assert abs(float(means[1]) - K_HAND_POSTERIOR_MEAN_SECOND) < K_HAND_TOLERANCE
    assert abs(float(variances[0]) - K_HAND_POSTERIOR_VARIANCE) < (
        K_HAND_TOLERANCE
    )
    assert abs(float(variances[1]) - K_HAND_POSTERIOR_VARIANCE) < (
        K_HAND_TOLERANCE
    )


# CEP:WHAT: The normal log density matches the hand value of the closed form at the declared point.
# CEP:WHY: A single hand-computed value pins the closed-form kernel (normalization constant, log variance, and quadratic term together) without any prn_core reference path.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong hand value fails.
# CEP:ASSUMES: the hand constants above.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_normal_log_density_matches_hand_value():
    log_density = normal_log_density(
        K_HAND_DENSITY_POINT, K_HAND_DENSITY_MEAN, K_HAND_DENSITY_VARIANCE
    )
    assert abs(float(log_density) - K_HAND_LOG_DENSITY) < K_HAND_TOLERANCE


# CEP:WHAT: The mixture posterior sums to one and matches the hand fractions 3/11 and 8/11.
# CEP:WHY: The hand fractions are Bayes rule computed by hand on the declared weights and densities, so the softmax kernel is pinned to an exact closed form and the normalization invariant is checked in the same test.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong component value or a total away from one fails.
# CEP:ASSUMES: the hand constants above.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_mixture_posterior_sums_to_one_and_matches_hand_value():
    posterior = mixture_component_posterior(
        K_HAND_LOG_COMPONENT_DENSITIES, K_HAND_MIXTURE_WEIGHTS
    )
    assert abs(float(jnp.sum(posterior)) - 1.0) < K_HAND_TOLERANCE
    assert abs(float(posterior[0]) - K_HAND_POSTERIOR_FIRST) < K_HAND_TOLERANCE
    assert abs(float(posterior[1]) - K_HAND_POSTERIOR_SECOND) < (
        K_HAND_TOLERANCE
    )


# CEP:WHAT: Repeated identical chain inputs produce bitwise-identical marginal arrays.
# CEP:WHY: The CEP&CC chapter 28 determinism policy for Python tooling: no randomness, no environment reads, so two calls on the same potentials must agree exactly (not just within tolerance).
# CEP:STATUS: complete
# CEP:FAILURE: any drift between the two runs fails.
# CEP:ASSUMES: the hand chain fixture.
# CEP:COST: two chain runs.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_chain_marginals_are_deterministic():
    unary = [
        unary_information_potential(K_HAND_MEAN_FIRST, K_HAND_VARIANCE),
        unary_information_potential(K_HAND_MEAN_SECOND, K_HAND_VARIANCE),
    ]
    pairwise = [pairwise_information_potential(K_HAND_TRANSITION_VARIANCE)]
    first_means, first_variances = chain_gaussian_marginals(unary, pairwise)
    second_means, second_variances = chain_gaussian_marginals(unary, pairwise)
    assert jnp.array_equal(first_means, second_means)
    assert jnp.array_equal(first_variances, second_variances)


# CEP:WHAT: Repeated identical mixture inputs produce bitwise-identical posterior arrays.
# CEP:WHY: The CEP&CC chapter 28 determinism policy: the softmax path must be a pure function of its inputs with bitwise-stable outputs on repeated calls.
# CEP:STATUS: complete
# CEP:FAILURE: any drift between the two runs fails.
# CEP:ASSUMES: the hand mixture fixture.
# CEP:COST: two kernel calls.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_mixture_posterior_is_deterministic():
    first = mixture_component_posterior(
        K_HAND_LOG_COMPONENT_DENSITIES, K_HAND_MIXTURE_WEIGHTS
    )
    second = mixture_component_posterior(
        K_HAND_LOG_COMPONENT_DENSITIES, K_HAND_MIXTURE_WEIGHTS
    )
    assert jnp.array_equal(first, second)

# Hand fixture of the scale-mixture moments with NONZERO component means: two
# equally weighted components with means -1 and 1 and variances 0.5 each. The
# mixture mean is 0 and the variance is E[X^2] - 0^2 = 0.5*(0.5 + 1) + 0.5*(0.5 + 1) = 1.5.
K_SPREAD_WEIGHTS: tuple = (0.5, 0.5)
K_SPREAD_MEANS: tuple = (-1.0, 1.0)
K_SPREAD_VARIANCES: tuple = (0.5, 0.5)
K_SPREAD_MEAN_VALUE: float = 0.0
K_SPREAD_VARIANCE_VALUE: float = 1.5

# Zero-variance prior fixture of the declared loud inf path.
K_ZERO_VARIANCE: float = 0.0
K_UNIT_PRIOR_MEAN: float = 1.0


# CEP:WHAT: The scale-mixture moments match the nonzero-mean hand value (mean 0, variance 1.5).
# CEP:WHY: The Student-t gate problem feeds the kernel zero means, so the mean-spread term of the variance is only pinned by this hand value; a kernel that silently drops the spread term fails here.
# CEP:STATUS: complete
# CEP:FAILURE: wrong mean or variance fails.
# CEP:ASSUMES: normalized weights, aligned component lists.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_scale_mixture_moments_nonzero_means():
    mean, variance = scale_mixture_moments(
        K_SPREAD_WEIGHTS, K_SPREAD_MEANS, K_SPREAD_VARIANCES
    )
    assert abs(float(mean) - K_SPREAD_MEAN_VALUE) < K_HAND_TOLERANCE
    assert abs(float(variance) - K_SPREAD_VARIANCE_VALUE) < (
        K_HAND_TOLERANCE
    )


# CEP:WHAT: A zero-variance prior produces an infinite precision and information pair, the declared loud failure path.
# CEP:WHY: The kernel's CEP:FAILURE declares inf propagation instead of a silent finite default; the test pins that the declared path actually fires.
# CEP:STATUS: complete
# CEP:FAILURE: a finite precision or information on the zero-variance input fails.
# CEP:ASSUMES: float32 arithmetic.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_zero_variance_prior_is_loud():
    precision, information = unary_information_potential(
        K_UNIT_PRIOR_MEAN, K_ZERO_VARIANCE
    )
    assert float(precision) == float("inf")
    assert float(information) == float("inf")

