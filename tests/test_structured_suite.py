# CEP:FILE: tests/test_structured_suite.py
# CEP:WHAT: Tests of the PRN-Structured benchmark gate's fixtures: the reference enumeration agrees with the exact core on tree instances, the independent variable-elimination reference agrees with the enumeration reference on dense instances, the two-variable hand anchor of the elimination path, the structural-uncertainty mixture of the exact core matches the reference mixture, and the tree generator is deterministic per seed.
# CEP:WHY: design.md section 45 defines the PRN-Structured suite and section 46.2 requires independent reference implementations; these tests pin the two independent reference paths (enumeration and elimination) to each other and to the exact core before the gate relies on them.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any agreement above tolerance or non-deterministic generation fails.
# CEP:ASSUMES: float32 tolerance is a named constant; the fixture sizes are named constants.
# CEP:COST: bounded by the enumeration of the fixtures.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""PRN-Structured benchmark gate tests."""

import numpy as np

from benchmarks.run_structured_suite import K_STRUCTURE_PRIOR_FIRST
from benchmarks.run_structured_suite import K_STRUCTURE_PRIOR_SECOND
from benchmarks.run_structured_suite import random_dense_factors
from benchmarks.run_structured_suite import random_tree_factors
from benchmarks.run_structured_suite import reference_elimination_query
from benchmarks.run_structured_suite import reference_marginals_and_partition
from benchmarks.run_structured_suite import structural_uncertainty_problem
from prn_core.evaluation.metrics import marginal_error
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals
from prn_core.models.prn import query_partition

# Binary domain size of the fixtures.
K_BINARY_DOMAIN: int = 2

# Fixture variable counts of the tree-agreement tests.
K_TREE_SIZES: tuple = (4, 5)

# Fixture seeds of the tree-agreement tests.
K_TREE_SEEDS: tuple = (31, 32)

# Enumeration-agreement tolerance (float32 exact core against float64 reference).
K_MARGINAL_TOLERANCE: float = 1e-5

# Partition-agreement tolerance on the log scale.
K_PARTITION_TOLERANCE: float = 1e-4

# Hand-anchor unary table of the two-variable elimination fixture.
K_HAND_UNARY: tuple = (0.6, 0.4)

# Hand-anchor pairwise table of the two-variable elimination fixture.
K_HAND_PAIRWISE: tuple = ((0.5, 0.5), (0.25, 0.75))

# Hand-anchor marginal of the second variable: (0.4, 0.6).
K_HAND_SECOND_MARGINAL: tuple = (0.4, 0.6)

# Hand-anchor marginal of the first variable: (0.6, 0.4).
K_HAND_FIRST_MARGINAL: tuple = (0.6, 0.4)

# Hand-anchor partition of the two-variable fixture (mass sums to one).
K_HAND_PARTITION: float = 1.0

# Structure-uncertainty mixture tolerance.
K_MIXTURE_TOLERANCE: float = 1e-5

# Structure-uncertainty variable count.
K_STRUCTURE_VARIABLE_COUNT: int = 4

# Scope width of a unary factor (the acyclicity check skips unary scopes).
K_UNARY_SCOPE_WIDTH: int = 1


# CEP:WHAT: The independent enumeration reference and the exact core agree on the tree fixtures' marginals.
# CEP:WHY: design.md section 46.2: the gate's ground truth and the system under test must agree before the tree rows mean anything.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal error above the declared tolerance fails.
# CEP:ASSUMES: the tree generator of the gate.
# CEP:COST: enumeration of the fixtures.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_reference_agrees_with_prn_on_trees():
    for variable_count in K_TREE_SIZES:
        for seed in K_TREE_SEEDS:
            factors = random_tree_factors(seed, variable_count)
            reference, _ = reference_marginals_and_partition(
                variable_count, factors
            )
            graph = build_model(
                [K_BINARY_DOMAIN] * variable_count, factors
            )
            prn = query_marginals(graph)
            for variable in range(variable_count):
                error = float(
                    marginal_error(reference[variable], prn[variable])
                )
                assert error < K_MARGINAL_TOLERANCE


# CEP:WHAT: The independent elimination reference and the independent enumeration reference agree on the dense fixtures' kept-variable marginals and partitions.
# CEP:WHY: The two ground-truth paths of the gate (different algorithms, no prn_core code) must agree with each other before either judges the exact core.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal or log-partition gap above tolerance fails.
# CEP:ASSUMES: the dense cyclic generator of the gate (the same instance class its elimination rows use).
# CEP:COST: one enumeration and one elimination pass per fixture.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_elimination_reference_agrees_with_enumeration():
    for seed in K_TREE_SEEDS:
        variable_count = K_TREE_SIZES[0]
        factors = random_dense_factors(seed, variable_count)
        keep = variable_count - 1
        elimination_marginal, elimination_partition = (
            reference_elimination_query(variable_count, factors, keep)
        )
        enumerated, enumerated_partition = (
            reference_marginals_and_partition(variable_count, factors)
        )
        assert float(
            np.max(np.abs(elimination_marginal - enumerated[keep]))
        ) < K_MARGINAL_TOLERANCE
        log_gap = abs(
            float(np.log(elimination_partition))
            - float(np.log(enumerated_partition))
        )
        assert log_gap < K_PARTITION_TOLERANCE


# CEP:WHAT: The elimination reference reproduces the hand-computed marginals and partition of the two-variable fixture.
# CEP:WHY: A hand anchor keeps the elimination path honest against arithmetic mistakes the two-reference agreement test cannot catch when both share a bug.
# CEP:STATUS: complete
# CEP:FAILURE: any deviation from the hand values fails.
# CEP:ASSUMES: the hand fixture constants.
# CEP:COST: one elimination pass over two variables.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_elimination_matches_hand_anchor():
    factors = [
        ([0], np.asarray(K_HAND_UNARY)),
        ([0, 1], np.asarray(K_HAND_PAIRWISE)),
    ]
    first_marginal, first_partition = reference_elimination_query(
        len(K_HAND_UNARY), factors, 0
    )
    second_marginal, second_partition = reference_elimination_query(
        len(K_HAND_UNARY), factors, 1
    )
    assert float(
        np.max(np.abs(first_marginal - np.asarray(K_HAND_FIRST_MARGINAL)))
    ) < K_MARGINAL_TOLERANCE
    assert float(
        np.max(np.abs(second_marginal - np.asarray(K_HAND_SECOND_MARGINAL)))
    ) < K_MARGINAL_TOLERANCE
    assert abs(first_partition - K_HAND_PARTITION) < K_PARTITION_TOLERANCE
    assert abs(second_partition - K_HAND_PARTITION) < K_PARTITION_TOLERANCE


# CEP:WHAT: The exact-core structural-uncertainty mixture matches the independent reference mixture of the two candidate structures.
# CEP:WHY: design.md section 45's structural-uncertainty bullet; the mixture weights are the declared structure priors and both sides mix the same queried and enumerated marginals.
# CEP:STATUS: complete
# CEP:FAILURE: any mixture marginal error above tolerance fails.
# CEP:ASSUMES: the structure constants of the gate.
# CEP:COST: two exact-core queries and two enumerations.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_structural_uncertainty_mixture():
    chain_factors, collider_factors = structural_uncertainty_problem()
    chain_reference, _ = reference_marginals_and_partition(
        K_STRUCTURE_VARIABLE_COUNT, chain_factors
    )
    collider_reference, _ = reference_marginals_and_partition(
        K_STRUCTURE_VARIABLE_COUNT, collider_factors
    )
    chain_graph = build_model(
        [K_BINARY_DOMAIN] * K_STRUCTURE_VARIABLE_COUNT, chain_factors
    )
    collider_graph = build_model(
        [K_BINARY_DOMAIN] * K_STRUCTURE_VARIABLE_COUNT, collider_factors
    )
    chain_prn = query_marginals(chain_graph)
    collider_prn = query_marginals(collider_graph)
    for variable in range(K_STRUCTURE_VARIABLE_COUNT):
        reference_mixture = (
            K_STRUCTURE_PRIOR_FIRST * chain_reference[variable]
            + K_STRUCTURE_PRIOR_SECOND * collider_reference[variable]
        )
        prn_mixture = (
            K_STRUCTURE_PRIOR_FIRST * chain_prn[variable]
            + K_STRUCTURE_PRIOR_SECOND * collider_prn[variable]
        )
        assert float(marginal_error(reference_mixture, prn_mixture)) < (
            K_MIXTURE_TOLERANCE
        )


# CEP:WHAT: The tree generator is deterministic per seed and its factor scopes are acyclic by construction.
# CEP:WHY: The gate's rows must be reproducible (design.md section 49) and the tree claim must be checked, not assumed.
# CEP:STATUS: complete
# CEP:FAILURE: any table or scope mismatch between the two draws, or a parent not earlier than its child, fails.
# CEP:ASSUMES: the generator of the gate.
# CEP:COST: two generator draws.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_tree_generator_deterministic_and_acyclic():
    first = random_tree_factors(K_TREE_SEEDS[0], K_TREE_SIZES[0])
    second = random_tree_factors(K_TREE_SEEDS[0], K_TREE_SIZES[0])
    assert len(first) == len(second)
    for (first_scope, first_table), (second_scope, second_table) in zip(
        first, second
    ):
        assert first_scope == second_scope
        assert np.array_equal(first_table, second_table)
    for scope, _ in first:
        if len(scope) == K_UNARY_SCOPE_WIDTH:
            continue
        assert scope[0] < scope[1]


# CEP:WHAT: The partition query of the exact core agrees with the enumeration reference on the tree fixtures.
# CEP:WHY: The partition agreement underwrites the cyclic-family rows and the variable-elimination partition row of the gate.
# CEP:STATUS: complete
# CEP:FAILURE: any log-partition gap above tolerance fails.
# CEP:ASSUMES: the tree fixtures.
# CEP:COST: enumeration of the fixtures.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_partition_agrees_with_reference():
    for seed in K_TREE_SEEDS:
        variable_count = K_TREE_SIZES[0]
        factors = random_tree_factors(seed, variable_count)
        _, reference_partition = reference_marginals_and_partition(
            variable_count, factors
        )
        graph = build_model(
            [K_BINARY_DOMAIN] * variable_count, factors
        )
        prn_partition = float(query_partition(graph))
        log_gap = abs(
            float(np.log(prn_partition))
            - float(np.log(reference_partition))
        )
        assert log_gap < K_PARTITION_TOLERANCE
