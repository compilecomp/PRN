# CEP:FILE: tests/test_diagnostics.py
# CEP:WHAT: Tests of the PRN-Diagnostics subsystem of design.md section 65 on hand-computed finite fixtures: the prior predictive masses and the normalization and plausibility checks of the conjugate grid fixture, the posterior predictive discrepancy and p-value hand values, the Pearson residual hand maximum, the SBC rank counts and the rank-mass uniformity of the exact posterior rows (plus the miscalibrated and negative-mass rows), the central credible interval hand bounds and the empirical coverage of the exact posterior rows (plus the unreachable-target clamp of the degenerate short rows and its honest unsupported report), the prior-data conflict and OOD flags on constructed fixtures, the exact binomial dependency p-value, the closed correction loop of design.md 65.4 whose missing dependency is detected, whose corrective factor is evaluated against a declared non-helping candidate, and whose report states the correction helped, and the same loop's worst-case aggregation over every affected pair (a candidate that resolves one flagged pair but not another cannot help, and an unflagged pair still sets the base worst-pair p-value).
# CEP:WHY: design.md section 50 requires hand-computed fixtures as ground truth for every subsystem gate; every constant below is derived by hand from the same conjugate grid (prior 0.3/0.7 with the declared likelihood rows), so the diagnostics' grid enumeration is pinned against Bayes-rule arithmetic done on paper, and the correction-loop case exercises the six steps of design.md 65.4 with both a helped and an unhelped candidate reported with the same prominence.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: wrong masses, statuses, hand values, or a wrong correction verdict fail.
# CEP:ASSUMES: the conjugate grid fixture's likelihood columns sum to one; the observation domain is the statistic support; the correction-loop fixture's variables have equal domain sizes (the match statistic's precondition).
# CEP:COST: constant; every fixture is a fixed tuple and every kernel is a grid enumeration with no sampling.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Diagnostics subsystem tests: predictive checks, SBC, coverage, conflict, correction."""

import math

import jax.numpy as jnp

from prn_core.diagnostics.conflict import ood_detection
from prn_core.diagnostics.conflict import prior_data_conflict
from prn_core.diagnostics.conflict import predictive_expectation
from prn_core.diagnostics.correction import CandidateCorrection
from prn_core.diagnostics.correction import dependency_p_value
from prn_core.diagnostics.correction import K_KIND_ADDED_FACTOR
from prn_core.diagnostics.correction import K_KIND_ALTERNATIVE_DISTRIBUTION
from prn_core.diagnostics.correction import K_NO_RECOMMENDATION
from prn_core.diagnostics.correction import run_correction_loop
from prn_core.diagnostics.coverage import central_credible_interval
from prn_core.diagnostics.coverage import coverage_diagnostic
from prn_core.diagnostics.posterior_predictive import pearson_residuals
from prn_core.diagnostics.posterior_predictive import ppc_p_value
from prn_core.diagnostics.posterior_predictive import posterior_discrepancy
from prn_core.diagnostics.posterior_predictive import posterior_discrepancy_check
from prn_core.diagnostics.posterior_predictive import posterior_expected_statistic
from prn_core.diagnostics.posterior_predictive import posterior_predictive_grid
from prn_core.diagnostics.prior_predictive import prior_predictive_check
from prn_core.diagnostics.prior_predictive import prior_predictive_grid
from prn_core.diagnostics.prior_predictive import prior_predictive_plausibility
from prn_core.diagnostics.results import K_STATUS_FAIL
from prn_core.diagnostics.results import K_STATUS_PASS
from prn_core.diagnostics.results import K_STATUS_UNSUPPORTED
from prn_core.diagnostics.sbc import exact_posterior_rows
from prn_core.diagnostics.sbc import sbc_rank
from prn_core.diagnostics.sbc import sbc_rank_masses
from prn_core.diagnostics.sbc import sbc_uniformity

# Float comparison tolerance of the hand-value assertions.
K_FLOAT_TOLERANCE: float = 1e-6

# Float comparison tolerance of the score assertions (float32 accumulation).
K_SCORE_TOLERANCE: float = 1e-5

# Float comparison tolerance of the binomial p-value assertions (float32 cell probabilities).
K_PVALUE_TOLERANCE: float = 1e-4

# The conjugate grid fixture: prior masses over the parameter support (0, 1).
K_GRID_PRIOR: tuple = (0.3, 0.7)

# The conjugate grid fixture: likelihood rows, one per observation of the domain (0, 1, 2), one column per parameter; every column sums to one.
K_GRID_LIKELIHOOD: tuple = ((0.5, 0.1), (0.3, 0.2), (0.2, 0.7))

# Ordered statistic support shared by the predictive fixtures.
K_STATISTIC_SUPPORT: tuple = (0.0, 1.0, 2.0)

# Hand-computed prior predictive masses of the conjugate grid fixture:
# 0.5*0.3 + 0.1*0.7 at 0, 0.3*0.3 + 0.2*0.7 at 1, 0.2*0.3 + 0.7*0.7 at 2.
K_PRIOR_PREDICTIVE: tuple = (0.22, 0.23, 0.55)

# A prior that does not total one (its prior predictive totals 1.2).
K_BAD_PRIOR: tuple = (0.4, 0.8)

# Hand-computed deviation of the bad prior's prior predictive from one.
K_BAD_TOTAL_DEVIATION: float = 0.2

# A likelihood row with a negative entry (its prior predictive dips below zero).
K_NEGATIVE_LIKELIHOOD: tuple = ((-0.5, 0.1), (0.3, 0.2), (0.2, 0.7))

# Hand-computed deviation of the negative-mass fixture: total 0.70 short by 0.30 plus the 0.08 negative mass.
K_NEGATIVE_MASS_DEVIATION: float = 0.38

# Well-formedness tolerance of the deliberate failure fixtures.
K_WELLFORMED_TOLERANCE: float = 0.01

# Plausibility threshold of the tail-mass fixtures.
K_PLAUSIBILITY_THRESHOLD: float = 0.05

# In-support observed statistic of the plausibility fixtures.
K_IN_SUPPORT_OBSERVATION: float = 1.0

# Hand-computed plausibility tail at the observed statistic 1: 0.23 + 0.55.
K_PLAUSIBLE_TAIL: float = 0.78

# An observed statistic above every support value (the exact zero tail).
K_EXTREME_STATISTIC: float = 5.0

# Hand-computed exact posterior of the observation 1 of the conjugate grid: (0.3*0.3, 0.2*0.7) over the evidence 0.23.
K_GRID_POSTERIOR: tuple = (9.0 / 23.0, 14.0 / 23.0)

# Hand-computed posterior predictive masses of the same posterior:
# 5.9/23, 5.5/23, and 11.6/23 over the observation domain.
K_GRID_POSTERIOR_PREDICTIVE: tuple = (5.9 / 23.0, 5.5 / 23.0, 11.6 / 23.0)

# Hand-computed posterior expectation of the statistic: 28.7/23.
K_GRID_EXPECTED_STATISTIC: float = 28.7 / 23.0

# Hand-computed discrepancy of the observed statistic 1: 5.7/23.
K_GRID_DISCREPANCY: float = 5.7 / 23.0

# Hand-computed p-value tail of the observed statistic 1: 17.1/23.
K_GRID_P_VALUE: float = 17.1 / 23.0

# Observed statistic shared by the discrepancy and p-value fixtures.
K_OBSERVED_STATISTIC: float = 1.0

# Discrepancy tolerances of the pass and fail sub-cases.
K_DISCREPANCY_TOLERANCE_PASS: float = 0.3
K_DISCREPANCY_TOLERANCE_FAIL: float = 0.1

# Extremeness threshold of the p-value fixtures.
K_EXTREMENESS_THRESHOLD: float = 0.1

# Extremeness threshold of the concentrated fixture (its tail complement 0.1 falls below it).
K_CONCENTRATED_EXTREMENESS_THRESHOLD: float = 0.2

# A predictive concentrated on the top statistic (the extreme-high tail).
K_CONCENTRATED_PREDICTIVE: tuple = (0.05, 0.05, 0.9)

# Observed statistic of the concentrated fixture.
K_CONCENTRATED_OBSERVATION: float = 2.0

# Hand-computed tail of the concentrated fixture at the observed statistic 2.
K_CONCENTRATED_TAIL: float = 0.9

# Pearson fixture: observed counts over three cells totaling 30.
K_PEARSON_COUNTS: tuple = (10.0, 12.0, 8.0)

# Pearson fixture: predictive probabilities of the same three cells.
K_PEARSON_PROBABILITIES: tuple = (0.2, 0.3, 0.5)

# Hand-computed largest absolute Pearson residual: (8 - 15) over sqrt(15).
K_PEARSON_MAX_RESIDUAL: float = 7.0 / math.sqrt(15.0)

# Pearson tolerances of the pass and fail sub-cases.
K_PEARSON_TOLERANCE_PASS: float = 2.0
K_PEARSON_TOLERANCE_FAIL: float = 1.0

# A count vector of zero total (the unsupported residual case).
K_EMPTY_COUNTS: tuple = (0.0, 0.0, 0.0)

# Rank fixture: the true value and five posterior samples (three strictly below).
K_RANK_TRUE: float = 1.5
K_RANK_SAMPLES: tuple = (0, 2, 1, 3, 0)
K_RANK_BELOW: int = 3

# Tie fixture: the true value with tied samples (only the 0 is strictly below).
K_TIE_TRUE: int = 1
K_TIE_SAMPLES: tuple = (1, 0, 2, 1)
K_TIE_BELOW: int = 1

# The fair half of the exact posterior's SBC rank masses (the Lean theorem's value).
K_RANK_HALF: float = 0.5

# Uniformity tolerance of the exact-posterior check (float32 deviation).
K_SBC_TOLERANCE: float = 1e-5

# Hand-computed first exact posterior row (the observation 0): (0.15, 0.07) over 0.22.
K_EXACT_ROW_Y0: tuple = (0.15 / 0.22, 0.07 / 0.22)

# Miscalibration tolerance of the declared posterior fixtures.
K_MISCALIBRATION_TOLERANCE: float = 0.1

# A miscalibrated posterior that always draws parameter 0 regardless of the data.
K_DELTA_ROWS: tuple = ((1.0, 0.0), (1.0, 0.0), (1.0, 0.0))

# Hand-computed deviation of the delta rows from the fair half.
K_DELTA_DEVIATION: float = 0.35

# A declared posterior row list with a negative entry (the unsupported rank case).
K_NEGATIVE_ROWS: tuple = ((0.5, 0.5), (-0.1, 1.1), (0.2, 0.8))

# Coverage fixtures: a symmetric and a peaked mass vector over the ordered support.
K_COVERAGE_MASSES: tuple = (0.25, 0.5, 0.25)
K_PEAKED_MASSES: tuple = (0.1, 0.8, 0.1)

# Nominal credible levels of the two interval fixtures.
K_CREDIBLE_LEVEL: float = 0.5
K_PEAKED_LEVEL: float = 0.8

# Hand-computed interval bounds of both fixtures: the central 50 percent and 80 percent intervals are (0.0, 1.0).
K_INTERVAL_LOWER: float = 0.0
K_INTERVAL_UPPER: float = 1.0

# The parameter support of the coverage fixture.
K_THETA_SUPPORT: tuple = (0.0, 1.0)

# Hand-computed exact posterior rows of the conjugate grid's three observations.
K_EXACT_ROW_Y1: tuple = (9.0 / 23.0, 14.0 / 23.0)
K_EXACT_ROW_Y2: tuple = (0.06 / 0.55, 0.49 / 0.55)

# The six aligned datasets of the coverage fixture: every observation paired with both truths.
K_COVERAGE_TRUTHS: tuple = (0.0, 1.0, 0.0, 1.0, 0.0, 1.0)

# Hand-computed empirical coverage of the six datasets: five of six truths covered.
K_COVERAGE_VALUE: float = 5.0 / 6.0

# Coverage tolerance (the deviation 1/3 of the fixture sits inside it).
K_COVERAGE_TOLERANCE: float = 0.35

# Degenerate coverage fixture: a short mass vector whose cumulative sums (0.1, 0.2, 0.3) never reach either interval target at the level 0.5 (targets 0.25 and 0.75).
K_SHORT_MASSES: tuple = (0.1, 0.1, 0.1)

# Hand-computed degenerate interval of the short fixture: both edges clamp to the last support value.
K_SHORT_INTERVAL_BOUND: float = 2.0

# Partially short fixture: the cumulative sums (0.1, 0.5, 0.6) reach the lower target 0.25 at index 1 but never the upper target 0.75.
K_PARTIAL_SHORT_MASSES: tuple = (0.1, 0.4, 0.1)

# Hand-computed lower bound of the partially short fixture: the first crossing of the lower target.
K_PARTIAL_SHORT_LOWER: float = 1.0

# Hand-computed predictive expectation of the conflict fixture: 1.33.
K_CONFLICT_CENTER: float = 1.33

# Conflict thresholds of the consistent and conflicting sub-cases.
K_CONFLICT_THRESHOLD: float = 0.1
K_CONFLICT_FAIL_THRESHOLD: float = 0.25

# Observed statistics of the conflict fixtures (in-support consistent and extreme-low).
K_CONFLICT_PASS_OBSERVATION: float = 2.0
K_CONFLICT_FAIL_OBSERVATION: float = 0.0

# Hand-computed extremeness tails: 0.22 + 0.55 at the distance 0.67 of the observation 2, and the single 0.22 at the distance 1.33 of the observation 0.
K_CONFLICT_PASS_TAIL: float = 0.77
K_CONFLICT_TAIL_OBS0: float = 0.22

# A predictive with a negative entry (the unsupported conflict and OOD case).
K_NEGATIVE_PROBABILITIES: tuple = (-0.1, 0.5, 0.6)

# OOD thresholds of the inlier and low-density sub-cases.
K_OOD_THRESHOLD: float = 0.2
K_OOD_LOW_THRESHOLD: float = 0.6

# OOD fixtures: two in-support values, one mixed with an out-of-support value, and the single top value.
K_OOD_PASS_VALUES: tuple = (1.0, 2.0)
K_OOD_MIXED_VALUES: tuple = (1.0, 3.0)
K_OOD_LOW_VALUES: tuple = (2.0,)

# Hand-computed minimum densities of the OOD fixtures: the 0.23 at the observation 1 and the 0.55 at the top value.
K_OOD_MIN_DENSITY: float = 0.23
K_OOD_LOW_DENSITY: float = 0.55

# Binomial fixture: four draws of a fair match statistic with all four matches.
K_BINOMIAL_TOTAL: int = 4
K_BINOMIAL_ALL_MATCH: int = 4
K_BINOMIAL_CENTER: int = 2
K_BINOMIAL_FAIR: float = 0.5

# Hand-computed two-sided tail of the all-match fixture: the counts 0 and 4 carry 2/16.
K_BINOMIAL_TWO_SIDED: float = 0.125

# Full tail of the centered fixture (every count is at least as far as the mean).
K_BINOMIAL_FULL_TAIL: float = 1.0

# The correction-loop dependency fixture: 18 matches in 20 draws of a fair pair.
K_MATCH_COUNT: int = 18
K_MATCH_TOTAL: int = 20

# Hand-computed two-sided binomial tail of the dependency fixture: the counts 0 through 2 and 18 through 20 carry 422/1048576.
K_MATCH_DETECTION_P_VALUE: float = 422.0 / 1048576.0

# The correction-loop fixture: two binary variables with uniform unary factors (an independent base model).
K_LOOP_DOMAINS: tuple = (2, 2)
K_LOOP_BASE_FACTORS: tuple = (((0,), (1.0, 1.0)), ((1,), (1.0, 1.0)))

# Observed joint counts of the correction loop over the row-major assignment cells (0, 0), (0, 1), (1, 0), (1, 1).
K_LOOP_COUNTS: tuple = (9, 1, 1, 9)

# Detection threshold of the correction loop.
K_LOOP_THRESHOLD: float = 0.01

# The corrective factor candidate: a pair factor favoring matches (the missing dependency).
K_MATCH_NAME: str = "match_factor"
K_MATCH_SCOPE: tuple = (0, 1)
K_MATCH_TABLE: tuple = ((4.0, 1.0), (1.0, 4.0))
K_MATCH_VARIABLE: int = 1

# The non-helping candidate: a replacement unary distribution of the first variable.
K_BIAS_NAME: str = "biased_unary"
K_BIAS_SCOPE: tuple = (1,)
K_BIAS_TABLE: tuple = (1.0, 3.0)
K_BIAS_VARIABLE: int = 0

# Hand-computed base score of the loop fixture: 20 draws at the cell probability 0.25.
K_LOOP_BASE_SCORE: float = 20.0 * math.log(0.25)

# Hand-computed corrected p-value of the match factor: the two-sided tail of 18 matches under the binomial law of the match probability 0.8.
K_LOOP_CORRECTED_P_VALUE: float = 0.4018769334889244

# Hand-computed corrected scores: the match factor's 18*ln(0.4) + 2*ln(0.1) and the biased unary's 10*ln(0.125) + 10*ln(0.375).
K_LOOP_MATCH_SCORE: float = 18.0 * math.log(0.4) + 2.0 * math.log(0.1)
K_LOOP_BIAS_SCORE: float = 10.0 * math.log(0.125) + 10.0 * math.log(0.375)

# Expected identification output of the loop fixture.
K_LOOP_AFFECTED_PAIR: tuple = (0, 1)
K_LOOP_AFFECTED_VARIABLES: tuple = (0, 1)

# Candidate count and evaluation indices of the loop fixture.
K_LOOP_EVALUATION_COUNT: int = 2
K_FIRST_EVALUATION: int = 0
K_SECOND_EVALUATION: int = 1

# Counts consistent with the base model (no dependency discrepancy).
K_LOOP_NULL_COUNTS: tuple = (5, 5, 5, 5)

# The triple-variable correction fixture: three binary variables with uniform unary factors (an independent base model).
K_TRIPLE_DOMAINS: tuple = (2, 2, 2)
K_TRIPLE_BASE_FACTORS: tuple = (
    ((0,), (1.0, 1.0)),
    ((1,), (1.0, 1.0)),
    ((2,), (1.0, 1.0)),
)

# Observed joint counts of the triple fixture over the row-major cells (0,0,0), (0,0,1), (0,1,0), (0,1,1), (1,0,0), (1,0,1), (1,1,0), (1,1,1).
K_TRIPLE_COUNTS: tuple = (16, 2, 2, 0, 0, 0, 0, 0)

# Detection threshold of the triple fixture.
K_TRIPLE_THRESHOLD: float = 0.01

# The candidate that resolves only one flagged pair: a pair factor favoring matches of the variables 0 and 1.
K_TRIPLE_MATCH_NAME: str = "match_factor_zero_one"
K_TRIPLE_MATCH_SCOPE: tuple = (0, 1)
K_TRIPLE_MATCH_TABLE: tuple = ((4.0, 1.0), (1.0, 4.0))
K_TRIPLE_MATCH_VARIABLE: int = 2

# Hand-computed match counts of the triple fixture: 18 for the pairs (0,1) and (0,2), 16 for the pair (1,2).
K_TRIPLE_AFFECTED_PAIRS: tuple = ((0, 1), (0, 2))
K_TRIPLE_AFFECTED_VARIABLES: tuple = (0, 1, 2)

# Hand-computed two-sided tails of the triple fixture: the 18-match pairs fall below the threshold (422/1048576), the 16-match pair does not (12392/1048576, above the threshold).
K_TRIPLE_FLAGGED_P_VALUE: float = 422.0 / 1048576.0

# Hand-computed base score of the triple fixture: 20 draws at the cell probability 0.125.
K_TRIPLE_BASE_SCORE: float = 20.0 * math.log(0.125)

# Hand-computed corrected cells of the candidate: 0.2 on the (0,0,*) and (1,1,*) cells and 0.05 elsewhere, so the score is 18*ln(0.2) + 2*ln(0.05).
K_TRIPLE_MATCH_SCORE: float = 18.0 * math.log(0.2) + 2.0 * math.log(0.05)

# Hand-computed worst-case corrected p-value of the candidate: the unresolved pair (0,2) keeps the fair match probability 0.5, so its corrected tail stays 422/1048576.
K_TRIPLE_WORST_PAIR_P_VALUE: float = 422.0 / 1048576.0

# The no-detection fixture: 12 matches in 20 fair draws (counts (12, 4, 4, 0)).
K_UNFLAGGED_COUNTS: tuple = (12, 4, 4, 0)

# Hand-computed two-sided tail of the no-detection fixture: one minus the 9-through-11 count mass, 527900/1048576.
K_UNFLAGGED_BASE_P_VALUE: float = 527900.0 / 1048576.0


# CEP:WHAT: The prior predictive masses of the conjugate grid match the hand-computed Bayes products.
# CEP:WHY: design.md section 65.2's prior predictive check needs the marginal observation distribution; the hand products pin the grid enumeration arithmetic (the numerical counterpart of the Lean priorPredictive normalization).
# CEP:STATUS: complete
# CEP:FAILURE: wrong masses fail.
# CEP:ASSUMES: the conjugate grid fixture's columns sum to one.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_prior_predictive_grid_matches_hand_masses():
    prior = jnp.asarray(K_GRID_PRIOR, dtype=jnp.float32)
    likelihood = jnp.asarray(K_GRID_LIKELIHOOD, dtype=jnp.float32)
    masses = prior_predictive_grid(prior, likelihood)
    for mass, expected in zip(masses, K_PRIOR_PREDICTIVE):
        assert abs(float(mass) - expected) < K_FLOAT_TOLERANCE


# CEP:ID: CS-347
# CEP:WHAT: The prior predictive well-formedness check passes on the conjugate grid and fails with the hand deviations on a prior that does not total one and on a likelihood row with a negative entry.
# CEP:WHY: design.md section 65.6 makes normalization a reported diagnostic, and the Lean priorPredictiveDistNormalized theorem certifies the exact statement; folding the negative-mass magnitude into the value must surface a grid that a total-only check would let pass.
# CEP:STATUS: complete
# CEP:FAILURE: wrong statuses or wrong deviation values fail.
# CEP:ASSUMES: the conjugate grid fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_prior_predictive_check_pass_and_fail():
    prior = jnp.asarray(K_GRID_PRIOR, dtype=jnp.float32)
    likelihood = jnp.asarray(K_GRID_LIKELIHOOD, dtype=jnp.float32)
    passed = prior_predictive_check(prior, likelihood, K_FLOAT_TOLERANCE)
    assert passed.status == K_STATUS_PASS
    assert passed.value < K_FLOAT_TOLERANCE
    bad_prior = jnp.asarray(K_BAD_PRIOR, dtype=jnp.float32)
    failed = prior_predictive_check(bad_prior, likelihood, K_WELLFORMED_TOLERANCE)
    assert failed.status == K_STATUS_FAIL
    assert abs(failed.value - K_BAD_TOTAL_DEVIATION) < K_FLOAT_TOLERANCE
    negative = jnp.asarray(K_NEGATIVE_LIKELIHOOD, dtype=jnp.float32)
    invalid = prior_predictive_check(prior, negative, K_WELLFORMED_TOLERANCE)
    assert invalid.status == K_STATUS_FAIL
    assert abs(invalid.value - K_NEGATIVE_MASS_DEVIATION) < K_FLOAT_TOLERANCE


# CEP:ID: CS-348
# CEP:WHAT: The prior predictive plausibility check passes with the hand tail 0.78 at the in-support statistic 1 and fails with the exact zero tail at a statistic above every support value.
# CEP:WHY: design.md section 65.2 requires checking whether the model's assumptions can produce a plausible observation; the extreme-high observation is the prior predictive's loudest failure mode and must report the exact zero rather than a clipped floor.
# CEP:STATUS: complete
# CEP:FAILURE: wrong statuses or wrong tails fail.
# CEP:ASSUMES: the ordered statistic support and the prior predictive fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_prior_predictive_plausibility_extreme_statistic():
    support = jnp.asarray(K_STATISTIC_SUPPORT, dtype=jnp.float32)
    predictive = jnp.asarray(K_PRIOR_PREDICTIVE, dtype=jnp.float32)
    plausible = prior_predictive_plausibility(
        support, predictive, K_IN_SUPPORT_OBSERVATION, K_PLAUSIBILITY_THRESHOLD
    )
    assert plausible.status == K_STATUS_PASS
    assert abs(plausible.value - K_PLAUSIBLE_TAIL) < K_FLOAT_TOLERANCE
    extreme = prior_predictive_plausibility(
        support, predictive, K_EXTREME_STATISTIC, K_PLAUSIBILITY_THRESHOLD
    )
    assert extreme.status == K_STATUS_FAIL
    assert extreme.value < K_FLOAT_TOLERANCE


# CEP:ID: CS-349
# CEP:WHAT: The posterior predictive masses, the posterior expectation, the discrepancy, and the p-value match the hand values of the conjugate grid's posterior, with the concentrated predictive failing the p-value check.
# CEP:WHY: design.md section 65.5's PPC formal targets (non-negative discrepancy, zero at the expectation) and section 65.2's replicate-statistic p-values are numerical regressions here; the concentrated fixture pins the two-sided extremeness rule (a tail of 0.9 has the complement 0.1 below the threshold 0.2).
# CEP:STATUS: complete
# CEP:FAILURE: wrong masses, expectations, discrepancies, tails, or statuses fail.
# CEP:ASSUMES: the exact posterior fixture of the observation 1.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_ppc_discrepancy_and_p_value():
    support = jnp.asarray(K_STATISTIC_SUPPORT, dtype=jnp.float32)
    posterior = jnp.asarray(K_GRID_POSTERIOR, dtype=jnp.float32)
    likelihood = jnp.asarray(K_GRID_LIKELIHOOD, dtype=jnp.float32)
    predictive = posterior_predictive_grid(posterior, likelihood)
    for mass, expected in zip(predictive, K_GRID_POSTERIOR_PREDICTIVE):
        assert abs(float(mass) - expected) < K_FLOAT_TOLERANCE
    expectation = posterior_expected_statistic(support, predictive)
    assert abs(expectation - K_GRID_EXPECTED_STATISTIC) < K_FLOAT_TOLERANCE
    discrepancy = posterior_discrepancy(
        K_OBSERVED_STATISTIC, support, predictive
    )
    assert abs(discrepancy - K_GRID_DISCREPANCY) < K_FLOAT_TOLERANCE
    passed = posterior_discrepancy_check(
        K_OBSERVED_STATISTIC, support, predictive, K_DISCREPANCY_TOLERANCE_PASS
    )
    assert passed.status == K_STATUS_PASS
    failed = posterior_discrepancy_check(
        K_OBSERVED_STATISTIC, support, predictive, K_DISCREPANCY_TOLERANCE_FAIL
    )
    assert failed.status == K_STATUS_FAIL
    consistent = ppc_p_value(
        K_OBSERVED_STATISTIC, support, predictive, K_EXTREMENESS_THRESHOLD
    )
    assert consistent.status == K_STATUS_PASS
    assert abs(consistent.value - K_GRID_P_VALUE) < K_FLOAT_TOLERANCE
    concentrated = jnp.asarray(K_CONCENTRATED_PREDICTIVE, dtype=jnp.float32)
    extreme = ppc_p_value(
        K_CONCENTRATED_OBSERVATION,
        support,
        concentrated,
        K_CONCENTRATED_EXTREMENESS_THRESHOLD,
    )
    assert extreme.status == K_STATUS_FAIL
    assert abs(extreme.value - K_CONCENTRATED_TAIL) < K_FLOAT_TOLERANCE


# CEP:ID: CS-350
# CEP:WHAT: The Pearson residual check reports the hand maximum 7 over sqrt(15), passes at the wide tolerance, fails at the tight one, and reports the unsupported status for a zero-total count vector.
# CEP:WHY: design.md section 65.2 requires residual analysis; the hand maximum pins the expected-count arithmetic (the total 30 times the predictive probabilities) and the zero-total case pins the design.md 65.6 UNSUPPORTED vocabulary instead of a division by zero.
# CEP:STATUS: complete
# CEP:FAILURE: wrong residuals, statuses, or values fail.
# CEP:ASSUMES: the aligned count and probability fixtures.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_pearson_residuals_hand_value():
    counts = jnp.asarray(K_PEARSON_COUNTS, dtype=jnp.float32)
    probabilities = jnp.asarray(K_PEARSON_PROBABILITIES, dtype=jnp.float32)
    passed = pearson_residuals(counts, probabilities, K_PEARSON_TOLERANCE_PASS)
    assert passed.status == K_STATUS_PASS
    assert abs(passed.value - K_PEARSON_MAX_RESIDUAL) < K_FLOAT_TOLERANCE
    failed = pearson_residuals(counts, probabilities, K_PEARSON_TOLERANCE_FAIL)
    assert failed.status == K_STATUS_FAIL
    assert abs(failed.value - K_PEARSON_MAX_RESIDUAL) < K_FLOAT_TOLERANCE
    empty = jnp.asarray(K_EMPTY_COUNTS, dtype=jnp.float32)
    invalid = pearson_residuals(empty, probabilities, K_PEARSON_TOLERANCE_PASS)
    assert invalid.status == K_STATUS_UNSUPPORTED


# CEP:WHAT: The SBC rank counts the strictly-below samples with ties excluded: three of five below the true value 1.5, and only the zero below the tied true value 1.
# CEP:WHY: design.md section 65.2 defines SBC through the rank of the true parameter against posterior samples; the two fixtures pin the strict inequality and the tie convention (the Lean sbcRank definition's array counterpart).
# CEP:STATUS: complete
# CEP:FAILURE: wrong counts fail.
# CEP:ASSUMES: finite sample lists.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_sbc_rank_counts_below():
    assert sbc_rank(K_RANK_TRUE, K_RANK_SAMPLES) == K_RANK_BELOW
    assert sbc_rank(K_TIE_TRUE, K_TIE_SAMPLES) == K_TIE_BELOW


# CEP:ID: CS-351
# CEP:WHAT: The exact posterior rows of the conjugate grid carry the hand Bayes values, their single-draw SBC rank masses are both the fair half (the uniformity pass), a declared posterior that always draws parameter 0 deviates by the hand 0.35 and fails, and a negative declared row reports the unsupported status.
# CEP:WHY: design.md section 65.5 requires the SBC rank of an exact posterior to be uniform over its support; the Lean sbcRankUniform theorem states both masses equal the fair half, and this test is its numerical regression (with the miscalibration detector and the design.md 65.6 UNSUPPORTED status on the two failure sides).
# CEP:STATUS: complete
# CEP:FAILURE: wrong rows, masses, deviations, or statuses fail.
# CEP:ASSUMES: the conjugate grid fixture and the declared posterior row contracts.
# CEP:COST: constant (three nested grid loops of the fixture's size).
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_sbc_uniformity_exact_posterior():
    prior = jnp.asarray(K_GRID_PRIOR, dtype=jnp.float32)
    likelihood = jnp.asarray(K_GRID_LIKELIHOOD, dtype=jnp.float32)
    rows = exact_posterior_rows(prior, likelihood)
    for mass, expected in zip(rows[0], K_EXACT_ROW_Y0):
        assert abs(float(mass) - expected) < K_FLOAT_TOLERANCE
    rank_zero, rank_one = sbc_rank_masses(prior, likelihood, rows)
    assert abs(rank_zero - K_RANK_HALF) < K_FLOAT_TOLERANCE
    assert abs(rank_one - K_RANK_HALF) < K_FLOAT_TOLERANCE
    uniform = sbc_uniformity(prior, likelihood, rows, K_SBC_TOLERANCE)
    assert uniform.status == K_STATUS_PASS
    assert uniform.value < K_SBC_TOLERANCE
    miscalibrated = jnp.asarray(K_DELTA_ROWS, dtype=jnp.float32)
    deviant = sbc_uniformity(
        prior, likelihood, miscalibrated, K_MISCALIBRATION_TOLERANCE
    )
    assert deviant.status == K_STATUS_FAIL
    assert abs(deviant.value - K_DELTA_DEVIATION) < K_FLOAT_TOLERANCE
    negative = jnp.asarray(K_NEGATIVE_ROWS, dtype=jnp.float32)
    invalid = sbc_uniformity(
        prior, likelihood, negative, K_MISCALIBRATION_TOLERANCE
    )
    assert invalid.status == K_STATUS_UNSUPPORTED


# CEP:ID: CS-352
# CEP:WHAT: The central credible interval returns the hand bounds (0.0, 1.0) on the symmetric and peaked mass fixtures, the six aligned exact-posterior datasets cover five of six truths (the hand 5/6, at least the nominal level, the Lean coverage theorem's direction), and the empty dataset list reports the unsupported status.
# CEP:WHY: design.md section 65.2 requires posterior coverage diagnostics and section 65.5 requires an exact posterior credible region to cover at least its nominal level under the prior-predictive joint; the six datasets enumerate exactly that joint (both truths per observed data row), so the hand 5/6 pins the cumulative-mass inversion and the coverage guarantee's direction.
# CEP:STATUS: complete
# CEP:FAILURE: wrong bounds, coverage values, or statuses fail.
# CEP:ASSUMES: ordered supports, normalized rows, and truths on the support.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_coverage_of_exact_interval():
    support = jnp.asarray(K_STATISTIC_SUPPORT, dtype=jnp.float32)
    masses = jnp.asarray(K_COVERAGE_MASSES, dtype=jnp.float32)
    lower, upper = central_credible_interval(support, masses, K_CREDIBLE_LEVEL)
    assert abs(lower - K_INTERVAL_LOWER) < K_FLOAT_TOLERANCE
    assert abs(upper - K_INTERVAL_UPPER) < K_FLOAT_TOLERANCE
    peaked = jnp.asarray(K_PEAKED_MASSES, dtype=jnp.float32)
    peaked_lower, peaked_upper = central_credible_interval(
        support, peaked, K_PEAKED_LEVEL
    )
    assert abs(peaked_lower - K_INTERVAL_LOWER) < K_FLOAT_TOLERANCE
    assert abs(peaked_upper - K_INTERVAL_UPPER) < K_FLOAT_TOLERANCE
    theta_support = jnp.asarray(K_THETA_SUPPORT, dtype=jnp.float32)
    row_fixtures = (
        K_EXACT_ROW_Y0,
        K_EXACT_ROW_Y0,
        K_EXACT_ROW_Y1,
        K_EXACT_ROW_Y1,
        K_EXACT_ROW_Y2,
        K_EXACT_ROW_Y2,
    )
    rows = [jnp.asarray(row, dtype=jnp.float32) for row in row_fixtures]
    covered = coverage_diagnostic(
        theta_support, rows, list(K_COVERAGE_TRUTHS), K_CREDIBLE_LEVEL,
        K_COVERAGE_TOLERANCE,
    )
    assert covered.status == K_STATUS_PASS
    assert abs(covered.value - K_COVERAGE_VALUE) < K_FLOAT_TOLERANCE
    assert covered.value >= K_CREDIBLE_LEVEL
    empty = coverage_diagnostic(
        theta_support, [], [], K_CREDIBLE_LEVEL, K_COVERAGE_TOLERANCE
    )
    assert empty.status == K_STATUS_UNSUPPORTED


# CEP:WHAT: The unreachable-target clamp of the central credible interval: a mass vector whose cumulative sums never reach either interval target clamps both edges to the last support value (the hand degenerate (2.0, 2.0)), a vector that reaches the lower but never the upper target clamps only the upper edge (the hand (1.0, 2.0), the case an all-false first-true search would invert), and the coverage diagnostic reports the degenerate row honestly as UNSUPPORTED.
# CEP:WHY: design.md section 65.2's interval construction is a cumulative-mass inversion whose declared failure mode is the short (unnormalized) row: the first-true search of an all-false mask would silently clamp to the first support value and can invert the interval, so the hand fixtures pin the corrected last-value clamp on both the degenerate and the partially short rows and the design.md 65.6 UNSUPPORTED status keeps the clamped interval out of the empirical coverage.
# CEP:STATUS: complete
# CEP:FAILURE: wrong bounds, an inverted interval, or a missing UNSUPPORTED status fail.
# CEP:ASSUMES: the ordered statistic support and the deliberately short mass fixtures.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_central_interval_unreachable_targets_clamp():
    support = jnp.asarray(K_STATISTIC_SUPPORT, dtype=jnp.float32)
    short = jnp.asarray(K_SHORT_MASSES, dtype=jnp.float32)
    short_lower, short_upper = central_credible_interval(support, short, K_CREDIBLE_LEVEL)
    assert (short_lower, short_upper) == (K_SHORT_INTERVAL_BOUND, K_SHORT_INTERVAL_BOUND)
    partial_lower, partial_upper = central_credible_interval(support, jnp.asarray(K_PARTIAL_SHORT_MASSES, dtype=jnp.float32), K_CREDIBLE_LEVEL)
    assert (partial_lower, partial_upper) == (K_PARTIAL_SHORT_LOWER, K_SHORT_INTERVAL_BOUND)
    clamped = coverage_diagnostic(support, [short], [K_SHORT_INTERVAL_BOUND], K_CREDIBLE_LEVEL, K_COVERAGE_TOLERANCE)
    assert clamped.status == K_STATUS_UNSUPPORTED


# CEP:ID: CS-353
# CEP:WHAT: The conflict check passes with the hand extremeness tail 0.77 at the observation 2, fails with the hand 0.22 tail at the extreme-low observation 0, fails with the exact zero tail at the out-of-support observation 5, and reports the unsupported status on a negative predictive.
# CEP:WHY: design.md section 65.2 requires prior-data conflict detection; extremeness measured from the predictive's own center (the hand expectation 1.33) covers both directions, and the negative-mass predictive must report the design.md 65.6 UNSUPPORTED status rather than a meaningless tail.
# CEP:STATUS: complete
# CEP:FAILURE: wrong centers, tails, or statuses fail.
# CEP:ASSUMES: the ordered support and the non-negative predictive fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_conflict_flags_extreme_observation():
    support = jnp.asarray(K_STATISTIC_SUPPORT, dtype=jnp.float32)
    predictive = jnp.asarray(K_PRIOR_PREDICTIVE, dtype=jnp.float32)
    center = predictive_expectation(support, predictive)
    assert abs(center - K_CONFLICT_CENTER) < K_FLOAT_TOLERANCE
    consistent = prior_data_conflict(
        K_CONFLICT_PASS_OBSERVATION, support, predictive, K_CONFLICT_THRESHOLD
    )
    assert consistent.status == K_STATUS_PASS
    assert abs(consistent.value - K_CONFLICT_PASS_TAIL) < K_FLOAT_TOLERANCE
    conflicting = prior_data_conflict(
        K_CONFLICT_FAIL_OBSERVATION, support, predictive,
        K_CONFLICT_FAIL_THRESHOLD,
    )
    assert conflicting.status == K_STATUS_FAIL
    assert abs(conflicting.value - K_CONFLICT_TAIL_OBS0) < K_FLOAT_TOLERANCE
    outside = prior_data_conflict(
        K_EXTREME_STATISTIC, support, predictive, K_CONFLICT_THRESHOLD
    )
    assert outside.status == K_STATUS_FAIL
    assert outside.value < K_FLOAT_TOLERANCE
    negative = jnp.asarray(K_NEGATIVE_PROBABILITIES, dtype=jnp.float32)
    invalid = prior_data_conflict(
        K_CONFLICT_PASS_OBSERVATION, support, negative, K_CONFLICT_THRESHOLD
    )
    assert invalid.status == K_STATUS_UNSUPPORTED


# CEP:ID: CS-354
# CEP:WHAT: The OOD check passes with the hand minimum density 0.23 on two in-support values, fails with the exact zero density of an out-of-support value, fails with the hand 0.55 on a single low-density value, and reports the unsupported status on a negative predictive.
# CEP:WHY: design.md section 65.2 requires out-of-distribution detection by the predictive density threshold; the out-of-support value must carry the exact zero density so the most extreme case can never be missed, and the negative predictive carries the design.md 65.6 UNSUPPORTED status.
# CEP:STATUS: complete
# CEP:FAILURE: wrong densities or statuses fail.
# CEP:ASSUMES: the ordered support and the non-negative predictive fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_ood_flags_low_density_observation():
    support = jnp.asarray(K_STATISTIC_SUPPORT, dtype=jnp.float32)
    predictive = jnp.asarray(K_PRIOR_PREDICTIVE, dtype=jnp.float32)
    inlier = ood_detection(
        list(K_OOD_PASS_VALUES), support, predictive, K_OOD_THRESHOLD
    )
    assert inlier.status == K_STATUS_PASS
    assert abs(inlier.value - K_OOD_MIN_DENSITY) < K_FLOAT_TOLERANCE
    flagged = ood_detection(
        list(K_OOD_MIXED_VALUES), support, predictive, K_OOD_THRESHOLD
    )
    assert flagged.status == K_STATUS_FAIL
    assert flagged.value < K_FLOAT_TOLERANCE
    low = ood_detection(
        list(K_OOD_LOW_VALUES), support, predictive, K_OOD_LOW_THRESHOLD
    )
    assert low.status == K_STATUS_FAIL
    assert abs(low.value - K_OOD_LOW_DENSITY) < K_FLOAT_TOLERANCE
    negative = jnp.asarray(K_NEGATIVE_PROBABILITIES, dtype=jnp.float32)
    invalid = ood_detection(
        list(K_OOD_LOW_VALUES), support, negative, K_OOD_LOW_THRESHOLD
    )
    assert invalid.status == K_STATUS_UNSUPPORTED


# CEP:ID: CS-355
# CEP:WHAT: The exact two-sided binomial tail p-value matches its hand values: 2/16 for all four matches of a fair statistic, one for the centered case, and 422/1048576 for 18 matches in 20 fair draws (the detection value of the correction-loop fixture).
# CEP:WHY: design.md section 65.4's detect step is the exact binomial law of the match statistic under the model's cell probabilities; the three hand values pin the at-least-as-far rule and the two-sided tail over the full count support with no sampling.
# CEP:STATUS: complete
# CEP:FAILURE: wrong tails fail.
# CEP:ASSUMES: match probabilities in the unit interval and observed counts within the totals.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_dependency_p_value_hand_value():
    extreme = dependency_p_value(
        K_BINOMIAL_ALL_MATCH, K_BINOMIAL_TOTAL, K_BINOMIAL_FAIR
    )
    assert abs(extreme - K_BINOMIAL_TWO_SIDED) < K_FLOAT_TOLERANCE
    centered = dependency_p_value(
        K_BINOMIAL_CENTER, K_BINOMIAL_TOTAL, K_BINOMIAL_FAIR
    )
    assert abs(centered - K_BINOMIAL_FULL_TAIL) < K_FLOAT_TOLERANCE
    detected = dependency_p_value(K_MATCH_COUNT, K_MATCH_TOTAL, K_BINOMIAL_FAIR)
    assert abs(detected - K_MATCH_DETECTION_P_VALUE) < K_FLOAT_TOLERANCE


# CEP:ID: CS-356
# CEP:WHAT: The closed correction loop of design.md 65.4 on the missing-dependency fixture: the dependency discrepancy of the 18-of-20 match counts is detected at the declared threshold, the affected pair and variables are identified, both declared candidates are evaluated (the corrective pair factor resolves the discrepancy at the hand p-value 0.4018769 and improves the hand score, the biased unary does neither), the report recommends the corrective factor, states that the correction helped, and the counts consistent with the base model detect nothing and recommend nothing; the triple-variable extension (two flagged pairs, 18/18/16 matches) pins the worst-case aggregation: a candidate that resolves the first flagged pair but leaves the second unresolved carries the hand minimum 422/1048576, does not help, and earns no recommendation even though its score beats the base; and the near-fair 12-match counts pin the base value to the actual worst pair p-value (527900/1048576) even when no pair is flagged.
# CEP:WHY: design.md section 65.4 requires the six-step loop with failures of corrections reported with the same prominence as successes and adoption never silent; every number in the report is a hand value (the base cells 0.25, the corrected cells 0.4/0.1, and the binomial tails), so the loop's detection, identification, evaluation, comparison, and verdict are all pinned; the unhelped candidate in the same report is the prominence check; and the triple extension is the resolved-every-flagged-pair check (a single-pair evaluation would have let the half-resolved candidate through) with the base value kept honest on both the flagged and the unflagged sides.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong detection, identification, flagged-pair set, p-value, score, base value, recommendation, or helped verdict fails.
# CEP:ASSUMES: the base model's and the triple fixture's equal domain sizes (the match statistic's precondition) and counts aligned with the row-major assignment enumeration.
# CEP:COST: constant (three graphs of four cells, one graph of eight cells, and four binomial tails of 20 draws).
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_correction_loop_missing_dependency_helped():
    base_factors = [
        (scope, table) for scope, table in K_LOOP_BASE_FACTORS
    ]
    match_candidate = CandidateCorrection(
        name=K_MATCH_NAME,
        kind=K_KIND_ADDED_FACTOR,
        variable=K_MATCH_VARIABLE,
        scope=K_MATCH_SCOPE,
        table=K_MATCH_TABLE,
    )
    bias_candidate = CandidateCorrection(
        name=K_BIAS_NAME,
        kind=K_KIND_ALTERNATIVE_DISTRIBUTION,
        variable=K_BIAS_VARIABLE,
        scope=K_BIAS_SCOPE,
        table=K_BIAS_TABLE,
    )
    report = run_correction_loop(
        K_LOOP_DOMAINS,
        base_factors,
        list(K_LOOP_COUNTS),
        [match_candidate, bias_candidate],
        K_LOOP_THRESHOLD,
    )
    assert report.detected
    assert report.affected_pairs == [K_LOOP_AFFECTED_PAIR]
    assert report.affected_variables == list(K_LOOP_AFFECTED_VARIABLES)
    assert (
        abs(report.base_dependency_p_value - K_MATCH_DETECTION_P_VALUE)
        < K_FLOAT_TOLERANCE
    )
    assert abs(report.base_log_predictive_score - K_LOOP_BASE_SCORE) < (
        K_SCORE_TOLERANCE
    )
    assert len(report.candidate_evaluations) == K_LOOP_EVALUATION_COUNT
    match_evaluation = report.candidate_evaluations[K_FIRST_EVALUATION]
    bias_evaluation = report.candidate_evaluations[K_SECOND_EVALUATION]
    assert match_evaluation.name == K_MATCH_NAME
    assert (
        abs(match_evaluation.dependency_p_value - K_LOOP_CORRECTED_P_VALUE)
        < K_PVALUE_TOLERANCE
    )
    assert (
        abs(match_evaluation.log_predictive_score - K_LOOP_MATCH_SCORE)
        < K_SCORE_TOLERANCE
    )
    assert match_evaluation.helped
    assert bias_evaluation.name == K_BIAS_NAME
    assert (
        abs(bias_evaluation.dependency_p_value - K_MATCH_DETECTION_P_VALUE)
        < K_FLOAT_TOLERANCE
    )
    assert (
        abs(bias_evaluation.log_predictive_score - K_LOOP_BIAS_SCORE)
        < K_SCORE_TOLERANCE
    )
    assert not bias_evaluation.helped
    assert report.recommendation == K_MATCH_NAME
    assert report.helped
    assert report.interpretation == (
        "correction helped; the recommended candidate resolves the discrepancy"
    )
    null_report = run_correction_loop(
        K_LOOP_DOMAINS,
        base_factors,
        list(K_LOOP_NULL_COUNTS),
        [match_candidate],
        K_LOOP_THRESHOLD,
    )
    assert not null_report.detected
    assert null_report.recommendation == K_NO_RECOMMENDATION
    assert not null_report.helped
    assert null_report.interpretation == (
        "no declared correction helped the detected discrepancy"
    )
    triple_factors = [
        (scope, table) for scope, table in K_TRIPLE_BASE_FACTORS
    ]
    triple_candidate = CandidateCorrection(
        name=K_TRIPLE_MATCH_NAME,
        kind=K_KIND_ADDED_FACTOR,
        variable=K_TRIPLE_MATCH_VARIABLE,
        scope=K_TRIPLE_MATCH_SCOPE,
        table=K_TRIPLE_MATCH_TABLE,
    )
    triple_report = run_correction_loop(
        K_TRIPLE_DOMAINS,
        triple_factors,
        list(K_TRIPLE_COUNTS),
        [triple_candidate],
        K_TRIPLE_THRESHOLD,
    )
    assert triple_report.detected
    assert triple_report.affected_pairs == list(K_TRIPLE_AFFECTED_PAIRS)
    assert triple_report.affected_variables == list(K_TRIPLE_AFFECTED_VARIABLES)
    assert (
        abs(triple_report.base_dependency_p_value - K_TRIPLE_FLAGGED_P_VALUE)
        < K_FLOAT_TOLERANCE
    )
    assert abs(triple_report.base_log_predictive_score - K_TRIPLE_BASE_SCORE) < (
        K_SCORE_TOLERANCE
    )
    assert len(triple_report.candidate_evaluations) == 1
    triple_evaluation = triple_report.candidate_evaluations[K_FIRST_EVALUATION]
    assert triple_evaluation.name == K_TRIPLE_MATCH_NAME
    assert (
        abs(triple_evaluation.dependency_p_value - K_TRIPLE_WORST_PAIR_P_VALUE)
        < K_PVALUE_TOLERANCE
    )
    assert (
        abs(triple_evaluation.log_predictive_score - K_TRIPLE_MATCH_SCORE)
        < K_SCORE_TOLERANCE
    )
    assert not triple_evaluation.helped
    assert triple_report.recommendation == K_NO_RECOMMENDATION
    assert not triple_report.helped
    unflagged_report = run_correction_loop(
        K_LOOP_DOMAINS,
        base_factors,
        list(K_UNFLAGGED_COUNTS),
        [match_candidate],
        K_LOOP_THRESHOLD,
    )
    assert not unflagged_report.detected
    assert (
        abs(unflagged_report.base_dependency_p_value - K_UNFLAGGED_BASE_P_VALUE)
        < K_FLOAT_TOLERANCE
    )
    assert unflagged_report.recommendation == K_NO_RECOMMENDATION
    assert not unflagged_report.helped
