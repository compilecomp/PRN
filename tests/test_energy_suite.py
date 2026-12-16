# CEP:FILE: tests/test_energy_suite.py
# CEP:WHAT: Tests of the PRN-Energy benchmark suite: the 1D Ising chain partition against the independent NumPy transfer-matrix reference and against a hand-computed length-2 closed form, the 2x2 Ising grid partition against a hand-written spin enumeration, the two-site Potts partition against a hand value, and marginals against the independent exhaustive enumeration on the tiny fixtures.
# CEP:WHY: design.md section 46.2 requires independent references and exact answers wherever calculable; these tests pin the gate's reference implementations to hand-computable closed forms so a wrong reference cannot silently certify a wrong PRN, and they exercise the same public facade (build_model, query_partition, query_marginals) the gate uses.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any tolerance breach or hand-value mismatch fails the corresponding test.
# CEP:ASSUMES: enumerable fixtures (2^4 chain, 2^4 grid, 3^2 Potts, 2^6 double-well chain).
# CEP:COST: O(product of domain sizes) per fixture.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: deterministic fixtures only; no randomness anywhere.

"""PRN-Energy suite tests: PRN versus the independent references and hand values."""

import math

import jax.numpy as jnp
import numpy as np

from benchmarks.run_energy_suite import double_well_factors
from benchmarks.run_energy_suite import ising_chain_factors
from benchmarks.run_energy_suite import ising_grid_factors
from benchmarks.run_energy_suite import reference_chain_transfer_partition
from benchmarks.run_energy_suite import reference_enumeration
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals
from prn_core.models.prn import query_partition

# Chain fixture constants: coupling J and field h shared by the length-2 hand check and
# the length-4 transfer-matrix check.
K_TEST_CHAIN_COUPLING: float = 0.6
K_TEST_CHAIN_FIELD: float = 0.25
K_TEST_CHAIN_HAND_LENGTH: int = 2
K_TEST_CHAIN_TRANSFER_LENGTH: int = 4

# Factor of the hand closed form Z = 2 e^J cosh(2h) + 2 e^{-J} (the two aligned spin
# configurations plus the two anti-aligned ones).
K_HAND_TWO: float = 2.0

# Grid fixture constants: a 2x2 open grid with coupling J and field h.
K_TEST_GRID_COUPLING: float = 0.5
K_TEST_GRID_FIELD: float = 0.3
K_TEST_GRID_ROWS: int = 2
K_TEST_GRID_COLUMNS: int = 2

# Spin values of the hand enumeration (table index 0 is spin -1, index 1 is spin +1).
K_TEST_SPINS: tuple = (-1, 1)

# Potts fixture constants: two 3-state sites with one indicator pair factor.
K_TEST_POTTS_STATES: int = 3
K_TEST_POTTS_COUPLING: float = 0.8

# Count of the off-diagonal (distinct-state) Potts pairs of the hand value 3 e^J + 6.
K_TEST_POTTS_OFF_COUNT: int = 6

# Double-well fixture constants (the gate's bimodal chain at test size).
K_TEST_DOUBLE_WELL_BARRIER: float = 2.0
K_TEST_DOUBLE_WELL_COUPLING: float = 2.0
K_TEST_DOUBLE_WELL_LENGTH: int = 6

# Marginal and partition tolerance against the references (float32 PRN kernels against
# float64 references).
K_REFERENCE_TOLERANCE: float = 1e-5

# Log-partition tolerance of the hand grid check.
K_PARTITION_LOG_TOLERANCE: float = 1e-5


# CEP:WHAT: The PRN chain partition agrees with the independent NumPy transfer-matrix reference on the length-4 fixture within tolerance.
# CEP:WHY: The chain row's ground truth is the deliberately different transfer-matrix algorithm; agreement on a second length certifies both the PRN enumeration and the reference at a fixture size small enough to verify by hand as well.
# CEP:STATUS: complete
# CEP:FAILURE: a relative error at or above the tolerance fails.
# CEP:ASSUMES: the shared chain fixture constants.
# CEP:COST: one PRN enumeration and one 2x2 matrix power.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_ising_chain_partition_matches_transfer_reference():
    domains, factors = ising_chain_factors(K_TEST_CHAIN_COUPLING, K_TEST_CHAIN_FIELD, K_TEST_CHAIN_TRANSFER_LENGTH)
    prn_partition = float(query_partition(build_model(domains, factors)))
    reference_partition = reference_chain_transfer_partition(
        K_TEST_CHAIN_COUPLING, K_TEST_CHAIN_FIELD, K_TEST_CHAIN_TRANSFER_LENGTH
    )
    relative_error = abs(prn_partition - reference_partition) / reference_partition
    assert relative_error < K_REFERENCE_TOLERANCE, f"chain partition relative error {relative_error}"


# CEP:WHAT: The PRN chain partition matches the hand-computable length-2 closed form Z = 2 e^J cosh(2h) + 2 e^{-J}.
# CEP:WHY: The two-site chain is small enough to derive on paper (the configurations ++, --, +-, -+), so this test anchors the PRN partition to mathematics rather than to any reference implementation.
# CEP:STATUS: complete
# CEP:FAILURE: a relative error at or above the tolerance fails.
# CEP:ASSUMES: the shared chain fixture constants.
# CEP:COST: one PRN enumeration of 4 configurations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_ising_chain_partition_hand_value():
    domains, factors = ising_chain_factors(K_TEST_CHAIN_COUPLING, K_TEST_CHAIN_FIELD, K_TEST_CHAIN_HAND_LENGTH)
    prn_partition = float(query_partition(build_model(domains, factors)))
    hand_partition = (
        K_HAND_TWO * math.exp(K_TEST_CHAIN_COUPLING) * math.cosh(K_HAND_TWO * K_TEST_CHAIN_FIELD)
        + K_HAND_TWO * math.exp(-K_TEST_CHAIN_COUPLING)
    )
    relative_error = abs(prn_partition - hand_partition) / hand_partition
    assert relative_error < K_REFERENCE_TOLERANCE, f"chain hand-value relative error {relative_error}"


# CEP:ID: CS-244
# CEP:WHAT: The PRN 2x2 grid partition matches a hand-written four-deep spin enumeration of the tiny open grid.
# CEP:WHY: The 2x2 grid has four spins and four edges (right pairs (0,1) and (2,3), down pairs (0,2) and (1,3)), so the enumeration Z = sum over spins of exp(J * (s0s1 + s2s3 + s0s2 + s1s3) + h * (s0 + s1 + s2 + s3)) is checkable by hand and independent of the gate's reference function.
# CEP:STATUS: complete
# CEP:FAILURE: a log-partition error at or above the tolerance fails.
# CEP:ASSUMES: the shared grid fixture constants and spin mapping.
# CEP:COST: one PRN enumeration of 16 configurations plus 16 hand terms.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_ising_grid_partition_hand_enumeration():
    domains, factors = ising_grid_factors(
        K_TEST_GRID_COUPLING,
        K_TEST_GRID_FIELD,
        K_TEST_GRID_ROWS,
        K_TEST_GRID_COLUMNS,
    )
    graph = build_model(domains, factors)
    prn_log_partition = float(np.log(float(query_partition(graph))))
    hand_partition = 0.0
    for first in K_TEST_SPINS:
        for second in K_TEST_SPINS:
            for third in K_TEST_SPINS:
                for fourth in K_TEST_SPINS:
                    pair_exponent = (
                        first * second
                        + third * fourth
                        + first * third
                        + second * fourth
                    )
                    field_exponent = first + second + third + fourth
                    hand_partition += math.exp(
                        K_TEST_GRID_COUPLING * pair_exponent
                        + K_TEST_GRID_FIELD * field_exponent
                    )
    hand_log_partition = float(np.log(hand_partition))
    log_error = abs(prn_log_partition - hand_log_partition)
    assert log_error < K_PARTITION_LOG_TOLERANCE, (
        f"grid hand log-partition error {log_error}"
    )


# CEP:WHAT: The PRN two-site Potts partition matches the hand value Z = 3 e^J + 6.
# CEP:WHY: The two-site Potts model is one indicator pair factor, so the nine configurations split into three equal-state pairs at weight e^J and six distinct-state pairs at weight 1; the hand value anchors the Potts row's semantics without any reference implementation.
# CEP:STATUS: complete
# CEP:FAILURE: a relative error at or above the tolerance fails.
# CEP:ASSUMES: the shared Potts fixture constants.
# CEP:COST: one PRN enumeration of 9 configurations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_potts_partition_hand_value():
    pair_table = np.exp(K_TEST_POTTS_COUPLING * np.eye(K_TEST_POTTS_STATES))
    graph = build_model([K_TEST_POTTS_STATES, K_TEST_POTTS_STATES], [([0, 1], pair_table)])
    prn_partition = float(query_partition(graph))
    hand_partition = K_TEST_POTTS_STATES * math.exp(K_TEST_POTTS_COUPLING) + K_TEST_POTTS_OFF_COUNT
    relative_error = abs(prn_partition - hand_partition) / hand_partition
    assert relative_error < K_REFERENCE_TOLERANCE, f"potts hand-value relative error {relative_error}"


# CEP:ID: CS-245
# CEP:WHAT: The PRN marginals match the independent exhaustive enumeration on the tiny fixtures (the length-4 chain, the 2x2 grid, and the bimodal double-well chain), variable by variable.
# CEP:WHY: The gate's grid-marginal rows and multimodal rows rest on the independent enumeration's marginal masses; this test certifies that reference against the PRN exact marginals on three different fixtures at test size, including the bimodal one whose center-site marginal is genuinely two-peaked information.
# CEP:STATUS: complete
# CEP:FAILURE: any per-variable marginal error at or above the tolerance fails.
# CEP:ASSUMES: the shared fixture constants and normalized marginals on both sides.
# CEP:COST: three PRN enumerations plus three reference enumerations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_marginals_match_reference_on_fixtures():
    fixtures = (
        ising_chain_factors(
            K_TEST_CHAIN_COUPLING, K_TEST_CHAIN_FIELD, K_TEST_CHAIN_TRANSFER_LENGTH
        ),
        ising_grid_factors(
            K_TEST_GRID_COUPLING,
            K_TEST_GRID_FIELD,
            K_TEST_GRID_ROWS,
            K_TEST_GRID_COLUMNS,
        ),
        double_well_factors(
            K_TEST_DOUBLE_WELL_BARRIER,
            K_TEST_DOUBLE_WELL_COUPLING,
            K_TEST_DOUBLE_WELL_LENGTH,
        ),
    )
    for domains, factors in fixtures:
        graph = build_model(domains, factors)
        prn_marginals = query_marginals(graph)
        _, reference_marginals = reference_enumeration(domains, factors)
        for variable in range(len(domains)):
            error = float(
                jnp.max(
                    jnp.abs(jnp.asarray(reference_marginals[variable]) - prn_marginals[variable])
                )
            )
            assert error < K_REFERENCE_TOLERANCE, (
                f"fixture variable {variable} marginal error {error}"
            )
