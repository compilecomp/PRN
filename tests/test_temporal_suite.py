# CEP:FILE: tests/test_temporal_suite.py
# CEP:WHAT: Tests of the PRN-Temporal gate fixtures: the independent NumPy forward-backward agrees with the JAX chain machinery on a hand-checked two-state two-symbol length-three fixture (including the hand-derived anchor gamma-zero), the DBN enumeration agrees with the PRN marginals on the gate fixture, the missing-evidence reference agrees with PRN on a two-step fixture, the switching enumeration agrees with the PRN conditional posterior, and the one-step-ahead predictive distributions of both sides are identical.
# CEP:WHY: design.md section 46.2 requires independent references and agreement checks ("Do not use PRN itself to generate its own ground truth") and section 14 fixes marginal error as the comparison metric; these tests pin the reference/PRN agreement that the five gate rows report, and the hand anchor (gamma-zero of the forward-backward fixture equals the exact fraction 2552/3965) keeps the reference itself auditable by hand.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement above the declared tolerance, or a drift of the hand anchor, fails the corresponding test.
# CEP:ASSUMES: the gate fixture constants of benchmarks/run_temporal_suite.py and the tiny fixtures of this file.
# CEP:COST: constant; every fixture is enumerable in milliseconds.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input; deterministic fixtures only.

"""PRN-Temporal suite tests: reference agreement fixtures."""

import numpy as np

from benchmarks import run_temporal_suite as temporal
from prn_core.inference.message_passing import chain_marginals
from prn_core.models.prn import build_model
from prn_core.models.prn import query_marginals

# Float comparison tolerance of every agreement test (float32 PRN kernels
# versus the float64 references; the observed gaps are far below this).
K_TEST_TOLERANCE: float = 1e-6

# --- Tiny forward-backward fixture: two states, two symbols, three steps.
# Hand-checkable: the smoothed first-step marginal gamma-zero(0) equals the
# exact fraction 2552/3965 (alpha-zero times beta-zero over their sum, with
# alpha-zero = (2/5, 3/20) and beta-zero = (319/2000, 471/2000)). ---

# Hidden state count of the tiny fixture.
K_FX_STATE_COUNT: int = 2

# Observation sequence length of the tiny fixture.
K_FX_LENGTH: int = 3

# Initial state distribution of the tiny fixture.
K_FX_INITIAL: tuple = (0.5, 0.5)

# State transition matrix of the tiny fixture (rows sum to one).
K_FX_TRANSITION: tuple = ((0.9, 0.1), (0.1, 0.9))

# Emission matrix of the tiny fixture (rows sum to one).
K_FX_EMISSION: tuple = ((0.8, 0.2), (0.3, 0.7))

# Fully observed sequence of the tiny fixture.
K_FX_OBSERVATIONS: tuple = (0, 1, 0)

# Missing-evidence sub-fixture: only step zero carries evidence over two steps.
K_FX_OBSERVED_STEPS: tuple = (0,)
K_FX_OBSERVED_SYMBOLS: tuple = (0,)
K_FX_MISSING_LENGTH: int = 2

# Hand-derived anchor of the tiny fixture: gamma-zero(0) = 2552/3965, the
# normalized alpha-zero(0) times beta-zero(0) = (2/5)(319/2000) over the
# step total 3965/40000.
K_EXPECTED_GAMMA_ZERO: float = 2552 / 3965

# Unit for the complementary anchor entry (the marginal sums to one).
K_UNIT_PROBABILITY: float = 1.0


# CEP:WHAT: The tiny fixture tables as float64 NumPy arrays (initial, transition, emission).
# CEP:WHY: One builder keeps the fixture shared by the forward-backward, missing-evidence, and predictive tests so the hand-checked values stay consistent.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the tiny fixture constants of this file.
# CEP:COST: constant.
# CEP:EVIDENCE: the tests of this file.
# CEP:SECURITY: no untrusted input.
def fixture_arrays():
    return (
        np.asarray(K_FX_INITIAL, dtype=np.float64),
        np.asarray(K_FX_TRANSITION, dtype=np.float64),
        np.asarray(K_FX_EMISSION, dtype=np.float64),
    )


# CEP:WHAT: The gate DBN fixture tables as float64 NumPy arrays (initial, transition, emission).
# CEP:WHY: The DBN agreement test reuses the exact gate fixture so the test certifies the row the gate reports.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the DBN constants of the gate module.
# CEP:COST: constant.
# CEP:EVIDENCE: test_dbn_enumeration_matches_prn_marginals.
# CEP:SECURITY: no untrusted input.
def dbn_gate_arrays():
    return (
        np.asarray(temporal.K_DBN_INITIAL, dtype=np.float64),
        np.asarray(temporal.K_DBN_TRANSITION, dtype=np.float64),
        np.asarray(temporal.K_DBN_EMISSION, dtype=np.float64),
    )


# CEP:WHAT: The gate switching fixture tables as float64 NumPy arrays (initial, transition, first-step emission, switching emission).
# CEP:WHY: The switching agreement test reuses the exact gate fixture so the test certifies the row the gate reports.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the switching constants of the gate module.
# CEP:COST: constant.
# CEP:EVIDENCE: test_switching_enumeration_matches_prn_conditional.
# CEP:SECURITY: no untrusted input.
def switching_gate_arrays():
    return (
        np.asarray(temporal.K_SWITCH_INITIAL, dtype=np.float64),
        np.asarray(temporal.K_SWITCH_TRANSITION, dtype=np.float64),
        np.asarray(temporal.K_SWITCH_EMISSION_FIRST, dtype=np.float64),
        np.asarray(temporal.K_SWITCH_EMISSION, dtype=np.float64),
    )


# CEP:WHAT: The independent NumPy forward-backward agrees with the JAX chain machinery on the fully observed tiny fixture.
# CEP:WHY: The smoothing row of the PRN-Temporal gate claims agreement of the two code paths; this test pins it on the hand-checkable fixture with the evidence unaries built through the gate's own table builder.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal disagreement above the tolerance fails.
# CEP:ASSUMES: the tiny fixture and the gate table builder.
# CEP:COST: two chain sweeps plus two reference sweeps.
# CEP:EVIDENCE: CI; the hmm_smoothing_marginals gate row.
# CEP:SECURITY: no untrusted input.
def test_forward_backward_matches_chain_messages():
    initial, transition, emission = fixture_arrays()
    reference = temporal.reference_forward_backward(initial, transition, emission, K_FX_OBSERVATIONS)
    unary_tables, pair_tables = temporal.hmm_evidence_tables(initial, transition, emission, range(K_FX_LENGTH), K_FX_OBSERVATIONS, K_FX_LENGTH)
    prn = chain_marginals(unary_tables, pair_tables)
    for reference_row, prn_row in zip(reference, prn):
        assert np.allclose(
            reference_row, np.asarray(prn_row), atol=K_TEST_TOLERANCE, rtol=0
        )


# CEP:WHAT: The hand-derived anchor of the tiny fixture: the smoothed first-step marginal equals the exact fraction 2552/3965 and its complement.
# CEP:WHY: The reference implementation itself needs an auditable ground truth (design.md section 46.2: whenever exact answers can be calculated, use them); the fraction comes from hand arithmetic on the fixture tables, not from any inference code.
# CEP:STATUS: complete
# CEP:FAILURE: any drift from the fraction fails the reference.
# CEP:ASSUMES: the tiny fixture constants.
# CEP:COST: constant.
# CEP:EVIDENCE: CI; the hand computation documented at the fixture constants.
# CEP:SECURITY: no untrusted input.
def test_forward_backward_hand_anchor():
    initial, transition, emission = fixture_arrays()
    reference = temporal.reference_forward_backward(initial, transition, emission, K_FX_OBSERVATIONS)
    assert abs(float(reference[0][0]) - K_EXPECTED_GAMMA_ZERO) < K_TEST_TOLERANCE
    assert abs(float(reference[0][1]) - (K_UNIT_PROBABILITY - K_EXPECTED_GAMMA_ZERO)) < K_TEST_TOLERANCE


# CEP:WHAT: The independent NumPy DBN enumeration agrees with the PRN exact marginals on the gate DBN fixture.
# CEP:WHY: The dbn_two_slice gate row claims agreement of the unrolled dynamic Bayesian network against brute-force enumeration; this test pins it through the public build_model and query_marginals facade.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal disagreement above the tolerance fails.
# CEP:ASSUMES: the gate DBN constants.
# CEP:COST: full enumeration on both sides.
# CEP:EVIDENCE: CI; the dbn_two_slice gate row.
# CEP:SECURITY: no untrusted input.
def test_dbn_enumeration_matches_prn_marginals():
    initial, transition, emission = dbn_gate_arrays()
    reference = temporal.reference_dbn_marginals(initial, transition, emission, temporal.K_DBN_SLICE_COUNT)
    graph = build_model(temporal.dbn_domain_sizes(), temporal.dbn_factor_list())
    prn = query_marginals(graph)
    for reference_row, prn_row in zip(reference, prn):
        assert np.allclose(
            reference_row, np.asarray(prn_row), atol=K_TEST_TOLERANCE, rtol=0
        )


# CEP:WHAT: The missing-evidence reference (which marginalizes the missing emission) agrees with the PRN graph marginals that carry evidence only on the observed step of a two-step fixture.
# CEP:WHY: The partially_observed_sequence gate row claims that unary tables of ones on unobserved steps equal exact marginalization of those emissions; this test pins the identity on the smallest hand-checkable fixture.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal disagreement above the tolerance fails.
# CEP:ASSUMES: the tiny fixture with one observed step of two.
# CEP:COST: full enumeration on both sides.
# CEP:EVIDENCE: CI; the partially_observed_sequence gate row.
# CEP:SECURITY: no untrusted input.
def test_missing_evidence_matches_prn():
    initial, transition, emission = fixture_arrays()
    reference = temporal.reference_missing_marginals(initial, transition, emission, K_FX_OBSERVED_STEPS, K_FX_OBSERVED_SYMBOLS, K_FX_MISSING_LENGTH)
    unary_tables, pair_tables = temporal.hmm_evidence_tables(initial, transition, emission, K_FX_OBSERVED_STEPS, K_FX_OBSERVED_SYMBOLS, K_FX_MISSING_LENGTH)
    graph = temporal.hmm_chain_graph(unary_tables, pair_tables, K_FX_MISSING_LENGTH, K_FX_STATE_COUNT)
    prn = query_marginals(graph)
    for reference_row, prn_row in zip(reference, prn):
        assert np.allclose(
            reference_row, np.asarray(prn_row), atol=K_TEST_TOLERANCE, rtol=0
        )


# CEP:WHAT: The independent NumPy switching enumeration agrees with the PRN conditional posterior on the gate switching fixture.
# CEP:WHY: The switching_observation_model gate row claims agreement of the switch posterior under the conditioning query; this test pins it on the exact gate fixture through the public build_model and query_conditional path.
# CEP:STATUS: complete
# CEP:FAILURE: any marginal disagreement above the tolerance fails.
# CEP:ASSUMES: the gate switching constants and the declared observation sequence.
# CEP:COST: full enumeration on both sides.
# CEP:EVIDENCE: CI; the switching_observation_model gate row.
# CEP:SECURITY: no untrusted input.
def test_switching_enumeration_matches_prn_conditional():
    initial, transition, emission_first, emission = switching_gate_arrays()
    reference = temporal.reference_switching_posterior(initial, transition, emission_first, emission, temporal.K_SWITCH_OBSERVATIONS)
    prn = temporal.prn_switch_posteriors()
    for reference_row, prn_row in zip(reference, prn):
        assert np.allclose(
            reference_row, np.asarray(prn_row), atol=K_TEST_TOLERANCE, rtol=0
        )


# CEP:WHAT: The one-step-ahead predictive symbol distributions of the chain machinery and the independent NumPy filter are identical on the tiny fixture.
# CEP:WHY: The hmm_predictive_nll_and_brier gate row scores both predictive rows and checks the difference; this test pins the underlying distribution agreement directly, before any scoring kernel runs.
# CEP:STATUS: complete
# CEP:FAILURE: any entry disagreement above the tolerance fails.
# CEP:ASSUMES: the tiny fixture and its observation prefix.
# CEP:COST: two chain sweeps plus one filter sweep.
# CEP:EVIDENCE: CI; the hmm_predictive_nll_and_brier gate row.
# CEP:SECURITY: no untrusted input.
def test_predictive_distributions_match():
    initial, transition, emission = fixture_arrays()
    reference = temporal.reference_filter_predictive(initial, transition, emission, K_FX_OBSERVATIONS)
    prn = temporal.prn_filter_predictive(initial, transition, emission, K_FX_OBSERVATIONS)
    assert np.allclose(reference, prn, atol=K_TEST_TOLERANCE, rtol=0)
