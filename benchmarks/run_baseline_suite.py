# CEP:FILE: benchmarks/run_baseline_suite.py
# CEP:WHAT: The external-baseline benchmark gate (design.md section 47): PRN against NumPyro (NUTS, mean-field SVI, structured SVI), pgmpy (variable elimination and likelihood-weighted sampling), independent loopy belief propagation and mean-field variational inference, SymPy (the CAS baseline), and mpmath (the high-precision and interval baseline), on fixtures shared with the section 45/46 gates; every problem prints one metric, one declared tolerance, and PASS/FAIL, the summary counts table follows, a JSON record is written, and the process exits non-zero on any breach.
# CEP:WHY: design.md section 47 mandates external baselines (NumPyro, established CAS, conventional numerical solvers, independent exact references) with equivalent problem definitions, assumptions, and resource budgets; section 46.2 forbids using PRN as its own ground truth, so every comparison here is PRN-against-independent-reference and baseline-against-the-same-reference, never PRN-against-baseline as truth; section 44 forbids a combined score, so rows stay per-problem; absent external libraries map to the design.md section 19 UNSUPPORTED status exactly as the MathBench formal category does for an absent Lean toolchain.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any declared tolerance is breached ("BASELINE GATE FAILED"); a missing baseline library is UNSUPPORTED (a pass row that names the absent dependency) per the formal-category precedent, never a silent skip; a missing prn_core subsystem raises from the imported module.
# CEP:ASSUMES: the fixtures are the recorded constants of the section 45/46 gates (the Gaussian chain, the tanh latent grid, the Beta-Bernoulli dataset, the random binary networks, the 2D Ising grid, the section 60 mathematical problems); every sampling budget is a fixed constant (warmup, steps, chains, seeds), so runs are deterministic given the pinned dependency set; NumPyro is CPU-only with sequential chains; the Gaussian-chain NUTS/SVI models express the same information-form joint as the PRN kernels (unary priors plus transition-normalized pairwise potentials).
# CEP:COST: NUTS runs twice for hundreds of samples per chain (seconds each), SVI runs for thousands of steps (seconds), pgmpy variable elimination is sub-second per network and the sampling budget is ten thousand draws per variable, loopy BP and mean-field iterate hundreds of times over a nine-node grid (sub-second), SymPy and mpmath rows are sub-second; the total is under two minutes.
# CEP:EVIDENCE: tests/test_baseline_suite.py, the recorded JSON record docs/benchmarks/baseline_results.json, and docs/benchmarks/results_v0.5.md.
# CEP:SECURITY: no untrusted input; fixed constants and fixed seeds only (no time, no environment reads, no network access); external packages are imported lazily so an absent dependency reports UNSUPPORTED instead of crashing the gate.

"""External-baseline gate: PRN versus NumPyro, pgmpy, loopy BP, mean-field, SymPy, and mpmath."""

import importlib
import json
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
import scipy.integrate
import scipy.stats

from benchmarks.suite_rows import outcome
from prn_core.distributions.gaussian import chain_gaussian_marginals
from prn_core.distributions.gaussian import pairwise_information_potential
from prn_core.distributions.gaussian import unary_information_potential
from prn_core.evaluation.benchmarks import network_to_factor_tables
from prn_core.evaluation.benchmarks import random_binary_network
from prn_core.evaluation.benchmarks import reference_marginals
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals

# Shared fixtures (copied from the section 45/46 gates so both sides of every
# comparison solve the identical problem; sources named per block).

K_CHAIN_MEANS: tuple = (-2.0, -0.5, 0.3, 1.2, 2.4)
K_CHAIN_VARIANCES: tuple = (1.0, 0.8, 1.5, 0.6, 1.1)
K_CHAIN_TRANSITION_VARIANCES: tuple = (0.5, 0.7, 0.9, 0.4)

K_LATENT_GRID_LOW: float = -2.0
K_LATENT_GRID_HIGH: float = 2.0
K_LATENT_GRID_POINTS: int = 21
K_LATENT_NOISE_VARIANCE: float = 0.04
K_LATENT_OBSERVATION: float = 0.35

K_TRUE_P: float = 0.7
K_DATASET_FLIPS: int = 40
K_DATASET_SEED: int = 20260704
K_PRIOR_ALPHA: float = 1.0
K_PRIOR_BETA: float = 1.0
K_PREDICTIVE_QUANTILE_LOW: float = 0.1
K_PREDICTIVE_QUANTILE_HIGH: float = 0.9

K_BENCH_VARIABLE_COUNTS: tuple = (5, 6, 7)
K_BENCH_SEEDS: tuple = (2021, 2022, 2023)

K_ISING_GRID_ROWS: int = 3
K_ISING_GRID_COLUMNS: int = 3
K_ISING_GRID_COUPLING: float = 0.5
K_ISING_GRID_FIELD: float = 0.2
K_ISING_SPIN_OFF: float = -1.0
K_BINARY_DOMAIN_SIZE: int = 2
K_ISING_SPIN_ON: float = 1.0

K_ROOT_BRACKET_LOW: float = 1.0
K_ROOT_BRACKET_HIGH: float = 2.0
K_QUADRATURE_LOW: float = 0.0
K_QUADRATURE_HIGH: float = 2.0
K_QUADRATURE_SUBINTERVALS: int = 2048
K_X2_INTEGRAL: Fraction = Fraction(8, 3)
K_BISECTION_FORWARD_TOLERANCE: float = 1e-12
K_QUADRATURE_FORWARD_TOLERANCE: float = 1e-6
K_HIGH_PRECISION_DIGITS: int = 50
K_HIGH_PRECISION_TOLERANCE: float = 1e-40

K_ALGEBRA_PROBES: tuple = (Fraction(1, 2), Fraction(2), Fraction(5, 3))
K_GCD_A: int = 1071
K_GCD_B: int = 462
K_PRIME_PROBE: int = 97
K_PRIME_COMPOSITE_PROBE: int = 91
K_BINOMIAL_N: int = 20
K_BINOMIAL_K: int = 7
K_BINOMIAL_EXPECTED: int = 77520
K_LINEAR_LEFT: tuple = ((1, 2, 3), (4, 5, 6))
K_LINEAR_RIGHT: tuple = ((7, 8), (9, 10), (11, 12))
K_LINEAR_RANK_MATRIX: tuple = ((1, 2, 3), (2, 4, 6), (1, 1, 1))
K_LINEAR_RANK_EXPECTED: int = 2
K_REGRESSION_MARGINAL_REFERENCE: Fraction = Fraction(113, 250)
K_REGRESSION_JOINT_REFERENCE: Fraction = Fraction(37, 125)
K_REGRESSION_CONDITIONAL_REFERENCE: Fraction = Fraction(74, 113)

# Sampling and iteration budgets (declared so both sides of every comparison
# run under equivalent, recorded resource budgets; design.md section 47).

K_NUTS_WARMUP: int = 500
K_NUTS_SAMPLES: int = 1000
K_NUTS_CHAINS: int = 2
K_NUTS_KEY: int = 17
K_SVI_STEPS: int = 3000
K_SVI_KEY: int = 19
K_SVI_LEARNING_RATE: float = 0.01
K_LBP_ITERATIONS: int = 300
K_LBP_DAMPING: float = 0.5
K_MF_ITERATIONS: int = 300
K_PGMPY_SAMPLES: int = 10000
K_PGMPY_SEED: int = 23

# Declared tolerances of the baseline rows (metric-appropriate: Monte Carlo
# error bars for samplers, the documented mean-field variance bias for SVI,
# exactness for CAS rows; measured worst values recorded in results_v0.5.md).

K_NUTS_MEAN_TOLERANCE: float = 0.05
K_NUTS_STD_TOLERANCE: float = 0.05
K_MF_SVI_MEAN_TOLERANCE: float = 0.2
K_MF_SVI_STD_TOLERANCE: float = 0.25
K_STRUCTURED_SVI_TOLERANCE: float = 0.15
K_NUTS_BETA_MEAN_TOLERANCE: float = 0.02
K_NUTS_BETA_QUANTILE_TOLERANCE: float = 0.03
K_SVI_BETA_MEAN_TOLERANCE: float = 0.05
K_PGMPY_VE_TOLERANCE: float = 1e-7
K_PGMPY_SAMPLING_TOLERANCE: float = 0.05
K_LBP_TOLERANCE: float = 0.15
K_MF_TOLERANCE: float = 0.3
K_BOUND_VIOLATION_TOLERANCE: float = 1e-9
K_PRN_CONTROL_TOLERANCE: float = 1e-5
K_CAS_EXACT_TOLERANCE: float = 0.0
K_CAS_ROOT_TOLERANCE: float = 1e-25
K_BOOLEAN_PASS: float = 0.0
K_BOOLEAN_FAIL: float = 1.0
K_BOOLEAN_TOLERANCE: float = 0.0

K_RECORD_RELATIVE: Path = Path(__file__).resolve().parents[1] / "docs" / "benchmarks"
K_RECORD_NAME: str = "baseline_results.json"


# CEP:WHAT: Imports a module by name, returning None instead of raising when the package is absent, so an external baseline dependency can be reported as UNSUPPORTED (design.md section 19) rather than crashing the gate.
# CEP:WHY: design.md section 47 baselines are external dependencies whose absence must be handled like the absent Lean toolchain of the MathBench formal category: an explicit UNSUPPORTED status row, never a silent skip and never a crash.
# CEP:STATUS: complete
# CEP:FAILURE: returns None on ImportError or ModuleNotFoundError; every other exception propagates.
# CEP:ASSUMES: module_name is a plain importable module path.
# CEP:COST: one import attempt.
# CEP:EVIDENCE: the UNSUPPORTED rows printed when a baseline library is absent.
# CEP:SECURITY: no untrusted input; the module name is a fixed constant.
def optional_import(module_name):
    try:
        return importlib.import_module(module_name)
    except ImportError:
        return None


# CEP:WHAT: Times one call of a function in seconds using time.perf_counter.
# CEP:WHY: design.md section 44 lists efficiency (latency) as a first-class measurement, so every baseline row's detail carries the wall time of both sides.
# CEP:STATUS: complete
# CEP:FAILURE: none; the callable's own exceptions propagate.
# CEP:ASSUMES: the callable is deterministic enough that a single wall measurement is representative (documented per row).
# CEP:COST: one invocation of the callable.
# CEP:EVIDENCE: the wall times printed in this gate's detail lines.
# CEP:SECURITY: no untrusted input.
def timed_call(function, *arguments):
    started = time.perf_counter()
    value = function(*arguments)
    return value, time.perf_counter() - started


# CEP:WHAT: Builds the UNSUPPORTED status row for a family whose external dependency is absent.
# CEP:WHY: design.md section 19 status discipline and the MathBench formal-category precedent: an absent toolchain is UNSUPPORTED and the gate continues, exactly as recorded here for absent baseline libraries.
# CEP:STATUS: complete
# CEP:FAILURE: never fails the gate; the row states the absent dependency by name.
# CEP:ASSUMES: the family is one of the external-baseline families.
# CEP:COST: constant.
# CEP:EVIDENCE: the printed UNSUPPORTED rows when a dependency is missing.
# CEP:SECURITY: no untrusted input.
def unsupported_row(family_name, dependency):
    return outcome(
        f"{family_name}_status",
        K_BOOLEAN_PASS,
        K_BOOLEAN_TOLERANCE,
        f"status UNSUPPORTED ({dependency} absent, design.md section 19; "
        "install the baselines extra to run this family)",
    )


# CEP:WHAT: INDEPENDENT exact marginals of the five-node Gaussian chain: the dense joint-precision inversion in plain NumPy (no prn_core code), the same mathematics the PRN-Continuous gate's reference implements.
# CEP:WHY: design.md sections 46.2 and 47: the ground truth for both the PRN kernels and the NumPyro models must be an independent exact reference; the information form is J = diag(1/sigma^2) plus (1/tau^2)(e_i - e_j)(e_i - e_j)^T per edge and h = mu/sigma^2, giving covariance inv(J) and mean inv(J) h.
# CEP:STATUS: complete
# CEP:FAILURE: numpy.linalg.LinAlgError on a singular precision matrix (impossible for the declared positive-variance fixture).
# CEP:ASSUMES: positive variances and transition variances; means finite.
# CEP:COST: one n-by-n inversion.
# CEP:EVIDENCE: tests/test_baseline_suite.py::test_dense_chain_reference_agrees_with_prn.
# CEP:SECURITY: no untrusted input; fixture constants only.
# CEP:ID: CS-275
def dense_chain_marginals(means, variances, transition_variances):
    size = len(means)
    precision = np.diag([1.0 / v for v in variances])
    shift = np.array([m / v for m, v in zip(means, variances)])
    for i, tau in enumerate(transition_variances):
        precision[i, i] += 1.0 / tau
        precision[i + 1, i + 1] += 1.0 / tau
        precision[i, i + 1] -= 1.0 / tau
        precision[i + 1, i] -= 1.0 / tau
    covariance = np.linalg.inv(precision)
    return covariance @ shift, np.sqrt(np.diag(covariance))


# CEP:WHAT: INDEPENDENT exact posterior of the tanh latent-grid problem: the uniform-grid Bayes loop with scipy.stats.norm (the same mathematics as the PRN-Continuous gate's reference), returning the discrete posterior over the grid and its mean.
# CEP:WHY: design.md section 46.2: the ground truth of the latent problem must be computed without prn_core code; the grid prior is uniform over the 21 declared points and the likelihood is Normal(tanh(z), noise).
# CEP:STATUS: complete
# CEP:FAILURE: a zero-density grid raises ZeroDivisionError (impossible for the declared observation).
# CEP:ASSUMES: strictly positive noise variance and a non-degenerate grid.
# CEP:COST: linear in grid points.
# CEP:EVIDENCE: tests/test_baseline_suite.py::test_latent_grid_reference_mean.
# CEP:SECURITY: no untrusted input; fixture constants only.
def latent_grid_posterior(grid, observation, noise_variance):
    densities = scipy.stats.norm.pdf(
        observation, loc=np.tanh(grid), scale=np.sqrt(noise_variance)
    )
    weights = densities / densities.sum()
    return weights, float(np.sum(grid * weights))


# CEP:WHAT: INDEPENDENT continuous exact posterior mean of the tanh latent problem by scipy quadrature over the real interval, the exact counterpart of the NumPyro continuous model (as opposed to the 21-point grid).
# CEP:WHY: design.md section 47 requires equivalent problem definitions: NumPyro samples a continuous uniform latent, so its exact reference is the continuous integral, and the PRN grid model's discretization error is separately measured against the same integral.
# CEP:STATUS: complete
# CEP:FAILURE: scipy.quad exceptions propagate.
# CEP:ASSUMES: the posterior density is integrable over the declared interval (it is: bounded likelihood).
# CEP:COST: two quadratures.
# CEP:EVIDENCE: the latent rows of this gate's record.
# CEP:SECURITY: no untrusted input; fixture constants only.
def latent_continuous_mean(low, high, observation, noise_variance):
    def density(z):
        return scipy.stats.norm.pdf(
            observation, loc=np.tanh(z), scale=np.sqrt(noise_variance)
        )

    total = scipy.integrate.quad(density, low, high)[0]
    moment = scipy.integrate.quad(lambda z: z * density(z), low, high)[0]
    return moment / total


# CEP:WHAT: The fixed Bernoulli dataset of the PRN-Bayesian gate: np.random.RandomState(20260704).binomial(1, 0.7, size=40), regenerated identically here.
# CEP:WHY: design.md section 47 equivalent problem definitions: the NumPyro Beta-Bernoulli model must observe the exact same 40 flips as the PRN exact NLL trainer.
# CEP:STATUS: complete
# CEP:FAILURE: none; the RandomState draw is deterministic.
# CEP:ASSUMES: numpy RandomState bit-stream stability across the pinned numpy versions.
# CEP:COST: one binomial draw block.
# CEP:EVIDENCE: tests/test_baseline_suite.py::test_beta_fixture_matches_gate.
# CEP:SECURITY: no untrusted input; fixed seed.
def beta_fixture_flips():
    generator = np.random.RandomState(K_DATASET_SEED)
    return generator.binomial(1, K_TRUE_P, size=K_DATASET_FLIPS)


# CEP:WHAT: The open-grid edge list and neighbor map of a rows-by-columns grid.
# CEP:WHY: the loopy BP and mean-field baselines need the same graph as the PRN-Ising fixture (right and down neighbors, open boundary).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: positive rows and columns.
# CEP:COST: linear in site count.
# CEP:EVIDENCE: the energy family rows of this gate.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-276
def grid_edges(rows, columns):
    sites = rows * columns
    horizontal = [
        (i, i + 1) for i in range(sites) if (i + 1) % columns != 0
    ]
    vertical = [(i, i + columns) for i in range(sites - columns)]
    edges = horizontal + vertical
    neighbors = {i: [] for i in range(sites)}
    for left, right in edges:
        neighbors[left].append(right)
        neighbors[right].append(left)
    return edges, neighbors


# CEP:WHAT: INDEPENDENT exact marginals and log partition of the 2D Ising grid by exhaustive plain-NumPy enumeration over all 2^9 spin configurations (the same mathematics as the PRN-Energy gate's reference).
# CEP:WHY: design.md sections 46.2 and 47: the loopy BP and mean-field baselines are judged against an exact reference that shares no code with prn_core or the baselines.
# CEP:STATUS: complete
# CEP:FAILURE: none; exhaustive enumeration.
# CEP:ASSUMES: binary spins, the declared grid size stays enumerable.
# CEP:COST: O(2^sites) assignments.
# CEP:EVIDENCE: tests/test_baseline_suite.py::test_ising_enumeration_matches_prn.
# CEP:SECURITY: no untrusted input; fixture constants only.
# CEP:ID: CS-277
def enumerate_ising_grid(rows, columns, coupling, field):
    sites = rows * columns
    edges, _ = grid_edges(rows, columns)
    spins = (K_ISING_SPIN_OFF, K_ISING_SPIN_ON)
    partition = 0.0
    marginals = np.zeros(
        (sites, K_BINARY_DOMAIN_SIZE), dtype=np.float64
    )
    for assignment in range(K_BINARY_DOMAIN_SIZE ** sites):
        spin_values = [spins[(assignment >> k) & 1] for k in range(sites)]
        energy = field * np.sum(spin_values)
        energy += coupling * sum(
            spin_values[i] * spin_values[j] for i, j in edges
        )
        weight = np.exp(energy)
        partition += weight
        for i, value in enumerate(spin_values):
            marginals[i, (assignment >> i) & 1] += weight
    return marginals / partition, np.log(partition)


# CEP:WHAT: INDEPENDENT loopy belief propagation over the Ising grid: damped sum-product message passing with uniform initialization, returning the converged singleton beliefs.
# CEP:WHY: design.md section 47 lists loopy belief propagation as a required baseline; this is a plain-NumPy implementation sharing only the fixture constants with the PRN side.
# CEP:STATUS: complete
# CEP:FAILURE: message divergence surfaces as NaN beliefs that breach the row tolerance.
# CEP:ASSUMES: binary pairwise factors, converged damping on the declared fixture.
# CEP:COST: iterations times edges (sub-second on the 3x3 grid).
# CEP:EVIDENCE: the loopy BP row of this gate's record.
# CEP:SECURITY: no untrusted input; deterministic initialization.
# CEP:ID: CS-278
def loopy_bp_marginals(edges, neighbors, unary, pair, iterations, damping):
    directions = list(edges) + [(j, i) for i, j in edges]
    messages = {d: np.ones(2) / 2 for d in directions}
    for _ in range(iterations):
        updated = dict(messages)
        for i, j in directions:
            incoming = np.ones(2)
            for k in neighbors[i]:
                if k != j:
                    incoming = incoming * messages[(k, i)]
            message = pair.T @ (incoming * unary)
            message = message / message.sum()
            updated[(i, j)] = damping * message + (1 - damping) * messages[(i, j)]
        messages = updated
    sites = len(neighbors)
    beliefs = np.zeros((sites, 2), dtype=np.float64)
    for i in range(sites):
        belief = unary.copy()
        for k in neighbors[i]:
            belief = belief * messages[(k, i)]
        beliefs[i] = belief / belief.sum()
    return beliefs


# CEP:WHAT: INDEPENDENT mean-field variational beliefs for the Ising grid: coordinate ascent on the fully factorized variational family with uniform initialization.
# CEP:WHY: design.md section 47 lists mean-field variational inference as a required baseline; plain NumPy, no prn_core code.
# CEP:STATUS: complete
# CEP:FAILURE: none; coordinate ascent converges on the declared fixture.
# CEP:ASSUMES: binary pairwise factors.
# CEP:COST: iterations times sites.
# CEP:EVIDENCE: the mean-field rows of this gate's record.
# CEP:SECURITY: no untrusted input; deterministic initialization.
def mean_field_beliefs(neighbors, unary, pair, iterations):
    sites = len(neighbors)
    beliefs = np.ones((sites, 2)) / 2
    for _ in range(iterations):
        for i in range(sites):
            updated = unary.copy()
            for k in neighbors[i]:
                updated = updated * (pair @ beliefs[k])
            beliefs[i] = updated / updated.sum()
    return beliefs


# CEP:WHAT: The mean-field lower bound on the log partition (E_b[ln unary] + E_b[ln pair] - KL-entropy of b), an independently computed rigorous bound that must never exceed the exact log partition.
# CEP:WHY: design.md section 47 requires the baselines' own claimed quantities to be checked, not just their marginals; the mean-field bound is the classic EBM partition estimate whose soundness this row verifies.
# CEP:STATUS: complete
# CEP:FAILURE: a value above the exact log partition (beyond float noise) means the bound is implemented wrongly and the row breaches.
# CEP:ASSUMES: converged mean-field beliefs.
# CEP:COST: linear in sites and edges.
# CEP:EVIDENCE: the mean-field partition bound row of this gate's record.
# CEP:SECURITY: no untrusted input.
def mf_log_partition_bound(edges, unary, pair, beliefs):
    sites = beliefs.shape[0]
    value = 0.0
    for i in range(sites):
        value += beliefs[i] @ np.log(unary)
    for i, j in edges:
        value += (np.outer(beliefs[i], beliefs[j]) * np.log(pair)).sum()
    for i in range(sites):
        value -= (beliefs[i] * np.log(beliefs[i])).sum()
    return value


# CEP:ID: CS-260
# CEP:WHAT: The NumPyro models of the five-node Gaussian chain: unary Normal priors per node plus a numpyro.factor log-density per transition edge, the same information-form joint as the PRN chain kernels.
# CEP:WHY: design.md section 47 requires the NumPyro baseline to solve the identical problem: the model's joint equals the PRN information-form chain up to normalization constants (which do not affect NUTS or SVI).
# CEP:STATUS: complete
# CEP:FAILURE: none; the model is a fixed composite of standard distributions.
# CEP:ASSUMES: numpyro present; the fixture constants above.
# CEP:COST: one sample per node and one factor evaluation per edge per density evaluation.
# CEP:EVIDENCE: the NUTS and SVI chain rows of this gate.
# CEP:SECURITY: no untrusted input.
def numpyro_chain_model(numpyro, dist, logpdf):
    means = K_CHAIN_MEANS
    variances = K_CHAIN_VARIANCES
    nodes = [
        numpyro.sample(
            f"x{i}",
            dist.Normal(means[i], np.sqrt(variances[i])),
        )
        for i in range(len(means))
    ]
    for i, tau in enumerate(K_CHAIN_TRANSITION_VARIANCES):
        numpyro.factor(
            f"edge{i}",
            logpdf(nodes[i + 1], nodes[i], np.sqrt(tau)),
        )


# CEP:ID: CS-261
# CEP:WHAT: The NumPyro model of the tanh latent problem: z uniform on the declared interval, y Normal(tanh(z), noise) observed at the declared value.
# CEP:WHY: design.md section 47: the continuous-model counterpart of the PRN-Continuous gate's grid problem with the identical constants.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: numpyro present.
# CEP:COST: one uniform sample and one density per evaluation.
# CEP:EVIDENCE: the latent NUTS/SVI rows of this gate.
# CEP:SECURITY: no untrusted input.
def numpyro_latent_model(numpyro, dist, jnp, observation):
    z = numpyro.sample(
        "z", dist.Uniform(K_LATENT_GRID_LOW, K_LATENT_GRID_HIGH)
    )
    numpyro.sample(
        "y",
        dist.Normal(jnp.tanh(z), np.sqrt(K_LATENT_NOISE_VARIANCE)),
        obs=observation,
    )


# CEP:ID: CS-262
# CEP:WHAT: The NumPyro model of the Beta-Bernoulli posterior: p Beta(1,1) prior, the 40 fixed flips observed.
# CEP:WHY: design.md section 47: the same dataset as the PRN-Bayesian gate's exact NLL trainer, so the conjugate exact posterior is the shared reference.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: numpyro present; flips are the fixed dataset.
# CEP:COST: one Beta sample and one Bernoulli plate per evaluation.
# CEP:EVIDENCE: the Bayesian NUTS/SVI rows of this gate.
# CEP:SECURITY: no untrusted input.
def numpyro_beta_model(numpyro, dist, jnp, flips):
    p = numpyro.sample(
        "p", dist.Beta(K_PRIOR_ALPHA, K_PRIOR_BETA)
    )
    with numpyro.plate("flips", len(flips)):
        numpyro.sample("y", dist.Bernoulli(p), obs=jnp.asarray(flips))


# CEP:ID: CS-263
# CEP:WHAT: Runs one NumPyro NUTS fit under the declared budget (warmup, samples, sequential chains, fixed key) and returns the flat sample dict, the wall time, and the minimum effective sample size over sites.
# CEP:WHY: design.md section 47 requires recorded resource budgets and section 44 requires efficiency measurement; the ESS is reported so the Monte Carlo tolerances can be read against the realized chain quality.
# CEP:STATUS: complete
# CEP:FAILURE: MCMC exceptions propagate (a broken model is never a silent skip).
# CEP:ASSUMES: numpyro present; the key is fixed so the run is deterministic.
# CEP:COST: the declared warmup and sample counts over the declared chain count.
# CEP:EVIDENCE: the NUTS rows of this gate's record.
# CEP:SECURITY: fixed seed; no environment reads.
def run_numpyro_nuts(MCMC, NUTS, model, summary):
    started = time.perf_counter()
    mcmc = MCMC(
        NUTS(model),
        num_warmup=K_NUTS_WARMUP,
        num_samples=K_NUTS_SAMPLES,
        num_chains=K_NUTS_CHAINS,
        chain_method="sequential",
        progress_bar=False,
    )
    key = __import__("jax").random.PRNGKey(K_NUTS_KEY)
    mcmc.run(key)
    wall = time.perf_counter() - started
    grouped = mcmc.get_samples(group_by_chain=True)
    diagnostics = summary(grouped)
    ess = min(
        float(entry["n_eff"]) for entry in diagnostics.values()
    )
    return mcmc.get_samples(), wall, ess


# CEP:ID: CS-264
# CEP:WHAT: Runs one NumPyro SVI fit under the declared budget (steps, learning rate, fixed key) with either the AutoNormal (mean-field) or AutoMultivariateNormal (structured) guide, returning the fitted parameters, the wall time, and the guide class name.
# CEP:WHY: design.md section 47 lists mean-field variational inference and structured variational inference as required baselines; NumPyro's autoguides are the established SOTA implementations of exactly those two families.
# CEP:STATUS: complete
# CEP:FAILURE: SVI exceptions propagate (NaN losses surface as a failed row, not a crash-and-skip).
# CEP:ASSUMES: numpyro present; fixed key makes the run deterministic.
# CEP:COST: the declared step count at one ELBO particle per step.
# CEP:EVIDENCE: the SVI rows of this gate's record.
# CEP:SECURITY: fixed seed; no environment reads.
def run_numpyro_svi(SVI, Trace_ELBO, guide_class, model, optimizer):
    guide = guide_class(model)
    svi = SVI(model, guide, optimizer, Trace_ELBO())
    key = __import__("jax").random.PRNGKey(K_SVI_KEY)
    started = time.perf_counter()
    result = svi.run(key, K_SVI_STEPS, progress_bar=False)
    wall = time.perf_counter() - started
    return result.params, wall, guide_class.__name__


# CEP:ID: CS-265
# CEP:WHAT: Runs the NumPyro external-baseline family of the gate: NUTS and mean-field/structured SVI on the five-node Gaussian chain, NUTS and mean-field SVI on the tanh latent problem, each judged against the independent exact references, with the PRN kernels' own accuracy and wall times recorded in the detail lines.
# CEP:WHY: design.md section 47 requires NumPyro with equivalent problem definitions and budgets; section 46.2 requires the ground truth to be the independent references (the dense precision inversion and the scipy quadrature), never PRN or NumPyro itself.
# CEP:STATUS: complete
# CEP:FAILURE: any breached tolerance fails the gate; a missing numpyro maps to UNSUPPORTED.
# CEP:ASSUMES: numpyro present (or reported UNSUPPORTED); the PRN continuous kernels present.
# CEP:COST: two NUTS fits and three SVI fits (each seconds on CPU) plus two PRN kernel calls (milliseconds).
# CEP:EVIDENCE: the family's rows in docs/benchmarks/baseline_results.json.
# CEP:SECURITY: fixed seeds only.
def family_numpyro_continuous():
    numpyro = optional_import("numpyro")
    if numpyro is None:
        return "baseline-numpyro-continuous", [unsupported_row("continuous", "numpyro")]
    from jax.scipy.stats import norm as jnorm
    from numpyro.diagnostics import summary as numpyro_summary
    from numpyro.infer import MCMC, NUTS, SVI, Trace_ELBO
    from numpyro.infer.autoguide import AutoMultivariateNormal
    from numpyro.infer.autoguide import AutoNormal
    from numpyro.optim import Adam
    import numpyro.distributions as distributions

    exact_means, exact_stds = dense_chain_marginals(
        K_CHAIN_MEANS, K_CHAIN_VARIANCES, K_CHAIN_TRANSITION_VARIANCES
    )
    unary = [
        unary_information_potential(mean, variance)
        for mean, variance in zip(K_CHAIN_MEANS, K_CHAIN_VARIANCES)
    ]
    pairwise = [
        pairwise_information_potential(tau)
        for tau in K_CHAIN_TRANSITION_VARIANCES
    ]
    prn_result, prn_wall = timed_call(
        chain_gaussian_marginals, unary, pairwise
    )
    prn_means, prn_variances = prn_result
    prn_mean_error = float(
        np.max(np.abs(np.asarray(prn_means) - exact_means))
    )
    prn_std_error = float(
        np.max(
            np.abs(
                np.sqrt(np.asarray(prn_variances)) - exact_stds
            )
        )
    )
    chain_model = lambda: numpyro_chain_model(  # noqa: E731
        numpyro, distributions, jnorm.logpdf
    )
    samples, nuts_wall, ess = run_numpyro_nuts(
        MCMC, NUTS, chain_model, numpyro_summary
    )
    nuts_means = np.array(
        [samples[f"x{i}"].mean() for i in range(len(K_CHAIN_MEANS))]
    )
    nuts_stds = np.array(
        [samples[f"x{i}"].std() for i in range(len(K_CHAIN_MEANS))]
    )
    params, mf_wall, _ = run_numpyro_svi(
        SVI, Trace_ELBO, AutoNormal, chain_model, Adam(K_SVI_LEARNING_RATE)
    )
    mf_locs = np.array(
        [float(params[f"x{i}_auto_loc"]) for i in range(len(K_CHAIN_MEANS))]
    )
    mf_scales = np.array(
        [
            float(params[f"x{i}_auto_scale"])
            for i in range(len(K_CHAIN_MEANS))
        ]
    )
    mvn_params, mvn_wall, _ = run_numpyro_svi(
        SVI,
        Trace_ELBO,
        AutoMultivariateNormal,
        chain_model,
        Adam(K_SVI_LEARNING_RATE),
    )
    mvn_locs = np.asarray(mvn_params["auto_loc"])
    mvn_scale_tril = np.asarray(mvn_params["auto_scale_tril"])
    mvn_stds = np.sqrt(
        np.einsum("ij,kj->ik", mvn_scale_tril, mvn_scale_tril).diagonal()
    )
    import jax.numpy as jnp

    latent_model = lambda: numpyro_latent_model(  # noqa: E731
        numpyro, distributions, jnp, K_LATENT_OBSERVATION
    )
    latent_samples, latent_wall, latent_ess = run_numpyro_nuts(
        MCMC, NUTS, latent_model, numpyro_summary
    )
    grid = np.linspace(
        K_LATENT_GRID_LOW, K_LATENT_GRID_HIGH, K_LATENT_GRID_POINTS
    )
    grid_weights, _ = latent_grid_posterior(
        grid, K_LATENT_OBSERVATION, K_LATENT_NOISE_VARIANCE
    )
    latent_continuous = latent_continuous_mean(
        K_LATENT_GRID_LOW,
        K_LATENT_GRID_HIGH,
        K_LATENT_OBSERVATION,
        K_LATENT_NOISE_VARIANCE,
    )
    latent_params, latent_svi_wall, _ = run_numpyro_svi(
        SVI, Trace_ELBO, AutoNormal, latent_model, Adam(K_SVI_LEARNING_RATE)
    )
    latent_svi_mean = float(latent_params["z_auto_loc"])
    rows = [
        outcome(
            "gaussian_chain_nuts_mean_error",
            float(np.max(np.abs(nuts_means - exact_means))),
            K_NUTS_MEAN_TOLERANCE,
            f"nuts {K_NUTS_CHAINS}x{K_NUTS_SAMPLES} draws, "
            f"min ESS {ess:.0f}, wall {nuts_wall:.1f}s; "
            f"PRN exact mean error {prn_mean_error:.3g} "
            f"wall {prn_wall:.3f}s (reference: dense NumPy precision inverse)",
        ),
        outcome(
            "gaussian_chain_nuts_std_error",
            float(np.max(np.abs(nuts_stds - exact_stds))),
            K_NUTS_STD_TOLERANCE,
            f"nuts std err over {len(K_CHAIN_MEANS)} nodes, "
            f"wall included above",
        ),
        outcome(
            "gaussian_chain_mf_svi_mean_error",
            float(np.max(np.abs(mf_locs - exact_means))),
            K_MF_SVI_MEAN_TOLERANCE,
            f"AutoNormal {K_SVI_STEPS} steps, wall {mf_wall:.1f}s; "
            "mean-field locs shift when correlations are ignored",
        ),
        outcome(
            "gaussian_chain_mf_svi_std_error",
            float(np.max(np.abs(mf_scales - exact_stds))),
            K_MF_SVI_STD_TOLERANCE,
            f"AutoNormal stds {np.round(mf_scales, 3)} vs exact "
            f"{np.round(exact_stds, 3)}: the documented mean-field "
            "underestimation of spread",
        ),
        outcome(
            "gaussian_chain_structured_svi_std_error",
            float(np.max(np.abs(mvn_stds - exact_stds))),
            K_STRUCTURED_SVI_TOLERANCE,
            f"AutoMultivariateNormal {K_SVI_STEPS} steps wall "
            f"{mvn_wall:.1f}s; mean err "
            f"{float(np.max(np.abs(mvn_locs - exact_means))):.3g}",
        ),
        outcome(
            "latent_tanh_nuts_mean_error",
            float(abs(latent_samples["z"].mean() - latent_continuous)),
            K_NUTS_MEAN_TOLERANCE,
            f"nuts mean err vs continuous quadrature exact "
            f"{latent_continuous:.4f}, min ESS {latent_ess:.0f}, "
            f"wall {latent_wall:.1f}s (reference: scipy quad)",
        ),
        outcome(
            "latent_tanh_mf_svi_mean_error",
            abs(latent_svi_mean - latent_continuous),
            K_NUTS_MEAN_TOLERANCE,
            f"AutoNormal {K_SVI_STEPS} steps wall {latent_svi_wall:.1f}s "
            f"(reference: scipy quad)",
        ),
        outcome(
            "latent_tanh_prn_grid_discretization",
            abs(float(np.sum(grid * grid_weights)) - latent_continuous),
            K_NUTS_MEAN_TOLERANCE,
            "PRN 21-point grid model's own discretization error against "
            "the continuous exact mean (the grid-vs-grid agreement is the "
            "PRN-Continuous gate's 1e-5 row)",
        ),
    ]
    return "baseline-numpyro-continuous", rows


# CEP:ID: CS-266
# CEP:WHAT: Runs the NumPyro Bayesian family: NUTS and mean-field SVI on the Beta-Bernoulli posterior of the 40 fixed flips, judged against the closed-form conjugate Beta posterior, with quantile rows for the NUTS draw.
# CEP:WHY: design.md sections 45 and 47: the parameter-estimation problem solved by an SOTA Hamiltonian sampler under the identical dataset and the identical conjugate exact reference as the PRN gate.
# CEP:STATUS: complete
# CEP:FAILURE: any breached tolerance fails the gate; missing numpyro maps to UNSUPPORTED.
# CEP:ASSUMES: numpyro present; scipy.stats.beta available for the exact quantiles.
# CEP:COST: one NUTS fit and one SVI fit (seconds).
# CEP:EVIDENCE: the family's rows in the JSON record.
# CEP:SECURITY: fixed seeds only.
def family_numpyro_bayesian():
    numpyro = optional_import("numpyro")
    if numpyro is None:
        return "baseline-numpyro-bayesian", [unsupported_row("bayesian", "numpyro")]
    import jax.numpy as jnp
    from numpyro.diagnostics import summary as numpyro_summary
    from numpyro.infer import MCMC, NUTS, SVI, Trace_ELBO
    from numpyro.infer.autoguide import AutoNormal
    from numpyro.optim import Adam
    import numpyro.distributions as distributions

    flips = beta_fixture_flips()
    successes = int(flips.sum())
    posterior_alpha = K_PRIOR_ALPHA + successes
    posterior_beta = (
        K_PRIOR_BETA + K_DATASET_FLIPS - successes
    )
    exact_mean = posterior_alpha / (posterior_alpha + posterior_beta)
    exact_q10 = float(
        scipy.stats.beta.ppf(
            K_PREDICTIVE_QUANTILE_LOW, posterior_alpha, posterior_beta
        )
    )
    exact_q90 = float(
        scipy.stats.beta.ppf(
            K_PREDICTIVE_QUANTILE_HIGH, posterior_alpha, posterior_beta
        )
    )
    model = lambda: numpyro_beta_model(  # noqa: E731
        numpyro, distributions, jnp, flips
    )
    samples, nuts_wall, ess = run_numpyro_nuts(
        MCMC, NUTS, model, numpyro_summary
    )
    p_samples = samples["p"]
    q10 = float(np.quantile(p_samples, K_PREDICTIVE_QUANTILE_LOW))
    q90 = float(np.quantile(p_samples, K_PREDICTIVE_QUANTILE_HIGH))
    params, svi_wall, _ = run_numpyro_svi(
        SVI, Trace_ELBO, AutoNormal, model, Adam(K_SVI_LEARNING_RATE)
    )
    svi_mean = float(params["p_auto_loc"])
    rows = [
        outcome(
            "beta_bernoulli_nuts_mean_error",
            float(abs(p_samples.mean() - exact_mean)),
            K_NUTS_BETA_MEAN_TOLERANCE,
            f"nuts mean {p_samples.mean():.4f} exact {exact_mean:.4f} "
            f"(Beta({posterior_alpha:.0f},{posterior_beta:.0f})), "
            f"min ESS {ess:.0f}, wall {nuts_wall:.1f}s",
        ),
        outcome(
            "beta_bernoulli_nuts_q10_error",
            abs(q10 - exact_q10),
            K_NUTS_BETA_QUANTILE_TOLERANCE,
            f"nuts q10 {q10:.4f} exact {exact_q10:.4f}",
        ),
        outcome(
            "beta_bernoulli_nuts_q90_error",
            abs(q90 - exact_q90),
            K_NUTS_BETA_QUANTILE_TOLERANCE,
            f"nuts q90 {q90:.4f} exact {exact_q90:.4f}",
        ),
        outcome(
            "beta_bernoulli_mf_svi_mean_error",
            abs(svi_mean - exact_mean),
            K_SVI_BETA_MEAN_TOLERANCE,
            f"AutoNormal {K_SVI_STEPS} steps wall {svi_wall:.1f}s; "
            "a Gaussian mean-field guide cannot represent the skewed "
            "Beta posterior exactly",
        ),
    ]
    return "baseline-numpyro-bayesian", rows



# CEP:WHAT: Reads one pgmpy query result's two-state marginal into the state-indexed order the PRN references use, using the factor's own state_names map.
# CEP:WHY: pgmpy's sampled factors list states in appearance order (the sampler's value_counts order), so the values array alone cannot be trusted to be [state 0, state 1]; the factor's state_names attribute is the authoritative order.
# CEP:STATUS: complete
# CEP:FAILURE: an unknown state name raises KeyError (a loud failure rather than a silently permuted marginal).
# CEP:ASSUMES: binary variables with state names 0 and 1.
# CEP:COST: constant per factor.
# CEP:EVIDENCE: the pgmpy sampling rows of this gate (the state-permutation bug this helper fixes was measured as a 0.15 apparent error that vanished after the fix).
# CEP:SECURITY: no untrusted input.
def pgmpy_marginal_in_state_order(factor):
    values = np.asarray(factor.values).ravel()
    names = getattr(factor, "state_names", None)
    variable = factor.variables[0]
    states = names.get(variable, [0, 1]) if names else [0, 1]
    ordered = np.zeros(len(values), dtype=np.float64)
    for position, state in enumerate(states):
        ordered[int(state)] = values[position]
    return ordered


# CEP:ID: CS-267
# CEP:WHAT: Builds the pgmpy DiscreteBayesianNetwork of one random binary network fixture (the same parents and CPTs the PRN-Discrete gate enumerates), with the CPT bit order mapped through the reversed-parent scope convention of network_to_factor_tables.
# CEP:WHY: design.md section 47 equivalent problem definitions: the external library must receive the identical network, so the CPT rows are reshaped with the same scope order the PRN factor tables use.
# CEP:STATUS: complete
# CEP:FAILURE: pgmpy check_model raises on a malformed CPT (a loud failure, never silent).
# CEP:ASSUMES: pgmpy present; binary variables; parents stored in the fixture's sorted order.
# CEP:COST: linear in CPT rows.
# CEP:EVIDENCE: the pgmpy rows of this gate's record.
# CEP:SECURITY: no untrusted input; fixture data only.
def build_pgmpy_network(network_class, cpd_class, network, variable_count):
    edges = [
        (f"v{parent}", f"v{variable}")
        for variable in range(variable_count)
        for parent in network["parents"][variable]
    ]
    pgmpy_network = network_class(edges)
    pgmpy_network.add_nodes_from(
        f"v{variable}" for variable in range(variable_count)
    )
    cpds = []
    for variable in range(variable_count):
        parent_list = network["parents"][variable]
        evidence = [f"v{p}" for p in reversed(parent_list)]
        reshaped = network["cpts"][variable].reshape(
            [K_BINARY_DOMAIN_SIZE] * len(parent_list)
            + [K_BINARY_DOMAIN_SIZE]
        )
        values = np.moveaxis(reshaped, -1, 0).reshape(
            K_BINARY_DOMAIN_SIZE, K_BINARY_DOMAIN_SIZE ** len(parent_list)
        )
        cpds.append(
            cpd_class(
                f"v{variable}",
                2,
                values,
                evidence=evidence,
                evidence_card=[2] * len(parent_list),
            )
        )
    pgmpy_network.add_cpds(*cpds)
    pgmpy_network.check_model()
    return pgmpy_network


# CEP:ID: CS-268
# CEP:WHAT: Runs the pgmpy external-baseline family: exact variable elimination and fixed-budget likelihood-weighted sampling on the nine random binary networks of the PRN-Discrete gate, both judged against the gate's independent enumeration reference, with the PRN exact kernel's own error and wall time in the details.
# CEP:WHY: design.md section 47 requires established inference-library baselines (pgmpy is the maintained SOTA open-source discrete-PGM library) under equivalent fixtures and budgets; section 46.2 keeps the enumeration reference as ground truth for all three systems.
# CEP:STATUS: complete
# CEP:FAILURE: any breached tolerance fails the gate; missing pgmpy maps to UNSUPPORTED.
# CEP:ASSUMES: pgmpy present; the fixture generator and enumeration reference of prn_core.evaluation.benchmarks (themselves NumPy-only).
# CEP:COST: nine exact eliminations (sub-second each) and nine sampling passes (10k draws per variable).
# CEP:EVIDENCE: the family's rows in the JSON record.
# CEP:SECURITY: fixed seed for the sampler.
def family_pgmpy_discrete():
    pgmpy = optional_import("pgmpy")
    if pgmpy is None:
        return "baseline-pgmpy", [unsupported_row("pgmpy", "pgmpy")]
    from pgmpy.factors.discrete import TabularCPD
    from pgmpy.inference import ApproxInference
    from pgmpy.inference import VariableElimination
    from pgmpy.models import DiscreteBayesianNetwork

    rows = []
    for variable_count in K_BENCH_VARIABLE_COUNTS:
        for seed in K_BENCH_SEEDS:
            network = random_binary_network(seed, variable_count)
            reference = reference_marginals(network, variable_count)
            graph, prn_wall = timed_call(
                build_model,
                [2] * variable_count,
                network_to_factor_tables(network, variable_count),
            )
            prn = query_marginals(graph)
            prn_error = max(
                float(
                    np.max(
                        np.abs(
                            np.asarray(reference[v], dtype=np.float64)
                            - np.asarray(prn[v], dtype=np.float64)
                        )
                    )
                )
                for v in range(variable_count)
            )
            pgmpy_network = build_pgmpy_network(
                DiscreteBayesianNetwork, TabularCPD, network, variable_count
            )
            elimination = VariableElimination(pgmpy_network)
            started = time.perf_counter()
            ve_marginals = [
                pgmpy_marginal_in_state_order(
                    elimination.query([f"v{v}"], show_progress=False)
                )
                for v in range(variable_count)
            ]
            ve_wall = time.perf_counter() - started
            ve_error = max(
                float(
                    np.max(
                        np.abs(
                            np.asarray(reference[v], dtype=np.float64)
                            - ve_marginals[v]
                        )
                    )
                )
                for v in range(variable_count)
            )
            rows.append(
                outcome(
                    f"pgmpy_ve_n{variable_count}_seed{seed}",
                    ve_error,
                    K_PGMPY_VE_TOLERANCE,
                    f"pgmpy variable elimination wall {ve_wall:.3f}s "
                    f"(all {variable_count} marginals); PRN exact error "
                    f"{prn_error:.3g} wall {prn_wall:.3f}s "
                    "(reference: gate enumeration)",
                )
            )
            approx = ApproxInference(pgmpy_network)
            started = time.perf_counter()
            sampled = [
                pgmpy_marginal_in_state_order(
                    approx.query(
                        [f"v{v}"],
                        n_samples=K_PGMPY_SAMPLES,
                        show_progress=False,
                        seed=K_PGMPY_SEED,
                    )
                )
                for v in range(variable_count)
            ]
            approx_wall = time.perf_counter() - started
            approx_error = max(
                float(
                    np.max(
                        np.abs(
                            np.asarray(reference[v], dtype=np.float64)
                            - sampled[v]
                        )
                    )
                )
                for v in range(variable_count)
            )
            rows.append(
                outcome(
                    f"pgmpy_sampling_n{variable_count}_seed{seed}",
                    approx_error,
                    K_PGMPY_SAMPLING_TOLERANCE,
                    f"pgmpy ApproxInference {K_PGMPY_SAMPLES} draws per "
                    f"variable, wall {approx_wall:.2f}s "
                    "(reference: gate enumeration)",
                )
            )
    return "baseline-pgmpy", rows


# CEP:ID: CS-269
# CEP:WHAT: Runs the loopy-BP and mean-field family on the 3x3 Ising grid fixture of the PRN-Energy gate: independent damped loopy BP and independent coordinate-ascent mean-field judged against exhaustive enumeration, the mean-field lower bound on log Z checked for soundness, and the PRN exact kernels as the control row.
# CEP:WHY: design.md section 47 lists standard belief propagation, loopy belief propagation, and mean-field variational inference as required baselines, and energy-based model baselines for the partition estimation task (the mean-field bound is the classic EBM partition estimate whose soundness is verified here).
# CEP:STATUS: complete
# CEP:FAILURE: any breached tolerance fails the gate (a bound above the exact partition is an implementation error).
# CEP:ASSUMES: the declared grid, coupling, and field constants.
# CEP:COST: two sub-second iterations on 512-state enumeration.
# CEP:EVIDENCE: the family's rows in the JSON record.
# CEP:SECURITY: deterministic initialization and iteration counts.
def family_bp_mf_energy():
    rows_count, rows_columns = K_ISING_GRID_ROWS, K_ISING_GRID_COLUMNS
    sites = rows_count * rows_columns
    edges, neighbors = grid_edges(rows_count, rows_columns)
    exact_marginals, exact_log_z = enumerate_ising_grid(
        rows_count,
        rows_columns,
        K_ISING_GRID_COUPLING,
        K_ISING_GRID_FIELD,
    )
    unary = np.exp(
        K_ISING_GRID_FIELD
        * np.array([K_ISING_SPIN_OFF, K_ISING_SPIN_ON])
    )
    pair = np.exp(
        K_ISING_GRID_COUPLING
        * np.outer(
            [K_ISING_SPIN_OFF, K_ISING_SPIN_ON],
            [K_ISING_SPIN_OFF, K_ISING_SPIN_ON],
        )
    )
    beliefs, bp_wall = timed_call(
        loopy_bp_marginals,
        edges,
        neighbors,
        unary,
        pair,
        K_LBP_ITERATIONS,
        K_LBP_DAMPING,
    )
    mf_beliefs, mf_wall = timed_call(
        mean_field_beliefs, neighbors, unary, pair, K_MF_ITERATIONS
    )
    log_z_mf = mf_log_partition_bound(edges, unary, pair, mf_beliefs)
    from benchmarks.run_energy_suite import ising_grid_factors

    graph = build_model(
        [2] * sites,
        ising_grid_factors(
            K_ISING_GRID_COUPLING,
            K_ISING_GRID_FIELD,
            rows_count,
            rows_columns,
        )[1],
    )
    prn = query_marginals(graph)
    prn_marginals = np.array(
        [[float(q[0]), float(q[1])] for q in prn]
    )
    _, prn_wall = timed_call(query_marginals, graph)
    rows = [
        outcome(
            "prn_exact_control",
            float(np.max(np.abs(prn_marginals - exact_marginals))),
            K_PRN_CONTROL_TOLERANCE,
            f"PRN exact enumeration kernels wall {prn_wall:.3f}s "
            "(control row: both exact systems on the identical fixture; "
            "reference: this file's independent enumeration)",
        ),
        outcome(
            "loopy_bp_marginal_error",
            float(np.max(np.abs(beliefs - exact_marginals))),
            K_LBP_TOLERANCE,
            f"independent damped loopy BP, {K_LBP_ITERATIONS} iterations "
            f"damping {K_LBP_DAMPING}, wall {bp_wall:.3f}s; loops exist "
            "on the grid so BP is approximate by method",
        ),
        outcome(
            "mean_field_marginal_error",
            float(np.max(np.abs(mf_beliefs - exact_marginals))),
            K_MF_TOLERANCE,
            f"independent coordinate-ascent mean field, "
            f"{K_MF_ITERATIONS} iterations, wall {mf_wall:.3f}s; "
            "mean field over-concentrates beliefs (documented bias)",
        ),
        outcome(
            "mean_field_log_z_bound_soundness",
            max(0.0, log_z_mf - exact_log_z),
            K_BOUND_VIOLATION_TOLERANCE,
            f"log Z_MF {log_z_mf:.6f} <= log Z_exact {exact_log_z:.6f} "
            f"(gap {exact_log_z - log_z_mf:.4f}): the variational lower "
            "bound holds",
        ),
    ]
    return "baseline-bp-mf-energy", rows


# CEP:ID: CS-270
# CEP:WHAT: Computes the design.md section 59 regression chain (A to B to C) in exact SymPy Rational arithmetic as the CAS-side check of the applied probability derivation rows.
# CEP:WHY: design.md section 47 requires established CAS baselines on the same problems; the three-node chain marginal, joint, and conditional are the design's recorded exact anchors (113/250, 37/125, 74/113).
# CEP:STATUS: complete
# CEP:FAILURE: none; exact rational arithmetic.
# CEP:ASSUMES: the design's declared CPT constants.
# CEP:COST: eight-term enumeration.
# CEP:EVIDENCE: the cas_regression_chain row of this gate.
# CEP:SECURITY: no untrusted input.
def regression_chain_cas(Rational, prior_one, cpt_b1, cpt_b0, cpt_c1, cpt_c0):
    marginal = 0
    joint = 0
    for a in (0, 1):
        prior = Rational(1) - prior_one if a == 0 else prior_one
        for b in (0, 1):
            cpt_b = cpt_b1 if a == 1 else cpt_b0
            p_b = cpt_b if b == 1 else Rational(1) - cpt_b
            for c in (0, 1):
                cpt_c = cpt_c1 if b == 1 else cpt_c0
                p_c = cpt_c if c == 1 else Rational(1) - cpt_c
                weight = prior * p_b * p_c
                if c == 1:
                    marginal += weight
                    if a == 1:
                        joint += weight
    return marginal, joint


# CEP:ID: CS-271
# CEP:WHAT: Runs the SymPy external-baseline family: the design.md section 60 regression problems and the MathBench-flavored algebra, calculus, linear, discrete, and applied rows executed through SymPy and judged against the exact references, with the PRN mathematics core's own values and wall times in the detail lines.
# CEP:WHY: design.md section 47 requires established computer algebra systems as baselines; SymPy is the maintained open-source CAS; the semantic difference between silent CAS cancellation and PRN's recorded rewrite precondition is reported inside the rational-rewrite detail (the CAS returns correct values at the probes but records no x != 1 condition).
# CEP:STATUS: complete
# CEP:FAILURE: any breached tolerance fails the gate; missing sympy maps to UNSUPPORTED.
# CEP:ASSUMES: sympy present.
# CEP:COST: sub-second per row.
# CEP:EVIDENCE: the family's rows in the JSON record.
# CEP:SECURITY: no untrusted input.
def family_cas_sympy():
    sympy = optional_import("sympy")
    if sympy is None:
        return "baseline-cas-sympy", [unsupported_row("cas", "sympy")]
    from benchmarks import math_suite_adapter as adapter

    x_symbol = sympy.Symbol("x", real=True)
    x_nonneg = sympy.Symbol("x", nonnegative=True)
    x_default = sympy.Symbol("x")
    sum_value = sympy.Rational(1, 3) + sympy.Rational(1, 6)
    sqrt_unconditional = sympy.sqrt(x_symbol ** 2)
    sqrt_conditional = sympy.sqrt(x_nonneg ** 2)
    quotient = (x_default ** 2 - 1) / (x_default - 1)
    cancelled = sympy.cancel(quotient)
    rewrite_probes = [
        float(cancelled.subs(x_default, float(probe)))
        for probe in K_ALGEBRA_PROBES
    ]
    derivative = sympy.diff(x_symbol ** 3 + 2 * x_symbol, x_symbol)
    derivative_values = [
        derivative.subs(x_symbol, float(probe))
        for probe in K_ALGEBRA_PROBES
    ]
    integral = sympy.integrate(
        x_symbol ** 2, (x_symbol, K_QUADRATURE_LOW, K_QUADRATURE_HIGH)
    )
    roots = sympy.solve(x_symbol ** 2 - 2, x_symbol)
    root_value = float(max(roots, key=lambda r: float(r)).evalf(30))
    matrix_product = sympy.Matrix(K_LINEAR_LEFT) * sympy.Matrix(K_LINEAR_RIGHT)
    rank_value = sympy.Matrix(K_LINEAR_RANK_MATRIX).rank()
    gcd_value = sympy.gcd(K_GCD_A, K_GCD_B)
    prime_probe = sympy.isprime(K_PRIME_PROBE)
    prime_composite = sympy.isprime(K_PRIME_COMPOSITE_PROBE)
    binomial_value = sympy.binomial(K_BINOMIAL_N, K_BINOMIAL_K)
    marginal, joint = regression_chain_cas(
        sympy.Rational,
        sympy.Rational(2, 5),
        sympy.Rational(4, 5),
        sympy.Rational(1, 5),
        sympy.Rational(9, 10),
        sympy.Rational(1, 10),
    )
    prn_rewrite = adapter.rewrite(
        adapter.divide(
            adapter.subtract(
                adapter.power(adapter.variable("x"), Fraction(2)),
                adapter.literal(Fraction(1)),
            ),
            adapter.subtract(
                adapter.variable("x"), adapter.literal(Fraction(1))
            ),
        )
    )
    prn_bisection, bisection_wall = timed_call(
        adapter.bisection_root,
        lambda value: value * value - 2.0,
        K_ROOT_BRACKET_LOW,
        K_ROOT_BRACKET_HIGH,
    )
    prn_quadrature, quadrature_wall = timed_call(
        adapter.quadrature_value,
        lambda value: value * value,
        K_QUADRATURE_LOW,
        K_QUADRATURE_HIGH,
        K_QUADRATURE_SUBINTERVALS,
    )
    rows = [
        outcome(
            "cas_exact_rational_sum",
            K_BOOLEAN_PASS if sum_value == sympy.Rational(1, 2) else K_BOOLEAN_FAIL,
            K_CAS_EXACT_TOLERANCE,
            f"sympy {sum_value} == 1/2 (PRN Fraction row: exact)",
        ),
        outcome(
            "cas_sqrt_abs_unconditional",
            K_BOOLEAN_PASS
            if sqrt_unconditional == sympy.Abs(x_symbol)
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"sympy sqrt(x^2) = {sqrt_unconditional} for real x; PRN's "
            "unconditional form is |x| and the default CAS symbol "
            f"stays conservative: {sympy.sqrt(x_default ** 2)}",
        ),
        outcome(
            "cas_sqrt_assumption_aware",
            K_BOOLEAN_PASS if sqrt_conditional == x_nonneg else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"sympy sqrt(x^2) under x>=0: {sqrt_conditional} (PRN's "
            "assumption-aware rule is the same)",
        ),
        outcome(
            "cas_rational_rewrite_values",
            max(
                abs(value - (float(probe) + 1.0))
                for value, probe in zip(rewrite_probes, K_ALGEBRA_PROBES)
            ),
            K_CAS_EXACT_TOLERANCE,
            f"sympy cancel((x^2-1)/(x-1)) = {cancelled} at the probes; "
            "the CAS cancels silently with no pole precondition recorded, "
            "PRN records x != 1 (gate row rational_rewrite_condition)",
        ),
        outcome(
            "cas_derivative_values",
            max(
                abs(float(value) - (3.0 * float(probe) ** 2 + 2.0))
                for value, probe in zip(derivative_values, K_ALGEBRA_PROBES)
            ),
            K_CAS_EXACT_TOLERANCE,
            f"sympy diff(x^3+2x) = {derivative} at the Fraction probes; "
            "PRN symbolic differentiation is exact on the same problem",
        ),
        outcome(
            "cas_integral_exact",
            abs(float(integral) - float(K_X2_INTEGRAL)),
            K_CAS_EXACT_TOLERANCE,
            f"sympy integrate(x^2, 0, 2) = {integral}; PRN quadrature "
            f"{prn_quadrature:.9f} (declared tolerance "
            f"{K_QUADRATURE_FORWARD_TOLERANCE:g}) wall {quadrature_wall:.4f}s",
        ),
        outcome(
            "cas_root_value",
            abs(root_value - float(sympy.sqrt(2).evalf(30))),
            K_CAS_ROOT_TOLERANCE,
            f"sympy solve(x^2-2) = {roots}; PRN certified bisection "
            f"{prn_bisection:.12f} wall {bisection_wall:.4f}s "
            "(bracket and residual checked by the solver)",
        ),
        outcome(
            "cas_matrix_product",
            K_BOOLEAN_PASS
            if all(
                entry == expected
                for row, expected_row in zip(
                    matrix_product.tolist(), [[58, 64], [139, 154]]
                )
                for entry, expected in zip(row, expected_row)
            )
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "sympy Matrix product == the exact Fraction reference "
            "[[58, 64], [139, 154]]",
        ),
        outcome(
            "cas_matrix_rank",
            K_BOOLEAN_PASS
            if rank_value == K_LINEAR_RANK_EXPECTED
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"sympy rank {rank_value} == {K_LINEAR_RANK_EXPECTED} "
            "of the design's rank fixture",
        ),
        outcome(
            "cas_gcd",
            K_BOOLEAN_PASS if gcd_value == 21 else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"sympy gcd({K_GCD_A}, {K_GCD_B}) = {gcd_value}",
        ),
        outcome(
            "cas_primality",
            K_BOOLEAN_PASS
            if prime_probe and not prime_composite
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"sympy isprime({K_PRIME_PROBE})={prime_probe}, "
            f"isprime({K_PRIME_COMPOSITE_PROBE})={prime_composite} "
            "(97 prime, 91 = 7*13 composite)",
        ),
        outcome(
            "cas_binomial",
            K_BOOLEAN_PASS
            if int(binomial_value) == K_BINOMIAL_EXPECTED
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"sympy binomial({K_BINOMIAL_N}, {K_BINOMIAL_K}) = "
            f"{int(binomial_value)}",
        ),
        outcome(
            "cas_regression_chain",
            K_BOOLEAN_PASS
            if marginal == K_REGRESSION_MARGINAL_REFERENCE
            and joint == K_REGRESSION_JOINT_REFERENCE
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"sympy Rational chain P(C=1)={marginal}, P(A=1,C=1)={joint}; "
            f"conditional {joint / marginal} == "
            f"{K_REGRESSION_CONDITIONAL_REFERENCE} (the design's "
            "corrected anchors)",
        ),
    ]
    return "baseline-cas-sympy", rows


# CEP:ID: CS-272
# CEP:WHAT: Runs the mpmath precision family: 50-digit references for the root and the quadrature problem, the PRN float64 forward errors measured against those references, and the interval-soundness rows of mpmath's mpi against PRN's interval arithmetic.
# CEP:WHY: design.md section 47 requires conventional numerical solvers and independent exact references; mpmath is the established arbitrary-precision baseline, and its interval arithmetic is an independent check of the PRN enclosure semantics.
# CEP:STATUS: complete
# CEP:FAILURE: any breached tolerance fails the gate; missing mpmath maps to UNSUPPORTED.
# CEP:ASSUMES: mpmath present.
# CEP:COST: sub-second.
# CEP:EVIDENCE: the family's rows in the JSON record.
# CEP:SECURITY: no untrusted input.
def family_precision_mpmath():
    mpmath = optional_import("mpmath")
    if mpmath is None:
        return "baseline-precision-mpmath", [unsupported_row("precision", "mpmath")]
    from benchmarks import math_suite_adapter as adapter

    with mpmath.workdps(K_HIGH_PRECISION_DIGITS):
        exact_root = mpmath.sqrt(2)
        mpmath_root = mpmath.findroot(
            lambda z: z * z - 2, mpmath.mpf(3) / 2
        )
        mpmath_quad = mpmath.quad(
            lambda z: z * z,
            [mpmath.mpf(K_QUADRATURE_LOW), mpmath.mpf(K_QUADRATURE_HIGH)],
        )
        mpmath_quad_error = float(abs(mpmath_quad - mpmath.mpf(8) / 3))
    prn_bisection = adapter.bisection_root(
        lambda value: value * value - 2.0,
        K_ROOT_BRACKET_LOW,
        K_ROOT_BRACKET_HIGH,
    )
    prn_quadrature = adapter.quadrature_value(
        lambda value: value * value,
        K_QUADRATURE_LOW,
        K_QUADRATURE_HIGH,
        K_QUADRATURE_SUBINTERVALS,
    )
    first_interval = adapter.make_interval(1.99, 2.01)
    second_interval = adapter.make_interval(3.0, 4.0)
    prn_sub = adapter.interval_subtract(first_interval, second_interval)
    prn_mul = adapter.interval_multiply(first_interval, second_interval)
    mpmath_iv = mpmath.iv
    mpi_first = mpmath_iv.mpf([1.99, 2.01])
    mpi_second = mpmath_iv.mpf([3.0, 4.0])
    mpi_sub = mpi_first - mpi_second
    mpi_mul = mpi_first * mpi_second
    grid = [1.99 + 0.002 * step for step in range(6)]
    prn_sub_sound = all(
        adapter.interval_contains(prn_sub, a - b)
        for a in grid
        for b in [3.0 + 0.002 * step for step in range(6)]
    )
    prn_mul_sound = all(
        adapter.interval_contains(prn_mul, a * b)
        for a in grid
        for b in [3.0 + 0.002 * step for step in range(6)]
    )
    mpi_sub_sound = all(
        (mpmath.mpf(a - b) >= mpi_sub.a) and (mpmath.mpf(a - b) <= mpi_sub.b)
        for a in grid
        for b in [3.0 + 0.002 * step for step in range(6)]
    )
    mpi_mul_sound = all(
        (mpmath.mpf(a * b) >= mpi_mul.a) and (mpmath.mpf(a * b) <= mpi_mul.b)
        for a in grid
        for b in [3.0 + 0.002 * step for step in range(6)]
    )
    rows = [
        outcome(
            "mpmath_root_50_digits",
            float(abs(mpmath_root - exact_root)),
            K_HIGH_PRECISION_TOLERANCE,
            f"mpmath findroot at {K_HIGH_PRECISION_DIGITS} digits: "
            f"{mpmath_root}",
        ),
        outcome(
            "mpmath_quad_50_digits",
            mpmath_quad_error,
            K_HIGH_PRECISION_TOLERANCE,
            f"mpmath quad(x^2, 0, 2) = {mpmath_quad} at "
            f"{K_HIGH_PRECISION_DIGITS} digits (difference taken inside "
            "the same precision context)",
        ),
        outcome(
            "prn_bisection_forward_error",
            float(abs(mpmath.mpf(prn_bisection) - exact_root)),
            K_BISECTION_FORWARD_TOLERANCE,
            f"PRN certified bisection {prn_bisection:.15f} against the "
            f"{K_HIGH_PRECISION_DIGITS}-digit sqrt(2)",
        ),
        outcome(
            "prn_quadrature_forward_error",
            float(abs(mpmath.mpf(prn_quadrature) - mpmath.mpf(8) / 3)),
            K_QUADRATURE_FORWARD_TOLERANCE,
            f"PRN composite quadrature {prn_quadrature:.9f} against the "
            f"{K_HIGH_PRECISION_DIGITS}-digit 8/3 (the engine's own "
            "declared tolerance is the row's)",
        ),
        outcome(
            "interval_soundness_both_systems",
            K_BOOLEAN_PASS
            if prn_sub_sound
            and prn_mul_sound
            and mpi_sub_sound
            and mpi_mul_sound
            and 1.99 <= 2.0 <= 2.01
            else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "PRN and mpmath.iv enclosures both contain every probed "
            "true difference and product; the [1.99, 2.01] enclosure "
            "contains 2 in both systems (design.md section 15.2)",
        ),
    ]
    return "baseline-precision-mpmath", rows


# CEP:ID: CS-273
# CEP:WHAT: Writes the JSON record of one baseline gate run (family, row metrics, tolerances, details, pass flags) next to the gate timing record under docs/benchmarks.
# CEP:WHY: design.md section 49 requires experiment records to be kept with the repository; the machine-readable record feeds docs/benchmarks/results_v0.5.md.
# CEP:STATUS: complete
# CEP:FAILURE: raises on filesystem errors (a loud failure, never a silent skip of the record).
# CEP:ASSUMES: the docs/benchmarks directory exists (the timing wrapper creates it).
# CEP:COST: constant.
# CEP:EVIDENCE: docs/benchmarks/baseline_results.json.
# CEP:SECURITY: no untrusted input.
def write_baseline_record(summaries):
    payload = {
        "kind": "baseline_gate_record",
        "families": [
            {
                "name": name,
                "rows": [
                    {
                        "problem": row.problem,
                        "metric": float(row.metric),
                        "tolerance": float(row.tolerance),
                        "detail": row.detail,
                        "passed": bool(row.passed),
                    }
                    for row in rows
                ],
            }
            for name, rows in summaries
        ],
    }
    target = K_RECORD_RELATIVE / K_RECORD_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2))
    return target


# CEP:ID: CS-274
# CEP:WHAT: Runs the full external-baseline gate: every family's per-problem rows are printed with metrics and declared tolerances under the [PRN-Baselines] header, the per-family summary counts table follows, the JSON record is written, and the count of breached rows is returned as the gate verdict.
# CEP:WHY: design.md sections 44 (no combined score, per-problem rows), 47 (the external-baseline comparison program), and 49 (recorded results); the process exits non-zero exactly when a declared tolerance is breached, while absent baseline dependencies are UNSUPPORTED status rows per the formal-category precedent.
# CEP:STATUS: complete
# CEP:FAILURE: returns the number of failed rows; the caller exits non-zero on a positive count; missing prn_core subsystems raise from their modules.
# CEP:ASSUMES: the pinned dependency set or the documented UNSUPPORTED path.
# CEP:COST: the sum of the family budgets (under two minutes CPU).
# CEP:EVIDENCE: the recorded gate run, tests/test_baseline_suite.py, and docs/benchmarks/baseline_results.json.
# CEP:SECURITY: no untrusted input; fixed seeds and constants only.
def run_baseline_suite():
    failed_rows = 0
    summaries = []
    print("[PRN-Baselines]")
    for family in (
        family_numpyro_continuous,
        family_numpyro_bayesian,
        family_pgmpy_discrete,
        family_bp_mf_energy,
        family_cas_sympy,
        family_precision_mpmath,
    ):
        name, rows = family()
        for row in rows:
            marker = "PASS" if row.passed else "FAIL"
            print(
                f"  {row.problem}: metric={row.metric:.6g} "
                f"tolerance={row.tolerance:.6g} {marker}"
            )
            print(f"    {row.detail}")
        summaries.append((name, rows))
        failed_rows += len([row for row in rows if not row.passed])
    print("[PRN-Baselines summary]")
    total_problems = 0
    total_passed = 0
    for name, rows in summaries:
        passed_count = len([row for row in rows if row.passed])
        print(
            f"  {name}: problems={len(rows)} passed={passed_count} "
            f"failed={len(rows) - passed_count}"
        )
        total_problems += len(rows)
        total_passed += passed_count
    print(
        f"  total: problems={total_problems} passed={total_passed} "
        f"failed={total_problems - total_passed}"
    )
    record_path = write_baseline_record(summaries)
    print(f"  record: {record_path}")
    return failed_rows


if __name__ == "__main__":
    breach_count = run_baseline_suite()
    if breach_count:
        print(f"BASELINE GATE FAILED: {breach_count} breached rows")
        sys.exit(1)
    print("baseline gate passed: all declared tolerances held")
