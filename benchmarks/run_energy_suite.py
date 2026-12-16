# CEP:FILE: benchmarks/run_energy_suite.py
# CEP:WHAT: The PRN-Energy benchmark gate (design.md section 45): a 1D Ising chain partition against an independent NumPy transfer-matrix reference, 2D Ising and Potts grid partitions plus 2D Ising grid marginals against independent NumPy exhaustive enumeration, and a bimodal double-well chain whose exact joint carries two exactly degenerate modes; every problem prints its own metric, tolerance, and PASS/FAIL row, a summary counts table follows, and the process exits non-zero on any breach.
# CEP:WHY: design.md section 45 declares PRN-Energy (Ising models, Potts models, multimodal distributions, partition-function estimation) a required suite, section 44 forbids collapsing the metrics into one combined score, and section 46.2 mandates independent references; the ground truth here is plain NumPy code (a transfer matrix for the chain, naive exhaustive enumeration for the grids) that shares only the model constants with the PRN side and never calls prn_core itself.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any declared tolerance is breached (the benchmark is a gate, not decoration); build_model raises ValueError through the validation airlock on a malformed fixture.
# CEP:ASSUMES: enumerable state spaces (2^8 chain, 2^9 grid, 3^9 Potts grid, 2^6 double-well chain), float32 PRN kernels against float64 references, and no randomness anywhere in the suite.
# CEP:COST: the references are O(product of domain sizes) plain loops; the transfer matrix is seven 2x2 matrix products; the PRN queries pay the exact kernels' enumeration cost.
# CEP:EVIDENCE: tests/test_energy_suite.py and the recorded gate run of this file.
# CEP:SECURITY: no untrusted input; deterministic constants only (no RNG, no time, no environment reads).

"""PRN-Energy gate: Ising/Potts partitions, grid marginals, and a bimodal chain."""

import sys

import jax.numpy as jnp
import numpy as np

from benchmarks.suite_rows import outcome
from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import marginal_error
from prn_core.evaluation.metrics import total_variation
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals
from prn_core.models.prn import query_partition

# Spin convention of the Ising potential tables (design.md section 2, psi = exp(-E)):
# table index 0 carries spin value -1 and table index 1 carries spin value +1.
K_SPIN_VALUES: tuple = (-1, 1)

# Domain size of one Ising spin (the two spin states of the binary family).
K_SPIN_DOMAIN: int = 2

# Halving divisor that locates the double-well middle sites (the named binary-family
# constant of the magic-number ban).
K_PAIR_TWO: int = 2

# 1D Ising chain problem constants: L=8 spins, coupling J, field h, with unary
# psi(s) = exp(h s) on every site and pair psi(s_i, s_j) = exp(J s_i s_j) on every
# adjacent pair.
K_ISING_CHAIN_LENGTH: int = 8
K_ISING_CHAIN_COUPLING: float = 0.6
K_ISING_CHAIN_FIELD: float = 0.3

# Tolerance of the chain partition row; the metric is the RELATIVE error
# |Z_prn - Z_ref| / Z_ref (documented choice: the PRN enumeration is float32 while the
# transfer reference is float64, so the absolute error scales with Z and the scale-free
# comparison is the relative one).
K_ISING_CHAIN_TOLERANCE: float = 1e-4

# 2D Ising grid problem constants: a 3x3 open-boundary grid (no wraparound), coupling J
# on the right/down neighbor edges, field h on every site.
K_ISING_GRID_ROWS: int = 3
K_ISING_GRID_COLUMNS: int = 3
K_ISING_GRID_COUPLING: float = 0.5
K_ISING_GRID_FIELD: float = 0.2

# Tolerance of the grid partition row (metric: |log Z_prn - log Z_ref|).
K_ISING_GRID_TOLERANCE: float = 1e-4

# Potts grid problem constants: a 3-state domain on the same 3x3 open grid with the
# pairwise indicator potential psi(s_i, s_j) = exp(J * [s_i == s_j]) and no fields.
K_POTTS_STATES: int = 3
K_POTTS_COUPLING: float = 0.7

# Tolerance of the Potts partition row; looser than the Ising row because the float32
# PRN enumeration sums 3^9 = 19683 terms.
K_POTTS_TOLERANCE: float = 1e-3

# Tolerance of the grid marginal rows (marginal error, KL, and TV, worst over spins).
K_ISING_MARGINAL_TOLERANCE: float = 1e-5

# Double-well chain problem constants: L=6 binary sites; the unary barrier A (middle
# sites pull toward state 1, end sites toward state 0) equals the ferromagnetic
# agreement coupling c, which makes the all-zeros configuration and the 001100
# configuration exactly degenerate (both carry weight exp(5c) = exp(2A + 3c)).
K_DOUBLE_WELL_LENGTH: int = 6
K_DOUBLE_WELL_BARRIER: float = 2.0
K_DOUBLE_WELL_COUPLING: float = 2.0

# The declared center variable of the bimodal marginal check; mirror site 3 carries the
# same marginal by the palindrome symmetry of the unary exponents.
K_DOUBLE_WELL_CENTER_VARIABLE: int = 2

# Declared minimum share of the total mass that the two heaviest joint configurations
# must carry (the bimodality witness; the measured share is about 0.65).
# Tolerance of the exact-degeneracy witness row: the two heaviest modes must
# carry equal mass up to float64 rounding when the barrier equals the coupling.
K_DEGENERACY_TOLERANCE: float = 1e-9

K_MODE_SHARE_MIN: float = 0.5

# Tolerance of the double-well marginal rows (marginal error and TV of the center site).
K_DOUBLE_WELL_TOLERANCE: float = 1e-5

# Boolean row encoding: metric 0 passes against tolerance 0, metric 1 fails.
K_BOOLEAN_PASS: float = 0.0
K_BOOLEAN_FAIL: float = 1.0
K_BOOLEAN_TOLERANCE: float = 0.0


# CEP:WHAT: The Ising pair potential table exp(J * s * s') indexed by the two spin table indices.
# CEP:WHY: One constructor keeps the spin-to-index mapping (index 0 is spin -1, index 1 is spin +1) documented in a single place for every Ising fixture on both the PRN side and the reference side.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: coupling is a finite float.
# CEP:COST: four exp evaluations.
# CEP:EVIDENCE: the Ising rows of this suite.
# CEP:SECURITY: no untrusted input.
def spin_pair_table(coupling):
    table = np.empty((K_SPIN_DOMAIN, K_SPIN_DOMAIN), dtype=np.float64)
    for first in range(K_SPIN_DOMAIN):
        for second in range(K_SPIN_DOMAIN):
            table[first, second] = np.exp(
                coupling * K_SPIN_VALUES[first] * K_SPIN_VALUES[second]
            )
    return table


# CEP:WHAT: The Ising unary potential table exp(h * s) indexed by the spin table index.
# CEP:WHY: The field term must enter every site exactly once in both the PRN factors and the transfer-matrix reference; a single table constructor keeps that mapping in one place.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: field is a finite float.
# CEP:COST: two exp evaluations.
# CEP:EVIDENCE: the Ising rows of this suite.
# CEP:SECURITY: no untrusted input.
def spin_unary_table(field):
    table = np.empty((K_SPIN_DOMAIN,), dtype=np.float64)
    for index in range(K_SPIN_DOMAIN):
        table[index] = np.exp(field * K_SPIN_VALUES[index])
    return table


# CEP:WHAT: The open-boundary grid edge list: (site, right neighbor) and (site, down neighbor) pairs over row-major sites with no wraparound.
# CEP:WHY: The 2D Ising and Potts rows need one shared topology; open boundaries keep the state space exactly 2^(rows*columns) with every grid edge listed once.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: positive rows and columns.
# CEP:COST: linear in site count.
# CEP:EVIDENCE: the grid rows of this suite.
# CEP:SECURITY: no untrusted input.
def open_grid_edges(rows, columns):
    edges = []
    for row in range(rows):
        for column in range(columns):
            site = row * columns + column
            if column + 1 < columns:
                edges.append((site, site + 1))
            if row + 1 < rows:
                edges.append((site, site + columns))
    return edges


# CEP:WHAT: The 1D Ising chain fixture: positional domains and the (scope, table) factor list with a unary per site and a pair per adjacent pair.
# CEP:WHY: The chain row feeds exactly this factor list to build_model on the PRN side and to the independent reference, so the two sides share nothing but the model constants.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: positive length.
# CEP:COST: linear in length.
# CEP:EVIDENCE: the chain row of this suite and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def ising_chain_factors(coupling, field, length):
    unary = spin_unary_table(field)
    pair = spin_pair_table(coupling)
    factors = [([site], unary) for site in range(length)]
    factors += [([site, site + 1], pair) for site in range(length - 1)]
    domains = [K_SPIN_DOMAIN] * length
    return domains, factors


# CEP:WHAT: The 2D Ising grid fixture: positional domains, a unary per site, and a pair per open-grid edge.
# CEP:WHY: The grid partition and grid marginal rows need the identical fixture on both sides; the row-major sites and the shared edge list keep the PRN factors and the reference enumeration in exact agreement about the topology.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: positive rows and columns.
# CEP:COST: linear in site count.
# CEP:EVIDENCE: the grid rows of this suite and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def ising_grid_factors(coupling, field, rows, columns):
    site_count = rows * columns
    unary = spin_unary_table(field)
    pair = spin_pair_table(coupling)
    factors = [([site], unary) for site in range(site_count)]
    factors += [
        ([left, right], pair) for left, right in open_grid_edges(rows, columns)
    ]
    domains = [K_SPIN_DOMAIN] * site_count
    return domains, factors


# CEP:WHAT: The Potts grid fixture: positional 3-state domains and one indicator pair factor exp(J * [s_i == s_j]) per open-grid edge, with no unary factors.
# CEP:WHY: The Potts row exercises a domain size above two with the indicator form of the Potts interaction; the diagonal of the shared pair table carries exp(J) and the off-diagonal carries 1.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: positive rows and columns.
# CEP:COST: linear in site count.
# CEP:EVIDENCE: the Potts row of this suite and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def potts_grid_factors(coupling, rows, columns):
    site_count = rows * columns
    pair = np.exp(coupling * np.eye(K_POTTS_STATES))
    factors = [
        ([left, right], pair) for left, right in open_grid_edges(rows, columns)
    ]
    domains = [K_POTTS_STATES] * site_count
    return domains, factors


# CEP:ID: CS-234
# CEP:WHAT: The bimodal double-well chain fixture: unary tables [1, exp(u)] with exponent +A on the two middle sites and -A elsewhere, plus ferromagnetic agreement pair tables exp(c * [x == x']).
# CEP:WHY: The unary landscape is a double well along the chain (state 0 strongly preferred at the ends, state 1 in the middle) and the deliberate equality barrier = coupling makes the all-zeros and the 001100 configurations exactly degenerate top modes (both exp(5c) = exp(2A + 3c)), the cleanest bimodal witness expressible with named constants.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: even length so the two middle sites exist.
# CEP:COST: linear in length.
# CEP:EVIDENCE: the multimodal rows of this suite and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def double_well_factors(barrier, coupling, length):
    if length % K_PAIR_TWO != 0:
        raise ValueError(
            "the double-well fixture requires an even length so the two "
            "middle sites are well-defined"
        )
    half = length // K_PAIR_TWO
    factors = []
    for site in range(length):
        if site == half - 1 or site == half:
            factors.append(
                ([site], np.asarray([1.0, np.exp(barrier)], dtype=np.float64))
            )
        else:
            factors.append(
                ([site], np.asarray([1.0, np.exp(-barrier)], dtype=np.float64))
            )
    pair = np.exp(coupling * np.eye(K_SPIN_DOMAIN))
    factors += [([site, site + 1], pair) for site in range(length - 1)]
    domains = [K_SPIN_DOMAIN] * length
    return domains, factors


# CEP:ID: CS-235
# CEP:WHAT: INDEPENDENT transfer-matrix reference for the 1D Ising chain partition: builds the 2x2 transfer matrix M[i, j] = exp(J s_i s_j + h s_j) and the start vector exp(h s), then returns start^T M^(L-1) ones in plain NumPy float64, touching no prn_core symbol.
# CEP:WHY: design.md section 46.2 demands an independent reference computed by a deliberately different algorithm; folding each site's unary into its entering transition lets the matrix power compute the same Z as the PRN enumeration without ever enumerating an assignment, so the reference shares only the coupling and field constants with the system under test.
# CEP:STATUS: complete
# CEP:FAILURE: none; exact float64 matrix arithmetic.
# CEP:ASSUMES: the shared coupling/field constants and the documented spin mapping (index 0 is spin -1, index 1 is spin +1).
# CEP:COST: length minus one 2x2 matrix products plus constant work.
# CEP:EVIDENCE: tests/test_energy_suite.py::test_ising_chain_partition_matches_transfer_reference and the hand-value test.
# CEP:SECURITY: no untrusted input; pure NumPy, no prn_core.
def reference_chain_transfer_partition(coupling, field, length):
    transfer = np.empty((K_SPIN_DOMAIN, K_SPIN_DOMAIN), dtype=np.float64)
    start_vector = np.empty((K_SPIN_DOMAIN,), dtype=np.float64)
    ones_vector = np.ones((K_SPIN_DOMAIN,), dtype=np.float64)
    for row_index in range(K_SPIN_DOMAIN):
        start_vector[row_index] = np.exp(field * K_SPIN_VALUES[row_index])
        for column_index in range(K_SPIN_DOMAIN):
            transfer[row_index, column_index] = np.exp(
                coupling * K_SPIN_VALUES[row_index] * K_SPIN_VALUES[column_index]
                + field * K_SPIN_VALUES[column_index]
            )
    propagated = np.eye(K_SPIN_DOMAIN, dtype=np.float64)
    for _ in range(length - 1):
        propagated = propagated @ transfer
    return float(start_vector @ propagated @ ones_vector)


# CEP:ID: CS-236
# CEP:WHAT: INDEPENDENT naive exhaustive reference for an arbitrary factor fixture: plain NumPy loops over every mixed-radix assignment multiply the shared factor tables and accumulate the partition and the per-variable marginal masses; no prn_core symbol is touched.
# CEP:WHY: design.md section 46.2's mandate ("Do not use PRN itself to generate its own ground truth"); the deliberately naive double loop has no code path shared with the system under test beyond the model constants, and it serves the grid, Potts, and double-well rows as their exact ground truth.
# CEP:STATUS: complete
# CEP:FAILURE: a zero partition divides through to NaNs; the fixtures are strictly positive by construction.
# CEP:ASSUMES: enumerable domain product and factor scopes inside the domains.
# CEP:COST: O(product of domain sizes times factor count).
# CEP:EVIDENCE: tests/test_energy_suite.py::test_marginals_match_reference_on_fixtures and every grid row of this suite.
# CEP:SECURITY: no untrusted input; pure NumPy, no prn_core.
def reference_enumeration(domains, factors):
    variable_count = len(domains)
    state_count = 1
    for domain_size in domains:
        state_count *= domain_size
    partition = 0.0
    marginals = [np.zeros(domain_size, dtype=np.float64) for domain_size in domains]
    for assignment_index in range(state_count):
        remaining = assignment_index
        digits = []
        for domain_size in domains:
            remaining, digit = divmod(remaining, domain_size)
            digits.append(digit)
        weight = 1.0
        for scope, table in factors:
            weight = weight * table[tuple(digits[variable] for variable in scope)]
        partition += weight
        for variable in range(variable_count):
            marginals[variable][digits[variable]] += weight
    normalized = [marginal / partition for marginal in marginals]
    return float(partition), normalized


# CEP:ID: CS-237
# CEP:WHAT: INDEPENDENT bimodality witness: the share of the total mass carried by the two heaviest joint configurations, computed by the same naive plain-NumPy enumeration with running best and second-best masses; no prn_core symbol is touched.
# CEP:WHY: The multimodal row needs a ground-truth statement that the exact joint is genuinely two-peaked rather than a reviewer's eyeball; the combined mass of the two heaviest configurations is that statement, measured on the reference side only.
# CEP:STATUS: complete
# CEP:FAILURE: a zero-total fixture divides by zero; the double-well fixture is strictly positive by construction.
# CEP:ASSUMES: enumerable domain product and factor scopes inside the domains.
# CEP:COST: O(product of domain sizes times factor count).
# CEP:EVIDENCE: the double_well_bimodal_share and double_well_degeneracy rows of this suite.
# CEP:SECURITY: no untrusted input; pure NumPy, no prn_core.
def reference_top_two_share(domains, factors):
    state_count = 1
    for domain_size in domains:
        state_count *= domain_size
    total_mass = 0.0
    best_mass = 0.0
    second_mass = 0.0
    for assignment_index in range(state_count):
        remaining = assignment_index
        digits = []
        for domain_size in domains:
            remaining, digit = divmod(remaining, domain_size)
            digits.append(digit)
        weight = 1.0
        for scope, table in factors:
            weight = weight * table[tuple(digits[variable] for variable in scope)]
        total_mass += weight
        if weight > best_mass:
            second_mass = best_mass
            best_mass = weight
        elif weight > second_mass:
            second_mass = weight
    return (best_mass + second_mass) / total_mass, best_mass, second_mass


# CEP:ID: CS-238
# CEP:WHAT: The 1D Ising chain partition row: the PRN exact partition through the model facade versus the independent NumPy transfer-matrix reference, reported as the relative error.
# CEP:WHY: design.md section 45 lists Ising models and partition-function estimation as PRN-Energy capabilities; the relative-error metric is the documented scale-free choice for a float32 PRN enumeration against a float64 reference, and the tolerance holds the measured error (about 4.5e-7) with a margin of about 220 times.
# CEP:STATUS: complete
# CEP:FAILURE: the row breaches its tolerance on any partition disagreement; the gate driver then exits non-zero.
# CEP:ASSUMES: the shared chain constants and the documented spin mapping.
# CEP:COST: one PRN exact enumeration plus one 2x2 matrix power.
# CEP:EVIDENCE: the gate run of this file and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def rows_ising_chain_partition():
    domains, factors = ising_chain_factors(
        K_ISING_CHAIN_COUPLING, K_ISING_CHAIN_FIELD, K_ISING_CHAIN_LENGTH
    )
    graph = build_model(domains, factors)
    prn_partition = float(query_partition(graph))
    reference_partition = reference_chain_transfer_partition(
        K_ISING_CHAIN_COUPLING, K_ISING_CHAIN_FIELD, K_ISING_CHAIN_LENGTH
    )
    absolute_error = abs(prn_partition - reference_partition)
    relative_error = absolute_error / reference_partition
    return (
        "ising_chain",
        [
            outcome(
                "ising_chain_partition",
                relative_error,
                K_ISING_CHAIN_TOLERANCE,
                f"Z_prn={prn_partition:.6g} Z_ref={reference_partition:.6g} "
                f"absolute={absolute_error:.3e} relative={relative_error:.3e} "
                "(metric: relative error; reference: NumPy transfer matrix)",
            )
        ],
    )


# CEP:ID: CS-239
# CEP:WHAT: The 2D Ising grid partition row: the PRN exact partition through the model facade versus the independent NumPy exhaustive enumeration, reported as the log-partition error.
# CEP:WHY: design.md section 45 covers Ising models on general topologies and the log scale is the natural metric of a partition (the absolute error would scale with Z, the log error is O(1) in the state-space size); the measured error is about 1.1e-7 against the 1e-4 tolerance.
# CEP:STATUS: complete
# CEP:FAILURE: the row breaches its tolerance on any partition disagreement; the gate driver then exits non-zero.
# CEP:ASSUMES: the shared grid constants and the documented spin mapping.
# CEP:COST: one PRN exact enumeration plus one 2^(rows*columns) reference enumeration.
# CEP:EVIDENCE: the gate run of this file and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def rows_ising_grid_partition():
    domains, factors = ising_grid_factors(
        K_ISING_GRID_COUPLING,
        K_ISING_GRID_FIELD,
        K_ISING_GRID_ROWS,
        K_ISING_GRID_COLUMNS,
    )
    graph = build_model(domains, factors)
    prn_log_partition = float(np.log(float(query_partition(graph))))
    reference_partition, _ = reference_enumeration(domains, factors)
    reference_log_partition = float(np.log(reference_partition))
    log_error = abs(prn_log_partition - reference_log_partition)
    return (
        "ising_grid",
        [
            outcome(
                "ising_grid_partition",
                log_error,
                K_ISING_GRID_TOLERANCE,
                f"log Z_prn={prn_log_partition:.6g} "
                f"log Z_ref={reference_log_partition:.6g} "
                "(metric: |log Z_prn - log Z_ref|; "
                f"reference: naive NumPy enumeration over 2^{K_ISING_GRID_ROWS * K_ISING_GRID_COLUMNS} spin configurations)",
            )
        ],
    )


# CEP:ID: CS-240
# CEP:WHAT: The Potts grid partition row: the PRN exact partition of the 3-state Potts model on the 3x3 open grid versus the independent NumPy exhaustive enumeration over 3^9 configurations, reported as the log-partition error.
# CEP:WHY: design.md section 45 lists Potts models as a PRN-Energy capability and the domain size above two is what distinguishes it from the Ising rows; the looser 1e-3 tolerance is the declared allowance that the float32 PRN enumeration sums 19683 terms (measured error about 5.3e-8).
# CEP:STATUS: complete
# CEP:FAILURE: the row breaches its tolerance on any partition disagreement; the gate driver then exits non-zero.
# CEP:ASSUMES: the shared Potts constants.
# CEP:COST: one PRN exact enumeration plus one 3^(rows*columns) reference enumeration.
# CEP:EVIDENCE: the gate run of this file and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def rows_potts_grid_partition():
    domains, factors = potts_grid_factors(
        K_POTTS_COUPLING, K_ISING_GRID_ROWS, K_ISING_GRID_COLUMNS
    )
    graph = build_model(domains, factors)
    prn_log_partition = float(np.log(float(query_partition(graph))))
    reference_partition, _ = reference_enumeration(domains, factors)
    reference_log_partition = float(np.log(reference_partition))
    log_error = abs(prn_log_partition - reference_log_partition)
    return (
        "potts_grid",
        [
            outcome(
                "potts_grid_partition",
                log_error,
                K_POTTS_TOLERANCE,
                f"log Z_prn={prn_log_partition:.6g} "
                f"log Z_ref={reference_log_partition:.6g} "
                "(metric: |log Z_prn - log Z_ref|; "
                f"reference: naive NumPy enumeration over 3^{K_ISING_GRID_ROWS * K_ISING_GRID_COLUMNS} configurations)",
            )
        ],
    )


# CEP:ID: CS-241
# CEP:WHAT: The 2D Ising grid marginal rows: the PRN exact marginals through the model facade versus the marginal masses accumulated by the independent NumPy enumeration, reported as three rows (marginal error, KL, TV), each the worst over the nine spins.
# CEP:WHY: design.md section 44 lists marginal error, KL, and TV as the inference-accuracy dimension and forbids collapsing them into one score; the worst-over-spins aggregation keeps every row a per-problem measurement while staying compact, and the measured values (about 1.2e-7, 7.9e-8, 9.7e-8) sit about 84 times below the tolerance.
# CEP:STATUS: complete
# CEP:FAILURE: any row breaches its tolerance on a marginal disagreement; the gate driver then exits non-zero.
# CEP:ASSUMES: the shared grid constants and normalized marginals on both sides.
# CEP:COST: one PRN exact marginal enumeration plus one 2^9 reference enumeration.
# CEP:EVIDENCE: the gate run of this file and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def rows_ising_grid_marginals():
    domains, factors = ising_grid_factors(
        K_ISING_GRID_COUPLING,
        K_ISING_GRID_FIELD,
        K_ISING_GRID_ROWS,
        K_ISING_GRID_COLUMNS,
    )
    graph = build_model(domains, factors)
    prn_marginals = query_marginals(graph)
    _, reference_marginals = reference_enumeration(domains, factors)
    worst_error = 0.0
    worst_kl = 0.0
    worst_tv = 0.0
    for variable in range(len(domains)):
        reference_row = jnp.asarray(reference_marginals[variable])
        prn_row = prn_marginals[variable]
        worst_error = max(
            worst_error, float(marginal_error(reference_row, prn_row))
        )
        worst_kl = max(worst_kl, float(kl_divergence(reference_row, prn_row)))
        worst_tv = max(worst_tv, float(total_variation(reference_row, prn_row)))
    return (
        "ising_marginals",
        [
            outcome(
                "ising_grid_marginal_error",
                worst_error,
                K_ISING_MARGINAL_TOLERANCE,
                f"worst marginal error over {K_ISING_GRID_ROWS * K_ISING_GRID_COLUMNS} spins {worst_error:.3e} "
                "(reference: naive NumPy enumeration)",
            ),
            outcome(
                "ising_grid_marginal_kl",
                worst_kl,
                K_ISING_MARGINAL_TOLERANCE,
                f"worst KL over {K_ISING_GRID_ROWS * K_ISING_GRID_COLUMNS} spins {worst_kl:.3e} "
                "(reference: naive NumPy enumeration)",
            ),
            outcome(
                "ising_grid_marginal_tv",
                worst_tv,
                K_ISING_MARGINAL_TOLERANCE,
                f"worst TV over {K_ISING_GRID_ROWS * K_ISING_GRID_COLUMNS} spins {worst_tv:.3e} "
                "(reference: naive NumPy enumeration)",
            ),
        ],
    )


# CEP:ID: CS-242
# CEP:WHAT: The multimodal double-well rows: the PRN marginal of the declared center variable versus the independent NumPy enumeration (marginal error and TV), the boolean bimodality row whose metric is 0 exactly when the two heaviest reference configurations carry at least the declared minimum share of the total mass, and the exact-degeneracy row measuring the log-ratio gap of the two heaviest mode masses.
# CEP:WHY: design.md section 45 lists multimodal distributions as a PRN-Energy capability; the double-well fixture has two exactly degenerate modes (all-zeros and 001100), so the center site's marginal is the sharp inference question (about 0.4/0.6 by the reference); the top-two share (measured about 0.65 against the 0.5 threshold) witnesses mass concentration in two modes, and the degeneracy log-ratio row is the witness that catches a drifted barrier or coupling (a share-only row would keep passing while one mode dominates).
# CEP:STATUS: complete
# CEP:FAILURE: any row breaches its tolerance; the boolean row fails when the fixture stops being bimodal at the declared share threshold, and the degeneracy row fails when the two heaviest modes are no longer equal up to float64 rounding.
# CEP:ASSUMES: the shared double-well constants, normalized marginals on both sides.
# CEP:COST: one PRN exact marginal enumeration plus two 2^6 reference enumerations.
# CEP:EVIDENCE: the gate run of this file and tests/test_energy_suite.py.
# CEP:SECURITY: no untrusted input.
def rows_double_well():
    domains, factors = double_well_factors(
        K_DOUBLE_WELL_BARRIER, K_DOUBLE_WELL_COUPLING, K_DOUBLE_WELL_LENGTH
    )
    graph = build_model(domains, factors)
    prn_marginals = query_marginals(graph)
    _, reference_marginals = reference_enumeration(domains, factors)
    center = K_DOUBLE_WELL_CENTER_VARIABLE
    reference_row = jnp.asarray(reference_marginals[center])
    prn_row = prn_marginals[center]
    marginal_error_value = float(marginal_error(reference_row, prn_row))
    tv_value = float(total_variation(reference_row, prn_row))
    top_two_share, best_mass, second_mass = reference_top_two_share(
        domains, factors
    )
    bimodal_metric = (
        K_BOOLEAN_PASS if top_two_share >= K_MODE_SHARE_MIN else K_BOOLEAN_FAIL
    )
    degeneracy_gap = abs(float(np.log(best_mass)) - float(np.log(second_mass)))
    return (
        "multimodal",
        [
            outcome(
                "double_well_center_marginal_error",
                marginal_error_value,
                K_DOUBLE_WELL_TOLERANCE,
                f"center marginal error {marginal_error_value:.3e} "
                "(reference: naive NumPy enumeration)",
            ),
            outcome(
                "double_well_center_marginal_tv",
                tv_value,
                K_DOUBLE_WELL_TOLERANCE,
                f"center marginal TV {tv_value:.3e} "
                "(reference: naive NumPy enumeration)",
            ),
            outcome(
                "double_well_bimodal_share",
                bimodal_metric,
                K_BOOLEAN_TOLERANCE,
                f"top-two share {top_two_share:.6g} "
                f"threshold {K_MODE_SHARE_MIN:.6g} "
                "(boolean row: metric 0 passes; the two heaviest configurations are "
                "all-zeros and 001100)",
            ),
            outcome(
                "double_well_degeneracy",
                degeneracy_gap,
                K_DEGENERACY_TOLERANCE,
                f"best mass {best_mass:.6g} second mass {second_mass:.6g} "
                f"log-ratio gap {degeneracy_gap:.3e} "
                "(the barrier-equals-coupling construction makes the two modes "
                "exactly degenerate, so a drifted barrier or coupling fails here)",
            ),
        ],
    )


# CEP:ID: CS-243
# CEP:WHAT: Runs the full PRN-Energy gate: every family's per-problem rows are printed with metrics and tolerances under the [PRN-Energy] header, the summary counts table follows, and the count of breached rows is returned as the gate verdict.
# CEP:WHY: design.md section 44 (no single combined score; per-problem metrics per family) and the gate contract: the process exits non-zero exactly when a declared tolerance is breached.
# CEP:STATUS: complete
# CEP:FAILURE: returns the number of failed rows; the caller exits non-zero on a positive count.
# CEP:ASSUMES: the prn_core exact kernels are present (a missing subsystem raises through the adapter-free direct imports).
# CEP:COST: the sum of the row costs (dominated by the 3^9 Potts reference enumeration).
# CEP:EVIDENCE: the recorded gate run of this file.
# CEP:SECURITY: no untrusted input; deterministic constants only.
def run_energy_suite():
    failed_rows = 0
    summaries = []
    print("[PRN-Energy]")
    for family in (
        rows_ising_chain_partition,
        rows_ising_grid_partition,
        rows_potts_grid_partition,
        rows_ising_grid_marginals,
        rows_double_well,
    ):
        name, rows = family()
        for row in rows:
            marker = "PASS" if row.passed else "FAIL"
            print(
                f"  {row.problem}: metric={row.metric:.6g} "
                f"tolerance={row.tolerance:.6g} {marker}"
            )
            print(f"    {row.detail}")
        summaries.append((name, rows))
        failed_rows += len([row for row in rows if not row.passed])
    print("[PRN-Energy summary]")
    total_problems = 0
    total_passed = 0
    for name, rows in summaries:
        print_summary(name, rows)
        total_problems += len(rows)
        total_passed += len([row for row in rows if row.passed])
    print(
        f"  total: problems={total_problems} passed={total_passed} "
        f"failed={total_problems - total_passed}"
    )
    return failed_rows


# CEP:WHAT: Prints the per-family summary counts line for one family's rows.
# CEP:WHY: design.md section 44 requires the summary to stay per-family (no collapsed score), so the table aggregates only counts, never metrics.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: rows carry their pass flag.
# CEP:COST: constant.
# CEP:EVIDENCE: this suite's printed report.
# CEP:SECURITY: no untrusted input.
def print_summary(name, rows):
    passed_count = len([row for row in rows if row.passed])
    failed_count = len(rows) - passed_count
    print(
        f"  {name}: problems={len(rows)} passed={passed_count} "
        f"failed={failed_count}"
    )


if __name__ == "__main__":
    failed_count = run_energy_suite()
    if failed_count > 0:
        print(f"ENERGY GATE FAILED: {failed_count} breached rows")
        sys.exit(1)
    print("energy gate passed: all declared tolerances held")
