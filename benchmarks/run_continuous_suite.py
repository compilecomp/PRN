# CEP:FILE: benchmarks/run_continuous_suite.py
# CEP:WHAT: The PRN-Continuous benchmark gate (design.md section 45): four problem families — Gaussian graphical models (five-node chain marginals), multimodal distributions (three-component mixture posterior), heavy-tailed distributions (Student-t scale mixture), and nonlinear latent-variable models (tanh observation map on a 21-point grid) — each reported as per-problem rows with one metric and one declared tolerance against INDEPENDENT references (a plain NumPy dense joint-precision inversion, scipy.stats.norm Bayes loops, and the closed form df/(df - 2) cross-checked by scipy.stats.t), followed by a summary table of counts and a non-zero exit on any breached row.
# CEP:WHY: design.md section 45 defines the PRN-Continuous suite and section 44 forbids a single combined score (per-problem metrics only); design.md section 46.2 mandates independent references, so every ground-truth value in this file comes from plain NumPy or SciPy code that never calls a prn_core kernel — the PRN side and the reference side share only the declared fixture constants.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any declared tolerance is breached ("CONTINUOUS GATE FAILED"); zero-variance fixtures would surface as inf or NaN metrics that breach their rows rather than silently pass.
# CEP:ASSUMES: the declared fixtures (fixed means, variances, weights, grids, and observations); no randomness anywhere in the gate.
# CEP:COST: one 5x5 dense inversion, a 320-point mixture grid, and a 21-point enumeration; all constant-size per problem and well under a second total.
# CEP:EVIDENCE: the gate run of this file (CI benchmark job) and tests/test_continuous_suite.py.
# CEP:SECURITY: no untrusted input; deterministic (no seeds, no time, no environment reads).

"""PRN-Continuous benchmark gate: PRN kernels vs independent references."""

import sys

import jax.numpy as jnp
import numpy as np
import scipy.stats

from benchmarks.suite_rows import outcome
from prn_core.distributions.gaussian import chain_gaussian_marginals
from prn_core.distributions.gaussian import mixture_component_posterior
from prn_core.distributions.gaussian import normal_log_density
from prn_core.distributions.gaussian import pairwise_information_potential
from prn_core.distributions.gaussian import scale_mixture_moments
from prn_core.distributions.gaussian import unary_information_potential
from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import marginal_error
from prn_core.evaluation.metrics import total_variation
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals

# Unary prior means of the five-node Gaussian chain fixture (shared by both sides).
K_CHAIN_MEANS: tuple = (-2.0, -0.5, 0.3, 1.2, 2.4)

# Unary prior variances of the five-node Gaussian chain fixture.
K_CHAIN_VARIANCES: tuple = (1.0, 0.8, 1.5, 0.6, 1.1)

# Transition variances of the four chain edges.
K_CHAIN_TRANSITION_VARIANCES: tuple = (0.5, 0.7, 0.9, 0.4)

# Gate tolerance on chain marginal mean and standard deviation error: the
# measured worst error is 5.6e-8 (float32 sweeps against the float64 dense
# inverse), so 1e-4 holds with three orders of margin.
K_CHAIN_TOLERANCE: float = 1e-4

# Mixture weights of the three-component mixture fixture (multimodal family).
K_MIXTURE_WEIGHTS: tuple = (0.5, 0.3, 0.2)

# Component means of the three-component mixture fixture.
K_MIXTURE_MEANS: tuple = (-1.5, 0.2, 1.8)

# Component variances of the three-component mixture fixture.
K_MIXTURE_VARIANCES: tuple = (0.4, 0.6, 0.9)

# The single declared observation of the mixture posterior problem.
K_MIXTURE_OBSERVATION: float = 0.55

# Gate tolerance on the mixture posterior rows: the measured worst metric
# against the scipy.stats.norm Bayes reference (cast to float32 before
# the comparison) is 2.98e-8.
K_MIXTURE_TOLERANCE: float = 1e-5

# Degrees of freedom of the standard Student-t scale mixture (df > 2 so the
# closed-form variance exists).
K_T_DEGREES_OF_FREEDOM: float = 5.0

# The df - 2 shift of the closed-form t variance df/(df - 2).
K_T_VARIANCE_SHIFT: float = 2.0

# Lower edge of the inverse-scale grid of the Student-t scale mixture.
K_T_GRID_LOW: float = 0.05

# Upper edge of the inverse-scale grid.
K_T_GRID_HIGH: float = 25.0

# Point count of the inverse-scale grid.
K_T_GRID_POINTS: int = 320

# Gate tolerance on the Student-t variance row: the discretized grid variance
# misses the closed form by a real quadrature error of 4.8e-5, so 1e-3 covers
# it with an order of magnitude of margin.
K_T_TOLERANCE: float = 1e-3

# Reference cross-check tolerance between the closed-form t variance and
# scipy.stats.t.var (both float64; the measured difference is 0.0).
K_T_REFERENCE_TOLERANCE: float = 1e-12

# Lower edge of the 21-point latent grid of the nonlinear problem.
K_LATENT_GRID_LOW: float = -2.0

# Upper edge of the latent grid.
K_LATENT_GRID_HIGH: float = 2.0

# Point count of the latent grid (the discrete latent domain size).
K_LATENT_GRID_POINTS: int = 21

# Observation noise variance of the nonlinear map y = tanh(x) + noise.
K_LATENT_NOISE_VARIANCE: float = 0.04

# The declared observation of the nonlinear latent problem.
K_LATENT_OBSERVATION: float = 0.35

# Gate tolerance on the nonlinear latent posterior rows: the measured worst
# metric (the TV row) against the scipy.stats.norm grid reference is 8.9e-8.
K_LATENT_TOLERANCE: float = 1e-5


# CEP:ID: CS-200
# CEP:WHAT: INDEPENDENT reference marginals of the Gaussian chain: builds the full dense joint precision and information vector over all nodes with plain NumPy loops, inverts the precision with numpy.linalg, and reads the marginal means and variances from the covariance blocks.
# CEP:WHY: design.md section 46.2 mandates an independent reference implementation ("Do not use PRN itself to generate its own ground truth"); the dense-matrix inversion path shares no code and no algorithm with the two-sweep Schur elimination of the PRN side — only the fixture constants are shared.
# CEP:STATUS: complete
# CEP:FAILURE: a singular joint precision makes numpy.linalg.inv raise LinAlgError (loud, never caught).
# CEP:ASSUMES: strictly positive variances and transition variances; one edge per adjacent pair.
# CEP:COST: one dense node-count-cubed inversion (node count 5).
# CEP:EVIDENCE: the gaussian_chain rows of this gate's report and tests/test_continuous_suite.py.
# CEP:SECURITY: no untrusted input; deterministic.
def reference_chain_marginals(means, variances, transition_variances):
    node_count = len(means)
    precision = np.zeros((node_count, node_count), dtype=np.float64)
    information = np.zeros(node_count, dtype=np.float64)
    for node in range(node_count):
        precision[node, node] = precision[node, node] + 1.0 / variances[node]
        information[node] = means[node] / variances[node]
    for edge in range(node_count - 1):
        coupling = 1.0 / transition_variances[edge]
        precision[edge, edge] = precision[edge, edge] + coupling
        precision[edge + 1, edge + 1] = precision[edge + 1, edge + 1] + coupling
        precision[edge, edge + 1] = precision[edge, edge + 1] - coupling
        precision[edge + 1, edge] = precision[edge + 1, edge] - coupling
    covariance = np.linalg.inv(precision)
    reference_means = covariance @ information
    reference_variances = np.diag(covariance)
    return reference_means, reference_variances


# CEP:WHAT: INDEPENDENT reference posterior of the mixture problem: Bayes rule over the declared components with scipy.stats.norm densities in one plain loop.
# CEP:WHY: design.md section 46.2 independent reference; the scipy.stats.norm density path is a deliberately different implementation of the same declared constants than the PRN normal_log_density and softmax kernels.
# CEP:STATUS: complete
# CEP:FAILURE: a zero total density yields NaNs from the division (loud, never clipped).
# CEP:ASSUMES: strictly positive component variances, non-negative weights.
# CEP:COST: constant per component.
# CEP:EVIDENCE: the mixture_component rows of this gate's report and tests/test_continuous_suite.py.
# CEP:SECURITY: no untrusted input; deterministic.
def reference_mixture_posterior(weights, means, variances, observation):
    joint = []
    for component in range(len(weights)):
        density = scipy.stats.norm.pdf(
            observation, means[component], np.sqrt(variances[component])
        )
        joint.append(weights[component] * density)
    total = sum(joint)
    return np.asarray([value / total for value in joint], dtype=np.float64)


# CEP:WHAT: The shared fixture of the Student-t problem: the fixed inverse-scale grid with normalized Gamma(df/2, rate df/2) weights and the component variances 1/lambda at each grid point.
# CEP:WHY: The scale-mixture representation of the standard Student-t is a normal with variance 1/lambda mixed over lambda following that Gamma law; the grid is the declared discretization the PRN side consumes as mixture components while the reference side compares against the closed form — the fixture is shared input, never ground truth.
# CEP:STATUS: complete
# CEP:FAILURE: an empty grid or non-positive densities yield NaN weights from the normalization.
# CEP:ASSUMES: the declared grid edges cover the bulk of the Gamma law.
# CEP:COST: linear in the grid point count.
# CEP:EVIDENCE: the student_t rows of this gate's report.
# CEP:SECURITY: no untrusted input; deterministic.
def student_t_scale_grid():
    grid = np.linspace(K_T_GRID_LOW, K_T_GRID_HIGH, K_T_GRID_POINTS)
    densities = scipy.stats.gamma.pdf(
        grid,
        K_T_DEGREES_OF_FREEDOM / K_T_VARIANCE_SHIFT,
        scale=K_T_VARIANCE_SHIFT / K_T_DEGREES_OF_FREEDOM,
    )
    weights = densities / densities.sum()
    component_variances = 1.0 / grid
    return weights, component_variances


# CEP:WHAT: INDEPENDENT reference posterior of the nonlinear latent problem: the Gaussian likelihood of the declared observation under tanh of each grid point with scipy.stats.norm, normalized over the grid.
# CEP:WHY: design.md section 46.2 independent reference; the scipy.stats.norm density loop shares no code with the PRN normal_log_density kernel or the discrete factor graph it feeds.
# CEP:STATUS: complete
# CEP:FAILURE: a zero total density yields NaNs from the division.
# CEP:ASSUMES: strictly positive noise variance.
# CEP:COST: linear in the grid point count.
# CEP:EVIDENCE: the nonlinear_latent rows of this gate's report.
# CEP:SECURITY: no untrusted input; deterministic.
def reference_latent_posterior(grid, observation, noise_variance):
    densities = []
    for point in grid:
        densities.append(
            scipy.stats.norm.pdf(
                observation, np.tanh(point), np.sqrt(noise_variance)
            )
        )
    masses = np.asarray(densities, dtype=np.float64)
    return masses / masses.sum()


# CEP:ID: CS-201
# CEP:WHAT: Runs the Gaussian graphical-models problem of the suite: exact chain marginals through the PRN information-form kernels against the dense NumPy inverse reference on the same declared fixture, reported as one mean-error row and one standard-deviation-error row.
# CEP:WHY: design.md section 45 lists Gaussian graphical models as the first PRN-Continuous family; the two rows keep the mean and the standard deviation errors as separate per-problem metrics (section 44 forbids collapsing them into one score), and the dense inversion is an algorithmically disjoint reference path from the PRN two-sweep Schur elimination.
# CEP:STATUS: complete
# CEP:FAILURE: any mean or standard deviation error above K_CHAIN_TOLERANCE fails its row.
# CEP:ASSUMES: the declared five-node chain fixture.
# CEP:COST: two chain sweeps plus one 5x5 dense inversion.
# CEP:EVIDENCE: the gaussian_chain rows of this gate's report and tests/test_continuous_suite.py.
# CEP:SECURITY: no untrusted input; deterministic.
def problem_gaussian_chain():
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
    standard_deviation_error = float(
        np.max(
            np.abs(np.sqrt(np.asarray(variances)) - np.sqrt(reference_variances))
        )
    )
    rows = [
        outcome(
            "gaussian_chain_mean_error",
            mean_error,
            K_CHAIN_TOLERANCE,
            "max abs mean error over 5 nodes vs dense inverse reference",
        ),
        outcome(
            "gaussian_chain_std_error",
            standard_deviation_error,
            K_CHAIN_TOLERANCE,
            "max abs standard deviation error over 5 nodes vs dense inverse "
            "reference (the mean and standard deviation errors are separate rows)",
        ),
    ]
    return "Gaussian graphical models", rows


# CEP:ID: CS-202
# CEP:WHAT: Runs the multimodal-distributions problem of the suite: the PRN mixture_component_posterior over the log densities of the three-component fixture against the scipy.stats.norm Bayes reference, reported as marginal-error, KL, and TV rows between the two posteriors.
# CEP:WHY: design.md section 45 lists multimodal distributions; the three inference metrics of section 44 each get their own row with the same declared tolerance (no combined score), and the reference is the scipy.stats.norm Bayes loop, independent of the PRN kernels.
# CEP:STATUS: complete
# CEP:FAILURE: any metric above K_MIXTURE_TOLERANCE fails its row (tiny negative KL readings are float32 rounding noise and pass inside the tolerance).
# CEP:ASSUMES: the declared three-component fixture and observation.
# CEP:COST: constant-size algebra.
# CEP:EVIDENCE: the mixture_component rows of this gate's report and tests/test_continuous_suite.py.
# CEP:SECURITY: no untrusted input; deterministic.
def problem_mixture_posterior():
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
    reference_row = jnp.asarray(reference, dtype=jnp.float32)
    rows = [
        outcome(
            "mixture_component_marginal_error",
            float(marginal_error(reference_row, posterior)),
            K_MIXTURE_TOLERANCE,
            "max abs component error vs scipy.stats.norm Bayes reference",
        ),
        outcome(
            "mixture_component_kl",
            float(kl_divergence(reference_row, posterior)),
            K_MIXTURE_TOLERANCE,
            "KL of the PRN posterior from the reference posterior",
        ),
        outcome(
            "mixture_component_tv",
            float(total_variation(reference_row, posterior)),
            K_MIXTURE_TOLERANCE,
            "TV between the PRN and reference posteriors",
        ),
    ]
    return "Multimodal distributions", rows


# CEP:ID: CS-203
# CEP:WHAT: Runs the heavy-tailed-distributions problem of the suite: the standard Student-t of declared degrees of freedom built as a scale mixture over the fixed inverse-scale grid through the PRN scale_mixture_moments kernel, compared against the closed-form t variance df/(df - 2) with a scipy.stats.t cross-check row.
# CEP:WHY: design.md section 45 lists heavy-tailed distributions; the grid discretization carries a real quadrature error, so the tolerance is measured against the closed form (the grid mixture variance misses it by 4.8e-5), and the closed-form reference itself is cross-checked against scipy.stats.t in its own row so every ground truth is independent of prn_core and audited.
# CEP:STATUS: complete
# CEP:FAILURE: a variance error above K_T_TOLERANCE fails the mixture row; a closed-form versus scipy.stats.t disagreement above K_T_REFERENCE_TOLERANCE fails the cross-check row.
# CEP:ASSUMES: degrees of freedom above two (the variance exists); the declared grid covers the Gamma law's bulk.
# CEP:COST: linear in the 320 grid points.
# CEP:EVIDENCE: the student_t rows of this gate's report.
# CEP:SECURITY: no untrusted input; deterministic.
def problem_student_t_mixture():
    weights, component_variances = student_t_scale_grid()
    component_means = np.zeros_like(component_variances)
    mixture_mean, mixture_variance = scale_mixture_moments(
        jnp.asarray(weights, dtype=jnp.float32),
        jnp.asarray(component_means, dtype=jnp.float32),
        jnp.asarray(component_variances, dtype=jnp.float32),
    )
    closed_variance = K_T_DEGREES_OF_FREEDOM / (
        K_T_DEGREES_OF_FREEDOM - K_T_VARIANCE_SHIFT
    )
    scipy_variance = float(scipy.stats.t.var(K_T_DEGREES_OF_FREEDOM))
    variance_error = abs(float(mixture_variance) - closed_variance)
    rows = [
        outcome(
            "student_t_scale_mixture_variance_error",
            variance_error,
            K_T_TOLERANCE,
            f"mixture mean {float(mixture_mean)} (t mean 0), grid mixture "
            f"variance {float(mixture_variance)} vs closed form df/(df - 2) "
            f"{closed_variance} (grid quadrature error is real)",
        ),
        outcome(
            "student_t_reference_crosscheck",
            abs(scipy_variance - closed_variance),
            K_T_REFERENCE_TOLERANCE,
            f"scipy.stats.t.var {scipy_variance} against the closed form "
            f"(the two independent references must agree)",
        ),
    ]
    return "Heavy-tailed distributions", rows


# CEP:ID: CS-204
# CEP:WHAT: Runs the nonlinear latent-variable problem of the suite: one latent variable over the 21-point grid whose unary table is the Gaussian likelihood of the declared observation under the nonlinear tanh map, inferred exactly through build_model and query_marginals, and compared against the scipy.stats.norm grid reference with marginal-error, KL, and TV rows.
# CEP:WHY: design.md section 45 lists nonlinear latent-variable models; discretizing the latent onto a grid turns the nonlinear posterior into an exact discrete factor-graph problem, so the PRN exact path (validation airlock included) is exercised end to end while the reference stays a plain scipy.stats.norm loop over the same grid.
# CEP:STATUS: complete
# CEP:FAILURE: any metric above K_LATENT_TOLERANCE fails its row (a tiny negative KL reading is float32 rounding noise around zero and passes inside the tolerance).
# CEP:ASSUMES: the declared grid, noise variance, and observation.
# CEP:COST: one 21-point enumeration.
# CEP:EVIDENCE: the nonlinear_latent rows of this gate's report.
# CEP:SECURITY: no untrusted input; deterministic.
def problem_nonlinear_latent():
    grid = np.linspace(
        K_LATENT_GRID_LOW, K_LATENT_GRID_HIGH, K_LATENT_GRID_POINTS
    )
    log_likelihood = normal_log_density(
        K_LATENT_OBSERVATION,
        jnp.tanh(jnp.asarray(grid, dtype=jnp.float32)),
        K_LATENT_NOISE_VARIANCE,
    )
    likelihood_table = jnp.exp(log_likelihood)
    graph = build_model([K_LATENT_GRID_POINTS], [([0], likelihood_table)])
    posterior = query_marginals(graph)[0]
    reference = reference_latent_posterior(
        grid, K_LATENT_OBSERVATION, K_LATENT_NOISE_VARIANCE
    )
    reference_row = jnp.asarray(reference, dtype=jnp.float32)
    rows = [
        outcome(
            "nonlinear_latent_marginal_error",
            float(marginal_error(reference_row, posterior)),
            K_LATENT_TOLERANCE,
            "max abs grid error vs scipy.stats.norm grid reference",
        ),
        outcome(
            "nonlinear_latent_kl",
            float(kl_divergence(reference_row, posterior)),
            K_LATENT_TOLERANCE,
            "KL of the PRN posterior from the reference posterior",
        ),
        outcome(
            "nonlinear_latent_tv",
            float(total_variation(reference_row, posterior)),
            K_LATENT_TOLERANCE,
            "TV between the PRN and reference posteriors",
        ),
    ]
    return "Nonlinear latent-variable models", rows


# CEP:ID: CS-205
# CEP:WHAT: Runs the full PRN-Continuous gate: prints the suite header, every problem's rows with metric and tolerance and PASS or FAIL markers, then the summary table of per-family counts, and returns the number of breached rows.
# CEP:WHY: design.md section 44 forbids a single combined score, so the gate reports per-problem rows with one metric each and only counts in the summary; the gate contract (exit non-zero exactly when a declared tolerance is breached) is implemented once here.
# CEP:STATUS: complete
# CEP:FAILURE: returns the number of failed rows; the caller exits non-zero on a positive count.
# CEP:ASSUMES: the four problem families are present and runnable.
# CEP:COST: the sum of the four problem costs (well under a second).
# CEP:EVIDENCE: the gate run of this file recorded in the CI artifact.
# CEP:SECURITY: no untrusted input; deterministic.
def run_continuous_suite():
    failed_rows = 0
    summaries = []
    print("[PRN-Continuous]")
    for problem in (
        problem_gaussian_chain,
        problem_mixture_posterior,
        problem_student_t_mixture,
        problem_nonlinear_latent,
    ):
        name, rows = problem()
        for row in rows:
            marker = "PASS" if row.passed else "FAIL"
            print(
                f"  {row.problem}: metric={row.metric:.6g} "
                f"tolerance={row.tolerance:.6g} {marker}"
            )
            print(f"    {row.detail}")
        summaries.append((name, rows))
        failed_rows += len([row for row in rows if not row.passed])
    print("[PRN-Continuous summary]")
    for name, rows in summaries:
        print_summary(name, rows)
    return failed_rows


# CEP:WHAT: Prints the per-family summary table line for one problem family's rows.
# CEP:WHY: design.md section 44 requires the summary to stay per-family counts (no collapsed score), so the table aggregates only counts, never metrics.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: rows carry their pass flag.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's printed report.
# CEP:SECURITY: no untrusted input.
def print_summary(name, rows):
    passed_count = len([row for row in rows if row.passed])
    failed_count = len(rows) - passed_count
    print(
        f"  {name}: problems={len(rows)} passed={passed_count} "
        f"failed={failed_count}"
    )


if __name__ == "__main__":
    exit_code = run_continuous_suite()
    if exit_code > 0:
        print(f"CONTINUOUS GATE FAILED: {exit_code} breached rows")
        sys.exit(1)
    print("continuous gate passed: all declared tolerances held")
