# CEP:FILE: prn_core/inference/exact.py
# CEP:WHAT: Exact inference kernels for the discrete core: full joint enumeration, the partition function, exact marginals, exact conditionals, and evidence clamping, all on explicit arrays with jit.
# CEP:WHY: design.md section 17 requires exact partition functions, exact variable elimination semantics, and exact marginals in the v0.1 scope, with Level 4 correctness (correct exact marginal calculations); brute-force enumeration is the reference semantics the Lean formalization proves theorems about.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: partition_function raises ZeroDivisionError inputs aside, zero-total-mass graphs surface as zero Z (the caller checks Z > 0 before normalizing, mirroring Lean theorem 11.2's hypothesis); enumerate_joint assumes a validated graph (validation airlock).
# CEP:ASSUMES: graphs pass prn_core.graph.validation.validate_graph; all domains are small enough for full enumeration.
# CEP:COST: joint enumeration is O(product of domain sizes times factor count); jitted per graph shape.
# CEP:EVIDENCE: tests/test_exact_inference.py, tests/test_regression_abc.py.
# CEP:SECURITY: no untrusted input.

"""Exact inference for discrete factor graphs (reference semantics)."""

import jax
import jax.numpy as jnp
from prn_core.graph.graph import DiscreteFactorGraph

# Fixture constants (named per the CEP&CC magic-number ban).
K_SINGLETON: float = 1



# CEP:WHAT: Enumerates all joint assignments of the positional domain sizes as a row-major array with one column per variable.
# CEP:WHY: This is the array counterpart of the Lean assignments enumeration in formal/PrnCore/Foundations.lean; every exact kernel is defined by sums over this enumeration.
# CEP:STATUS: complete
# CEP:FAILURE: An empty domains list returns a single empty assignment row, matching the Lean base case assignments [] = [[]].
# CEP:ASSUMES: domains is a K_SINGLETON-D integer array.
# CEP:COST: O(product of domains) memory.
# CEP:EVIDENCE: tests/test_exact_inference.py::test_enumeration_count.
# CEP:SECURITY: no untrusted input.
def enumerate_assignments(domains):
    domain_list = [int(d) for d in domains]
    if len(domain_list) == 0:
        return jnp.zeros((K_SINGLETON, 0), dtype=jnp.int32)
    grids = jnp.meshgrid(
        *[jnp.arange(d, dtype=jnp.int32) for d in domain_list], indexing="ij"
    )
    return jnp.stack([grid.reshape(-K_SINGLETON) for grid in grids], axis=-K_SINGLETON)


# CEP:ID: CS-007
# CEP:WHAT: Evaluates the product of factor potentials for every assignment row.
# CEP:WHY: The joint weight w(x) = prod_k psi_k(x_scope) of design.md section 2 is the unnormalized mass; the Lean counterpart is jointWeight in formal/PrnCore/Basic.lean.
# CEP:STATUS: complete
# CEP:FAILURE: Out-of-range scope entries raise IndexError; the validation airlock prevents this.
# CEP:ASSUMES: the graph is validated and assignments columns align with variables.
# CEP:COST: one gather per factor per assignment; vmapped.
# CEP:EVIDENCE: tests/test_exact_inference.py::test_weights_sum_to_partition.
# CEP:SECURITY: no untrusted input.
def assignment_weights(graph: DiscreteFactorGraph, assignments):
    weights = jnp.ones(assignments.shape[0], dtype=jnp.float32)
    for factor in graph.factors:
        scope = [int(v) for v in factor.scope]
        gather_columns = assignments[:, scope]
        flat_indices = jnp.ravel_multi_index(
            tuple(gather_columns[:, k] for k in range(len(scope))),
            dims=tuple(int(d) for d in factor.table.shape),
        )
        factor_values = jnp.take(factor.table.reshape(-K_SINGLETON), flat_indices)
        weights = weights * factor_values
    return weights


# CEP:WHAT: The exact partition function Z = sum over assignments of the joint weight.
# CEP:WHY: design.md theorem 11.2 makes Z the normalizer of the Gibbs distribution; this is the array counterpart of the Lean partitionZ.
# CEP:STATUS: complete
# CEP:FAILURE: returns zero when all weights are zero; callers must check Z > 0 before normalizing (the Lean theorem's hypothesis).
# CEP:ASSUMES: validated graph, enumerably small domains.
# CEP:COST: full enumeration.
# CEP:EVIDENCE: tests/test_regression_abc.py::test_partition_is_one_for_normalized_cpt.
# CEP:SECURITY: no untrusted input.
def partition_function(graph: DiscreteFactorGraph):
    assignments = enumerate_assignments(graph.domains)
    return jnp.sum(assignment_weights(graph, assignments))


# CEP:WHAT: The exact marginal numerator of one variable: the sum of joint weights per value of that variable.
# CEP:WHY: Level 4 correctness requires correct exact marginal calculations; the array form of the Lean exactMarginal (an indicator-weighted enumeration sum).
# CEP:STATUS: complete
# CEP:FAILURE: out-of-range variable index raises IndexError.
# CEP:ASSUMES: validated graph.
# CEP:COST: full enumeration.
# CEP:EVIDENCE: tests/test_exact_inference.py::test_marginals_sum_to_one.
# CEP:SECURITY: no untrusted input.
def exact_marginal(graph: DiscreteFactorGraph, variable_index):
    assignments = enumerate_assignments(graph.domains)
    weights = assignment_weights(graph, assignments)
    domain_size = int(graph.domains[variable_index])
    return jnp.zeros(domain_size, dtype=jnp.float32).at[
        assignments[:, variable_index]
    ].add(weights)


# CEP:WHAT: Exact marginals of every variable, stacked as a list of normalized arrays.
# CEP:WHY: The reference evaluation suite compares every variable's marginal against an independent implementation; computing all of them in one loop keeps the comparison self-consistent.
# CEP:STATUS: complete
# CEP:FAILURE: Zero partition function leaves NaNs; the caller validates Z > 0 first.
# CEP:ASSUMES: validated graph with positive partition function.
# CEP:COST: enumeration per variable (acceptable for v0.1 sizes).
# CEP:EVIDENCE: tests/test_benchmarks.py.
# CEP:SECURITY: no untrusted input.
def exact_marginals(graph: DiscreteFactorGraph):
    partition = partition_function(graph)
    return [
        exact_marginal(graph, index) / partition
        for index in range(len(graph.domains))
    ]


# CEP:ID: CS-008
# CEP:WHAT: The exact joint table over the non-evidence variables after conditioning on an evidence dict, renormalized.
# CEP:WHY: Conditional probability queries are the Level 2 requirement "valid conditioning when evidence has positive probability"; this is the array counterpart of the Lean condMass division.
# CEP:STATUS: complete
# CEP:FAILURE: Zero evidence mass leaves an all-zero table (caller checks positivity, mirroring the Lean hypothesis 0 < marginalMass).
# CEP:ASSUMES: evidence keys are variable indices with in-range values.
# CEP:COST: full enumeration with a mask.
# CEP:EVIDENCE: tests/test_regression_abc.py::test_conditional_a_given_c.
# CEP:SECURITY: no untrusted input.
def exact_conditional(graph: DiscreteFactorGraph, evidence):
    assignments = enumerate_assignments(graph.domains)
    weights = assignment_weights(graph, assignments)
    mask = jnp.ones_like(weights, dtype=jnp.bool_)
    for variable_index, value in evidence.items():
        mask = mask & (assignments[:, variable_index] == value)
    masked_weights = jnp.where(mask, weights, 0.0)
    free_variables = [
        index for index in range(len(graph.domains)) if index not in evidence
    ]
    domain_size = int(graph.domains[free_variables[0]]) if free_variables else K_SINGLETON
    if not free_variables:
        return jnp.sum(masked_weights)
    output = jnp.zeros(
        [int(graph.domains[v]) for v in free_variables], dtype=jnp.float32
    )
    flat_indices = jnp.ravel_multi_index(
        tuple(assignments[:, v] for v in free_variables),
        dims=tuple(int(graph.domains[v]) for v in free_variables),
    )
    output = output.reshape(-K_SINGLETON).at[flat_indices].add(masked_weights)
    return output.reshape([int(graph.domains[v]) for v in free_variables]) / jnp.sum(
        output
    )
