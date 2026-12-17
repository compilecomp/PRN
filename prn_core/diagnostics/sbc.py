# CEP:FILE: prn_core/diagnostics/sbc.py
# CEP:WHAT: Simulation-based calibration of design.md section 65.2 on finite grids: the SBC rank statistic (the count of posterior samples strictly below the true parameter value), the exact posterior rows of a grid model (the array counterpart of the Lean posteriorValid), the single-draw SBC rank masses (the array counterpart of the Lean sbcRankZeroMass and sbcRankOneMass), and the rank uniformity diagnostic against a declared tolerance.
# CEP:WHY: design.md section 65.2 requires simulation-based calibration to check whether the inference algorithm recovers correctly calibrated posteriors on simulated problems with known ground truth, and the Lean sbcRankUniform theorem certifies that the single-draw rank masses of the exact posterior are both exactly the fair half; this module computes the same rank masses by grid enumeration for any declared posterior rows (exact or approximate), so the uniformity diagnostic is the numerical regression against the theorem for exact rows and the miscalibration detector for approximate ones.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: posterior rows with any negative entry report UNSUPPORTED (rank masses of a negative measure are not probabilities); rank masses are computed for the single posterior draw by declaration, matching the proved Lean uniformity statement.
# CEP:ASSUMES: prior_probabilities is a (parameter support,) array of prior masses; likelihood_matrix is a (observation domain, parameter support) array whose every column sums to one over the observation domain; posterior_rows is a (observation domain, parameter support) array, one declared posterior row per observation, each summing to one; the parameter support is ordered ascending by index (the rank-mass kernels read the strictly-above and strictly-below masses as the slices after and before the true parameter's index).
# CEP:COST: the rank masses are quadratic in the grid sizes per call (three nested grid loops); no sampling anywhere.
# CEP:EVIDENCE: tests/test_diagnostics.py.
# CEP:SECURITY: no untrusted input.

"""Simulation-based calibration: rank statistics and uniformity (design.md 65.2)."""

import jax.numpy as jnp

from prn_core.diagnostics.results import DiagnosticResult
from prn_core.diagnostics.results import K_STATUS_FAIL
from prn_core.diagnostics.results import K_STATUS_PASS
from prn_core.diagnostics.results import K_STATUS_UNSUPPORTED

# Last-axis index of the reduction over the parameter support.
K_LAST_AXIS: int = -1

# Keepdims flag of the evidence reduction so the rows divide by a column vector.
K_KEEP_DIMS: bool = True

# The fair-coin half of the SBC tie-break (the Lean sbcFairCoinHalf's value).
K_RANK_HALF: float = 0.5

# The exact unit row total of probability rows.
K_UNIT_ROW: float = 1.0

# Zero mass floor of the masked sums.
K_ZERO_MASS: float = 0.0


# CEP:WHAT: The SBC rank statistic: the count of posterior samples strictly below the true parameter value.
# CEP:WHY: design.md section 65.2 defines SBC through the rank of the true parameter against posterior samples; this is the array counterpart of the Lean sbcRank definition (the lower rank, with ties handled by the fair-coin half of the rank masses).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the sample list is finite.
# CEP:COST: linear in the sample count.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_sbc_rank_counts_below.
# CEP:SECURITY: no untrusted input.
def sbc_rank(true_value, posterior_samples):
    below = 0
    for sample in posterior_samples:
        if sample < true_value:
            below += 1
    return below


# CEP:WHAT: The exact posterior rows of a grid model: for every observation in the domain, the posterior over the parameter support proportional to the likelihood column times the prior mass.
# CEP:WHY: The SBC uniformity check needs the exact posterior as its known ground truth (the inference output it certifies); this is the array counterpart of the Lean posteriorValid construction, one row per observation, each normalized by the observation's evidence.
# CEP:STATUS: complete
# CEP:FAILURE: an observation of zero evidence yields an all-zero row divided by zero (undefined values), which the uniformity diagnostic reports rather than hides.
# CEP:ASSUMES: the same shape contract as the module header.
# CEP:COST: one broadcast product and one division, linear in the grid size.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_sbc_uniformity_exact_posterior.
# CEP:SECURITY: no untrusted input.
def exact_posterior_rows(prior_probabilities, likelihood_matrix):
    numerators = likelihood_matrix * prior_probabilities[jnp.newaxis, :]
    evidence = jnp.sum(numerators, axis=K_LAST_AXIS, keepdims=K_KEEP_DIMS)
    return numerators / evidence


# CEP:ID: CS-292
# CEP:WHAT: The single-draw SBC rank masses of a declared posterior: the rank-zero mass is the prior-weighted sum over true values and observations of the declared posterior's probability that one draw is strictly above the true value plus the fair half of its tie probability, and the rank-one mass is the same with the strictly-below probability.
# CEP:WHY: design.md section 65.2 requires SBC on simulated problems with known ground truth; the Lean sbcRankZeroMass and sbcRankOneMass definitions are exactly these masses, and the theorem sbcRankUniform proves they are both the fair half when the declared posterior is the exact one; enumerating the grids instead of sampling keeps every value exact and deterministic for any declared posterior, which is what makes the check a calibration detector rather than a noisy estimate.
# CEP:STATUS: complete
# CEP:FAILURE: none; the masses of an ill-formed posterior row are computed as declared, and the uniformity diagnostic reports the row's validity.
# CEP:ASSUMES: the declared posterior rows align with the observation domain and parameter support of the prior and likelihood; the fair-coin tie-break of the Lean theorem is the declared convention.
# CEP:COST: quadratic in the grid sizes (three nested loops over true values, observations, and the draw support).
# CEP:EVIDENCE: tests/test_diagnostics.py::test_sbc_uniformity_exact_posterior.
# CEP:SECURITY: no untrusted input.
def sbc_rank_masses(prior_probabilities, likelihood_matrix, posterior_rows):
    theta_count = posterior_rows.shape[K_LAST_AXIS]
    observation_count = posterior_rows.shape[0]
    rank_zero = K_ZERO_MASS
    rank_one = K_ZERO_MASS
    for true_index in range(theta_count):
        prior_mass = float(prior_probabilities[true_index])
        for observation_index in range(observation_count):
            likelihood_mass = float(
                likelihood_matrix[observation_index, true_index]
            )
            row = posterior_rows[observation_index]
            above = float(jnp.sum(row[true_index + 1:]))
            below = float(jnp.sum(row[:true_index]))
            tie = float(row[true_index])
            weight = prior_mass * likelihood_mass
            rank_zero += weight * (above + K_RANK_HALF * tie)
            rank_one += weight * (below + K_RANK_HALF * tie)
    return rank_zero, rank_one


# CEP:ID: CS-293
# CEP:WHAT: The SBC rank uniformity diagnostic: the value is the largest absolute deviation of the two rank masses from the fair half, and the status is pass exactly when that deviation is within the declared tolerance; a declared posterior with any negative entry reports UNSUPPORTED.
# CEP:WHY: design.md section 65.2 requires checking whether the inference algorithm recovers correctly calibrated posteriors, and the Lean sbcRankUniform theorem states the exact posterior's rank masses are both exactly the fair half; measuring the deviation from that half is the numerical counterpart, and the design.md section 65.6 UNSUPPORTED status covers posterior rows that are not probability rows at all, which no rank statement can be made about.
# CEP:STATUS: complete
# CEP:FAILURE: a deviation above the tolerance fails (the posterior rows are miscalibrated against the prior); negative posterior rows are UNSUPPORTED.
# CEP:ASSUMES: the same shape contract as sbc_rank_masses.
# CEP:COST: one rank-mass computation plus one maximum.
# CEP:EVIDENCE: tests/test_diagnostics.py::test_sbc_uniformity_exact_posterior.
# CEP:SECURITY: no untrusted input.
def sbc_uniformity(prior_probabilities, likelihood_matrix, posterior_rows, tolerance):
    if jnp.any(posterior_rows < K_ZERO_MASS):
        return DiagnosticResult(
            status=K_STATUS_UNSUPPORTED,
            value=float("nan"),
            reference=tolerance,
            interpretation="posterior rows carry negative mass; SBC ranks are undefined",
        )
    rank_zero, rank_one = sbc_rank_masses(
        prior_probabilities, likelihood_matrix, posterior_rows
    )
    value = max(
        abs(rank_zero - K_RANK_HALF), abs(rank_one - K_RANK_HALF)
    )
    if value <= tolerance:
        return DiagnosticResult(
            status=K_STATUS_PASS,
            value=value,
            reference=tolerance,
            interpretation="SBC rank masses are uniform over the rank support",
        )
    return DiagnosticResult(
        status=K_STATUS_FAIL,
        value=value,
        reference=tolerance,
        interpretation="SBC rank masses deviate from uniform; the posterior rows are miscalibrated",
    )
