# CEP:FILE: tests/test_bayesian_suite.py
# CEP:WHAT: Tests of the PRN-Bayesian gate fixtures: the hand value of the conjugate Beta posterior mean reference, the NLL trainer fit reaching the declared tolerance on the fixed dataset, the agreement of the two independent Monte Carlo sides on the posterior predictive, the hand-computed coverage fraction of the calibration kernel, the equality of the mirrored softplus and sigma-epsilon constants against their prn_core sources, and the hand value of the independent ECE reference loop.
# CEP:WHY: design.md section 45 defines the PRN-Bayesian suite bullets and section 46.2 requires independent references, so the tests pin the gate's reference arithmetic (the exact Fraction hand values) and its declared tolerances so the gate cannot drift from its fixtures; the mirrors import the gate module itself so fixture and test can never diverge.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a wrong hand value, a fit above the declared tolerance, Monte Carlo sides beyond the declared tolerance, or a wrong coverage fraction fails.
# CEP:ASSUMES: the gate module's constants and fixtures are the shared fixtures of these mirrors; float tolerances are named constants.
# CEP:COST: two bounded NLL fits (one per fit-mirroring test) and two Monte Carlo passes.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input; fixed seeds only.

"""PRN-Bayesian gate fixture tests."""

from fractions import Fraction

import jax
import jax.numpy as jnp
import numpy as np

from benchmarks.run_bayesian_suite import beta_posterior_mean
from benchmarks.run_bayesian_suite import K_SIGMA_EPSILON
from benchmarks.run_bayesian_suite import K_SOFTPLUS_THRESHOLD
from benchmarks.run_bayesian_suite import build_mean_field_posterior
from benchmarks.run_bayesian_suite import dataset_counts
from benchmarks.run_bayesian_suite import fit_unary_factor
from benchmarks.run_bayesian_suite import fitted_mean_leaves
from benchmarks.run_bayesian_suite import gibbs_probability_one
from benchmarks.run_bayesian_suite import K_DATASET_FLIPS
from benchmarks.run_bayesian_suite import K_JAX_SAMPLE_SEED
from benchmarks.run_bayesian_suite import K_PARAMETER_TOLERANCE
from benchmarks.run_bayesian_suite import K_POSTERIOR_RHO
from benchmarks.run_bayesian_suite import K_PREDICTIVE_COUNT
from benchmarks.run_bayesian_suite import K_PREDICTIVE_TOLERANCE
from benchmarks.run_bayesian_suite import K_REFERENCE_SAMPLE_SEED
from benchmarks.run_bayesian_suite import posterior_predictive_samples
from benchmarks.run_bayesian_suite import reference_predictive_samples
from benchmarks.run_bayesian_suite import simulate_fixed_dataset
from benchmarks.run_bayesian_suite import reference_ece
from prn_core.bayesian.posteriors import K_SIGMA_EPSILON as K_CORE_SIGMA_EPSILON
from prn_core.energies.neural import K_SOFTPLUS_THRESHOLD as K_CORE_SOFTPLUS_THRESHOLD
from prn_core.evaluation.calibration import empirical_coverage

# Exact-arithmetic comparison tolerance of the hand references.
K_EXACT_TOLERANCE: float = 1e-12

# Float32 kernel comparison tolerance of the coverage hand value.
K_KERNEL_TOLERANCE: float = 1e-6

# Fixed successes of the gate dataset (the seeded RandomState stream is deterministic).
K_FIXTURE_SUCCESSES: int = 26

# Hand-computed conjugate posterior mean of the fixture: successes 26 with the uniform prior over 40 trials gives 27 over 42.
K_HAND_POSTERIOR_MEAN: Fraction = Fraction(27, 42)

# Coverage fixture bounds and truths: two of the three true values lie inside.
K_COVERAGE_LOWER: tuple = (0.0, 0.5, 0.9)
K_COVERAGE_UPPER: tuple = (1.0, 0.6, 0.95)
K_COVERAGE_TRUTH: tuple = (0.5, 0.55, 0.97)

# Hand-computed coverage fraction of the tiny fixture: two of three inside.
K_HAND_COVERAGE: Fraction = Fraction(2, 3)


# CEP:WHAT: The conjugate Beta posterior mean reference matches the hand-computed fraction 27/42 on the fixed dataset (successes 26 under the uniform prior).
# CEP:WHY: design.md section 46.2 requires the gate's reference arithmetic to be pinned by an independent hand value, not by the formula it is supposed to verify.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong success count or a mean off the hand fraction fails.
# CEP:ASSUMES: the seeded fixture dataset.
# CEP:COST: one dataset pass.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_beta_posterior_mean_matches_hand_value():
    successes = int(simulate_fixed_dataset().sum())
    assert successes == K_FIXTURE_SUCCESSES
    mean = beta_posterior_mean(successes, K_DATASET_FLIPS)
    assert abs(mean - float(K_HAND_POSTERIOR_MEAN)) < K_EXACT_TOLERANCE


# CEP:ID: CS-232
# CEP:WHAT: The exact NLL trainer fit on the fixed dataset reaches the declared parameter_estimation tolerance: the fitted factor's Gibbs readout of value one stays within the row tolerance of both the conjugate Beta posterior mean and the empirical frequency.
# CEP:WHY: design.md section 45 parameter estimation is measured by the gate row against the conjugate references; this mirror reruns the identical fixture (the same seeds and step budget) so the trainer's bounded-step residual cannot silently drift past the declared tolerance.
# CEP:STATUS: complete
# CEP:FAILURE: a row metric above the declared tolerance fails with the estimate and both references in the message.
# CEP:ASSUMES: the gate module's fixture and tolerance.
# CEP:COST: one bounded NLL fit.
# CEP:EVIDENCE: CI; the parameter_estimation row of benchmarks/run_bayesian_suite.py.
# CEP:SECURITY: no untrusted input.
def test_trainer_fit_reaches_declared_tolerance():
    fitted, _ = fit_unary_factor()
    successes, failures = dataset_counts()
    empirical = successes / K_DATASET_FLIPS
    posterior_mean = beta_posterior_mean(successes, K_DATASET_FLIPS)
    estimate = gibbs_probability_one(fitted, successes, failures)
    metric = abs(estimate - posterior_mean) + abs(estimate - empirical)
    message = (
        f"estimate {estimate} beta posterior mean {posterior_mean} "
        f"empirical {empirical}"
    )
    assert metric <= K_PARAMETER_TOLERANCE, message


# CEP:ID: CS-233
# CEP:WHAT: The two independent Monte Carlo sides of the posterior predictive agree within the declared tolerance on the gate fixture: the jax-side posterior samples and the NumPy RandomState reference of the same mean-field Gaussian and the same count.
# CEP:WHY: design.md section 46.2 requires the Monte Carlo reference to use a different RNG than the PRN side so the agreement is statistical; this mirror pins that cross-check to the gate row's declared tolerance with the same seeds.
# CEP:STATUS: complete
# CEP:FAILURE: a predictive difference above the declared tolerance fails with both predictives in the message.
# CEP:ASSUMES: the gate module's fixture, seeds, and tolerance.
# CEP:COST: two Monte Carlo passes of the declared count.
# CEP:EVIDENCE: CI; the posterior_prediction row of benchmarks/run_bayesian_suite.py.
# CEP:SECURITY: randomness only through the declared seeds.
def test_posterior_predictive_sides_agree():
    fitted, _ = fit_unary_factor()
    successes, failures = dataset_counts()
    posterior = build_mean_field_posterior(fitted, K_POSTERIOR_RHO)
    samples = posterior_predictive_samples(
        jax.random.PRNGKey(K_JAX_SAMPLE_SEED),
        posterior,
        successes,
        failures,
        K_PREDICTIVE_COUNT,
    )
    prn_predictive = float(jnp.mean(samples))
    reference_samples = reference_predictive_samples(
        K_REFERENCE_SAMPLE_SEED,
        fitted_mean_leaves(fitted),
        K_POSTERIOR_RHO,
        successes,
        failures,
        K_PREDICTIVE_COUNT,
    )
    reference_predictive = float(np.mean(reference_samples))
    difference = abs(prn_predictive - reference_predictive)
    message = f"prn predictive {prn_predictive} reference {reference_predictive}"
    assert difference <= K_PREDICTIVE_TOLERANCE, message


# CEP:WHAT: The empirical_coverage kernel equals the hand-computed fraction two thirds on the tiny three-interval fixture (two of three truths inside).
# CEP:WHY: design.md section 44 lists coverage as its own calibration diagnostic; the hand fraction pins the inclusive-bound counting of the kernel the gate's coverage row relies on.
# CEP:STATUS: complete
# CEP:FAILURE: a coverage off the hand fraction beyond the float32 tolerance fails.
# CEP:ASSUMES: aligned bound and truth tuples.
# CEP:COST: constant.
# CEP:EVIDENCE: CI; the epistemic_uncertainty_coverage row of benchmarks/run_bayesian_suite.py.
# CEP:SECURITY: no untrusted input.
def test_empirical_coverage_matches_hand_fraction():
    lower = jnp.asarray(K_COVERAGE_LOWER, dtype=jnp.float32)
    upper = jnp.asarray(K_COVERAGE_UPPER, dtype=jnp.float32)
    truth = jnp.asarray(K_COVERAGE_TRUTH, dtype=jnp.float32)
    coverage = empirical_coverage(lower, upper, truth)
    assert abs(coverage - float(K_HAND_COVERAGE)) < K_KERNEL_TOLERANCE

# CEP:WHAT: The mirrored constants equal their prn_core sources exactly.
# CEP:WHY: The independent Monte Carlo reference re-declares the softplus threshold and sigma epsilon it must reproduce; an undetected drift between the mirrors and the prn_core originals would silently turn the cross-check into a comparison of two different models (the chapter 66.9 stale-copy class), so the equality is pinned.
# CEP:STATUS: complete
# CEP:FAILURE: any mirrored constant differing from its source fails.
# CEP:ASSUMES: the prn_core modules expose the two named constants.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_mirrored_constants_match_prn_core():
    assert K_SOFTPLUS_THRESHOLD == K_CORE_SOFTPLUS_THRESHOLD
    assert K_SIGMA_EPSILON == K_CORE_SIGMA_EPSILON


# Hand ECE fixture of the independent reference loop: predictions 0.8, 0.5,
# 0.55, 0.2 with outcomes 1, 1, 0, 1 over two bins. Binary confidence is
# max(p, 1-p), so the confidences are 0.8, 0.5, 0.55, 0.8; the boundary
# confidence 0.5 belongs to the bottom bin (0, 0.5] under the half-open
# convention. Bottom bin count 1 (confidence 0.5, accuracy 0); top bin count 3
# (confidences 0.8, 0.55, 0.8, accuracy 1/3); ECE = (1*|0.5-0| + 3*|43/60 -
# 20/60|)/4 = (0.5 + 1.15)/4 = 0.4125.
K_HAND_ECE_PREDICTIONS: tuple = (0.8, 0.5, 0.55, 0.2)
K_HAND_ECE_OUTCOMES: tuple = (1, 1, 0, 1)
K_HAND_ECE_BIN_COUNT: int = 2
K_HAND_ECE_VALUE: float = 0.4125


# CEP:WHAT: The independent ECE reference loop matches its hand value on the two-bin boundary fixture.
# CEP:WHY: The ece_calibration row's ground truth is the plain-NumPy loop; a hand value with a confidence exactly on an interior bin edge pins the loop's edge convention (the half-open (l, u] membership) so the kernel and the reference cannot silently disagree at boundaries.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong ECE fails the hand value.
# CEP:ASSUMES: the declared half-open convention of the loop.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_reference_ece_hand_value():
    value = reference_ece(
        list(K_HAND_ECE_PREDICTIONS), list(K_HAND_ECE_OUTCOMES)
    )
    assert abs(value - K_HAND_ECE_VALUE) < K_KERNEL_TOLERANCE

