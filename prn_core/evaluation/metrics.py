# CEP:FILE: prn_core/evaluation/metrics.py
# CEP:WHAT: Evaluation metrics for distributions: KL divergence, total variation distance, marginal absolute error, and the design.md section 44 prediction metrics (mean negative log-likelihood, multiclass Brier score, and discrete CRPS), all in jax arrays with explicit zero-mass conventions.
# CEP:WHY: design.md section 44 lists prediction metrics NLL, Brier score, and CRPS as their own evaluation dimension next to the probabilistic inference metrics KL, TV, and marginal error; the KL nonnegativity is the theorem the Lean klNonneg certifies and these kernels are the numerical regressions against it.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: KL guards both operands at the K_LOG_ZERO_FLOOR, so a zero-mass entry under the reference yields a large finite value (about the floor-scaled log ratio), never the mathematical infinity; NLL with a zero predicted probability for the observed outcome yields inf (a declared failure of that prediction, not a crash); the callers report the values rather than clip them.
# CEP:ASSUMES: probability vectors are non-negative and normalized; prediction rows share one support; outcomes are integer outcome indices.
# CEP:COST: elementwise reductions over the prediction matrix.
# CEP:EVIDENCE: tests/test_metrics.py.
# CEP:SECURITY: no untrusted input.

"""Distribution metrics: KL, TV, marginal error, NLL, Brier, CRPS."""

import jax.numpy as jnp

# Probability floor below which a mass is treated as zero in the KL zero-convention (avoids log(0) divergence by the standard 0 log 0 = 0 convention).
K_LOG_ZERO_FLOOR: float = 1e-12

# Last-axis index of the reduction and gather operations over probability rows.
K_LAST_AXIS: int = -1


# CEP:WHAT: KL(p || q) = sum p log(p/q) with the 0 log 0 = 0 convention.
# CEP:WHY: The Lean klNonneg theorem states KL >= 0 under absolute continuity; this kernel is the numerical regression surface for that guarantee.
# CEP:STATUS: complete
# CEP:FAILURE: both operands are floored at K_LOG_ZERO_FLOOR, so a zero-mass entry under either vector yields a large finite value (about log(p/floor)), never infinity; float32 rounding can leave a magnitude of order 1e-8 around the exact zero (documented in the suite gates that read it).
# CEP:ASSUMES: both vectors are normalized.
# CEP:COST: elementwise.
# CEP:EVIDENCE: tests/test_metrics.py::test_kl_nonnegative.
# CEP:SECURITY: no untrusted input.
def kl_divergence(reference, approximation):
    guarded_reference = jnp.maximum(reference, K_LOG_ZERO_FLOOR)
    guarded_approximation = jnp.maximum(approximation, K_LOG_ZERO_FLOOR)
    return jnp.sum(reference * (jnp.log(guarded_reference) - jnp.log(guarded_approximation)))


# CEP:WHAT: Total variation distance TV(p, q) = 0.5 sum |p - q|.
# CEP:WHY: design.md section 14 lists TV as a primary inference-accuracy metric that, unlike KL, stays finite on all mass configurations.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: normalized vectors.
# CEP:COST: elementwise.
# CEP:EVIDENCE: tests/test_metrics.py::test_tv_zero_on_identity_and_half_on_disjoint.
# CEP:SECURITY: no untrusted input.
def total_variation(reference, approximation):
    return jnp.sum(jnp.abs(reference - approximation)) / 2.0


# CEP:WHAT: The maximum absolute entrywise error between two marginal vectors.
# CEP:WHY: design.md section 14 requires marginal error as the headline exact-inference accuracy check against the independent reference.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: aligned vectors.
# CEP:COST: elementwise.
# CEP:EVIDENCE: tests/test_benchmarks.py.
# CEP:SECURITY: no untrusted input.
def marginal_error(reference_marginal, approximate_marginal):
    return jnp.max(jnp.abs(reference_marginal - approximate_marginal))


# CEP:ID: CS-184
# CEP:WHAT: The mean negative log-likelihood of observed outcomes under predicted distributions: NLL = -mean over rows of log(predicted[row, outcome[row]]).
# CEP:WHY: design.md section 44 lists NLL as the primary prediction-dimension metric; the per-row log of the observed outcome's predicted probability is the strictly proper scoring kernel the mean aggregates.
# CEP:STATUS: complete
# CEP:FAILURE: a zero predicted probability at the observed outcome yields inf for that row and inf mean (the declared failure of the prediction, reported not clipped).
# CEP:ASSUMES: predicted_probabilities is (instance, support) with non-negative entries and outcomes are in-range integer indices.
# CEP:COST: one gather and one mean reduction.
# CEP:EVIDENCE: tests/test_metrics.py::test_nll_zero_for_certain_correct_predictions.
# CEP:SECURITY: no untrusted input.
def negative_log_likelihood(predicted_probabilities, outcomes):
    observed = jnp.take_along_axis(
        predicted_probabilities, outcomes[:, jnp.newaxis], axis=K_LAST_AXIS
    )
    return -jnp.mean(jnp.log(observed))


# CEP:ID: CS-185
# CEP:WHAT: The multiclass Brier score of predicted distributions against observed outcomes: the mean over rows of the squared Euclidean distance between the predicted probability vector and the one-hot outcome vector.
# CEP:WHY: design.md section 44 lists the Brier score as a prediction metric that, unlike NLL, stays finite on zero-probability mistakes; the multiclass form covers the binary case as the support-of-two instance.
# CEP:STATUS: complete
# CEP:FAILURE: none; bounded by two on any valid probability row.
# CEP:ASSUMES: predicted_probabilities is (instance, support) and outcomes are in-range integer indices.
# CEP:COST: one one-hot subtraction and reductions.
# CEP:EVIDENCE: tests/test_metrics.py::test_brier_zero_for_certain_correct_predictions.
# CEP:SECURITY: no untrusted input.
def brier_score(predicted_probabilities, outcomes):
    one_hot = jnp.eye(predicted_probabilities.shape[K_LAST_AXIS])[outcomes]
    return jnp.mean(
        jnp.sum(
            (predicted_probabilities - one_hot) ** K_BRIER_SQUARE, axis=K_LAST_AXIS
        )
    )


# Half factor of the CRPS pairwise term (the energy identity CRPS = E|X-y| - 0.5 E|X-X'|).
K_CRPS_PAIR_HALF: float = 0.5

# Exponent of the squared-error form of the Brier score.
K_BRIER_SQUARE: int = 2

# CEP:ID: CS-186
# CEP:WHAT: The discrete continuous-ranked probability score of predicted distributions over numeric support values: CRPS = mean over rows of the energy form E|X - y| minus 0.5 E|X - X'| with X and X' independent draws of the predicted row.
# CEP:WHY: design.md section 44 lists CRPS as the prediction metric that measures calibration and sharpness jointly; on a numeric support the energy form reduces to pairwise absolute support distances weighted by the product of predicted masses, computable exactly without sampling.
# CEP:STATUS: complete
# CEP:FAILURE: none; bounded by the support diameter on valid probability rows.
# CEP:ASSUMES: predicted_probabilities is (instance, support) over the same support_values (support,) numeric array, and outcomes are in-range integer indices.
# CEP:COST: one broadcast (support by support) absolute-distance matrix and one row-by-distance matrix product plus reductions.
# CEP:EVIDENCE: tests/test_metrics.py::test_crps_zero_for_certain_correct_predictions.
# CEP:SECURITY: no untrusted input.
def crps_discrete(predicted_probabilities, support_values, outcomes):
    pairwise_distances = jnp.abs(
        support_values[:, jnp.newaxis] - support_values[jnp.newaxis, :]
    )
    observed_distances = jnp.abs(
        support_values[jnp.newaxis, :]
        - support_values[outcomes][:, jnp.newaxis]
    )
    term_observed = jnp.sum(
        predicted_probabilities * observed_distances, axis=K_LAST_AXIS
    )
    term_pair = jnp.sum(
        predicted_probabilities
        * (predicted_probabilities @ pairwise_distances),
        axis=K_LAST_AXIS,
    )
    return jnp.mean(term_observed - K_CRPS_PAIR_HALF * term_pair)
