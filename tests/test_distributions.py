# CEP:FILE: tests/test_distributions.py
# CEP:WHAT: Tests of the categorical family operations: normalization sums to one, marginalization over the last axis, conditioning slices, log-softmax consistency, and explicit-key sampling reproducibility.
# CEP:WHY: design.md Level 2 correctness (nonnegative mass, normalization, valid marginalization, valid conditioning) and the design.md 9.2 explicit PRNG key rule are verified here.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any numeric disagreement fails.
# CEP:ASSUMES: float32 tolerance is a named constant.
# CEP:COST: constant-size tables.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Categorical distribution operation tests."""

import jax
import jax.numpy as jnp
import numpy as np

from prn_core.distributions.categorical import categorical_log_probabilities
from prn_core.distributions.categorical import condition_on_evidence
from prn_core.distributions.categorical import marginalize_last_axis
from prn_core.distributions.categorical import normalize_to_probabilities
from prn_core.distributions.categorical import sample_index

# Fixture constants (named per the CEP&CC magic-number ban).
K_W_ONE: float = 1.0
K_W_THREE: float = 3.0
K_P_01: float = 0.1
K_P_04: float = 0.4
K_P_06: float = 0.6
K_P_09: float = 0.9
K_P_02: float = 0.2
K_P_03: float = 0.3
K_P_05: float = 0.5


# Ternary domain size of the test tables.
K_TERNARY_DOMAIN: int = 3

# Binary domain size of the conditioning test tables.
K_BINARY_DOMAIN: int = 2

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Fixed key seed for the sampling test (explicit-key determinism mandate).
K_SAMPLE_KEY_SEED: int = 7


# CEP:WHAT: normalize_to_probabilities produces a non-negative array summing to one.
# CEP:WHY: The Level 2 normalization requirement on the categorical family.
# CEP:STATUS: complete
# CEP:FAILURE: any drift fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_normalize_sums_to_one():
    weights = jnp.asarray([K_W_ONE, K_W_THREE, K_W_ONE], dtype=jnp.float32)
    normalized = normalize_to_probabilities(weights)
    assert jnp.all(normalized >= 0.0)
    assert abs(float(jnp.sum(normalized)) - K_W_ONE) < K_FLOAT_TOLERANCE


# CEP:WHAT: marginalize_last_axis sums the last axis and preserves the leading axes.
# CEP:WHY: Marginalization is the Level 2 primitive the exact kernels compose.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_marginalize_last_axis():
    table = jnp.asarray(np.arange(6, dtype=np.float32).reshape(2, 3))
    marginal = marginalize_last_axis(table)
    expected = jnp.asarray([K_W_THREE, 12.0], dtype=jnp.float32)
    assert jnp.allclose(marginal, expected, atol=K_FLOAT_TOLERANCE)


# CEP:WHAT: condition_on_evidence slices one value off an axis and drops it.
# CEP:WHY: Conditioning on evidence is the Level 2 requirement the caller renormalizes.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_condition_on_evidence():
    table = jnp.asarray(
        [[K_P_01, K_P_09], [K_P_04, K_P_06]], dtype=jnp.float32
    )
    sliced = condition_on_evidence(table, axis=0, value=1)
    assert jnp.allclose(sliced, jnp.asarray([K_P_04, K_P_06]), atol=K_FLOAT_TOLERANCE)


# CEP:WHAT: categorical_log_probabilities equals the log of the softmax.
# CEP:WHY: The design.md section 6 categorical message m = softmax(eta) must be consistent with its log-space form used by the KL and VI modules.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_log_softmax_matches_softmax():
    logits = jnp.asarray([K_P_01, -K_P_02, K_W_THREE], dtype=jnp.float32)
    log_probs = categorical_log_probabilities(logits)
    probs = jnp.exp(logits) / jnp.sum(jnp.exp(logits))
    assert jnp.allclose(log_probs, jnp.log(probs), atol=K_FLOAT_TOLERANCE)


# CEP:WHAT: Sampling from an explicit key is reproducible and respects the support.
# CEP:WHY: The design.md 9.2 explicit-key rule: two draws with the same key must agree.
# CEP:STATUS: complete
# CEP:FAILURE: disagreement between same-key draws fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: randomness only through the key.
def test_sample_index_reproducible():
    key = jax.random.PRNGKey(K_SAMPLE_KEY_SEED)
    probabilities = jnp.asarray([K_P_02, K_P_05, K_P_03], dtype=jnp.float32)
    first = sample_index(key, probabilities)
    second = sample_index(key, probabilities)
    assert first == second
    assert 0 <= first < K_TERNARY_DOMAIN


# CEP:WHAT: A zero-mass weight array raises ZeroDivisionError instead of silently returning NaN.
# CEP:WHY: The loud-failure contract of CEP&CC 66.3: zero partition functions are the design.md 11.2 precondition violation and must surface.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: adversarial input.
def test_normalize_zero_mass_raises():
    try:
        normalize_to_probabilities(jnp.zeros(3, dtype=jnp.float32))
    except ZeroDivisionError:
        return
    raise AssertionError("zero mass did not raise")
