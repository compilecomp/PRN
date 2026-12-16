# CEP:FILE: tests/test_continuous_suite.py
# CEP:WHAT: Reference-agreement tests of the PRN-Continuous gate fixtures in pytest form: the gate's five-node Gaussian chain against a dense NumPy inverse reference, the gate's three-component mixture posterior against its scipy.stats.norm Bayes reference, and a hand-computable mixture posterior against exact hand fractions.
# CEP:WHY: design.md section 46.2 requires every benchmark ground truth to be independent of prn_core; these tests re-verify the gate's own fixtures against the same independent references the gate rows use (plus one hand value), mirroring the tests/test_metrics.py convention of pinning hand values next to the gate that reports them.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any error above the declared gate tolerance or a wrong hand fraction fails.
# CEP:ASSUMES: the gate module imports cleanly (its process entry is guarded by the main check).
# CEP:COST: one 5x5 dense inversion per chain test.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""PRN-Continuous gate fixture tests: reference agreement."""

import jax.numpy as jnp
import numpy as np

from benchmarks.run_continuous_suite import K_CHAIN_MEANS
from benchmarks.run_continuous_suite import K_CHAIN_TOLERANCE
from benchmarks.run_continuous_suite import K_CHAIN_TRANSITION_VARIANCES
from benchmarks.run_continuous_suite import K_CHAIN_VARIANCES
from benchmarks.run_continuous_suite import K_MIXTURE_MEANS
from benchmarks.run_continuous_suite import K_MIXTURE_OBSERVATION
from benchmarks.run_continuous_suite import K_MIXTURE_TOLERANCE
from benchmarks.run_continuous_suite import K_MIXTURE_VARIANCES
from benchmarks.run_continuous_suite import K_MIXTURE_WEIGHTS
from benchmarks.run_continuous_suite import reference_chain_marginals
from benchmarks.run_continuous_suite import reference_mixture_posterior
from prn_core.distributions.gaussian import chain_gaussian_marginals
from prn_core.distributions.gaussian import mixture_component_posterior
from prn_core.distributions.gaussian import normal_log_density
from prn_core.distributions.gaussian import pairwise_information_potential
from prn_core.distributions.gaussian import unary_information_potential

# Hand mixture fixture of this file: weights 0.5, 0.3, and 0.2 over densities
# 2, 1, and 0.5, so the posterior is proportional to (1, 0.3, 0.1), which is
# exactly (5/7, 3/14, 1/14).
K_HAND_WEIGHTS: tuple = (0.5, 0.3, 0.2)
K_HAND_LOG_DENSITIES: tuple = (0.6931471805599453, 0.0, -0.6931471805599453)
K_HAND_FIRST: float = 5.0 / 7.0
K_HAND_SECOND: float = 3.0 / 14.0
K_HAND_THIRD: float = 1.0 / 14.0

# Index of the third component of the hand mixture fixture (the magic-number ban).
K_HAND_THIRD_INDEX: int = 2

# Comparison tolerance of the hand fractions against the float32 kernel.
K_HAND_TOLERANCE: float = 1e-5


# CEP:ID: CS-207
# CEP:WHAT: The gate's five-node Gaussian chain fixture: the PRN information-form marginals agree with the dense NumPy inverse reference on the same declared constants within the gate tolerance.
# CEP:WHY: The gate and this test read the identical fixture constants; the dense-matrix inversion is an algorithmically disjoint path (design.md section 46.2), so agreement here certifies the gate rows are not self-confirming.
# CEP:STATUS: complete
# CEP:FAILURE: any mean or variance error above the gate tolerance fails.
# CEP:ASSUMES: the gate fixture constants.
# CEP:COST: one 5x5 inversion.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_gate_chain_fixture_matches_dense_reference():
    unary_potentials = [
        unary_information_potential(mean, variance)
        for mean, variance in zip(K_CHAIN_MEANS, K_CHAIN_VARIANCES)
    ]
    pairwise_precisions = [
        pairwise_information_potential(transition)
        for transition in K_CHAIN_TRANSITION_VARIANCES
    ]
    means, variances = chain_gaussian_marginals(
        unary_potentials, pairwise_precisions
    )
    reference_means, reference_variances = reference_chain_marginals(
        K_CHAIN_MEANS, K_CHAIN_VARIANCES, K_CHAIN_TRANSITION_VARIANCES
    )
    mean_error = float(np.max(np.abs(np.asarray(means) - reference_means)))
    variance_error = float(
        np.max(np.abs(np.asarray(variances) - reference_variances))
    )
    assert mean_error < K_CHAIN_TOLERANCE
    assert variance_error < K_CHAIN_TOLERANCE


# CEP:ID: CS-208
# CEP:WHAT: The gate's three-component mixture fixture: the PRN mixture_component_posterior over the PRN normal_log_density log densities agrees with the gate's scipy.stats.norm Bayes reference within the gate tolerance.
# CEP:WHY: design.md section 46.2: the pytest re-verification uses the gate's own fixture and the gate's independent reference path, so the mixture rows of the gate are confirmed outside the gate process itself.
# CEP:STATUS: complete
# CEP:FAILURE: any component error above the gate tolerance fails.
# CEP:ASSUMES: the gate mixture fixture constants.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_gate_mixture_fixture_matches_reference():
    log_densities = normal_log_density(
        K_MIXTURE_OBSERVATION,
        jnp.asarray(K_MIXTURE_MEANS, dtype=jnp.float32),
        jnp.asarray(K_MIXTURE_VARIANCES, dtype=jnp.float32),
    )
    posterior = mixture_component_posterior(
        log_densities, jnp.asarray(K_MIXTURE_WEIGHTS, dtype=jnp.float32)
    )
    reference = reference_mixture_posterior(
        K_MIXTURE_WEIGHTS,
        K_MIXTURE_MEANS,
        K_MIXTURE_VARIANCES,
        K_MIXTURE_OBSERVATION,
    )
    error = float(np.max(np.abs(np.asarray(posterior) - reference)))
    assert error < K_MIXTURE_TOLERANCE


# CEP:WHAT: The mixture posterior kernel returns the hand fractions (5/7, 3/14, 1/14) on the hand fixture.
# CEP:WHY: The hand-computed Bayes fractions are independent of prn_core (design.md section 46.2) and pin the softmax kernel to an exact closed form with three components.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong component value fails.
# CEP:ASSUMES: the hand constants above.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_mixture_posterior_matches_hand_value():
    posterior = mixture_component_posterior(
        K_HAND_LOG_DENSITIES, K_HAND_WEIGHTS
    )
    assert abs(float(posterior[0]) - K_HAND_FIRST) < K_HAND_TOLERANCE
    assert abs(float(posterior[1]) - K_HAND_SECOND) < K_HAND_TOLERANCE
    assert abs(float(posterior[K_HAND_THIRD_INDEX]) - K_HAND_THIRD) < (
        K_HAND_TOLERANCE
    )
