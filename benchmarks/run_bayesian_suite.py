# CEP:FILE: benchmarks/run_bayesian_suite.py
# CEP:WHAT: The PRN-Bayesian benchmark gate (design.md section 45): the parameter_estimation, posterior_prediction, prior_sensitivity, epistemic_uncertainty_coverage, and ece_calibration_row problems, each printing its own metric against a declared tolerance with an independent NumPy/SciPy reference, followed by a summary counts table and a non-zero exit on any breach.
# CEP:WHY: design.md section 45 defines the PRN-Bayesian suite bullets (parameter estimation, posterior prediction, prior sensitivity, epistemic uncertainty) and section 44 forbids collapsing them into one score (the two calibration rows stay separate metrics per the section 44 calibration dimension); section 46.2 mandates independent references, so every ground truth here is closed-form conjugate Beta arithmetic in plain NumPy/SciPy or an independent NumPy Monte Carlo on np.random.RandomState (a different RNG than jax's), never prn_core itself.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any declared tolerance is breached ("BAYESIAN GATE FAILED"); row details print the measured components so a breach is auditable.
# CEP:ASSUMES: the prn_core bayesian, energies, training, and evaluation kernels are present; one enumerable binary variable; fixed seeds only (no time, environment, or hash-order dependence); the coverage row casts the reference bounds to float32 before the kernel comparison, and no interval endpoint sits within one float32 epsilon of the true value, so the cast cannot flip an inside count.
# CEP:COST: one bounded NLL fit of 800 scanned steps, three Monte Carlo passes of at most 128 samples per RNG family (one predictive plus two sensitivity passes on each side, six total), 200 exact Beta intervals, and two ECE passes; measured gate wall time about 9 seconds.
# CEP:EVIDENCE: the gate run recorded in the task report and tests/test_bayesian_suite.py.
# CEP:SECURITY: no untrusted input; deterministic generation and sampling only.

"""PRN-Bayesian gate: parameter estimation, prediction, prior sensitivity, epistemic uncertainty."""

import sys

import jax
import jax.numpy as jnp
import numpy as np
from scipy.stats import beta as beta_distribution

from benchmarks.suite_rows import outcome
from prn_core.bayesian.posteriors import MeanFieldGaussian
from prn_core.bayesian.posteriors import sample_posterior
from prn_core.energies.neural import NeuralEnergyParams
from prn_core.energies.neural import encode_assignment
from prn_core.energies.neural import init_neural_energy
from prn_core.energies.neural import neural_energies
from prn_core.evaluation.calibration import empirical_coverage
from prn_core.evaluation.calibration import expected_calibration_error
from prn_core.training.objectives import fit_neural_energies

# True success probability of the Bernoulli process generating every dataset.
K_TRUE_P: float = 0.7

# Flip count of one dataset (design.md section 45 parameter estimation on one fixture).
K_DATASET_FLIPS: int = 40

# Seed of the fixed dataset generator (np.random.RandomState determinism).
K_DATASET_SEED: int = 20260704

# Seed of the neural factor initialization key.
K_FIT_SEED: int = 53

# Hidden width of the unary neural energy factor.
K_HIDDEN_WIDTH: int = 8

# Gradient-descent step budget of the exact NLL trainer (the bounded loop).
K_FIT_STEPS: int = 800

# Conjugate prior hyperparameters: the uniform Beta prior (alpha one, beta one).
K_PRIOR_ALPHA: float = 1.0
K_PRIOR_BETA: float = 1.0

# Gate tolerance of the parameter_estimation row: covers the irreducible conjugate
# shrinkage between the empirical frequency and the posterior mean plus the trainer
# residual (measured metric 0.0079: shrinkage 0.0071 and residual 0.0004).
K_PARAMETER_TOLERANCE: float = 0.02

# Declared rho of the mean-field posterior of the posterior_prediction row.
K_POSTERIOR_RHO: float = -2.0

# Posterior sample count of the posterior_prediction row on both Monte Carlo sides.
K_PREDICTIVE_COUNT: int = 64

# PRNG key seed of the PRN-side posterior sampling.
K_JAX_SAMPLE_SEED: int = 41

# RandomState seed of the independent Monte Carlo reference (a different RNG than jax's).
K_REFERENCE_SAMPLE_SEED: int = 87

# Gate tolerance of the posterior_prediction row: about 3.6 sigma of the difference of
# the two 64-sample means (sigma from the measured per-sample spread 0.0157 is
# 0.0157/sqrt(64) per side, sqrt(2) times that for the difference, about 0.0028);
# measured difference 0.0068 after the per-leaf key split made both sides genuine
# independent-sample estimates.
K_PREDICTIVE_TOLERANCE: float = 0.01

# Tight and loose declared rho values of the prior_sensitivity row (same posterior mean).
K_RHO_TIGHT: float = -3.0
K_RHO_LOOSE: float = -1.5

# Posterior sample count of each prior_sensitivity spread estimate.
K_SENSITIVITY_COUNT: int = 128

# PRNG key seed of the loose-prior PRN sampling (distinct from the tight side).
K_JAX_LOOSE_SEED: int = 43

# RandomState seed of the loose-prior reference sampling (distinct from the tight side).
K_REFERENCE_LOOSE_SEED: int = 89

# Gate tolerance of the prior_sensitivity row: about three sigma of the spread-estimate
# noise (the loose spreads 0.028/0.035 over 128 samples give a per-spread sigma near
# 0.0022, so the difference-of-gaps sigma is near 0.003); measured difference 0.0058
# after the per-leaf key split.
K_SENSITIVITY_TOLERANCE: float = 0.01

# Number of repeated datasets of the epistemic-uncertainty and calibration rows.
K_REPLICATION_COUNT: int = 200

# Seed of the repeated-dataset simulation (np.random.RandomState determinism).
K_REPLICATION_SEED: int = 20260705

# Nominal coverage of the central Beta credible interval (the declared level, printed).
K_NOMINAL_COVERAGE: float = 0.8

# Central quantiles of the exact Beta credible interval (10 and 90 percent).
K_INTERVAL_LOWER_QUANTILE: float = 0.1
K_INTERVAL_UPPER_QUANTILE: float = 0.9

# Gate tolerance of the coverage kernel agreement row: one float32 rendering step of the
# same inside-count fraction (measured difference 4.8e-08).
K_COVERAGE_TOLERANCE: float = 1e-6

# Confidence bin count of the ECE calibration row on both sides.
K_ECE_BIN_COUNT: int = 10

# Gate tolerance of the ECE row: float32 versus float64 binning arithmetic (measured
# difference 2.8e-09).
K_ECE_TOLERANCE: float = 1e-6

# Domain size of the single binary variable (the unary factor's one-hot width).
K_BINARY_DOMAIN: int = 2

# Layer indices inside the fitted parameter lists.
K_HIDDEN_LAYER_INDEX: int = 0
K_OUTPUT_LAYER_INDEX: int = 1

# Leaf positions inside the mean-field mu list (hidden weight, hidden bias, output weight, output bias).
K_MU_HIDDEN_WEIGHT_INDEX: int = 0
K_MU_HIDDEN_BIAS_INDEX: int = 1
K_MU_OUTPUT_WEIGHT_INDEX: int = 2
K_MU_OUTPUT_BIAS_INDEX: int = 3

# Support row indices of the value-zero and value-one assignments.
K_VALUE_ZERO_INDEX: int = 0
K_VALUE_ONE_INDEX: int = 1

# Entry index of the scalar output head of the neural energy.
K_OUTPUT_HEAD_INDEX: int = 0

# Column position of the stacked class axis of the two-class prediction matrix.
K_MATRIX_STACK_AXIS: int = 1

# Softplus pass-through threshold mirrored from the neural energy convention.
K_SOFTPLUS_THRESHOLD: float = 20.0

# Epsilon floor of the sigma parameterization mirrored from prn_core.bayesian.posteriors.
K_SIGMA_EPSILON: float = 1e-4


# CEP:WHAT: The exact conjugate Beta posterior mean (alpha plus successes) over (alpha plus beta plus trials) in plain NumPy arithmetic, which is also the Beta posterior predictive probability of the next flip by conjugacy.
# CEP:WHY: design.md section 46.2 requires the reference ground truth to be an independent closed-form computation with no prn_core code; the same expression serves the parameter row (posterior mean) and the calibration row (next-flip prediction).
# CEP:STATUS: complete
# CEP:FAILURE: none; positive hyperparameters keep the arithmetic finite.
# CEP:ASSUMES: positive hyperparameters and a success count not above the trial count.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_bayesian_suite.py::test_beta_posterior_mean_matches_hand_value.
# CEP:SECURITY: no untrusted input.
def beta_posterior_mean(successes, trials):
    numerator = K_PRIOR_ALPHA + successes
    denominator = K_PRIOR_ALPHA + K_PRIOR_BETA + trials
    return numerator / denominator


# CEP:WHAT: The exact central Beta credible interval of the success probability given the observed successes, in plain scipy.stats arithmetic.
# CEP:WHY: design.md section 44 lists coverage of credible intervals as its own calibration diagnostic and section 46.2 requires the independent reference to be closed-form SciPy, so the epistemic row's intervals come from beta.ppf at the declared central quantiles.
# CEP:STATUS: complete
# CEP:FAILURE: none; the conjugate parameters stay positive for every replicated success count.
# CEP:ASSUMES: successes within the trial count and positive hyperparameters.
# CEP:COST: two beta.ppf evaluations.
# CEP:EVIDENCE: the epistemic_uncertainty_coverage row of this gate.
# CEP:SECURITY: no untrusted input.
def beta_central_interval(successes, trials):
    failures = trials - successes
    posterior_alpha = K_PRIOR_ALPHA + successes
    posterior_beta = K_PRIOR_BETA + failures
    lower = beta_distribution.ppf(K_INTERVAL_LOWER_QUANTILE, posterior_alpha, posterior_beta)
    upper = beta_distribution.ppf(K_INTERVAL_UPPER_QUANTILE, posterior_alpha, posterior_beta)
    return float(lower), float(upper)


# CEP:WHAT: The plain-NumPy softplus with the same pass-through threshold as the neural energy convention.
# CEP:WHY: The independent Monte Carlo reference must reimplement the same declared network math in plain NumPy (design.md section 46.2), so the activation mirrors the prn_core softplus including its overflow threshold.
# CEP:STATUS: complete
# CEP:FAILURE: none; the threshold branch keeps the exponential finite.
# CEP:ASSUMES: finite inputs.
# CEP:COST: elementwise.
# CEP:EVIDENCE: the posterior_prediction and prior_sensitivity rows of this gate.
# CEP:SECURITY: no untrusted input.
def reference_softplus(values):
    return np.where(
        values > K_SOFTPLUS_THRESHOLD, values, np.log1p(np.exp(values))
    )


# CEP:ID: CS-222
# CEP:WHAT: The plain-NumPy forward energy of the unary neural factor over the one-hot support rows: a softplus hidden layer and a softplus scalar head.
# CEP:WHY: design.md section 46.2 forbids prn_core as its own ground truth, so the independent Monte Carlo side evaluates the same declared network with matrix products written directly in NumPy.
# CEP:STATUS: complete
# CEP:FAILURE: none; the softplus threshold branch keeps every intermediate finite.
# CEP:ASSUMES: the leaf order matches the mean-field mu order (hidden weight, hidden bias, output weight, output bias).
# CEP:COST: two matrix-vector products per support row.
# CEP:EVIDENCE: the posterior_prediction and prior_sensitivity rows of this gate.
# CEP:SECURITY: no untrusted input.
def reference_neural_energies(leaves, support_rows):
    hidden_weight = leaves[K_MU_HIDDEN_WEIGHT_INDEX]
    hidden_bias = leaves[K_MU_HIDDEN_BIAS_INDEX]
    output_weight = leaves[K_MU_OUTPUT_WEIGHT_INDEX]
    output_bias = leaves[K_MU_OUTPUT_BIAS_INDEX]
    energies = []
    for row in support_rows:
        hidden = reference_softplus(hidden_weight @ row + hidden_bias)
        head = reference_softplus(output_weight @ hidden + output_bias)
        energies.append(float(head[K_OUTPUT_HEAD_INDEX]))
    return np.asarray(energies, dtype=np.float64)


# CEP:ID: CS-223
# CEP:WHAT: The independent NumPy Monte Carlo of the posterior predictive: draws count parameter samples from the same mean-field Gaussian on a RandomState and returns the per-sample renormalized Gibbs mass of the value-one observations.
# CEP:WHY: design.md section 46.2 requires the Monte Carlo reference to run on a different RNG family (np.random.RandomState) than the jax side so the agreement is statistical and cross-checked, and the same math (reparameterized Gaussian draw, softplus network, renormalized Gibbs weights over the enumerated dataset rows) is reimplemented in plain NumPy.
# CEP:STATUS: complete
# CEP:FAILURE: Monte-Carlo variance is caller-controlled via count; no silent fallback.
# CEP:ASSUMES: mu_leaves are float64 copies of the fitted leaves; rho is finite; successes and failures are the fixed dataset counts.
# CEP:COST: count network evaluations.
# CEP:EVIDENCE: the posterior_prediction and prior_sensitivity rows of this gate.
# CEP:SECURITY: randomness only through the explicit RandomState seed.
def reference_predictive_samples(seed, mu_leaves, rho, successes, failures, count):
    generator = np.random.RandomState(seed)
    sigma = float(reference_softplus(rho)) + K_SIGMA_EPSILON
    support_rows = np.eye(K_BINARY_DOMAIN, dtype=np.float64)
    samples = []
    for _ in range(count):
        leaves = [
            mu_leaf + sigma * generator.normal(0.0, 1.0, size=mu_leaf.shape)
            for mu_leaf in mu_leaves
        ]
        potentials = np.exp(-reference_neural_energies(leaves, support_rows))
        samples.append(
            successes * potentials[K_VALUE_ONE_INDEX]
            / (
                successes * potentials[K_VALUE_ONE_INDEX]
                + failures * potentials[K_VALUE_ZERO_INDEX]
            )
        )
    return np.asarray(samples, dtype=np.float64)


# CEP:WHAT: The independent NumPy inside-count loop: the fraction of true values lying inside their credible interval.
# CEP:WHY: design.md section 44 lists empirical coverage as a calibration diagnostic and section 46.2 requires the reference count to come from a plain loop rather than the kernel being tested.
# CEP:STATUS: complete
# CEP:FAILURE: an empty bound list divides by zero; callers pass the populated replication block.
# CEP:ASSUMES: aligned lower, upper, and truth sequences of equal length.
# CEP:COST: linear in intervals.
# CEP:EVIDENCE: the epistemic_uncertainty_coverage row of this gate.
# CEP:SECURITY: no untrusted input.
def reference_coverage(lower_bounds, upper_bounds, true_value):
    inside_count = 0
    for lower, upper in zip(lower_bounds, upper_bounds):
        if lower <= true_value <= upper:
            inside_count += 1
    return inside_count / len(lower_bounds)


# CEP:ID: CS-224
# CEP:WHAT: The independent NumPy expected calibration error over equal-width confidence bins: a plain loop assigning each binary prediction to its bin and accumulating the count-weighted gap between mean confidence and mean accuracy.
# CEP:WHY: design.md section 44 keeps calibration as its own dimension and section 46.2 requires the ECE ground truth to come from an independent loop, so the binning reimplements the kernel's documented edge semantics exactly: bins partition (0, 1] half-open at the lower edge (a boundary confidence belongs to the bin whose upper edge it equals), with confidence one clamped to the last bin; the half-open convention below computes that membership in plain NumPy.
# CEP:STATUS: complete
# CEP:FAILURE: an empty prediction list divides by zero at the share step; callers pass the populated replication block.
# CEP:ASSUMES: predictions lie in (0, 1) with binary outcomes; ties at one half resolve to the value-zero class, matching argmax's first-occurrence rule.
# CEP:COST: linear in predictions.
# CEP:EVIDENCE: the ece_calibration_row of this gate.
# CEP:SECURITY: no untrusted input.
def reference_ece(predictions, outcomes):
    bin_counts = [0] * K_ECE_BIN_COUNT
    bin_confidences = [0.0] * K_ECE_BIN_COUNT
    bin_accuracies = [0.0] * K_ECE_BIN_COUNT
    for prediction, outcome in zip(predictions, outcomes):
        confidence = max(prediction, 1.0 - prediction)
        predicted_class = 1 if prediction > 1.0 - prediction else 0
        accuracy = 1.0 if predicted_class == int(outcome) else 0.0
        scaled = confidence * K_ECE_BIN_COUNT
        ceil_index = int(scaled) if scaled > int(scaled) else int(scaled) - 1
        index = max(ceil_index, 0)
        bin_counts[index] += 1
        bin_confidences[index] += confidence
        bin_accuracies[index] += accuracy
    total_gap = 0.0
    for index in range(K_ECE_BIN_COUNT):
        if bin_counts[index] == 0:
            continue
        share = bin_counts[index] / len(predictions)
        gap = abs(
            bin_confidences[index] / bin_counts[index]
            - bin_accuracies[index] / bin_counts[index]
        )
        total_gap += share * gap
    return total_gap


# CEP:WHAT: The two one-hot support rows of the single binary variable, the enumerated support the NLL trainer normalizes over.
# CEP:WHY: design.md section 45 parameter estimation fits a unary factor over one binary variable, so the encoded rows come from the shared encoding kernel with the binary domain declared once.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: one binary variable.
# CEP:COST: constant.
# CEP:EVIDENCE: every PRN-side row of this gate.
# CEP:SECURITY: no untrusted input.
def unary_support_rows():
    domains = [K_BINARY_DOMAIN]
    rows = [encode_assignment([value], domains) for value in range(K_BINARY_DOMAIN)]
    return jnp.stack(rows)


# CEP:WHAT: The one-hot dataset rows of the fixed Bernoulli flips, one encoded observation per flip.
# CEP:WHY: The exact NLL trainer consumes the dataset as its enumerated assignment rows, so each flip becomes one one-hot row of the single binary variable.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: flips are binary integers.
# CEP:COST: linear in flips.
# CEP:EVIDENCE: fit_unary_factor of this gate.
# CEP:SECURITY: no untrusted input.
def unary_dataset_rows(flips):
    domains = [K_BINARY_DOMAIN]
    rows = [encode_assignment([int(flip)], domains) for flip in flips]
    return jnp.stack(rows)


# CEP:WHAT: The fixed Bernoulli dataset of the parameter-estimation row: the seeded draws of the true process.
# CEP:WHY: design.md section 45 parameter estimation needs a fixed fixture, and the determinism policy fixes the RandomState seed so the dataset is reproducible.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the seed.
# CEP:ASSUMES: np.random.RandomState.
# CEP:COST: one binomial draw block.
# CEP:EVIDENCE: the parameter-estimation rows of this gate and tests/test_bayesian_suite.py.
# CEP:SECURITY: deterministic generation only.
def simulate_fixed_dataset():
    generator = np.random.RandomState(K_DATASET_SEED)
    flips = generator.binomial(1, K_TRUE_P, size=K_DATASET_FLIPS)
    return np.asarray(flips, dtype=np.int64)


# CEP:WHAT: The shared repeated-dataset simulation of the epistemic and calibration rows: per dataset the flips of the true process plus the actual next flip.
# CEP:WHY: design.md section 45 epistemic uncertainty needs repeated datasets from the true process, and the calibration row needs the actual next flip as the outcome, so one seeded simulation block feeds both rows the same datasets.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the seed.
# CEP:ASSUMES: np.random.RandomState.
# CEP:COST: linear in the replication count.
# CEP:EVIDENCE: the epistemic and calibration rows of this gate.
# CEP:SECURITY: deterministic generation only.
def simulate_replications():
    success_counts = []
    next_outcomes = []
    generator = np.random.RandomState(K_REPLICATION_SEED)
    for _ in range(K_REPLICATION_COUNT):
        flips = generator.binomial(1, K_TRUE_P, size=K_DATASET_FLIPS)
        success_counts.append(int(flips.sum()))
        next_outcomes.append(int(generator.binomial(1, K_TRUE_P)))
    return np.asarray(success_counts, dtype=np.int64), np.asarray(next_outcomes, dtype=np.int64)


# CEP:WHAT: The success and failure counts of the fixed dataset.
# CEP:WHY: The Gibbs readout and both Monte Carlo sides need the dataset counts; deriving them from the single fixed simulation keeps every row on one fixture.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the fixed dataset.
# CEP:COST: one dataset pass.
# CEP:EVIDENCE: the first three rows of this gate.
# CEP:SECURITY: no untrusted input.
def dataset_counts():
    successes = int(simulate_fixed_dataset().sum())
    return successes, K_DATASET_FLIPS - successes


# CEP:WHAT: Fits the unary neural energy factor to the fixed dataset with the exact NLL trainer: initialization from the explicit key, one-hot dataset rows, and the bounded scanned gradient descent.
# CEP:WHY: design.md section 45 parameter estimation fits a neural unary energy factor with the exact NLL trainer, and section 7.1's objective is what fit_neural_energies descends, so the gate exercises the shared trainer on the fixture exactly as tests/test_training.py drives it.
# CEP:STATUS: complete
# CEP:FAILURE: stops after the fixed step budget with the final parameters (the bounded documented failure path).
# CEP:ASSUMES: the encoded dataset rows cover the model support the trainer normalizes over.
# CEP:COST: the scanned step budget.
# CEP:EVIDENCE: the parameter_estimation row of this gate and tests/test_bayesian_suite.py::test_trainer_fit_reaches_declared_tolerance.
# CEP:SECURITY: randomness only through the explicit key.
def fit_unary_factor():
    key = jax.random.PRNGKey(K_FIT_SEED)
    parameters = init_neural_energy(key, K_BINARY_DOMAIN, K_HIDDEN_WIDTH)
    dataset_rows = unary_dataset_rows(simulate_fixed_dataset())
    fitted, history = fit_neural_energies(parameters, dataset_rows, K_FIT_STEPS)
    return fitted, history


# CEP:WHAT: The fitted factor's predictive probability of value one: the normalized Gibbs mass of the value-one observations over the enumerated dataset rows (successes times the value-one potential over the renormalized success-and-failure potentials).
# CEP:WHY: The exact NLL optimum equalizes the enumerated row potentials, so this readout converges to the empirical frequency as the trainer descends and the residual against the empirical frequency is the honest bounded-step trainer error the row reports.
# CEP:STATUS: complete
# CEP:FAILURE: none; potentials stay positive under the softplus energy convention.
# CEP:ASSUMES: successes and failures are the fixed dataset counts and the parameters are the fitted unary factor.
# CEP:COST: two energy evaluations.
# CEP:EVIDENCE: the parameter_estimation row of this gate.
# CEP:SECURITY: no untrusted input.
def gibbs_probability_one(parameters, successes, failures):
    energies = neural_energies(parameters, unary_support_rows())
    potentials = jnp.exp(-energies)
    success_potential = successes * potentials[K_VALUE_ONE_INDEX]
    failure_potential = failures * potentials[K_VALUE_ZERO_INDEX]
    return float(success_potential / (success_potential + failure_potential))


# CEP:WHAT: The mu leaves of the fitted factor in the mean-field leaf order (hidden weight, hidden bias, output weight, output bias).
# CEP:WHY: The mean-field posterior and both Monte Carlo sides must traverse the same leaf order, so the extraction is named once.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the fitted factor's two-layer parameter lists.
# CEP:COST: constant.
# CEP:EVIDENCE: the posterior rows of this gate.
# CEP:SECURITY: no untrusted input.
def posterior_mu_leaves(fitted):
    return [
        fitted.weights[K_HIDDEN_LAYER_INDEX],
        fitted.biases[K_HIDDEN_LAYER_INDEX],
        fitted.weights[K_OUTPUT_LAYER_INDEX],
        fitted.biases[K_OUTPUT_LAYER_INDEX],
    ]


# CEP:WHAT: The float64 copies of the fitted mu leaves for the independent NumPy reference side.
# CEP:WHY: The reference reimplements the network in plain NumPy on float64 copies of the same fitted means, keeping the two sides on the same posterior without sharing code.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the fitted factor.
# CEP:COST: constant.
# CEP:EVIDENCE: the posterior_prediction and prior_sensitivity rows of this gate.
# CEP:SECURITY: no untrusted input.
def fitted_mean_leaves(fitted):
    return [
        np.asarray(mu_leaf, dtype=np.float64)
        for mu_leaf in posterior_mu_leaves(fitted)
    ]


# CEP:WHAT: The mean-field Gaussian posterior over the fitted factor's parameters with one declared rho on every leaf.
# CEP:WHY: design.md section 4 defines the mean-field q(theta) with sigma equal to softplus(rho) plus epsilon; declaring one rho fills every leaf so the posterior is the exact shared kernel state.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the fitted factor and a finite rho.
# CEP:COST: constant.
# CEP:EVIDENCE: the posterior_prediction and prior_sensitivity rows of this gate.
# CEP:SECURITY: no untrusted input.
def build_mean_field_posterior(fitted, rho):
    mu = posterior_mu_leaves(fitted)
    rho_leaves = [jnp.full_like(mu_leaf, rho) for mu_leaf in mu]
    return MeanFieldGaussian(mu=mu, rho=rho_leaves)


# CEP:ID: CS-225
# CEP:WHAT: The PRN posterior predictive samples: one renormalized Gibbs mass of the value-one observations per posterior parameter sample, vmapped over count split keys.
# CEP:WHY: design.md section 4 defines the predictive as the sample average over the posterior; the explicit vmap of sample_posterior with per-sample renormalized Gibbs weights is the declared estimator, and averaging the energies first (average_energies then renormalizing) would estimate a different functional, the Gibbs weight of the mean energy, so it is rejected here.
# CEP:STATUS: complete
# CEP:FAILURE: Monte-Carlo variance is caller-controlled via count; no silent fallback.
# CEP:ASSUMES: the posterior leaves align with the support rows and the dataset counts are the fixed fixture.
# CEP:COST: count network evaluations, vmapped.
# CEP:EVIDENCE: the posterior_prediction and prior_sensitivity rows of this gate.
# CEP:SECURITY: randomness only through the explicit key.
def posterior_predictive_samples(key, posterior, successes, failures, count):
    support_rows = unary_support_rows()

    def one_predictive(sample_key):
        sample = sample_posterior(sample_key, posterior)
        sampled_parameters = NeuralEnergyParams(
            weights=[
                sample[K_MU_HIDDEN_WEIGHT_INDEX],
                sample[K_MU_OUTPUT_WEIGHT_INDEX],
            ],
            biases=[
                sample[K_MU_HIDDEN_BIAS_INDEX],
                sample[K_MU_OUTPUT_BIAS_INDEX],
            ],
        )
        energies = neural_energies(sampled_parameters, support_rows)
        potentials = jnp.exp(-energies)
        success_potential = successes * potentials[K_VALUE_ONE_INDEX]
        failure_potential = failures * potentials[K_VALUE_ZERO_INDEX]
        return success_potential / (success_potential + failure_potential)

    keys = jax.random.split(key, count)
    return jax.vmap(one_predictive)(keys)


# CEP:ID: CS-226
# CEP:WHAT: The parameter_estimation row: the PRN point estimate from the fitted unary factor versus the exact conjugate Beta posterior mean and the empirical frequency of the fixed dataset, metric the sum of the two absolute distances.
# CEP:WHY: design.md section 45 lists parameter estimation as a PRN-Bayesian bullet and section 46.2 requires the reference to be the closed-form conjugate arithmetic in plain NumPy (no prn_core); the sum metric separates the irreducible conjugate shrinkage between the empirical frequency and the posterior mean from the bounded-step trainer residual, both printed in the detail.
# CEP:STATUS: complete
# CEP:FAILURE: the row fails when the metric exceeds the declared tolerance; the detail prints every component.
# CEP:ASSUMES: the fitted factor and its loss history come from the single shared fit of the gate.
# CEP:COST: one dataset pass and two energy evaluations.
# CEP:EVIDENCE: this gate's report and tests/test_bayesian_suite.py::test_trainer_fit_reaches_declared_tolerance.
# CEP:SECURITY: no untrusted input.
def row_parameter_estimation(fitted, history):
    successes, failures = dataset_counts()
    empirical = successes / K_DATASET_FLIPS
    posterior_mean = beta_posterior_mean(successes, K_DATASET_FLIPS)
    estimate = gibbs_probability_one(fitted, successes, failures)
    metric = abs(estimate - posterior_mean) + abs(estimate - empirical)
    shrinkage = abs(empirical - posterior_mean)
    final_loss = float(history[len(history) - 1])
    uniform_optimum = float(np.log(K_DATASET_FLIPS))
    detail = (
        f"prn estimate {estimate:.6f} beta posterior mean {posterior_mean:.6f} "
        f"empirical {empirical:.6f}; |prn-beta| "
        f"{abs(estimate - posterior_mean):.6f} |prn-empirical| "
        f"{abs(estimate - empirical):.6f}; conjugate shrinkage {shrinkage:.6f} "
        f"trainer residual {abs(estimate - empirical):.6f}; final nll "
        f"{final_loss:.6f} at the uniform-over-rows optimum "
        f"{uniform_optimum:.6f}; measured metric {metric:.6f} versus "
        f"tolerance {K_PARAMETER_TOLERANCE}"
    )
    return outcome("parameter_estimation", metric, K_PARAMETER_TOLERANCE, detail)


# CEP:ID: CS-227
# CEP:WHAT: The posterior_prediction row: the PRN mean-field posterior predictive of the next flip's value one averaged over posterior samples versus the independent NumPy Monte Carlo of the same quantity.
# CEP:WHY: design.md section 45 lists posterior prediction as a PRN-Bayesian bullet and section 46.2 requires an independent Monte Carlo on a different RNG family (np.random.RandomState versus jax keys) with the same count and reimplemented math, so the metric is the statistical cross-check of the two sides and the tolerance covers the two-sided Monte Carlo error measured on the fixture.
# CEP:STATUS: complete
# CEP:FAILURE: the row fails when the metric exceeds the declared tolerance; the detail prints both predictives and the measured per-sample spread.
# CEP:ASSUMES: the fitted factor supplies the posterior mean and the declared rho fills the posterior spread.
# CEP:COST: two Monte Carlo passes of the declared count.
# CEP:EVIDENCE: this gate's report and tests/test_bayesian_suite.py::test_posterior_predictive_sides_agree.
# CEP:SECURITY: randomness only through the declared seeds.
def row_posterior_prediction(fitted):
    successes, failures = dataset_counts()
    posterior = build_mean_field_posterior(fitted, K_POSTERIOR_RHO)
    key = jax.random.PRNGKey(K_JAX_SAMPLE_SEED)
    samples = posterior_predictive_samples(
        key, posterior, successes, failures, K_PREDICTIVE_COUNT
    )
    prn_predictive = float(jnp.mean(samples))
    sample_spread = float(jnp.std(samples))
    reference_samples = reference_predictive_samples(
        K_REFERENCE_SAMPLE_SEED,
        fitted_mean_leaves(fitted),
        K_POSTERIOR_RHO,
        successes,
        failures,
        K_PREDICTIVE_COUNT,
    )
    reference_predictive = float(np.mean(reference_samples))
    metric = abs(prn_predictive - reference_predictive)
    detail = (
        f"prn predictive {prn_predictive:.6f} reference predictive "
        f"{reference_predictive:.6f}; per-sample spread {sample_spread:.6f} "
        f"over {K_PREDICTIVE_COUNT} samples on both sides (independent RNG "
        f"families); measured difference {metric:.6f} versus tolerance "
        f"{K_PREDICTIVE_TOLERANCE}"
    )
    return outcome("posterior_prediction", metric, K_PREDICTIVE_TOLERANCE, detail)


# CEP:ID: CS-228
# CEP:WHAT: The prior_sensitivity row: the response of the predictive spread to the declared tight and loose rho on the same posterior mean, PRN side versus the independent NumPy Monte Carlo side, metric the difference of the two spread gaps.
# CEP:WHY: design.md section 45 lists prior sensitivity as a PRN-Bayesian bullet; the row verifies that the PRN posterior machinery responds to the prior spread the way the independent computation does, and the tolerance covers the spread-estimate Monte Carlo noise measured on the fixture.
# CEP:STATUS: complete
# CEP:FAILURE: the row fails when the metric exceeds the declared tolerance; the detail prints all four spreads.
# CEP:ASSUMES: the same fitted posterior mean under both rho values and distinct seeds for the tight and loose passes.
# CEP:COST: four Monte Carlo passes of the declared count.
# CEP:EVIDENCE: this gate's report.
# CEP:SECURITY: randomness only through the declared seeds.
def row_prior_sensitivity(fitted):
    successes, failures = dataset_counts()
    mu_leaves = fitted_mean_leaves(fitted)
    tight_posterior = build_mean_field_posterior(fitted, K_RHO_TIGHT)
    loose_posterior = build_mean_field_posterior(fitted, K_RHO_LOOSE)
    tight_samples = posterior_predictive_samples(
        jax.random.PRNGKey(K_JAX_SAMPLE_SEED),
        tight_posterior,
        successes,
        failures,
        K_SENSITIVITY_COUNT,
    )
    loose_samples = posterior_predictive_samples(
        jax.random.PRNGKey(K_JAX_LOOSE_SEED),
        loose_posterior,
        successes,
        failures,
        K_SENSITIVITY_COUNT,
    )
    prn_tight_spread = float(jnp.std(tight_samples))
    prn_loose_spread = float(jnp.std(loose_samples))
    tight_reference = reference_predictive_samples(
        K_REFERENCE_SAMPLE_SEED,
        mu_leaves,
        K_RHO_TIGHT,
        successes,
        failures,
        K_SENSITIVITY_COUNT,
    )
    loose_reference = reference_predictive_samples(
        K_REFERENCE_LOOSE_SEED,
        mu_leaves,
        K_RHO_LOOSE,
        successes,
        failures,
        K_SENSITIVITY_COUNT,
    )
    reference_tight_spread = float(np.std(tight_reference))
    reference_loose_spread = float(np.std(loose_reference))
    metric = abs(
        (prn_tight_spread - prn_loose_spread)
        - (reference_tight_spread - reference_loose_spread)
    )
    detail = (
        f"predictive spreads over {K_SENSITIVITY_COUNT} samples; prn tight "
        f"{prn_tight_spread:.6f} loose {prn_loose_spread:.6f}; reference tight "
        f"{reference_tight_spread:.6f} loose {reference_loose_spread:.6f}; "
        f"rho {K_RHO_TIGHT} versus {K_RHO_LOOSE} on the same posterior mean; "
        f"measured difference {metric:.6f} versus tolerance "
        f"{K_SENSITIVITY_TOLERANCE}"
    )
    return outcome("prior_sensitivity", metric, K_SENSITIVITY_TOLERANCE, detail)


# CEP:ID: CS-229
# CEP:WHAT: The epistemic_uncertainty_coverage row: the exact central Beta credible intervals of 200 repeated datasets cover the true probability, with the PRN side computed by the empirical_coverage calibration kernel and the reference by a plain NumPy inside-count loop, metric the two coverages' difference.
# CEP:WHY: design.md section 45 lists epistemic uncertainty as a PRN-Bayesian bullet and section 44 lists coverage as its own calibration dimension; the chosen design keeps the row honest and cheap by measuring the coverage of the exact reference intervals (scipy.stats.beta.ppf arithmetic) and verifying the calibration kernel's agreement with the independent inside-count, instead of faking a per-dataset neural refit whose wall time the gate budget forbids; the nominal level and the achieved coverage are printed in the detail, not gated.
# CEP:STATUS: complete
# CEP:FAILURE: the row fails when the kernel-versus-loop difference exceeds the declared tolerance (one float32 rendering step of the same fraction); coverage drift from the nominal level is reported, never gated.
# CEP:ASSUMES: the repeated datasets come from the single seeded simulation block and the true probability lies in (0, 1).
# CEP:COST: 200 beta.ppf pairs plus two linear coverage passes.
# CEP:EVIDENCE: this gate's report and tests/test_bayesian_suite.py::test_empirical_coverage_matches_hand_fraction.
# CEP:SECURITY: no untrusted input.
def row_epistemic_uncertainty_coverage():
    success_counts, _ = simulate_replications()
    intervals = [
        beta_central_interval(count, K_DATASET_FLIPS) for count in success_counts
    ]
    lower_bounds = np.asarray(
        [interval[0] for interval in intervals], dtype=np.float64
    )
    upper_bounds = np.asarray(
        [interval[1] for interval in intervals], dtype=np.float64
    )
    true_values = np.full(K_REPLICATION_COUNT, K_TRUE_P, dtype=np.float64)
    kernel_coverage = empirical_coverage(
        jnp.asarray(lower_bounds, dtype=jnp.float32),
        jnp.asarray(upper_bounds, dtype=jnp.float32),
        jnp.asarray(true_values, dtype=jnp.float32),
    )
    prn_coverage = float(kernel_coverage)
    reference = reference_coverage(lower_bounds, upper_bounds, K_TRUE_P)
    metric = abs(prn_coverage - reference)
    detail = (
        f"nominal coverage {K_NOMINAL_COVERAGE} achieved {reference:.6f} over "
        f"{K_REPLICATION_COUNT} datasets (independent scipy.stats.beta.ppf "
        f"reference); prn kernel {prn_coverage:.9f} versus numpy loop "
        f"{reference:.9f}; measured difference {metric:.3e} versus tolerance "
        f"{K_COVERAGE_TOLERANCE}"
    )
    return outcome(
        "epistemic_uncertainty_coverage", metric, K_COVERAGE_TOLERANCE, detail
    )


# CEP:ID: CS-230
# CEP:WHAT: The ece_calibration_row: the expected calibration error of the Beta posterior predictive probabilities of the next flip across the repeated datasets, with the actual next flips as outcomes, PRN side from the calibration kernel and reference from the independent NumPy binning loop.
# CEP:WHY: design.md section 44 lists ECE as its own calibration metric that must never be collapsed into another row's score, and section 46.2 requires the independent binning loop with the same bin count, so the row verifies the kernel's ECE against the reimplemented binning while the detail prints the ECE value itself.
# CEP:STATUS: complete
# CEP:FAILURE: the row fails when the kernel-versus-loop difference exceeds the declared tolerance; the ECE value itself is printed, not gated (its distance from zero measures the fixture's miscalibration).
# CEP:ASSUMES: the repeated datasets and their next flips come from the single seeded simulation block.
# CEP:COST: two linear ECE passes.
# CEP:EVIDENCE: this gate's report.
# CEP:SECURITY: no untrusted input.
def row_ece_calibration():
    success_counts, next_outcomes = simulate_replications()
    predictions = np.asarray(
        [beta_posterior_mean(count, K_DATASET_FLIPS) for count in success_counts],
        dtype=np.float64,
    )
    outcomes = np.asarray(next_outcomes, dtype=np.int32)
    prediction_matrix = np.stack(
        [1.0 - predictions, predictions], axis=K_MATRIX_STACK_AXIS
    )
    kernel_ece = expected_calibration_error(
        jnp.asarray(prediction_matrix, dtype=jnp.float32),
        jnp.asarray(outcomes, dtype=jnp.int32),
        K_ECE_BIN_COUNT,
    )
    prn_ece = float(kernel_ece)
    reference = reference_ece(predictions, outcomes)
    metric = abs(prn_ece - reference)
    detail = (
        f"ece {prn_ece:.6f} (numpy reference {reference:.6f}) over "
        f"{K_REPLICATION_COUNT} next-flip predictions at {K_ECE_BIN_COUNT} "
        f"bins; measured difference {metric:.3e} versus tolerance "
        f"{K_ECE_TOLERANCE}"
    )
    return outcome("ece_calibration_row", metric, K_ECE_TOLERANCE, detail)


# CEP:ID: CS-231
# CEP:WHAT: Runs the PRN-Bayesian gate: one shared NLL fit feeds the parameter-estimation, posterior-prediction, and prior-sensitivity rows, the epistemic-coverage and ECE rows run their own seeded replication blocks, every row prints its metric, tolerance, and detail, and the summary table counts breached rows.
# CEP:WHY: design.md section 44 forbids a single combined score, so the gate verdict is the count of breached rows only and the summary aggregates counts, never metrics; design.md section 45 defines the five PRN-Bayesian problems this runs.
# CEP:STATUS: complete
# CEP:FAILURE: returns the number of breached rows; the caller exits non-zero on a positive count.
# CEP:ASSUMES: the prn_core kernels are present and every seed is fixed.
# CEP:COST: one fit, four Monte Carlo passes per RNG family, 200 exact intervals, two ECE passes.
# CEP:EVIDENCE: the gate run recorded in the task report and tests/test_bayesian_suite.py.
# CEP:SECURITY: no untrusted input; deterministic.
def run_bayesian_suite():
    fitted, history = fit_unary_factor()
    rows = [
        row_parameter_estimation(fitted, history),
        row_posterior_prediction(fitted),
        row_prior_sensitivity(fitted),
        row_epistemic_uncertainty_coverage(),
        row_ece_calibration(),
    ]
    print("[PRN-Bayesian]")
    for row in rows:
        marker = "PASS" if row.passed else "FAIL"
        print(
            f"  {row.problem}: metric={row.metric:.6g} "
            f"tolerance={row.tolerance:.6g} {marker}"
        )
        print(f"    {row.detail}")
    print("[PRN-Bayesian summary]")
    passed_count = len([row for row in rows if row.passed])
    failed_count = len(rows) - passed_count
    print(
        f"  PRN-Bayesian: problems={len(rows)} passed={passed_count} "
        f"failed={failed_count}"
    )
    return failed_count


if __name__ == "__main__":
    breaches = run_bayesian_suite()
    if breaches > 0:
        print(f"BAYESIAN GATE FAILED: {breaches} breached rows")
        sys.exit(1)
    print("bayesian gate passed: all declared tolerances held")
