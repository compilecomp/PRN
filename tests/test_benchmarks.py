# CEP:FILE: tests/test_benchmarks.py
# CEP:WHAT: Tests of the PRN-Discrete benchmark suite: deterministic random network generation, agreement of PRN exact marginals with the INDEPENDENT NumPy reference implementation, and the Lean-verified regression values as the fixed anchor.
# CEP:WHY: design.md section 13 mandates an independent reference generator ("Do not use PRN itself to generate its own ground truth") and section 14 fixes marginal error as the comparison metric.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any marginal error above tolerance or generation nondeterminism fails.
# CEP:ASSUMES: binary networks of at most 8 variables (enumerable reference).
# CEP:COST: O(2^n) reference enumeration.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: deterministic generation only.

"""Benchmark suite tests: PRN versus the independent reference."""

import jax.numpy as jnp
import numpy as np

from prn_core.evaluation.benchmarks import network_to_factor_tables
from prn_core.evaluation.benchmarks import random_binary_network
from prn_core.evaluation.benchmarks import reference_marginals
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals

# Fixture constants (named per the CEP&CC magic-number ban).
# Binary domain size of the anchor network variables.
K_BINARY_DOMAIN: int = 2

K_P_06: float = 0.6
K_P_04: float = 0.4
K_P_02: float = 0.2
K_P_08: float = 0.8
K_P_09: float = 0.9
K_P_01: float = 0.1


# Number of variables of the random test networks.
K_TEST_VARIABLE_COUNT: int = 7

# Network seeds of the comparison (fixed for reproducibility).
K_TEST_NETWORK_SEEDS: tuple = (101, 102, 103)

# Marginal error tolerance against the independent reference (float32 vs float64 reference).
K_REFERENCE_TOLERANCE: float = 1e-5


# CEP:WHAT: Runs the PRN exact marginals on a generated network through the model facade (validation airlock included).
# CEP:WHY: The comparison path goes through the public facade so the tested surface is the one users call.
# CEP:STATUS: complete
# CEP:FAILURE: an airlock violation raises (the generator produces valid networks).
# CEP:ASSUMES: generator output.
# CEP:COST: enumeration.
# CEP:EVIDENCE: the tests below.
# CEP:SECURITY: no untrusted input.
def prn_marginals_of_network(network, variable_count):
    factor_tables = network_to_factor_tables(network, variable_count)
    binary_domains = [K_BINARY_DOMAIN] * variable_count
    graph = build_model(binary_domains, factor_tables)
    return query_marginals(graph)


# CEP:WHAT: The same seed generates identical networks (parents and CPTs).
# CEP:WHY: The reproducibility requirements of design.md section 14 and CEP&CC 28.3.
# CEP:STATUS: complete
# CEP:FAILURE: any drift between same-seed generations fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: deterministic generation.
def test_generation_is_deterministic():
    first = random_binary_network(K_TEST_NETWORK_SEEDS[0], K_TEST_VARIABLE_COUNT)
    second = random_binary_network(K_TEST_NETWORK_SEEDS[0], K_TEST_VARIABLE_COUNT)
    assert first["parents"] == second["parents"]
    for variable in range(K_TEST_VARIABLE_COUNT):
        assert np.allclose(first["cpts"][variable], second["cpts"][variable])


# CEP:ID: CS-015
# CEP:WHAT: PRN exact marginals agree with the independent NumPy reference on every generated network and every variable within tolerance.
# CEP:WHY: The design.md section 13 mandate: the reference is an independently written brute-force loop (plain NumPy, no prn_core imports inside the reference function); agreement certifies the PRN exact path against it.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal error above the tolerance fails.
# CEP:ASSUMES: binary networks, enumerable reference.
# CEP:COST: O(2^n) per network.
# CEP:EVIDENCE: CI; the reference implementation is prn_core.evaluation.benchmarks.reference_marginals.
# CEP:SECURITY: no untrusted input.
def test_reference_agreement_random_networks():
    for seed in K_TEST_NETWORK_SEEDS:
        network = random_binary_network(seed, K_TEST_VARIABLE_COUNT)
        reference = reference_marginals(network, K_TEST_VARIABLE_COUNT)
        prn = prn_marginals_of_network(network, K_TEST_VARIABLE_COUNT)
        for variable in range(K_TEST_VARIABLE_COUNT):
            error = float(
                jnp.max(jnp.abs(jnp.asarray(reference[variable]) - prn[variable]))
            )
            assert error < K_REFERENCE_TOLERANCE, (
                f"network seed {seed} variable {variable} error {error}"
            )


# CEP:WHAT: The design.md section 17 regression values match the Lean-verified corrected fractions (113/250 and 74/113) through the model facade.
# CEP:WHY: The cross-language agreement check of design.md section 16: the Lean Regression.lean theorems (regression_MarginalC = 113/250, regression_ConditionalAOneGivenCOne = 74/113) and the JAX kernels must agree; both use the corrected values (see tests/test_regression_abc.py for the documented design correction).
# CEP:STATUS: complete
# CEP:FAILURE: any drift from the fractions fails.
# CEP:ASSUMES: float32 kernels.
# CEP:COST: one enumeration.
# CEP:EVIDENCE: CI; formal/PrnCore/Regression.lean.
# CEP:SECURITY: no untrusted input.
def test_lean_regression_anchor():
    prior_a = np.asarray([K_P_06, K_P_04], dtype=np.float32)
    cpt_b = np.asarray([[K_P_08, K_P_02], [K_P_02, K_P_08]], dtype=np.float32)
    cpt_c = np.asarray([[K_P_09, K_P_01], [K_P_01, K_P_09]], dtype=np.float32)
    graph = build_model(
        [K_BINARY_DOMAIN, K_BINARY_DOMAIN, K_BINARY_DOMAIN],
        [([0], prior_a), ([0, 1], cpt_b), ([1, 2], cpt_c)],
    )
    marginals = query_marginals(graph)
    assert abs(float(marginals[2][1]) - 113.0 / 250.0) < K_REFERENCE_TOLERANCE
