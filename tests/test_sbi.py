# CEP:FILE: tests/test_sbi.py
# CEP:WHAT: Tests of the simulation-based inference subsystem: the point-mass ABC exactness fixture where the ABC posterior recovers the exactly known posterior of the deterministic identity simulator, the hand-computed tolerance-smoothing value at a positive tolerance, the exact acceptance probability equal to the hand prior predictive tolerance-ball probability with the seeded rejection rate near it, the summary-statistic ball fixture where the declared summary changes the hand acceptance value and posterior, the argmax and decreasing-objective guarantees of NPE, NLE, and NRE after fixed-seed short training with the NPE bit-for-bit reproducibility under one key, the sequential rounds exhausting the declared simulation budget exactly and stopping at it with the degenerate-budget refusals at entry, and the unsupported statuses when no simulator is declared.
# CEP:WHY: design.md section 69.4 states the formal guarantees these tests numerically mirror (the normalized ABC posterior, the point-mass exactness, and the acceptance rate equal to the prior predictive ball probability), and design.md section 69.3 requires the approximation information and the unsupported status on every SBI result; the deterministic identity simulator with a known posterior makes every fixture hand-checkable, the halved-summary fixture proves the declared summary statistic is applied inside the ball comparison rather than skipped, and the degenerate-budget fixture proves a zero round count or a zero step budget fails loudly instead of returning a supported none posterior or crashing mid-run.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any exactness, hand value, argmax, objective-decrease, budget, reproducibility, degenerate-budget refusal, or unsupported-status assertion failing.
# CEP:ASSUMES: the identity simulator fixture over the four-cell grid; float32 tolerance is a named constant.
# CEP:COST: constant; three short training runs and one sequential run (the shared fixtures are cached).
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""SBI tests: ABC exactness, hand acceptance, NPE/NLE/NRE, sequential rounds."""

import functools
import math

import jax
import jax.numpy as jnp
import pytest

from prn_core.sbi.abc import K_REASON_SAMPLED_POSTERIOR
from prn_core.sbi.abc import SimulatorSpec
from prn_core.sbi.abc import abc_acceptance_probability
from prn_core.sbi.abc import abc_posterior
from prn_core.sbi.abc import rejection_abc
from prn_core.sbi.neural import neural_likelihood_estimation
from prn_core.sbi.neural import neural_posterior_estimation
from prn_core.sbi.neural import neural_ratio_estimation
from prn_core.sbi.sequential import sequential_sbi

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Loose declared tolerance for the trained neural posteriors on the trivially
# learnable deterministic simulator (measured total variation about 0.0024).
K_NEURAL_TV_TOLERANCE: float = 0.05

# Half factor of the test's total-variation computation.
K_TV_HALF: float = 0.5

# Master seed of the SBI test fixtures (one explicit key per run).
K_SBI_SEED: int = 11

# Rejection sampler draw count.
K_REJECTION_DRAWS: int = 400

# Declared band of the seeded rejection acceptance rate around the exact
# prior predictive ball probability (measured 0.76 against the exact 0.75).
K_ACCEPTANCE_BAND: float = 0.05

# Four-cell grid of the deterministic identity simulator.
K_GRID: tuple = (0.0, 1.0, 2.0, 3.0)

# Uniform prior over the four parameter cells.
K_PRIOR: tuple = (0.25, 0.25, 0.25, 0.25)

# Observed value of every fixture (grid cell one).
K_OBSERVED_VALUE: float = 1.0

# Point-mass tolerance of the exactness fixture.
K_POINT_MASS_TOLERANCE: float = 0.0

# Positive tolerance of the smoothing fixture (ball covers cells zero, one, two).
K_SMOOTHING_TOLERANCE: float = 1.5

# Hand-computed point-mass ABC posterior: the exactly known posterior of the
# identity simulator at the observed cell one.
K_EXACT_POSTERIOR: tuple = (0.0, 1.0, 0.0, 0.0)

# Hand-computed smoothed ABC posterior at tolerance 1.5: the ball covers the
# simulated observations of the first three parameters only.
K_SMOOTHED_POSTERIOR: tuple = (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0, 0.0)

# Hand-computed prior predictive ball probability at tolerance 1.5: three of
# the four parameters' deterministic observations lie in the ball.
K_BALL_ACCEPTANCE: float = 0.75

# Hand-computed prior predictive ball probability at the point-mass tolerance.
K_POINT_MASS_ACCEPTANCE: float = 0.25

# Index of the observed cell (grid cell one).
K_OBSERVED_INDEX: int = 1

# Identity table of the deterministic simulator (observation equals parameter).
K_IDENTITY_TABLE: tuple = (
    (1.0, 0.0, 0.0, 0.0),
    (0.0, 1.0, 0.0, 0.0),
    (0.0, 0.0, 1.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
)

# Sequential fixture budget and round count.
K_SEQUENTIAL_BUDGET: int = 24
K_SEQUENTIAL_ROUNDS: int = 3

# Degenerate sequential budgets of the loud-failure fixture (zero rounds, zero steps,
# and a budget below the round count).
K_ZERO_ROUNDS: int = 0
K_ZERO_STEPS: int = 0
K_SHORT_BUDGET: int = 2

# Cache depth of the shared trained fixtures.
K_CACHE_SIZE: int = 1

# Scale factor of the halved summary statistic of the summary fixture.
K_SUMMARY_HALF: float = 0.5

# Hand-computed ball acceptance under the halved summary at tolerance 1.5:
# every summarized cell lies within the ball, so the acceptance is one and
# the ABC posterior collapses back to the prior.
K_HALVED_SUMMARY_ACCEPTANCE: float = 1.0

# Hand-computed ABC posterior under the halved summary at tolerance 1.5: the
# full-ball acceptance makes every numerator the prior mass.
K_HALVED_SUMMARY_POSTERIOR: tuple = (0.25, 0.25, 0.25, 0.25)

# Short training budget of the reproducibility fixture (the run happens twice).
K_SHORT_STEPS: int = 40

# Short pair budget of the reproducibility fixture.
K_SHORT_PAIRS: int = 64


# CEP:WHAT: Builds the identity simulator fixture over the four-cell grid.
# CEP:WHY: The deterministic identity simulator has the exactly known posterior every exactness assertion is hand-checked against; one constructor keeps the fixture single-sourced.
# CEP:STATUS: complete
# CEP:FAILURE: none; a fixed fixture.
# CEP:ASSUMES: the declared grid, prior, and identity table constants.
# CEP:COST: constant.
# CEP:EVIDENCE: this module's tests.
# CEP:SECURITY: no untrusted input.
def identity_spec():
    return SimulatorSpec(
        parameter_grid=jnp.asarray(K_GRID, dtype=jnp.float32),
        prior_masses=jnp.asarray(K_PRIOR, dtype=jnp.float32),
        observation_grid=jnp.asarray(K_GRID, dtype=jnp.float32),
        likelihood_table=jnp.asarray(K_IDENTITY_TABLE, dtype=jnp.float32),
    )


# CEP:WHAT: Builds the no-simulator fixture: the same grids and prior with a none simulator table.
# CEP:WHY: design.md section 69.3 requires the unsupported status when no simulator is declared; this is the declared absence every entry point must refuse.
# CEP:STATUS: complete
# CEP:FAILURE: none; a fixed fixture.
# CEP:ASSUMES: the declared grid and prior constants.
# CEP:COST: constant.
# CEP:EVIDENCE: this module's unsupported-status test.
# CEP:SECURITY: no untrusted input.
def no_simulator_spec():
    return SimulatorSpec(
        parameter_grid=jnp.asarray(K_GRID, dtype=jnp.float32),
        prior_masses=jnp.asarray(K_PRIOR, dtype=jnp.float32),
        observation_grid=jnp.asarray(K_GRID, dtype=jnp.float32),
        likelihood_table=None,
    )


# CEP:WHAT: The independently computed Bayes posterior of the identity simulator at the observed cell (the referee of the exactness fixture).
# CEP:WHY: The exactness assertion must compare against a posterior computed independently of the ABC path; the referee normalizes the simulator row times the prior in plain jax operations.
# CEP:STATUS: complete
# CEP:FAILURE: none; a fixed computation.
# CEP:ASSUMES: the identity simulator fixture.
# CEP:COST: constant.
# CEP:EVIDENCE: this module's exactness test.
# CEP:SECURITY: no untrusted input.
def referee_posterior():
    spec = identity_spec()
    row = spec.likelihood_table[K_OBSERVED_INDEX]
    numerators = spec.prior_masses * row
    return numerators / jnp.sum(numerators)


# CEP:WHAT: Builds the shared trained NPE fixture once per test session from the module seed key.
# CEP:WHY: The argmax, tolerance, and objective assertions consume the identical deterministic artifact; caching keeps the suite at one shared training cost.
# CEP:STATUS: complete
# CEP:FAILURE: propagates training failures.
# CEP:ASSUMES: the identity simulator fixture.
# CEP:COST: one NPE training run.
# CEP:EVIDENCE: this module's tests.
# CEP:SECURITY: no untrusted input.
@functools.lru_cache(maxsize=K_CACHE_SIZE)
def trained_npe():
    return neural_posterior_estimation(
        identity_spec(), K_OBSERVED_VALUE, jax.random.PRNGKey(K_SBI_SEED)
    )


# CEP:WHAT: Builds the shared trained NLE fixture once per test session from the module seed key.
# CEP:WHY: The likelihood argmax and objective assertions consume the identical deterministic artifact; caching keeps the suite at one shared training cost.
# CEP:STATUS: complete
# CEP:FAILURE: propagates training failures.
# CEP:ASSUMES: the identity simulator fixture.
# CEP:COST: one NLE training run.
# CEP:EVIDENCE: this module's tests.
# CEP:SECURITY: no untrusted input.
@functools.lru_cache(maxsize=K_CACHE_SIZE)
def trained_nle():
    return neural_likelihood_estimation(
        identity_spec(), K_OBSERVED_VALUE, jax.random.PRNGKey(K_SBI_SEED)
    )


# CEP:WHAT: Builds the shared trained NRE fixture once per test session from the module seed key.
# CEP:WHY: The ratio argmax and objective assertions consume the identical deterministic artifact; caching keeps the suite at one shared training cost.
# CEP:STATUS: complete
# CEP:FAILURE: propagates training failures.
# CEP:ASSUMES: the identity simulator fixture.
# CEP:COST: one NRE training run.
# CEP:EVIDENCE: this module's tests.
# CEP:SECURITY: no untrusted input.
@functools.lru_cache(maxsize=K_CACHE_SIZE)
def trained_nre():
    return neural_ratio_estimation(
        identity_spec(), K_OBSERVED_VALUE, jax.random.PRNGKey(K_SBI_SEED)
    )


# CEP:WHAT: Builds the shared sequential fixture once per test session from the module seed key.
# CEP:WHY: The budget, round, and argmax assertions consume the identical deterministic artifact; caching keeps the suite at one shared sequential cost.
# CEP:STATUS: complete
# CEP:FAILURE: propagates run failures.
# CEP:ASSUMES: the identity simulator fixture and the declared budget and rounds.
# CEP:COST: one sequential run.
# CEP:EVIDENCE: this module's tests.
# CEP:SECURITY: no untrusted input.
@functools.lru_cache(maxsize=K_CACHE_SIZE)
def sequential_run():
    return sequential_sbi(
        identity_spec(),
        K_OBSERVED_VALUE,
        jax.random.PRNGKey(K_SBI_SEED),
        K_SEQUENTIAL_BUDGET,
        K_SEQUENTIAL_ROUNDS,
    )


# CEP:WHAT: ABC with the point-mass kernel recovers the exactly known posterior of the deterministic simulator, and a declared reference turns the result's assurance into a certified total-variation bound of zero.
# CEP:WHY: design.md section 69.4, second target: for the point-mass tolerance the ABC posterior equals the true posterior; the certified assurance at zero distance is the numerical mirror of the exactness statement, and the referee posterior is computed independently of the ABC path.
# CEP:STATUS: complete
# CEP:FAILURE: any cell of the point-mass ABC posterior departing from the referee or the hand exact posterior, or the certified bound departing from zero.
# CEP:ASSUMES: the identity simulator fixture and the point-mass tolerance.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_abc_point_mass_recovers_exact_posterior():
    result = abc_posterior(
        identity_spec(), K_OBSERVED_VALUE, K_POINT_MASS_TOLERANCE,
        reference=referee_posterior(),
    )
    assert result.status == "supported"
    for cell, expected in zip(result.posterior, K_EXACT_POSTERIOR):
        assert abs(float(cell) - expected) < K_FLOAT_TOLERANCE
    for cell, referee in zip(result.posterior, referee_posterior()):
        assert abs(float(cell) - float(referee)) < K_FLOAT_TOLERANCE
    assert abs(result.acceptance_rate - K_POINT_MASS_ACCEPTANCE) < (
        K_FLOAT_TOLERANCE
    )
    assert result.assurance.kind == "certified"
    assert abs(result.assurance.certified.bound) < K_FLOAT_TOLERANCE


# CEP:WHAT: A positive tolerance smooths the ABC posterior to the hand-computed value and the acceptance probability to the hand prior predictive ball probability.
# CEP:WHY: design.md section 69.4, first and third targets at a positive tolerance: the kernel-weighted posterior stays normalized while the ball widens, and the acceptance probability is the prior predictive ball mass (three of the four parameters' observations in the ball).
# CEP:STATUS: complete
# CEP:FAILURE: any cell of the smoothed posterior or the acceptance probability departing from the hand values.
# CEP:ASSUMES: the identity simulator fixture and the smoothing tolerance.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_abc_tolerance_smoothing_hand_value():
    result = abc_posterior(
        identity_spec(), K_OBSERVED_VALUE, K_SMOOTHING_TOLERANCE
    )
    for cell, expected in zip(result.posterior, K_SMOOTHED_POSTERIOR):
        assert abs(float(cell) - expected) < K_FLOAT_TOLERANCE
    assert abs(result.acceptance_rate - K_BALL_ACCEPTANCE) < K_FLOAT_TOLERANCE
    assert abs(float(jnp.sum(result.posterior)) - 1.0) < K_FLOAT_TOLERANCE


# CEP:WHAT: The exact ABC acceptance probability equals the hand prior predictive ball probability.
# CEP:WHY: design.md section 69.4, third target: the ABC acceptance probability equals the prior predictive probability of the tolerance ball, which makes rejection sampling's acceptance rate computable; the hand value three quarters is computed from the fixture by counting the parameters whose deterministic observations lie in the ball.
# CEP:STATUS: complete
# CEP:FAILURE: the acceptance probability departing from the hand value.
# CEP:ASSUMES: the identity simulator fixture and the smoothing tolerance.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_abc_acceptance_rate_equals_hand_ball_probability():
    probability = abc_acceptance_probability(
        identity_spec(), K_OBSERVED_VALUE, K_SMOOTHING_TOLERANCE
    )
    assert abs(probability - K_BALL_ACCEPTANCE) < K_FLOAT_TOLERANCE


# CEP:WHAT: The halved summary statistic of the summary fixture: half of every grid value.
# CEP:WHY: design.md section 69.2 requires summary statistics in the ABC comparison; the halving changes which cells lie in the tolerance ball at the smoothing tolerance, so the fixture distinguishes a genuinely applied summary from a silently skipped one.
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure scalar function.
# CEP:ASSUMES: the input is a jnp scalar or array of grid values.
# CEP:COST: elementwise.
# CEP:EVIDENCE: test_abc_summary_statistic_matches_hand_ball.
# CEP:SECURITY: no untrusted input.
def halved_summary(values):
    return values * K_SUMMARY_HALF


# CEP:WHAT: A declared summary statistic is applied inside the ball comparison: under the halved summary at the smoothing tolerance every summarized cell lies in the ball, so the acceptance probability is one and the ABC posterior is the prior, unlike the raw-value fixture whose acceptance is three quarters.
# CEP:WHY: design.md section 69.2 requires ABC to compare summaries of observations rather than raw observations; a summary implementation that silently fell back to raw values would reproduce the raw hand values (acceptance three quarters, smoothed posterior) and fail this fixture, and the result record must carry the applied summary name.
# CEP:STATUS: complete
# CEP:FAILURE: an acceptance probability off the hand value one, a posterior off the prior, a wrong summary name, or a total mass off one.
# CEP:ASSUMES: the identity simulator fixture, the smoothing tolerance, and the halved summary function.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_abc_summary_statistic_matches_hand_ball():
    result = abc_posterior(
        identity_spec(), K_OBSERVED_VALUE, K_SMOOTHING_TOLERANCE,
        summary=halved_summary,
    )
    assert result.status == "supported"
    assert result.summary == "halved_summary"
    assert abs(result.acceptance_rate - K_HALVED_SUMMARY_ACCEPTANCE) < (
        K_FLOAT_TOLERANCE
    )
    for cell, expected in zip(result.posterior, K_HALVED_SUMMARY_POSTERIOR):
        assert abs(float(cell) - expected) < K_FLOAT_TOLERANCE
    assert abs(float(jnp.sum(result.posterior)) - 1.0) < K_FLOAT_TOLERANCE


# CEP:WHAT: NPE is bit-for-bit reproducible under one explicit key: two short training runs with the same key produce identical posterior values.
# CEP:WHY: design.md section 38 requires explicit PRNG keys and deterministic execution, and the neural estimators are declared deterministic under fixed seeds; the assertion catches any hidden state or wall-clock dependence in the trainer before it can reach the recorded results.
# CEP:STATUS: complete
# CEP:FAILURE: two same-key runs differing in any cell of the returned posterior.
# CEP:ASSUMES: the identity simulator fixture and the module seed key.
# CEP:COST: two short training runs of the declared budget.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: randomness only through the explicit key.
def test_npe_reproducible_under_one_key():
    first = neural_posterior_estimation(
        identity_spec(), K_OBSERVED_VALUE, jax.random.PRNGKey(K_SBI_SEED),
        steps=K_SHORT_STEPS, pair_count=K_SHORT_PAIRS,
    )
    second = neural_posterior_estimation(
        identity_spec(), K_OBSERVED_VALUE, jax.random.PRNGKey(K_SBI_SEED),
        steps=K_SHORT_STEPS, pair_count=K_SHORT_PAIRS,
    )
    assert bool(jnp.array_equal(first.value, second.value))


# CEP:WHAT: The seeded rejection sampler's empirical acceptance rate lies within the declared band of the exact prior predictive ball probability, and its empirical posterior is supported with an unguaranteed assurance.
# CEP:WHY: design.md section 69.2 requires the rejection form; the empirical rate is a binomial frequency around the population value the Lean abcAcceptanceProb_eq_ballMass theorem pins, and the sample-based posterior honestly carries no bound.
# CEP:STATUS: complete
# CEP:FAILURE: the empirical rate leaving the declared band, or a supported result without the unguaranteed assurance.
# CEP:ASSUMES: the identity simulator fixture, the smoothing tolerance, and the module seed key.
# CEP:COST: one rejection run of the declared draw count.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: randomness only through the explicit key.
def test_rejection_acceptance_rate_near_hand_ball_probability():
    result = rejection_abc(
        identity_spec(),
        K_OBSERVED_VALUE,
        K_SMOOTHING_TOLERANCE,
        jax.random.PRNGKey(K_SBI_SEED),
        K_REJECTION_DRAWS,
    )
    assert result.status == "supported"
    assert abs(result.acceptance_rate - K_BALL_ACCEPTANCE) <= K_ACCEPTANCE_BAND
    assert result.assurance.kind == "unguaranteed"
    assert result.assurance.unguaranteed.conditions[0] == K_REASON_SAMPLED_POSTERIOR


# CEP:WHAT: The seeded rejection posterior at the point-mass tolerance concentrates its argmax on the observed cell.
# CEP:WHY: design.md section 69.2's rejection ABC must at minimum recover the mode of the exactly known posterior of the deterministic simulator; the argmax assertion is robust to the finite draw count while remaining meaningful.
# CEP:STATUS: complete
# CEP:FAILURE: an argmax away from the observed cell.
# CEP:ASSUMES: the identity simulator fixture and the module seed key.
# CEP:COST: one rejection run of the declared draw count.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: randomness only through the explicit key.
def test_rejection_posterior_argmax():
    result = rejection_abc(
        identity_spec(),
        K_OBSERVED_VALUE,
        K_POINT_MASS_TOLERANCE,
        jax.random.PRNGKey(K_SBI_SEED),
        K_REJECTION_DRAWS,
    )
    assert int(jnp.argmax(result.posterior)) == K_OBSERVED_INDEX
    assert result.draws == K_REJECTION_DRAWS
    assert result.accepted_count > 0


# CEP:WHAT: NPE after fixed-seed short training predicts the correct argmax on the noiseless deterministic simulator, stays within the declared loose total-variation tolerance of the exactly known posterior, and decreases its training objective.
# CEP:WHY: design.md section 69.2 requires neural posterior estimation; on the trivially learnable deterministic simulator the trained estimator must at least place the argmax correctly (the meaningful deterministic claim) while the objective decrease proves the training descended, and the loose tolerance records how far the amortized posterior actually is.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong argmax, a total variation above the declared tolerance, or a final loss at or above the initial loss.
# CEP:ASSUMES: the identity simulator fixture and the module seed key.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_npe_argmax_and_objective():
    run = trained_npe()
    assert run.status == "supported"
    assert int(jnp.argmax(run.value)) == K_OBSERVED_INDEX
    distance = float(
        K_TV_HALF
        * jnp.sum(jnp.abs(jnp.asarray(run.value) - jnp.asarray(K_EXACT_POSTERIOR)))
    )
    assert distance <= K_NEURAL_TV_TOLERANCE
    assert run.final_loss < float(run.loss_history[0])


# CEP:WHAT: NLE after fixed-seed short training predicts the correct likelihood argmax at the declared parameter and decreases its training objective.
# CEP:WHY: design.md section 69.2 requires neural likelihood estimation; on the deterministic simulator the surrogate likelihood must peak at the parameter's own observation cell, and the objective decrease proves the training descended.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong argmax or a final loss at or above the initial loss.
# CEP:ASSUMES: the identity simulator fixture and the module seed key.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_nle_argmax_and_objective():
    run = trained_nle()
    assert run.status == "supported"
    assert int(jnp.argmax(run.value)) == K_OBSERVED_INDEX
    assert run.final_loss < float(run.loss_history[0])


# CEP:WHAT: NRE after fixed-seed short training predicts the correct ratio-posterior argmax at the observed value and decreases its binary classification objective.
# CEP:WHY: design.md section 69.2 requires neural ratio estimation; on the deterministic simulator the matched-versus-unmatched classifier must rank the observed cell's parameter highest, and the objective decrease proves the contrastive training descended.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong argmax or a final loss at or above the initial loss.
# CEP:ASSUMES: the identity simulator fixture and the module seed key.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_nre_argmax_and_objective():
    run = trained_nre()
    assert run.status == "supported"
    assert int(jnp.argmax(run.value)) == K_OBSERVED_INDEX
    assert run.final_loss < float(run.loss_history[0])


# CEP:WHAT: The sequential rounds allocate the declared budget exactly and stop at it: the total simulation count equals the budget, the round records count the declared rounds, the allocations sum to the budget, and the run is reproducible under one key.
# CEP:WHY: design.md section 69.2 requires adaptive simulation allocation across rounds under a declared simulation budget; the exhaustion contract (the sum of the entropy-driven round allocations equals the budget exactly and the rounds stop there) is the budget guarantee the design demands, and bit-for-bit reproducibility is the design.md section 38 explicit-key rule.
# CEP:STATUS: complete
# CEP:FAILURE: a total simulation count off the budget, a wrong round count, allocations not summing to the budget, or two same-key runs differing.
# CEP:ASSUMES: the identity simulator fixture, the declared budget and rounds, and the module seed key.
# CEP:COST: one cached sequential run plus one reproducibility run.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: randomness only through the explicit key.
def test_sequential_rounds_exhaust_declared_budget():
    run = sequential_run()
    assert run.status == "supported"
    assert run.total_simulations == K_SEQUENTIAL_BUDGET
    assert run.budget == K_SEQUENTIAL_BUDGET
    assert len(run.round_records) == K_SEQUENTIAL_ROUNDS
    assert sum(record.simulations for record in run.round_records) == (
        K_SEQUENTIAL_BUDGET
    )
    assert run.round_records[0].proposal == "prior"
    repeat = sequential_sbi(
        identity_spec(),
        K_OBSERVED_VALUE,
        jax.random.PRNGKey(K_SBI_SEED),
        K_SEQUENTIAL_BUDGET,
        K_SEQUENTIAL_ROUNDS,
    )
    assert bool(jnp.array_equal(run.posterior, repeat.posterior))


# CEP:WHAT: The sequential posterior concentrates its argmax on the observed cell after the declared rounds.
# CEP:WHY: The sequential rounds exist to sharpen the amortized posterior; the argmax on the deterministic simulator is the meaningful deterministic quality claim of the run.
# CEP:STATUS: complete
# CEP:FAILURE: an argmax away from the observed cell.
# CEP:ASSUMES: the cached sequential fixture.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_sequential_posterior_argmax():
    run = sequential_run()
    assert int(jnp.argmax(run.posterior)) == K_OBSERVED_INDEX


# CEP:WHAT: Degenerate sequential budgets fail loudly at entry: a zero round count, a zero per-round step budget, and a budget below the round count each raise ValueError before any simulator is touched, instead of returning a supported result with a none posterior or crashing mid-run with an index error.
# CEP:WHY: design.md section 38 requires degenerate inputs to fail explicitly rather than silently produce partial results; the sequential run with zero rounds previously returned the supported status with a none posterior and a zero-step run crashed inside the loss history, so the entry validation is pinned by this loud-failure fixture to keep both failure modes loud.
# CEP:STATUS: complete
# CEP:FAILURE: any of the three degenerate declarations passing silently instead of raising ValueError.
# CEP:ASSUMES: the identity simulator fixture and the module seed key.
# CEP:COST: constant (every case raises at entry before any computation).
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_sequential_degenerate_budgets_fail_loudly():
    spec = identity_spec()
    key = jax.random.PRNGKey(K_SBI_SEED)
    with pytest.raises(ValueError):
        sequential_sbi(spec, K_OBSERVED_VALUE, key, K_SEQUENTIAL_BUDGET, K_ZERO_ROUNDS)
    with pytest.raises(ValueError):
        sequential_sbi(
            spec, K_OBSERVED_VALUE, key, K_SEQUENTIAL_BUDGET, K_SEQUENTIAL_ROUNDS,
            steps=K_ZERO_STEPS,
        )
    with pytest.raises(ValueError):
        sequential_sbi(
            spec, K_OBSERVED_VALUE, key, K_SHORT_BUDGET, K_SEQUENTIAL_ROUNDS
        )


# CEP:WHAT: Every SBI entry point returns the unsupported status with a none value and an unguaranteed assurance when no simulator is declared.
# CEP:WHY: design.md section 69.3 requires the unsupported status when no simulator is declared; the refusal must be uniform across the exact ABC path, the rejection path, the three neural estimators, and the sequential rounds, and the assurance must refuse to claim any bound.
# CEP:STATUS: complete
# CEP:FAILURE: any entry point returning a supported status, a value, or a claimed bound.
# CEP:ASSUMES: the no-simulator fixture and the module seed key.
# CEP:COST: constant (every path refuses before any computation).
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_missing_simulator_is_unsupported():
    spec = no_simulator_spec()
    key = jax.random.PRNGKey(K_SBI_SEED)
    exact = abc_posterior(spec, K_OBSERVED_VALUE, K_SMOOTHING_TOLERANCE)
    rejection = rejection_abc(
        spec, K_OBSERVED_VALUE, K_SMOOTHING_TOLERANCE, key, K_REJECTION_DRAWS
    )
    npe = neural_posterior_estimation(spec, K_OBSERVED_VALUE, key)
    nle = neural_likelihood_estimation(spec, K_OBSERVED_VALUE, key)
    nre = neural_ratio_estimation(spec, K_OBSERVED_VALUE, key)
    sequential = sequential_sbi(
        spec, K_OBSERVED_VALUE, key, K_SEQUENTIAL_BUDGET, K_SEQUENTIAL_ROUNDS
    )
    for result in (exact, rejection):
        assert result.status == "unsupported"
        assert result.posterior is None
        assert result.assurance.kind == "unguaranteed"
    for result in (npe, nle, nre):
        assert result.status == "unsupported"
        assert result.value is None
        assert result.assurance.kind == "unguaranteed"
    assert math.isnan(exact.acceptance_rate)
    assert sequential.status == "unsupported"
    assert sequential.posterior is None
    assert sequential.total_simulations == 0
