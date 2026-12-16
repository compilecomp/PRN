# CEP:FILE: prn_core/evaluation/benchmarks.py
# CEP:WHAT: The PRN-Discrete reference benchmark generator: random binary Bayesian networks with an INDEPENDENT NumPy brute-force reference implementation of exact marginals and conditionals.
# CEP:WHY: design.md section 13 (PRN-Suite, PRN-Discrete) requires every synthetic benchmark to have an independent reference generator so PRN never validates itself against its own output; the reference here is deliberately written as plain NumPy loops with no prn_core imports.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Zero-probability evidence queries are skipped by the caller (the design.md conditioning precondition).
# CEP:ASSUMES: NumPy RandomState with an explicit fixed seed: the generator is deterministic.
# CEP:COST: O(2^n) reference enumeration, sized for n at most 10 by the callers.
# CEP:EVIDENCE: tests/test_benchmarks.py (reference agreement on random networks).
# CEP:SECURITY: no untrusted input; deterministic generation only.

"""PRN-Discrete benchmark: random binary networks with an independent reference."""

import numpy as np

# Fixed master seed for benchmark generation (determinism mandate of design.md 14: reproducibility).
K_BENCHMARK_MASTER_SEED: int = 20260704

# Binary domain size of the generated networks (the BNqMark-style binary scope of design.md section 12A).
K_BINARY_DOMAIN_SIZE: int = 2

# Maximum number of parents per variable in the generated networks (keeps the reference enumeration bounded).
K_MAX_PARENTS: int = 3


# CEP:ID: CS-004
# CEP:WHAT: Generates a random binary Bayesian network: a parent assignment per variable (at most K_MAX_PARENTS parents among earlier variables) and a CPT with entries drawn uniformly and row-normalized.
# CEP:WHY: The design.md PRN-Discrete suite needs random Bayesian networks with varying size, density, and CPT randomness; the structure-first loop guarantees acyclicity by construction.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the seed.
# CEP:ASSUMES: NumPy RandomState.
# CEP:COST: linear in variable count.
# CEP:EVIDENCE: tests/test_benchmarks.py::test_reference_agreement_random_networks.
# CEP:SECURITY: deterministic generation.
def random_binary_network(seed, variable_count):
    rng = np.random.RandomState(seed)
    cpt_tables = {}
    parents = {}
    for variable in range(variable_count):
        parent_count = min(variable, rng.randint(0, K_MAX_PARENTS + 1))
        parent_list = sorted(
            rng.choice(variable, size=parent_count, replace=False).tolist()
        )
        parents[variable] = parent_list
        row_count = K_BINARY_DOMAIN_SIZE ** parent_count
        raw = rng.uniform(
            K_REFERENCE_CPT_FLOOR, 1.0 - K_REFERENCE_CPT_FLOOR, size=(row_count,)
        )
        complementary = 1.0 - raw
        cpt = np.stack([raw, complementary], axis=-1)
        cpt = cpt / cpt.sum(axis=-1, keepdims=True)
        cpt_tables[variable] = cpt
    return {"parents": parents, "cpts": cpt_tables}


# Floor of the CPT entries so no reference row is degenerate (named constant for the magic-number ban).
K_REFERENCE_CPT_FLOOR: float = 0.05


# CEP:ID: CS-005
# CEP:WHAT: INDEPENDENT reference exact marginals of the network: plain NumPy nested loops over all 2^n assignments with no prn_core code involved.
# CEP:WHY: design.md section 13 mandates the independent reference generator ("Do not use PRN itself to generate its own ground truth"); a deliberately naive loop implementation has no code path shared with the system under test.
# CEP:STATUS: complete
# CEP:FAILURE: none; exact enumeration.
# CEP:ASSUMES: binary variables only.
# CEP:COST: O(2^n).
# CEP:EVIDENCE: tests/test_benchmarks.py::test_reference_agreement_random_networks.
# CEP:SECURITY: deterministic.
def reference_marginals(network, variable_count):
    joint = np.zeros((K_BINARY_DOMAIN_SIZE ** variable_count,), dtype=np.float64)
    for assignment_index in range(K_BINARY_DOMAIN_SIZE ** variable_count):
        bits = [
            (assignment_index >> shift) & 1 for shift in range(variable_count)
        ]
        probability = 1.0
        for variable in range(variable_count):
            parent_list = network["parents"][variable]
            row_index = 0
            for position, parent in enumerate(parent_list):
                row_index |= bits[parent] << position
            probability = probability * network["cpts"][variable][row_index, bits[variable]]
        joint[assignment_index] = probability
    marginals = []
    for variable in range(variable_count):
        column = np.array(
            [
                (assignment_index >> variable) & 1
                for assignment_index in range(K_BINARY_DOMAIN_SIZE ** variable_count)
            ],
            dtype=np.int64,
        )
        mass = np.zeros((K_BINARY_DOMAIN_SIZE,), dtype=np.float64)
        np.add.at(mass, column, joint)
        marginals.append(mass / mass.sum())
    return marginals


# CEP:WHAT: Converts the generated network into (scope, table) factor pairs, reshaping each row-indexed CPT into one axis per parent plus the child axis, with the parent axes ordered most-significant-row-bit first.
# CEP:WHY: The reference enumerates parent rows with parent[0] at the least significant bit, so the reshape axis order is the reversed parent list; the conversion is pure data relabeling (no inference), keeping the reference path and the PRN path separated except for the shared input.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: binary network of the generator.
# CEP:COST: linear in variable count.
# CEP:EVIDENCE: tests/test_benchmarks.py.
# CEP:SECURITY: deterministic.
def network_to_factor_tables(network, variable_count):
    factors = []
    for variable in range(variable_count):
        parent_list = network["parents"][variable]
        scope = list(reversed(parent_list)) + [variable]
        table = network["cpts"][variable].reshape(
            [K_BINARY_DOMAIN_SIZE] * len(parent_list) + [K_BINARY_DOMAIN_SIZE]
        )
        factors.append((scope, table))
    return factors
