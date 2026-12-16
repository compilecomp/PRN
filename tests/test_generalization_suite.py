# CEP:FILE: tests/test_generalization_suite.py
# CEP:WHAT: Tests of the PRN-Generalization suite fixtures: deterministic family generation, the star-topology reference against PRN on a tiny hand-checkable star with a hand-derived hub marginal, the skewed-family reference agreement, the misspecification fixture agreement on the same wrong model, the incomplete-evidence conditional agreement on a three-variable chain, and the impossible-evidence zero mass detected on both sides.
# CEP:WHY: design.md section 45 defines the PRN-Generalization bullets and section 46.2 mandates independent references with exact answers wherever they can be calculated; every fixture is small enough to hand-check (declared tables and declared evidence), so a disagreement localizes to one mechanism instead of hiding in generator noise.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any agreement error above the tolerance, any nonzero impossible-evidence mass, or a drifted hand-derived marginal value fails.
# CEP:ASSUMES: the gate module's independent reference functions and fixture constants (plain NumPy references with no prn_core code inside them).
# CEP:COST: enumerations of at most 72 joint assignments per fixture (the star family fixture dominates).
# CEP:EVIDENCE: CI run of this file and benchmarks/run_generalization_suite.py.
# CEP:SECURITY: no untrusted input; deterministic fixtures only.

"""PRN-Generalization suite tests: fixture-level agreement with the independent reference."""

import jax.numpy as jnp
import numpy as np

from benchmarks.run_generalization_suite import build_family_instance
from benchmarks.run_generalization_suite import evidence_indicator_factors
from benchmarks.run_generalization_suite import impossible_evidence_network
from benchmarks.run_generalization_suite import K_IMPOSSIBLE_EVIDENCE
from benchmarks.run_generalization_suite import K_STAR_FAMILY
from benchmarks.run_generalization_suite import K_TABLE_FAMILY_SKEWED
from benchmarks.run_generalization_suite import misspecified_network
from benchmarks.run_generalization_suite import prn_marginal_rows
from benchmarks.run_generalization_suite import reference_conditional_table
from benchmarks.run_generalization_suite import reference_marginal_rows
from prn_core.models.prn import build_model
from prn_core.models.prn import query_conditional
from prn_core.models.prn import query_partition

# Fixture tolerance: the suite's declared family tolerance (float32 PRN against the float64 reference).
K_TEST_TOLERANCE: float = 1e-5

# Skewed-family test seed (distinct from the gate's row seeds).
K_TEST_SKEWED_SEED: int = 3501

# Hand-checkable star fixture: a binary hub with three binary leaves and declared pair tables.
K_STAR_HAND_HUB: int = 0
K_STAR_HAND_LEAF_ONE: int = 1
K_STAR_HAND_LEAF_TWO: int = 2
K_STAR_HAND_LEAF_THREE: int = 3
K_STAR_HAND_DOMAINS: tuple = (2, 2, 2, 2)
K_STAR_HAND_TABLE_ONE: np.ndarray = np.asarray([[0.7, 0.1], [0.2, 0.4]], dtype=np.float64)
K_STAR_HAND_TABLE_TWO: np.ndarray = np.asarray([[0.3, 0.5], [0.1, 0.3]], dtype=np.float64)
K_STAR_HAND_TABLE_THREE: np.ndarray = np.asarray([[0.2, 0.6], [0.4, 0.2]], dtype=np.float64)
# Hand-derived hub marginal: the leaves marginalize out independently, so P(H=1) is proportional to the product of the hub row sums (0.6 * 0.4 * 0.6 versus 0.8 * 0.8 * 0.8), giving 0.144 / 0.656.
K_STAR_HAND_HUB_MASS_ONE: float = 0.144 / 0.656

# Three-variable chain fixture for the incomplete-evidence conditional.
K_TEST_CHAIN_ROOT: int = 0
K_TEST_CHAIN_MIDDLE: int = 1
K_TEST_CHAIN_TAIL: int = 2
K_TEST_CHAIN_DOMAINS: tuple = (2, 2, 2)
K_TEST_CHAIN_PRIOR: np.ndarray = np.asarray([0.6, 0.4], dtype=np.float64)
K_TEST_CHAIN_PAIR_AB: np.ndarray = np.asarray([[0.8, 0.2], [0.3, 0.7]], dtype=np.float64)
K_TEST_CHAIN_PAIR_BC: np.ndarray = np.asarray([[0.5, 0.5], [0.1, 0.9]], dtype=np.float64)
# Declared incomplete evidence: only the tail variable is observed (value 1), leaving variables 0 and 1 free.
K_TEST_CHAIN_EVIDENCE: dict = {K_TEST_CHAIN_TAIL: 1}

# Exact-zero mass convention of the impossible-evidence test (IEEE zero propagation).
K_EXACT_ZERO_MASS: float = 0.0


# CEP:WHAT: The same seed generates identical star-family instances (domains, scopes, and tables).
# CEP:WHY: The reproducibility requirements of design.md section 14 and standard.md 28.3 (fixed seeds, no hidden state) must hold for the generalization generator before any agreement number is trusted.
# CEP:STATUS: complete
# CEP:FAILURE: any drift between same-seed generations fails.
# CEP:ASSUMES: the declared family constants.
# CEP:COST: two instance constructions.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: deterministic generation.
# CEP:ID: CS-258
def test_family_generation_is_deterministic():
    first = build_family_instance(
        K_STAR_FAMILY, K_TEST_SKEWED_SEED, K_TABLE_FAMILY_SKEWED
    )
    second = build_family_instance(
        K_STAR_FAMILY, K_TEST_SKEWED_SEED, K_TABLE_FAMILY_SKEWED
    )
    assert first[0] == second[0]
    for scope_first, scope_second in zip(first[1], second[1]):
        assert scope_first[0] == scope_second[0]
        assert np.array_equal(scope_first[1], scope_second[1])


# CEP:WHAT: The hand-checkable star fixture: the hub with its three leaf pair tables.
# CEP:WHY: The star-topology agreement test needs a tiny fixture whose tables are declared constants so the hub marginal is hand-derivable (the leaves marginalize out independently).
# CEP:STATUS: complete
# CEP:FAILURE: none; the fixture is deterministic.
# CEP:ASSUMES: the declared hand-check constants.
# CEP:COST: constant-time fixture construction.
# CEP:EVIDENCE: test_star_hand_check_reference_agreement.
# CEP:SECURITY: no untrusted input.
def star_hand_check_network():
    factors = [
        ([K_STAR_HAND_HUB, K_STAR_HAND_LEAF_ONE], K_STAR_HAND_TABLE_ONE),
        ([K_STAR_HAND_HUB, K_STAR_HAND_LEAF_TWO], K_STAR_HAND_TABLE_TWO),
        ([K_STAR_HAND_HUB, K_STAR_HAND_LEAF_THREE], K_STAR_HAND_TABLE_THREE),
    ]
    return list(K_STAR_HAND_DOMAINS), factors


# CEP:WHAT: The star-topology reference agrees with PRN on the tiny hand-checkable star, and the PRN hub marginal matches the hand-derived row-sum value.
# CEP:WHY: design.md section 45 unseen graph topologies are validated on a fixture small enough to check by hand; the hand-derived constant anchors the independent reference itself (not just the agreement) so a shared bug on both sides cannot pass silently.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal error above the tolerance or a drifted hand-derived hub value fails.
# CEP:ASSUMES: the declared hand-check fixture.
# CEP:COST: one enumeration per side over 16 assignments.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_star_hand_check_reference_agreement():
    domains, factors = star_hand_check_network()
    reference = reference_marginal_rows(domains, factors)
    prn = prn_marginal_rows(domains, factors)
    for variable in range(len(domains)):
        error = float(jnp.max(jnp.abs(jnp.asarray(reference[variable]) - prn[variable])))
        assert error < K_TEST_TOLERANCE
    hub_mass_one = float(prn[K_STAR_HAND_HUB][1])
    assert abs(hub_mass_one - K_STAR_HAND_HUB_MASS_ONE) < K_TEST_TOLERANCE


# CEP:WHAT: The skewed-family reference agrees with PRN on a generated star instance (entries p = 0.02 + 0.96 * u^3 concentrated near 0/1).
# CEP:WHY: design.md section 45 distribution shift requires the skewed family's near-0/1 entries to be handled exactly by both sides before the gate's shift rows are trusted.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal error above the tolerance fails.
# CEP:ASSUMES: the declared family and skew constants.
# CEP:COST: one enumeration per side.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: deterministic generation.
def test_skewed_family_reference_agreement():
    domains, factors = build_family_instance(
        K_STAR_FAMILY, K_TEST_SKEWED_SEED, K_TABLE_FAMILY_SKEWED
    )
    reference = reference_marginal_rows(domains, factors)
    prn = prn_marginal_rows(domains, factors)
    for variable in range(len(domains)):
        error = float(jnp.max(jnp.abs(jnp.asarray(reference[variable]) - prn[variable])))
        assert error < K_TEST_TOLERANCE


# CEP:WHAT: PRN and the independent reference enumerate the SAME deliberately wrong model and agree: the misspecification fixture's BC factor is replaced by the declared wrong table.
# CEP:WHY: design.md section 45 misspecified factors: the measured property is agreement on the same misspecified model, so PRN must compute the wrong model exactly (a silent repair would break the agreement and fail this test).
# CEP:STATUS: complete
# CEP:FAILURE: any marginal error above the tolerance fails (a disagreement means a kernel defect or an undocumented repair).
# CEP:ASSUMES: the misspecification fixture.
# CEP:COST: one enumeration per side over 8 assignments.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_misspecified_fixture_agreement():
    domains, factors = misspecified_network()
    reference = reference_marginal_rows(domains, factors)
    prn = prn_marginal_rows(domains, factors)
    for variable in range(len(domains)):
        error = float(jnp.max(jnp.abs(jnp.asarray(reference[variable]) - prn[variable])))
        assert error < K_TEST_TOLERANCE


# CEP:WHAT: The three-variable chain fixture: the prior, the AB pair, and the BC pair tables.
# CEP:WHY: The incomplete-evidence conditional test needs a fully declared three-variable network so the conditioning arithmetic is hand-checkable.
# CEP:STATUS: complete
# CEP:FAILURE: none; the fixture is deterministic.
# CEP:ASSUMES: the declared chain constants.
# CEP:COST: constant-time fixture construction.
# CEP:EVIDENCE: test_incomplete_evidence_conditional_agreement.
# CEP:SECURITY: no untrusted input.
def chain_fixture_network():
    factors = [
        ([K_TEST_CHAIN_ROOT], K_TEST_CHAIN_PRIOR),
        ([K_TEST_CHAIN_ROOT, K_TEST_CHAIN_MIDDLE], K_TEST_CHAIN_PAIR_AB),
        ([K_TEST_CHAIN_MIDDLE, K_TEST_CHAIN_TAIL], K_TEST_CHAIN_PAIR_BC),
    ]
    return list(K_TEST_CHAIN_DOMAINS), factors


# CEP:WHAT: The incomplete-evidence conditional agreement: PRN query_conditional over the free variables matches the independent reference conditioning on the three-variable chain with only the tail observed.
# CEP:WHY: design.md section 45 incomplete evidence: the conditional over the free variables must agree entrywise between the two sides, and the reference evidence mass must be strictly positive (the conditioning precondition).
# CEP:STATUS: complete
# CEP:FAILURE: a conditional error above the tolerance or non-positive evidence mass fails.
# CEP:ASSUMES: the declared chain fixture and evidence.
# CEP:COST: one conditional enumeration per side.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_incomplete_evidence_conditional_agreement():
    domains, factors = chain_fixture_network()
    reference_table, mass = reference_conditional_table(
        domains, factors, K_TEST_CHAIN_EVIDENCE
    )
    prn_table = query_conditional(build_model(domains, factors), K_TEST_CHAIN_EVIDENCE)
    error = float(jnp.max(jnp.abs(jnp.asarray(reference_table) - prn_table)))
    assert error < K_TEST_TOLERANCE
    assert mass > K_EXACT_ZERO_MASS


# CEP:WHAT: Both sides report the impossible evidence as exactly zero mass: the reference conditional mass and the PRN clamped-graph partition function.
# CEP:WHY: design.md section 45 incomplete evidence covers the zero-mass precondition: evidence hitting the fixture's exact zero table entry must be detected (never a silent NaN), and the clamped partition is the PRN-side detector.
# CEP:STATUS: complete
# CEP:FAILURE: any nonzero mass on either side fails the test.
# CEP:ASSUMES: the impossible-evidence fixture with its exact zero entry.
# CEP:COST: one reference enumeration plus one clamped-graph partition.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-259
def test_impossible_evidence_zero_mass_both_sides():
    domains, factors = impossible_evidence_network()
    _, reference_mass = reference_conditional_table(
        domains, factors, K_IMPOSSIBLE_EVIDENCE
    )
    clamped = build_model(
        domains, factors + evidence_indicator_factors(domains, K_IMPOSSIBLE_EVIDENCE)
    )
    partition = float(query_partition(clamped))
    assert reference_mass == K_EXACT_ZERO_MASS
    assert partition == K_EXACT_ZERO_MASS
