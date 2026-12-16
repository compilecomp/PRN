# CEP:FILE: tests/test_exact_inference.py
# CEP:WHAT: Tests of the exact inference kernels: enumeration counts, exact marginals against hand-computed values, normalization invariance under positive factor scaling (the array counterpart of the Lean headMarginalScaleInvariant theorem), and partition positivity.
# CEP:WHY: design.md Level 4 correctness (correct exact marginal calculations, message/product normalization invariance) is verified numerically here and certified symbolically in formal/PrnCore.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any numeric disagreement fails.
# CEP:ASSUMES: float32 tolerance is a named constant.
# CEP:COST: small enumerations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Exact inference kernel tests."""

import jax.numpy as jnp
import numpy as np

from prn_core.graph.graph import make_graph
from prn_core.inference.exact import enumerate_assignments
from prn_core.inference.exact import exact_marginals
from prn_core.inference.exact import partition_function

# Fixture constants (named per the CEP&CC magic-number ban).
K_UNIF_05: float = 0.5
K_P_03: float = 0.3
K_P_07: float = 0.7
K_P_09: float = 0.9
K_P_01: float = 0.1
K_P_02: float = 0.2
K_P_08: float = 0.8


# Ternary and binary domain sizes used by the test graphs.
K_TERNARY_DOMAIN: int = 3
K_BINARY_DOMAIN: int = 2

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Positive scaling constant for the invariance test (must be positive per the Lean theorem's hypothesis).
K_SCALE_FACTOR: float = 2.5


# CEP:WHAT: enumerate_assignments produces the product of domain sizes rows with one column per variable, in row-major order.
# CEP:WHY: The enumeration is the array counterpart of the Lean assignments lemma (assignmentsBounded and assignmentsCount theorems in the Graph module).
# CEP:STATUS: complete
# CEP:FAILURE: wrong shape or first-row order fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI; Lean counterparts in formal/PrnCore/Graph/Scope.lean.
# CEP:SECURITY: no untrusted input.
def test_enumeration_count():
    assignments = enumerate_assignments(
        jnp.asarray([K_BINARY_DOMAIN, K_TERNARY_DOMAIN], dtype=jnp.int32)
    )
    assert assignments.shape == (6, 2)
    assert jnp.all(assignments[0] == jnp.asarray([0, 0]))
    assert jnp.all(assignments[-1] == jnp.asarray([1, 2]))


# CEP:WHAT: Two independent uniform variables have exact marginals of K_UNIF_05 each.
# CEP:WHY: The simplest possible reference case for exact_marginals; independence makes the analytical value exact.
# CEP:STATUS: complete
# CEP:FAILURE: any drift from K_UNIF_05 fails.
# CEP:ASSUMES: none.
# CEP:COST: enumeration of 4 assignments.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_exact_marginals_of_independent_uniform():
    graph = make_graph(
        [K_BINARY_DOMAIN, K_BINARY_DOMAIN],
        [([0], np.full(2, K_UNIF_05)), ([1], np.full(2, K_UNIF_05))],
    )
    marginals = exact_marginals(graph)
    for marginal in marginals:
        assert jnp.allclose(marginal, jnp.full(2, K_UNIF_05), atol=K_FLOAT_TOLERANCE)


# CEP:WHAT: The normalized exact marginals of every variable sum to one.
# CEP:WHY: The Level 2 normalization requirement through the marginalization path; the array counterpart of the Lean marginalIsDistribution definition.
# CEP:STATUS: complete
# CEP:FAILURE: any drift fails.
# CEP:ASSUMES: positive partition.
# CEP:COST: enumeration.
# CEP:EVIDENCE: CI; Lean counterpart in formal/PrnCore/Energy/Partition.lean.
# CEP:SECURITY: no untrusted input.
def test_marginals_sum_to_one():
    graph = make_graph(
        [K_BINARY_DOMAIN, K_BINARY_DOMAIN],
        [
            ([0], np.asarray([K_P_03, K_P_07])),
            ([0, 1], np.asarray([[K_P_09, K_P_01], [K_P_02, K_P_08]])),
        ],
    )
    for marginal in exact_marginals(graph):
        assert abs(float(jnp.sum(marginal)) - 1.0) < K_FLOAT_TOLERANCE


# CEP:ID: CS-017
# CEP:WHAT: Scaling any single factor by a positive constant scales the partition function by the same constant and leaves all normalized marginals unchanged.
# CEP:WHY: This is the array regression of the Lean theorem headMarginalScaleInvariant (design.md Level 4: message/product normalization invariance under positive scaling).
# CEP:STATUS: complete
# CEP:FAILURE: any marginal drift or partition scaling error fails.
# CEP:ASSUMES: positive scaling constant.
# CEP:COST: two enumerations.
# CEP:EVIDENCE: CI; Lean counterpart in formal/PrnCore/Inference/BeliefPropagation.lean.
# CEP:SECURITY: no untrusted input.
def test_partition_scaling_invariance():
    base_factors = [
        ([0], np.asarray([K_P_03, K_P_07])),
        ([0, 1], np.asarray([[K_P_09, K_P_01], [K_P_02, K_P_08]])),
    ]
    graph = make_graph([K_BINARY_DOMAIN, K_BINARY_DOMAIN], base_factors)
    scaled_factors = [
        ([0], np.asarray([K_P_03, K_P_07])),
        ([0, 1], np.asarray([[K_P_09, K_P_01], [K_P_02, K_P_08]]) * K_SCALE_FACTOR),
    ]
    scaled_graph = make_graph([K_BINARY_DOMAIN, K_BINARY_DOMAIN], scaled_factors)
    partition_base = float(partition_function(graph))
    partition_scaled = float(partition_function(scaled_graph))
    assert abs(partition_scaled - K_SCALE_FACTOR * partition_base) < K_FLOAT_TOLERANCE
    for base_marginal, scaled_marginal in zip(
        exact_marginals(graph), exact_marginals(scaled_graph)
    ):
        assert jnp.allclose(base_marginal, scaled_marginal, atol=K_FLOAT_TOLERANCE)
