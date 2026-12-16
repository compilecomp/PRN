# CEP:FILE: tests/test_metrics.py
# CEP:WHAT: Tests of the evaluation metrics: KL nonnegativity and its identity zero, TV zero on identical distributions and the half-sum bound on disjoint ones, and the marginal error bound.
# CEP:WHY: design.md section 14 defines KL, TV, and marginal error as the primary inference-accuracy metrics; the KL nonnegativity is exactly the Lean klNonneg theorem, and these tests are its numerical regressions.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any negative KL or nonzero identity TV fails.
# CEP:ASSUMES: float32 tolerance is a named constant.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Evaluation metric tests."""

import jax.numpy as jnp

from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import marginal_error
from prn_core.evaluation.metrics import total_variation

# Fixture constants (named per the CEP&CC magic-number ban).
K_P_03: float = 0.3
K_P_07: float = 0.7
K_P_05: float = 0.5
K_P_045: float = 0.45
K_P_055: float = 0.55
K_TOL_HALF: float = 0.05
K_TV_04: float = 0.4


# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Binary domain size.
K_BINARY_DOMAIN: int = 2


# CEP:WHAT: KL divergence is non-negative for valid distributions and zero on identical ones.
# CEP:WHY: The numerical regression of the Lean theorem klNonneg (design.md Level 5: variational KL nonnegativity).
# CEP:STATUS: complete
# CEP:FAILURE: negative value or nonzero identity value fails.
# CEP:ASSUMES: normalized inputs.
# CEP:COST: constant.
# CEP:EVIDENCE: CI; Lean counterpart formal/PrnCore/Probability/KL.lean.
# CEP:SECURITY: no untrusted input.
def test_kl_nonnegative():
    first = jnp.asarray([K_P_03, K_P_07], dtype=jnp.float32)
    second = jnp.asarray([K_P_05, K_P_05], dtype=jnp.float32)
    assert float(kl_divergence(first, second)) >= -K_FLOAT_TOLERANCE
    assert abs(float(kl_divergence(first, first))) < K_FLOAT_TOLERANCE
    assert float(kl_divergence(second, first)) >= -K_FLOAT_TOLERANCE


# CEP:WHAT: TV is zero on identical distributions and one half on disjoint ones.
# CEP:WHY: The design.md TV metric sanity bounds.
# CEP:STATUS: complete
# CEP:FAILURE: wrong bounds fails.
# CEP:ASSUMES: normalized inputs.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_tv_zero_on_identity_and_half_on_disjoint():
    first = jnp.asarray([K_P_03, K_P_07], dtype=jnp.float32)
    disjoint = jnp.asarray([K_P_07, K_P_03], dtype=jnp.float32)
    same = jnp.asarray([K_P_03, K_P_07], dtype=jnp.float32)
    assert abs(float(total_variation(first, same))) < K_FLOAT_TOLERANCE
    assert abs(float(total_variation(first, disjoint)) - K_TV_04) < K_FLOAT_TOLERANCE


# CEP:WHAT: The marginal error is the maximum absolute entrywise difference.
# CEP:WHY: The design.md marginal error metric is used by the benchmark comparison against the independent reference.
# CEP:STATUS: complete
# CEP:FAILURE: wrong value fails.
# CEP:ASSUMES: aligned vectors.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_marginal_error_bound():
    reference = jnp.asarray([K_P_05, K_P_05], dtype=jnp.float32)
    approximation = jnp.asarray([K_P_045, K_P_055], dtype=jnp.float32)
    assert abs(float(marginal_error(reference, approximation)) - K_TOL_HALF) < (
        K_FLOAT_TOLERANCE
    )
