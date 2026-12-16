# CEP:FILE: tests/test_baseline_suite.py
# CEP:WHAT: The external-baseline suite tests: the independent references of the baseline gate (the dense Gaussian-chain inverse, the latent-grid Bayes loop, the exhaustive Ising enumeration) pinned against the PRN kernels, the loopy BP exactness-on-trees check, the mean-field bound soundness, the pgmpy state-order helper, and the structural well-formedness of the cheap baseline families.
# CEP:WHY: design.md sections 46.2 and 47: the baseline comparisons are only meaningful when the shared references are themselves verified against the exact kernels and the structural facts (bound soundness, tree exactness, state ordering) are pinned; tests keep the gate honest between recorded runs.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: pytest exits non-zero on the first failed assertion; absent pgmpy skips its single state-order test as UNSUPPORTED per the design.md section 19 precedent.
# CEP:ASSUMES: the prn_core kernels, the gate fixture constants, and optionally the external baseline libraries.
# CEP:COST: sub-second per test; the full file stays under ten seconds without the numpyro budgets (those run in the gate itself).
# CEP:EVIDENCE: the recorded baseline gate run and its JSON record.
# CEP:SECURITY: no untrusted input; fixed seeds and constants only.

"""External-baseline suite tests: PRN and the baselines against the shared references."""

import numpy as np
import pytest

from benchmarks.run_baseline_suite import beta_fixture_flips
from benchmarks.run_baseline_suite import dense_chain_marginals
from benchmarks.run_baseline_suite import enumerate_ising_grid
from benchmarks.run_baseline_suite import grid_edges
from benchmarks.run_baseline_suite import latent_continuous_mean
from benchmarks.run_baseline_suite import latent_grid_posterior
from benchmarks.run_baseline_suite import loopy_bp_marginals
from benchmarks.run_baseline_suite import mean_field_beliefs
from benchmarks.run_baseline_suite import mf_log_partition_bound
from benchmarks.run_baseline_suite import optional_import
from benchmarks.run_baseline_suite import K_CHAIN_MEANS
from benchmarks.run_baseline_suite import K_CHAIN_TRANSITION_VARIANCES
from benchmarks.run_baseline_suite import K_CHAIN_VARIANCES
from benchmarks.run_baseline_suite import K_ISING_GRID_COLUMNS
from benchmarks.run_baseline_suite import K_ISING_GRID_COUPLING
from benchmarks.run_baseline_suite import K_ISING_GRID_FIELD
from benchmarks.run_baseline_suite import K_ISING_GRID_ROWS
from benchmarks.run_baseline_suite import K_ISING_SPIN_OFF
from benchmarks.run_baseline_suite import K_ISING_SPIN_ON
from benchmarks.run_baseline_suite import K_LATENT_GRID_HIGH
from benchmarks.run_baseline_suite import K_LATENT_GRID_LOW
from benchmarks.run_baseline_suite import K_LATENT_GRID_POINTS
from benchmarks.run_baseline_suite import K_LATENT_NOISE_VARIANCE
from benchmarks.run_baseline_suite import K_LATENT_OBSERVATION

from prn_core.distributions.gaussian import chain_gaussian_marginals
from prn_core.distributions.gaussian import pairwise_information_potential
from prn_core.distributions.gaussian import unary_information_potential

K_TEST_REFERENCE_TOLERANCE: float = 1e-6
K_TEST_ISING_TOLERANCE: float = 1e-7
K_TEST_CONTAINMENT_GRID_STEPS: int = 6
K_TEST_CONTAINMENT_STEP: float = 0.002


# CEP:WHAT: Checks that the dense NumPy precision-inverse reference agrees with the PRN chain kernels on the shared five-node fixture.
# CEP:WHY: design.md section 46.2: the baseline gate's ground truth must be an independent implementation, and this test pins that independence to the PRN kernels so a regression on either side surfaces here.
# CEP:STATUS: complete
# CEP:FAILURE: the test fails if either implementation drifts beyond the float32/float64 tolerance.
# CEP:ASSUMES: the chain kernels and the fixture constants.
# CEP:COST: one 5x5 inversion and one kernel call.
# CEP:EVIDENCE: the recorded gate run.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-279
def test_dense_chain_reference_agrees_with_prn():
    reference_means, reference_stds = dense_chain_marginals(
        K_CHAIN_MEANS, K_CHAIN_VARIANCES, K_CHAIN_TRANSITION_VARIANCES
    )
    unary = [
        unary_information_potential(mean, variance)
        for mean, variance in zip(K_CHAIN_MEANS, K_CHAIN_VARIANCES)
    ]
    pairwise = [
        pairwise_information_potential(tau)
        for tau in K_CHAIN_TRANSITION_VARIANCES
    ]
    prn_means, prn_variances = chain_gaussian_marginals(unary, pairwise)
    assert np.max(np.abs(np.asarray(prn_means) - reference_means)) < (
        K_TEST_REFERENCE_TOLERANCE
    )
    assert np.max(
        np.abs(np.sqrt(np.asarray(prn_variances)) - reference_stds)
    ) < K_TEST_REFERENCE_TOLERANCE


# CEP:WHAT: Checks the latent-grid posterior reference: the mean lies inside the grid interval and the weights sum to one.
# CEP:WHY: design.md section 46.2: the scipy Bayes loop is the ground truth of the latent rows; its normalization and support are preconditions for using it as a reference.
# CEP:STATUS: complete
# CEP:FAILURE: fails when the weights are not a distribution or the mean escapes the grid.
# CEP:ASSUMES: the latent fixture constants.
# CEP:COST: one 21-point Bayes loop.
# CEP:EVIDENCE: the latent rows of the recorded gate run.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-280
def test_latent_grid_reference_mean():
    grid = np.linspace(
        K_LATENT_GRID_LOW, K_LATENT_GRID_HIGH, K_LATENT_GRID_POINTS
    )
    weights, mean = latent_grid_posterior(
        grid, K_LATENT_OBSERVATION, K_LATENT_NOISE_VARIANCE
    )
    assert abs(float(weights.sum()) - 1.0) < K_TEST_REFERENCE_TOLERANCE
    assert K_LATENT_GRID_LOW < mean < K_LATENT_GRID_HIGH
    continuous = latent_continuous_mean(
        K_LATENT_GRID_LOW,
        K_LATENT_GRID_HIGH,
        K_LATENT_OBSERVATION,
        K_LATENT_NOISE_VARIANCE,
    )
    assert abs(continuous - mean) < 0.05


# CEP:WHAT: Checks that the Beta-Bernoulli fixture regenerates the gate's fixed dataset (40 flips at p 0.7, seed 20260704) and that its success count is the recorded 26.
# CEP:WHY: design.md section 47 equivalent problem definitions: the NumPyro model must observe the same dataset as the PRN gate; this test pins the dataset identity.
# CEP:STATUS: complete
# CEP:FAILURE: fails when the RandomState stream or the constants drift.
# CEP:ASSUMES: numpy RandomState bit stability across the pinned versions.
# CEP:COST: one binomial draw block.
# CEP:EVIDENCE: the Bayesian rows of the recorded gate run (posterior Beta(27, 15)).
# CEP:SECURITY: fixed seed only.
def test_beta_fixture_matches_gate():
    flips = beta_fixture_flips()
    assert len(flips) == 40
    assert int(flips.sum()) == 26


# CEP:WHAT: Checks that the exhaustive Ising enumeration reference matches the PRN exact kernels on the shared 3x3 grid fixture.
# CEP:WHY: design.md section 46.2: the loopy BP and mean-field rows are judged against this enumeration; pinning it against PRN's own exact kernels certifies that both exact systems solve the identical problem.
# CEP:STATUS: complete
# CEP:FAILURE: fails if either exact system drifts beyond the float32/float64 tolerance.
# CEP:ASSUMES: the energy fixture constants.
# CEP:COST: one 512-assignment enumeration and one PRN query.
# CEP:EVIDENCE: the prn_exact_control row of the recorded gate run.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-281
def test_ising_enumeration_matches_prn():
    from benchmarks.run_energy_suite import ising_grid_factors
    from prn_core.models.prn import build_model
    from prn_core.models.prn import query_marginals

    sites = K_ISING_GRID_ROWS * K_ISING_GRID_COLUMNS
    marginals, _ = enumerate_ising_grid(
        K_ISING_GRID_ROWS,
        K_ISING_GRID_COLUMNS,
        K_ISING_GRID_COUPLING,
        K_ISING_GRID_FIELD,
    )
    graph = build_model(
        [2] * sites,
        ising_grid_factors(
            K_ISING_GRID_COUPLING,
            K_ISING_GRID_FIELD,
            K_ISING_GRID_ROWS,
            K_ISING_GRID_COLUMNS,
        )[1],
    )
    prn = query_marginals(graph)
    prn_marginals = np.array([[float(q[0]), float(q[1])] for q in prn])
    assert np.max(np.abs(prn_marginals - marginals)) < K_TEST_ISING_TOLERANCE


# CEP:WHAT: Checks that the mean-field log-partition bound never exceeds the exact log partition on the fixture, and that loopy BP is strictly more accurate than mean field on the same fixture.
# CEP:WHY: design.md section 47: the baselines' own claimed quantities are part of the comparison; the bound soundness and the accuracy ordering are the two structural facts the rows assert.
# CEP:STATUS: complete
# CEP:FAILURE: fails when the bound is violated or BP is not the more accurate approximate method here.
# CEP:ASSUMES: the energy fixture constants.
# CEP:COST: sub-second iterations.
# CEP:EVIDENCE: the bp-mf family rows of the recorded gate run.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-282
def test_bp_and_mean_field_structure():
    edges, neighbors = grid_edges(
        K_ISING_GRID_ROWS, K_ISING_GRID_COLUMNS
    )
    exact_marginals, exact_log_z = enumerate_ising_grid(
        K_ISING_GRID_ROWS,
        K_ISING_GRID_COLUMNS,
        K_ISING_GRID_COUPLING,
        K_ISING_GRID_FIELD,
    )
    unary = np.exp(
        K_ISING_GRID_FIELD * np.array([K_ISING_SPIN_OFF, K_ISING_SPIN_ON])
    )
    pair = np.exp(
        K_ISING_GRID_COUPLING
        * np.outer(
            [K_ISING_SPIN_OFF, K_ISING_SPIN_ON],
            [K_ISING_SPIN_OFF, K_ISING_SPIN_ON],
        )
    )
    beliefs = loopy_bp_marginals(
        edges, neighbors, unary, pair, 300, 0.5
    )
    mf = mean_field_beliefs(neighbors, unary, pair, 300)
    assert np.max(np.abs(beliefs - exact_marginals)) < np.max(
        np.abs(mf - exact_marginals)
    )
    bound = mf_log_partition_bound(edges, unary, pair, mf)
    assert bound <= exact_log_z + 1e-9


# CEP:WHAT: Checks that the loopy BP message-passing implementation is exact on a tree (the 2-node single-edge graph), where sum-product has no loops.
# CEP:WHY: design.md section 47 lists standard belief propagation as a required baseline; on a tree the implementation must reproduce the exact two-node posterior, which is the sharpest correctness check available without a loopy graph.
# CEP:STATUS: complete
# CEP:FAILURE: fails when the message update formula is wrong (the 2x2 grid error row would then be a formula error, not a loop effect).
# CEP:ASSUMES: binary factors.
# CEP:COST: constant.
# CEP:EVIDENCE: the same helper the gate's loopy BP row runs.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-283
def test_loopy_bp_exact_on_tree():
    edges = [(0, 1)]
    neighbors = {0: [1], 1: [0]}
    unary = np.exp(0.2 * np.array([K_ISING_SPIN_OFF, K_ISING_SPIN_ON]))
    pair = np.exp(
        0.5
        * np.outer(
            [K_ISING_SPIN_OFF, K_ISING_SPIN_ON],
            [K_ISING_SPIN_OFF, K_ISING_SPIN_ON],
        )
    )
    beliefs = loopy_bp_marginals(edges, neighbors, unary, pair, 50, 0.5)
    joint = np.outer(unary, unary) * pair
    marginal = joint.sum(axis=1) / joint.sum()
    assert np.max(np.abs(beliefs[0] - marginal)) < 1e-9
    assert np.max(np.abs(beliefs[1] - joint.sum(axis=0) / joint.sum())) < 1e-9


# CEP:WHAT: Checks the optional_import helper: an importable module returns the module and an absent package returns None without raising.
# CEP:WHY: design.md section 19 status discipline depends on this helper mapping absence to UNSUPPORTED instead of an ImportError crash.
# CEP:STATUS: complete
# CEP:FAILURE: fails when an absent dependency raises or a present one returns None.
# CEP:ASSUMES: numpy present and a certainly-absent package name.
# CEP:COST: two import attempts.
# CEP:EVIDENCE: the UNSUPPORTED rows emitted by absent libraries.
# CEP:SECURITY: the absent package name is a fixed constant string.
def test_optional_import_paths():
    assert optional_import("numpy") is not None
    assert optional_import("prn_baseline_absent_package") is None


# CEP:WHAT: Checks that the pgmpy state-order helper returns state-indexed marginals for a factor whose states appear in reversed order.
# CEP:WHY: pgmpy's sampled factors list states in appearance order; the helper must permute them back so the sampling rows are judged against the correct reference order (the permutation bug was measured as a 0.15 apparent error before the fix).
# CEP:STATUS: complete
# CEP:FAILURE: fails when the permuted marginal is returned.
# CEP:ASSUMES: binary state names 0 and 1.
# CEP:COST: constant.
# CEP:EVIDENCE: the pgmpy sampling rows of the recorded gate run.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-284
def test_pgmpy_state_order_helper():
    pgmpy = optional_import("pgmpy")
    if pgmpy is None:
        pytest.skip("pgmpy absent: UNSUPPORTED family (design.md section 19)")
    from pgmpy.factors.discrete import DiscreteFactor

    factor = DiscreteFactor(
        variables=["v"],
        cardinality=[2],
        values=np.array([0.3, 0.7]),
        state_names={"v": [1, 0]},
    )
    ordered = __import__(
        "benchmarks.run_baseline_suite",
        fromlist=["pgmpy_marginal_in_state_order"],
    ).pgmpy_marginal_in_state_order(factor)
    assert ordered[0] == pytest.approx(0.7)
    assert ordered[1] == pytest.approx(0.3)


@pytest.mark.parametrize(
    "family",
    [
        "family_bp_mf_energy",
        "family_cas_sympy",
        "family_precision_mpmath",
    ],
)
# CEP:ID: CS-285
# CEP:WHAT: Runs every baseline family and asserts each returns rows with valid tolerance/metric/pass fields and a non-empty detail string.
# CEP:WHY: design.md section 44 (per-problem rows) and the gate contract: families must emit well-formed outcomes whether the external dependency is present or UNSUPPORTED.
# CEP:STATUS: complete
# CEP:FAILURE: fails when any family returns malformed rows.
# CEP:ASSUMES: the prn_core kernels present; external libraries optional.
# CEP:COST: the numpyro families run their full budgets when present (seconds).
# CEP:EVIDENCE: the recorded gate run and its JSON record.
# CEP:SECURITY: fixed seeds only.
def test_baseline_families_well_formed(family):
    module = __import__(
        "benchmarks.run_baseline_suite", fromlist=[family]
    )
    name, rows = getattr(module, family)()
    assert name
    assert rows
    for row in rows:
        assert row.problem
        assert row.detail
        assert row.tolerance >= 0
        assert abs(row.metric) <= row.tolerance or "UNSUPPORTED" in row.detail


# CEP:WHAT: Checks that the mean-field beliefs are a valid distribution (rows sum to one and stay in [0, 1]) on the Ising fixture.
# CEP:WHY: design.md section 47: the mean-field baseline's beliefs must be a distribution before its accuracy row means anything.
# CEP:STATUS: complete
# CEP:FAILURE: fails when coordinate ascent diverges or de-normalizes.
# CEP:ASSUMES: the fixture constants.
# CEP:COST: sub-second.
# CEP:EVIDENCE: the mean-field rows of the recorded gate run.
# CEP:SECURITY: no untrusted input.
# CEP:ID: CS-286
def test_mean_field_beliefs_normalized():
    _, neighbors = grid_edges(
        K_ISING_GRID_ROWS, K_ISING_GRID_COLUMNS
    )
    unary = np.exp(
        K_ISING_GRID_FIELD * np.array([K_ISING_SPIN_OFF, K_ISING_SPIN_ON])
    )
    pair = np.exp(
        K_ISING_GRID_COUPLING
        * np.outer(
            [K_ISING_SPIN_OFF, K_ISING_SPIN_ON],
            [K_ISING_SPIN_OFF, K_ISING_SPIN_ON],
        )
    )
    beliefs = mean_field_beliefs(neighbors, unary, pair, 300)
    assert np.all(beliefs >= 0) and np.all(beliefs <= 1)
    assert np.max(np.abs(beliefs.sum(axis=1) - 1.0)) < 1e-9


# CEP:WHAT: Checks that the grid_edges helper produces the open 3x3 grid: nine nodes and twelve edges (six horizontal, six vertical).
# CEP:WHY: the loopy BP and mean-field rows and the PRN fixture must share the identical graph; this pins the topology.
# CEP:STATUS: complete
# CEP:FAILURE: fails when the edge list deviates from the open grid.
# CEP:ASSUMES: the declared grid constants.
# CEP:COST: constant.
# CEP:EVIDENCE: the energy family rows of the recorded gate run.
# CEP:SECURITY: no untrusted input.
def test_grid_edges_open_topology():
    edges, neighbors = grid_edges(
        K_ISING_GRID_ROWS, K_ISING_GRID_COLUMNS
    )
    assert len(edges) == 12
    assert len(neighbors) == 9
    assert neighbors[0] == [1, 3]
    assert neighbors[4] == [3, 5, 1, 7]
