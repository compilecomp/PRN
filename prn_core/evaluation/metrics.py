# CEP:FILE: prn_core/evaluation/metrics.py
# CEP:WHAT: Evaluation metrics for distributions: KL divergence, total variation distance, and marginal absolute error, all in float32 with explicit handling of zero-mass conventions.
# CEP:WHY: design.md section 14 requires inference accuracy metrics KL, TV distance, and marginal error as the primary metrics; the KL nonnegativity is the theorem the Lean klNonneg certifies and these kernels are the numerical regressions against it.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: KL with zero masses under the reference distribution yields inf (the absolute-continuity violation the Lean theorem's hypothesis forbids); the callers must guard.
# CEP:ASSUMES: probability vectors are non-negative and normalized.
# CEP:COST: elementwise reductions.
# CEP:EVIDENCE: tests/test_metrics.py.
# CEP:SECURITY: no untrusted input.

"""Distribution metrics: KL, TV, marginal error."""

import jax.numpy as jnp

# Probability floor below which a mass is treated as zero in the KL zero-convention (avoids log(0) divergence by the standard 0 log 0 = 0 convention).
K_LOG_ZERO_FLOOR: float = 1e-12


# CEP:WHAT: KL(p || q) = sum p log(p/q) with the 0 log 0 = 0 convention.
# CEP:WHY: The Lean klNonneg theorem states KL >= 0 under absolute continuity; this kernel is the numerical regression surface for that guarantee.
# CEP:STATUS: complete
# CEP:FAILURE: inf when q has zero mass where p is positive (absolute-continuity violation, documented).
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
# CEP:EVIDENCE: tests/test_metrics.py::test_tv_zero_on_identity.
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
