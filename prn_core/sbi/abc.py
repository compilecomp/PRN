# CEP:FILE: prn_core/sbi/abc.py
# CEP:WHAT: The ABC layer of design.md section 69: the declared grid simulator specification (parameter grid, prior masses, observation grid, and the row-stochastic simulator table, or no simulator at all), the exact grid ABC posterior and acceptance probability with the uniform kernel and summary statistics, and the seeded rejection ABC sampler that returns the empirical posterior plus the acceptance rate, all through the section 39 result conventions with the unsupported status when no simulator is declared and an assurance record from the certificate subsystem.
# CEP:WHY: design.md section 69.2 lists Approximate Bayesian Computation first among the required SBI capabilities for simulators whose likelihood cannot be evaluated; the exact grid path is the numerical mirror of the Lean theorems of formal/PrnCore/SBI/AbcPosterior.lean (the kernel-weighted posterior mass, the acceptance probability equal to the prior predictive tolerance-ball mass, and the point-mass exactness), the rejection path is the sampling estimator of the same objects, and design.md section 69.3 requires every SBI result to carry its approximation information per section 39 and the unsupported status from section 19 when the simulator is missing.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table yields the unsupported status with no posterior rather than an error; a zero acceptance probability on the exact path raises ValueError (the declared tolerance ball has no prior predictive mass, the zero-normalizer precondition the Lean layer carries as an explicit hypothesis); a rejection run that accepts no proposal raises ValueError; the empirical posterior is a sample-based approximation whose assurance record is honestly unguaranteed.
# CEP:ASSUMES: the simulator table is row-stochastic over the observation grid and the prior masses are nonnegative and normalized; randomness only through the explicit jax PRNG key; the summary statistic is a pure scalar function applied to grid values and the observed value.
# CEP:COST: the exact path is one matrix-vector product over the grid; the rejection path is one categorical draw per proposal plus one histogram reduction.
# CEP:EVIDENCE: tests/test_sbi.py (the point-mass exactness fixture, the hand acceptance probabilities, the seeded rejection rate, and the unsupported paths).
# CEP:SECURITY: no untrusted input.

"""Rejection ABC and the exact grid ABC posterior over declared simulators (design.md section 69)."""

from typing import NamedTuple

import jax
import jax.numpy as jnp

from prn_core.certificates.bounds import certified_tv_bound
from prn_core.certificates.records import Unguaranteed
from prn_core.certificates.records import unguaranteed_status

# Status of an SBI result computed on a declared simulator.
K_STATUS_SUPPORTED: str = "supported"

# Status of an SBI result with no simulator declared (design.md section 19 unsupported status).
K_STATUS_UNSUPPORTED: str = "unsupported"

# Method name of the ABC results.
K_METHOD_ABC: str = "abc"

# Estimator name of the exact kernel-weighted grid path.
K_ESTIMATOR_EXACT_GRID: str = "exact-grid"

# Estimator name of the seeded rejection sampling path.
K_ESTIMATOR_REJECTION: str = "rejection-sampling"

# Summary statistic name of the identity summary.
K_SUMMARY_IDENTITY: str = "identity"

# Reason recorded when no simulator is declared.
K_REASON_NO_SIMULATOR: str = "no simulator is declared, so simulation-based inference is unsupported"

# Reason recorded when no reference is declared for a certified bound.
K_REASON_NO_REFERENCE: str = "no reference posterior was declared, so no bound is attempted"

# Reason recorded for the empirical posterior of the rejection sampler.
K_REASON_SAMPLED_POSTERIOR: str = "the empirical posterior is sample-based with no bound available"

# Grid-membership slack of the declared-value resolution.
K_GRID_SLACK: float = 1e-6


class SimulatorSpec(NamedTuple):
    # CEP:WHAT: The declared grid simulator: the numeric parameter grid, the prior masses over it, the numeric observation grid, and the row-stochastic simulator table, with none marking that no simulator is declared.
    # CEP:WHY: design.md section 69.1 models a simulator x ~ S(theta) whose likelihood cannot be evaluated; on the finite discretized grids the declared simulator is the row-stochastic table used only through forward sampling (and through the kernel-weighted ball sums the Lean layer reasons about), and the none table is the explicit no-simulator state every SBI entry point refuses with the unsupported status.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record. A none table makes every consumer report the unsupported status.
    # CEP:ASSUMES: prior masses are nonnegative and normalized over the parameter grid; the table is (parameter, observation) row-stochastic over the observation grid.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_sbi.py.
    # CEP:SECURITY: no untrusted input.
    parameter_grid: jnp.ndarray
    prior_masses: jnp.ndarray
    observation_grid: jnp.ndarray
    likelihood_table: object


class AbcResult(NamedTuple):
    # CEP:WHAT: One ABC result: the status, the method, the estimator, the posterior over the parameter grid, the acceptance rate, the accepted count and draw count, the tolerance, the summary statistic name, the interpretation, and the assurance record from the certificate subsystem.
    # CEP:WHY: design.md section 39 requires every result to carry the approximation method, the assumptions, and the approximation information, and design.md section 69.3 requires the approximation information and the unsupported status on SBI results; the record keeps all of them inseparable so no caller can read a posterior without its status, its tolerance, and its assurance record.
    # CEP:STATUS: complete
    # CEP:FAILURE: the unsupported status carries a none posterior and a not-a-number acceptance rate, the explicit refusal rather than a silent default.
    # CEP:ASSUMES: the status is one of the two module constants; the assurance record comes from the certificate subsystem vocabulary.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_sbi.py.
    # CEP:SECURITY: no untrusted input.
    status: str
    method: str
    estimator: str
    posterior: object
    acceptance_rate: float
    accepted_count: int
    draws: int
    tolerance: float
    summary: str
    interpretation: str
    assurance: object


# CEP:WHAT: Applies the declared summary statistic to grid values, or the values themselves when no summary is declared.
# CEP:WHY: ABC compares summaries of observations, not raw observations; the identity default is the no-summary case of design.md section 69.2 and the vmap keeps the summary a pure scalar function.
# CEP:STATUS: complete
# CEP:FAILURE: none; the summary is the caller's pure function.
# CEP:ASSUMES: the summary is a pure scalar function over jnp scalars.
# CEP:COST: one vmapped evaluation over the grid.
# CEP:EVIDENCE: tests/test_sbi.py.
# CEP:SECURITY: no untrusted input.
def _summarized(values, summary):
    if summary is None:
        return values
    return jax.vmap(summary)(values)


# CEP:WHAT: Resolves a declared value to the index of its grid cell.
# CEP:WHY: The one-hot encodings of the neural estimators and the sequential rounds consume grid indices; a declared value that is not a grid value is an explicit input error rather than a silent nearest-cell guess.
# CEP:STATUS: complete
# CEP:FAILURE: a value farther from every grid cell than the declared slack raises ValueError.
# CEP:ASSUMES: the grid is a one-dimensional jnp array of cell values.
# CEP:COST: one argmin reduction.
# CEP:EVIDENCE: tests/test_sbi.py.
# CEP:SECURITY: no untrusted input.
def grid_index(grid, value):
    index = int(jnp.argmin(jnp.abs(grid - value)))
    if abs(float(grid[index]) - value) > K_GRID_SLACK:
        raise ValueError(f"the declared value {value} is not a grid value")
    return index


# CEP:ID: CS-332
# CEP:WHAT: The simulator tolerance-ball probabilities: for every parameter grid cell, the probability that a simulated observation lands inside the uniform-kernel tolerance ball of the observed value under the declared summary statistic; this is the kernel-weighted simulator sum the ABC posterior numerator multiplies the prior by.
# CEP:WHY: design.md section 69.4 defines the ABC posterior through exactly this ball probability (the Lean abcBallProb definition), and both the exact posterior and the acceptance probability below are built from it; computing it once keeps the two numerical mirrors of the Lean layer consistent with each other.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table raises ValueError; this helper serves only declared simulators.
# CEP:ASSUMES: the observed value is comparable to the observation grid values under the summary; the table is row-stochastic.
# CEP:COST: one broadcast distance reduction and one matrix-vector product over the grid.
# CEP:EVIDENCE: tests/test_sbi.py::test_abc_point_mass_recovers_exact_posterior and the hand acceptance values.
# CEP:SECURITY: no untrusted input.
def abc_ball_probabilities(spec, observed_value, tolerance, summary=None):
    if spec.likelihood_table is None:
        raise ValueError(K_REASON_NO_SIMULATOR)
    observed_summary = _summarized(jnp.asarray([observed_value], dtype=jnp.float32), summary)[0]
    distances = jnp.abs(_summarized(spec.observation_grid, summary) - observed_summary)
    kernel = (distances <= tolerance).astype(jnp.float32)
    return spec.likelihood_table @ kernel


# CEP:ID: CS-331
# CEP:WHAT: The ABC acceptance probability: the prior-weighted sum of the simulator tolerance-ball probabilities, which is the prior predictive probability of the tolerance ball and the normalizer of the ABC posterior.
# CEP:WHY: design.md section 69.4, third target: the ABC acceptance probability equals the prior predictive probability of the tolerance ball, which makes rejection sampling's acceptance rate computable; this kernel is the numerical mirror of the Lean abcAcceptanceProb_eq_ballMass theorem, so the returned number is the exact expected acceptance rate of the seeded rejection sampler.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table raises ValueError; use abc_posterior for the unsupported-status path.
# CEP:ASSUMES: the prior masses are normalized; the same contract as abc_ball_probabilities.
# CEP:COST: one ball-probability pass plus one dot product.
# CEP:EVIDENCE: tests/test_sbi.py::test_abc_acceptance_rate_equals_hand_ball_probability.
# CEP:SECURITY: no untrusted input.
def abc_acceptance_probability(spec, observed_value, tolerance, summary=None):
    ball_probabilities = abc_ball_probabilities(spec, observed_value, tolerance, summary)
    return float(jnp.dot(spec.prior_masses, ball_probabilities))


# CEP:ID: CS-330
# CEP:WHAT: THE exact grid ABC posterior under the uniform kernel: the prior masses reweighted by the simulator tolerance-ball probabilities and normalized, together with the exact acceptance probability as the acceptance rate, the point-mass and smoothed tolerance behavior of design.md section 69.4, and an assurance record that is a Lean-backed certified total-variation bound when a reference posterior is declared and unguaranteed otherwise.
# CEP:WHY: design.md section 69.4, first and second targets: the ABC posterior is the normalized kernel-weighted prior (the Lean abcPosterior construction and abcPosteriorNormalizedForPositiveTolerance theorem), it equals the true posterior at the point-mass tolerance on a deterministic grid simulator, and it smooths as the tolerance grows; design.md section 69.3 requires the approximation information and the unsupported status on the result, and design.md section 70.5 requires the assurance record to come from the certificate subsystem.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table yields the unsupported status with a none posterior; a zero acceptance probability raises ValueError (the zero-normalizer precondition the Lean layer carries explicitly); a declared reference turns the result's assurance into the certified total-variation bound of the posterior against it.
# CEP:ASSUMES: the prior masses are normalized and the simulator table row-stochastic; the reference, when declared, is a normalized posterior over the same parameter grid.
# CEP:COST: one ball-probability pass plus normalization.
# CEP:EVIDENCE: tests/test_sbi.py::test_abc_point_mass_recovers_exact_posterior and test_abc_tolerance_smoothing_hand_value.
# CEP:SECURITY: no untrusted input.
def abc_posterior(spec, observed_value, tolerance, summary=None, reference=None):
    if spec.likelihood_table is None:
        return AbcResult(
            status=K_STATUS_UNSUPPORTED,
            method=K_METHOD_ABC,
            estimator=K_ESTIMATOR_EXACT_GRID,
            posterior=None,
            acceptance_rate=float("nan"),
            accepted_count=0,
            draws=0,
            tolerance=tolerance,
            summary=K_SUMMARY_IDENTITY if summary is None else summary.__name__,
            interpretation=K_REASON_NO_SIMULATOR,
            assurance=unguaranteed_status(Unguaranteed(conditions=(K_REASON_NO_SIMULATOR,))),
        )
    ball_probabilities = abc_ball_probabilities(spec, observed_value, tolerance, summary)
    acceptance_probability = float(jnp.dot(spec.prior_masses, ball_probabilities))
    if acceptance_probability <= 0.0:
        raise ValueError(
            "the tolerance ball has zero prior predictive mass, so the ABC posterior is undefined"
        )
    posterior = spec.prior_masses * ball_probabilities / acceptance_probability
    if reference is None:
        assurance = unguaranteed_status(
            Unguaranteed(conditions=(K_REASON_NO_REFERENCE,))
        )
    else:
        assurance = certified_tv_bound(jnp.asarray(reference), posterior)
    return AbcResult(
        status=K_STATUS_SUPPORTED,
        method=K_METHOD_ABC,
        estimator=K_ESTIMATOR_EXACT_GRID,
        posterior=posterior,
        acceptance_rate=acceptance_probability,
        accepted_count=0,
        draws=0,
        tolerance=tolerance,
        summary=K_SUMMARY_IDENTITY if summary is None else summary.__name__,
        interpretation=(
            "the exact kernel-weighted grid ABC posterior; the acceptance rate is the "
            "exact prior predictive tolerance-ball probability"
        ),
        assurance=assurance,
    )


# CEP:ID: CS-329
# CEP:WHAT: THE seeded rejection ABC sampler: draw parameters from the prior, forward-simulate each through the declared simulator, accept when the summarized simulated observation lies within the tolerance ball of the summarized observed value, and return the empirical posterior over the parameter grid plus the empirical acceptance rate.
# CEP:WHY: design.md section 69.2 requires Approximate Bayesian Computation for simulators whose likelihood cannot be evaluated, and the rejection form with the uniform kernel is the reference estimator of that capability; the acceptance rate is the empirical frequency whose population value the Lean abcAcceptanceProb_eq_ballMass theorem pins to the prior predictive ball probability, and the result carries the design.md section 39 approximation information (tolerance, summary, draw count) with an honestly unguaranteed assurance record.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table yields the unsupported status with a none posterior; a run that accepts no proposal raises ValueError (the empirical posterior is undefined) rather than returning zeros; the empirical rate is a random variable whose seed is explicit.
# CEP:ASSUMES: the prior masses are normalized and the table row-stochastic; the draws count is declared; randomness only through the explicit key.
# CEP:COST: one categorical draw per proposal for the parameter, one for the observation, and one histogram reduction over the accepted subset.
# CEP:EVIDENCE: tests/test_sbi.py::test_rejection_acceptance_rate_near_hand_ball_probability and test_rejection_posterior_argmax.
# CEP:SECURITY: randomness only through the explicit key.
def rejection_abc(spec, observed_value, tolerance, key, draws, summary=None):
    if spec.likelihood_table is None:
        return AbcResult(
            status=K_STATUS_UNSUPPORTED,
            method=K_METHOD_ABC,
            estimator=K_ESTIMATOR_REJECTION,
            posterior=None,
            acceptance_rate=float("nan"),
            accepted_count=0,
            draws=0,
            tolerance=tolerance,
            summary=K_SUMMARY_IDENTITY if summary is None else summary.__name__,
            interpretation=K_REASON_NO_SIMULATOR,
            assurance=unguaranteed_status(Unguaranteed(conditions=(K_REASON_NO_SIMULATOR,))),
        )
    parameter_count = spec.prior_masses.shape[0]
    key_parameter, key_observation = jax.random.split(key)
    parameter_logits = jnp.broadcast_to(
        jnp.log(spec.prior_masses[jnp.newaxis, :]), (draws, parameter_count)
    )
    parameter_indices = jax.random.categorical(key_parameter, parameter_logits)
    table_rows = spec.likelihood_table[parameter_indices]
    observation_indices = jax.random.categorical(key_observation, jnp.log(table_rows))
    observed_summary = _summarized(
        jnp.asarray([observed_value], dtype=jnp.float32), summary
    )[0]
    simulated_summaries = _summarized(spec.observation_grid, summary)[observation_indices]
    accepted_mask = jnp.abs(simulated_summaries - observed_summary) <= tolerance
    accepted_count = int(jnp.sum(accepted_mask))
    if accepted_count == 0:
        raise ValueError(
            "the rejection sampler accepted no proposal, so the empirical posterior is undefined"
        )
    accepted_parameters = parameter_indices[accepted_mask]
    counts = jnp.zeros(parameter_count, dtype=jnp.float32)
    counts = counts.at[accepted_parameters].add(1.0)
    posterior = counts / accepted_count
    return AbcResult(
        status=K_STATUS_SUPPORTED,
        method=K_METHOD_ABC,
        estimator=K_ESTIMATOR_REJECTION,
        posterior=posterior,
        acceptance_rate=accepted_count / draws,
        accepted_count=accepted_count,
        draws=draws,
        tolerance=tolerance,
        summary=K_SUMMARY_IDENTITY if summary is None else summary.__name__,
        interpretation=(
            "the empirical rejection-ABC posterior over the parameter grid; the acceptance "
            "rate is the empirical frequency of the tolerance ball"
        ),
        assurance=unguaranteed_status(
            Unguaranteed(conditions=(K_REASON_SAMPLED_POSTERIOR,))
        ),
    )
