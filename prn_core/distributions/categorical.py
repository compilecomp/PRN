# CEP:FILE: prn_core/distributions/categorical.py
# CEP:WHAT: Categorical distribution operations on JAX arrays: normalization, marginalization over axes, conditioning (evidence clamping), and log-space softmax.
# CEP:WHY: design.md section 6 defines the message representation families with categorical as the first supported family, and Level 2 correctness (nonnegative mass, normalization, valid marginalization and conditioning) is implemented here for the discrete core.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: normalize_to_probabilities raises ZeroDivisionError on a zero total mass input; conditioning returns NaN-free zeros by construction only when the evidence has positive mass, which the caller must check.
# CEP:ASSUMES: arrays are non-negative potential arrays with the last axis(s) as value axes.
# CEP:COST: one reduction per call; jitted by callers where it matters.
# CEP:EVIDENCE: tests/test_distributions.py.
# CEP:SECURITY: no untrusted input.

"""Categorical family operations for the PRN discrete core."""

import jax
import jax.numpy as jnp

# Numerical floor used to detect zero-mass inputs (values below it are treated as zero).
K_MASS_EPSILON: float = 0.0


# CEP:WHAT: Normalizes a non-negative weight array so it sums to one along all axes.
# CEP:WHY: The Gibbs construction p(x) = w(x)/Z of design.md section 2 needs a robust normalizer; this is the array form of the Lean partition function theorem 11.2.
# CEP:STATUS: complete
# CEP:FAILURE: ZeroDivisionError if the total mass is zero (the Z > 0 precondition of design 11.2 is violated).
# CEP:ASSUMES: weights are finite non-negative.
# CEP:COST: one full reduction.
# CEP:EVIDENCE: tests/test_distributions.py::test_normalize_sums_to_one.
# CEP:SECURITY: no untrusted input.
def normalize_to_probabilities(weights):
    total = jnp.sum(weights)
    if total <= K_MASS_EPSILON:
        raise ZeroDivisionError("cannot normalize a zero-mass weight array")
    return weights / total


# CEP:WHAT: Sums a table over its last axis, producing the marginal over the leading axes.
# CEP:WHY: Marginalization is the Level 2 correctness primitive and the array form of the Lean exactMarginal computation.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: table is an array with at least one axis.
# CEP:COST: one reduction.
# CEP:EVIDENCE: tests/test_distributions.py::test_marginalize_last_axis.
# CEP:SECURITY: no untrusted input.
def marginalize_last_axis(table):
    return jnp.sum(table, axis=-1)


# CEP:WHAT: Conditions a table on evidence by slicing one value along an axis and dropping that axis.
# CEP:WHY: Conditioning when the evidence has positive probability is a Level 2 requirement; the caller must renormalize the slice, mirroring the Lean condMass construction.
# CEP:STATUS: complete
# CEP:FAILURE: An out-of-range value raises IndexError from the slice.
# CEP:ASSUMES: value is within the domain of the conditioned axis.
# CEP:COST: one slice.
# CEP:EVIDENCE: tests/test_distributions.py::test_condition_on_evidence.
# CEP:SECURITY: no untrusted input.
def condition_on_evidence(table, axis, value):
    return jnp.take(table, value, axis=axis)


# CEP:WHAT: Log-space categorical probabilities from logits via log softmax.
# CEP:WHY: The design.md section 6 categorical message m(x) = softmax(eta) is stored in log space for the sampling and KL computations of later modules.
# CEP:STATUS: complete
# CEP:FAILURE: numerically stable by construction (max subtraction).
# CEP:ASSUMES: logits are finite.
# CEP:COST: one max reduction plus elementwise ops.
# CEP:EVIDENCE: tests/test_distributions.py::test_log_softmax_matches_softmax.
# CEP:SECURITY: no untrusted input.
def categorical_log_probabilities(logits):
    shifted = logits - jnp.max(logits, axis=-1, keepdims=True)
    return shifted - jnp.log(jnp.sum(jnp.exp(shifted), axis=-1, keepdims=True))


# CEP:WHY: Explicit-key categorical sampling with alias-free inverse-CDF draw.
# CEP:WHAT: Draws one index from a categorical distribution given an explicit PRNG key.
# CEP:STATUS: complete
# CEP:FAILURE: NaN inputs propagate; the caller validates probabilities.
# CEP:ASSUMES: probabilities are non-negative and sum to one.
# CEP:COST: one random draw plus a searchsorted; deterministic given the key.
# CEP:EVIDENCE: tests/test_distributions.py::test_sample_index_reproducible.
# CEP:SECURITY: randomness only through the explicit key per design.md section 9.2.
def sample_index(key, probabilities):
    uniform = jax.random.uniform(key, shape=())
    cumulative = jnp.cumsum(probabilities)
    return int(jnp.searchsorted(cumulative, uniform, side="right"))
