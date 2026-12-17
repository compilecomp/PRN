# CEP:FILE: tests/test_robustness.py
# CEP:WHAT: Tests of the PRN-Robustness subsystem of design.md section 66 on hand-computed finite fixtures: the BMA mixture and model posterior hand values of the two-model grid with the mixture-to-component TV bound, the prior perturbation inside the Lean-stated bound with its hand posterior and distance, the likelihood and structural spread verdicts, the identifiability flag on the flat-likelihood fixture and its peaked counterpart, the stability verdicts of a constructed stable, sensitive, and unstable conclusion with the named mover, and the model comparison posterior with the averaging requirement and the empty-list report.
# CEP:WHY: design.md section 46.2 (benchmark integrity) requires exact hand-computed answers as the ground truth a gate measures against, and design.md section 50 requires the unit tests of every subsystem operation; every constant below is derived by hand from the same two-model and three-cell grids the kernels enumerate, so the mixture arithmetic, the Bayes-rule posteriors, the perturbation bound of the Lean sensPosteriorTvBound theorem, and the verdict bands are pinned against paper arithmetic instead of trusted.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: wrong masses, distances, verdicts, statuses, or a named mover fail.
# CEP:ASSUMES: the fixture posteriors are normalized rows on their shared grids; the stability support values are ordered; every tolerance is a named constant.
# CEP:COST: constant; every fixture is a fixed tuple and every kernel is a grid computation with no sampling.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Robustness subsystem tests: BMA, sensitivity, identifiability, stability, selection."""

import jax.numpy as jnp

from prn_core.robustness.bma import bayesian_model_averaging
from prn_core.robustness.bma import K_STATUS_PASS as K_BMA_STATUS_PASS
from prn_core.robustness.bma import K_STATUS_UNSUPPORTED
from prn_core.robustness.bma import model_posterior
from prn_core.robustness.identifiability import identifiability_diagnostic
from prn_core.robustness.identifiability import K_STATUS_IDENTIFIED
from prn_core.robustness.identifiability import K_STATUS_UNIDENTIFIED
from prn_core.robustness.selection import averaging_required
from prn_core.robustness.selection import compare_models
from prn_core.robustness.selection import K_STATUS_AMBIGUOUS
from prn_core.robustness.selection import K_STATUS_DECISIVE
from prn_core.robustness.selection import K_STATUS_SINGLE
from prn_core.robustness.selection import K_STATUS_AVERAGING
from prn_core.robustness.sensitivity import likelihood_sensitivity
from prn_core.robustness.sensitivity import K_STATUS_INSENSITIVE
from prn_core.robustness.sensitivity import K_STATUS_PASS
from prn_core.robustness.sensitivity import K_STATUS_SENSITIVE
from prn_core.robustness.sensitivity import prior_sensitivity
from prn_core.robustness.sensitivity import structural_sensitivity
from prn_core.robustness.stability import conclusion_stability
from prn_core.robustness.stability import K_STATUS_SENSITIVE as K_STABILITY_STATUS_SENSITIVE
from prn_core.robustness.stability import K_STATUS_STABLE
from prn_core.robustness.stability import K_STATUS_UNSTABLE

# Float comparison tolerance of the hand-value assertions.
K_FLOAT_TOLERANCE: float = 1e-6

# Cell count of the shared grid of the BMA and sensitivity fixtures.
K_GRID_CELLS: int = 3

# Model count of the BMA and comparison fixtures.
K_MODEL_COUNT: int = 2

# BMA fixture: per-model posteriors on the shared three-cell grid.
K_BMA_POSTERIORS: tuple = ((0.2, 0.5, 0.3), (0.6, 0.1, 0.3))

# BMA fixture: per-model evidences p(D|M_m).
K_BMA_EVIDENCES: tuple = (2.0, 1.0)

# BMA fixture: prior model weights p(M_m).
K_BMA_MODEL_PRIORS: tuple = (0.5, 0.5)

# Hand-computed model posterior: numerators (1.0, 0.5) over the normalizer 1.5.
K_BMA_MODEL_POSTERIOR: tuple = (2.0 / 3.0, 1.0 / 3.0)

# Hand-computed BMA mixture: (2/3)A + (1/3)B cell by cell.
K_BMA_MIXTURE: tuple = (1.0 / 3.0, 11.0 / 30.0, 3.0 / 10.0)

# Hand-computed mixture-to-component distances: to A the 2/15, to B the 4/15.
K_BMA_TVS: tuple = (2.0 / 15.0, 4.0 / 15.0)

# Hand-computed component bounds: one minus the model posterior weights.
K_BMA_BOUNDS: tuple = (1.0 / 3.0, 2.0 / 3.0)

# Declared tolerance of the BMA bound check.
K_BMA_TOLERANCE: float = 1e-6

# Empty model list fixture (the unsupported BMA case).
K_BMA_EMPTY: tuple = ()

# Prior sensitivity fixture: likelihood over the shared three-cell grid.
K_SENS_LIKELIHOOD: tuple = (0.1, 0.2, 0.4)

# Prior sensitivity fixture: the base prior.
K_SENS_PRIOR: tuple = (0.5, 0.3, 0.2)

# Prior sensitivity fixture: the declared perturbation set of perturbed priors.
K_SENS_PERTURBED: tuple = ((0.4, 0.3, 0.3),)

# Hand-computed base posterior: numerators (0.05, 0.06, 0.08) over 0.19.
K_SENS_BASE_POSTERIOR: tuple = (5.0 / 19.0, 6.0 / 19.0, 8.0 / 19.0)

# Hand-computed perturbed posterior: numerators (0.04, 0.06, 0.12) over 0.22.
K_SENS_PERTURBED_POSTERIOR: tuple = (2.0 / 11.0, 3.0 / 11.0, 6.0 / 11.0)

# Hand-computed cell delta of the perturbed prior (the largest mass change).
K_SENS_CELL_DELTA: float = 0.1

# Hand-computed summed likelihood of the fixture.
K_SENS_LIKELIHOOD_TOTAL: float = 0.7

# Hand-computed evidence of the base prior.
K_SENS_EVIDENCE: float = 0.19

# Hand-computed Lean bound: delta times the summed likelihood over the evidence.
K_SENS_LEAN_BOUND: float = 7.0 / 19.0

# Hand-computed observed distance: the halves of 17, 9, and 26 over 209.
K_SENS_OBSERVED_TV: float = 26.0 / 209.0

# Declared tolerance of the Lean bound check.
K_SENS_TOLERANCE: float = 1e-6

# Likelihood sensitivity fixture: the uniform prior (the posterior equals the likelihood).
K_LIKELIHOOD_PRIOR: tuple = (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)

# Likelihood sensitivity fixture: the base likelihood.
K_LIKELIHOOD_BASE: tuple = (0.2, 0.3, 0.5)

# Likelihood sensitivity fixture: the perturbed likelihoods (the sensitive and the tame one).
K_LIKELIHOOD_PERTURBED: tuple = ((0.3, 0.3, 0.4), (0.22, 0.3, 0.48))

# Hand-computed spread under the sensitive perturbation.
K_LIKELIHOOD_TV: float = 0.1

# Hand-computed spread under the tame perturbation.
K_LIKELIHOOD_TAME_TV: float = 0.02

# Index of the tame perturbation within the declared likelihood perturbation list.
K_LIKELIHOOD_TAME_INDEX: int = 1

# Declared spread tolerance of the likelihood and structural fixtures.
K_SPREAD_TOLERANCE: float = 0.05

# Structural sensitivity fixture: the base structure posterior.
K_STRUCTURAL_BASE: tuple = (0.2, 0.5, 0.3)

# Structural sensitivity fixture: the declared candidate structures' posteriors.
K_STRUCTURAL_ALTERNATIVES: tuple = ((0.22, 0.5, 0.28), (0.4, 0.4, 0.2))

# Structural sensitivity fixture: the labels of the declared candidate structures.
K_STRUCTURAL_LABELS: tuple = ("chain", "fork")

# Hand-computed distances from the base to each alternative structure.
K_STRUCTURAL_TVS: tuple = (0.02, 0.2)

# Identifiability fixture: the flat likelihood over four cells.
K_FLAT_LIKELIHOOD: tuple = (0.25, 0.25, 0.25, 0.25)

# Identifiability fixture: the prior of the flat-likelihood case.
K_IDENT_FLAT_PRIOR: tuple = (0.1, 0.2, 0.3, 0.4)

# Identifiability fixture: the peaked likelihood over three cells.
K_PEAKED_LIKELIHOOD: tuple = (1.0, 1.0, 2.0)

# Identifiability fixture: the prior of the peaked case.
K_IDENT_PEAKED_PRIOR: tuple = (0.2, 0.3, 0.5)

# Hand-computed peaked posterior: numerators (0.2, 0.3, 1.0) over 1.5.
K_IDENT_PEAKED_POSTERIOR: tuple = (2.0 / 15.0, 1.0 / 5.0, 2.0 / 3.0)

# Hand-computed peaked information: the distance from the prior, one sixth.
K_IDENT_PEAKED_TV: float = 1.0 / 6.0

# Hand-computed peaked concentration: the peak posterior mass.
K_IDENT_CONCENTRATION: float = 2.0 / 3.0

# Grid cell of the peaked posterior mode.
K_IDENT_MODE_INDEX: int = 2

# Declared tolerance of the identifiability flags.
K_IDENT_TOLERANCE: float = 0.01

# Support values of the conclusion functional (the posterior mean of the support).
K_CONCLUSION_SUPPORT: tuple = (0.0, 1.0, 2.0)

# Stable conclusion fixture: the baseline posterior (mean 1.1).
K_STABLE_BASELINE: tuple = (0.2, 0.5, 0.3)

# Stable conclusion fixture: the declared perturbation set (means 1.08 and 1.12).
K_STABLE_PERTURBATIONS: tuple = (("grid shift", (0.21, 0.5, 0.29)), ("grid tilt", (0.19, 0.5, 0.31)))

# Hand-computed deviation of the stable fixture.
K_STABLE_DEVIATION: float = 0.02

# Sensitive conclusion fixture: the perturbation (mean 1.0) of the same baseline.
K_SENSITIVE_PERTURBATIONS: tuple = (("mass tilt", (0.25, 0.5, 0.25)),)

# Hand-computed deviation of the sensitive fixture.
K_SENSITIVE_DEVIATION: float = 0.1

# Unstable conclusion fixture: the baseline posterior (mean 0.2).
K_UNSTABLE_BASELINE: tuple = (0.8, 0.2, 0.0)

# Unstable conclusion fixture: the perturbation that flips the mass (mean 1.8).
K_UNSTABLE_PERTURBATIONS: tuple = (("mass flip", (0.0, 0.2, 0.8)),)

# Hand-computed deviation of the unstable fixture.
K_UNSTABLE_DEVIATION: float = 1.6

# Stable band of the stability verdicts.
K_STABLE_BAND: float = 0.05

# Unstable band of the stability verdicts.
K_UNSTABLE_BAND: float = 0.2

# Name of the perturbation that moves the unstable conclusion.
K_UNSTABLE_MOVER: str = "mass flip"

# Name of the perturbation with the largest move of the stable conclusion.
K_STABLE_MOVER: str = "grid shift"

# Selection fixture: evidences of the decisive comparison.
K_DECISIVE_EVIDENCES: tuple = (3.0, 1.0)

# Selection fixture: evidences of the ambiguous comparison.
K_AMBIGUOUS_EVIDENCES: tuple = (1.2, 1.0)

# Selection fixture: prior model weights and names.
K_SELECTION_PRIORS: tuple = (0.5, 0.5)
K_SELECTION_NAMES: tuple = ("linear", "quadratic")

# Hand-computed decisive model posterior.
K_DECISIVE_POSTERIOR: tuple = (0.75, 0.25)

# Hand-computed ambiguous model posterior: numerators (0.6, 0.5) over 1.1.
K_AMBIGUOUS_POSTERIOR: tuple = (6.0 / 11.0, 5.0 / 11.0)

# Decisive threshold of the comparison fixtures.
K_DECISIVE_THRESHOLD: float = 0.7

# Negligible threshold of the averaging requirement fixtures.
K_NEGLIGIBLE_THRESHOLD: float = 0.1

# Single-model fixture: only the first model carries non-negligible mass.
K_SINGLE_WEIGHTS: tuple = (0.95, 0.04)

# Model count of the averaging-required verdicts.
K_REQUIRED_COUNT: float = 2.0


# CEP:WHAT: The declared conclusion functional of the stability fixtures: the posterior mean of the support values.
# CEP:WHY: design.md 66.4 evaluates a declared conclusion functional over the perturbation set; the support mean is the hand-checkable functional whose value moves 0.02, 0.1, and 1.6 across the three fixtures.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the posterior aligns with the support values.
# CEP:COST: one product and one reduction.
# CEP:EVIDENCE: the stability verdict assertions below.
# CEP:SECURITY: no untrusted input.
def conclusion_mean(posterior):
    return jnp.sum(jnp.asarray(K_CONCLUSION_SUPPORT) * posterior)


# CEP:WHAT: The BMA mixture of the two-model grid equals its hand value cell by cell, the model posterior equals (2/3, 1/3) and sums to one, and an empty model list reports the unsupported status.
# CEP:WHY: design.md 66.3 defines the mixture and the model posterior, and the Lean bmaNormalized and modelPosteriorNormalized theorems make both normalize; the hand values pin the averaging arithmetic on paper and the empty-list case pins the declared failure behavior.
# CEP:STATUS: complete
# CEP:FAILURE: wrong mixture cells, wrong model posterior, a non-unit posterior total, or a wrong empty-list status fails.
# CEP:ASSUMES: the two-model fixture rows are normalized on the shared three-cell grid.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_bma_mixture_matches_hand_value():
    posteriors = jnp.asarray(K_BMA_POSTERIORS, dtype=jnp.float32)
    evidences = jnp.asarray(K_BMA_EVIDENCES, dtype=jnp.float32)
    model_priors = jnp.asarray(K_BMA_MODEL_PRIORS, dtype=jnp.float32)
    weights = model_posterior(evidences, model_priors)
    weights_list = weights.tolist()
    assert len(weights_list) == K_MODEL_COUNT
    assert abs(weights_list[0] - K_BMA_MODEL_POSTERIOR[0]) < K_FLOAT_TOLERANCE
    assert abs(weights_list[1] - K_BMA_MODEL_POSTERIOR[1]) < K_FLOAT_TOLERANCE
    assert abs(sum(weights_list) - 1.0) < K_FLOAT_TOLERANCE
    result = bayesian_model_averaging(
        posteriors, evidences, model_priors, K_BMA_TOLERANCE
    )
    mixture = result.mixture.tolist()
    assert len(mixture) == K_GRID_CELLS
    for cell in range(K_GRID_CELLS):
        assert abs(mixture[cell] - K_BMA_MIXTURE[cell]) < K_FLOAT_TOLERANCE
    assert abs(sum(mixture) - 1.0) < K_FLOAT_TOLERANCE
    empty = bayesian_model_averaging(
        jnp.asarray(K_BMA_EMPTY, dtype=jnp.float32),
        jnp.asarray(K_BMA_EMPTY, dtype=jnp.float32),
        jnp.asarray(K_BMA_EMPTY, dtype=jnp.float32),
        K_BMA_TOLERANCE,
    )
    assert empty.status == K_STATUS_UNSUPPORTED


# CEP:WHAT: Every mixture-to-component distance of the two-model fixture equals its hand value and stays within the total weight of the other components, and the full report carries the pass status.
# CEP:WHY: design.md 66.5 makes the mixture-to-component bound the third formal target (the Lean bmaTvToComponent theorem); the hand values 2/15 and 4/15 against the bounds 1/3 and 2/3 pin the theorem's guarantee numerically on the same fixture as the mixture.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong distance, a distance beyond its bound, or a wrong status fails.
# CEP:ASSUMES: the same two-model fixture as the mixture test.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_bma_tv_bound_respected():
    posteriors = jnp.asarray(K_BMA_POSTERIORS, dtype=jnp.float32)
    evidences = jnp.asarray(K_BMA_EVIDENCES, dtype=jnp.float32)
    model_priors = jnp.asarray(K_BMA_MODEL_PRIORS, dtype=jnp.float32)
    result = bayesian_model_averaging(
        posteriors, evidences, model_priors, K_BMA_TOLERANCE
    )
    distances = result.component_tvs.tolist()
    bounds = result.component_bounds.tolist()
    for model in range(K_MODEL_COUNT):
        assert abs(distances[model] - K_BMA_TVS[model]) < K_FLOAT_TOLERANCE
        assert abs(bounds[model] - K_BMA_BOUNDS[model]) < K_FLOAT_TOLERANCE
        assert distances[model] <= bounds[model] + K_BMA_TOLERANCE
    assert result.status == K_BMA_STATUS_PASS


# CEP:WHAT: The prior perturbation of the fixture moves the posterior by the hand distance 26/209, which stays within the Lean-stated bound delta times the summed likelihood over the evidence (7/19), and the base and perturbed posteriors equal their hand values.
# CEP:WHY: design.md 66.5 requires a prior perturbation to move the posterior by at most a computable bound; the Lean sensPosteriorTvBound theorem proves the delta * sum(likelihood) / evidence bound, and this fixture checks the observed distance, the cell delta, and the bound against paper arithmetic so the theorem's guarantee is exercised numerically.
# CEP:STATUS: complete
# CEP:FAILURE: wrong posteriors, wrong delta or bound, a distance beyond the bound, or a wrong status fails.
# CEP:ASSUMES: the fixture likelihood and priors are aligned on the shared three-cell grid.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_prior_sensitivity_respects_lean_bound():
    likelihood = jnp.asarray(K_SENS_LIKELIHOOD, dtype=jnp.float32)
    prior = jnp.asarray(K_SENS_PRIOR, dtype=jnp.float32)
    perturbed = [jnp.asarray(one, dtype=jnp.float32) for one in K_SENS_PERTURBED]
    result = prior_sensitivity(likelihood, prior, perturbed, K_SENS_TOLERANCE)
    base = result.base_posterior.tolist()
    moved = result.perturbed_posteriors[0].tolist()
    for cell in range(K_GRID_CELLS):
        assert abs(base[cell] - K_SENS_BASE_POSTERIOR[cell]) < K_FLOAT_TOLERANCE
        assert abs(moved[cell] - K_SENS_PERTURBED_POSTERIOR[cell]) < (
            K_FLOAT_TOLERANCE
        )
    assert abs(result.cell_deltas[0] - K_SENS_CELL_DELTA) < K_FLOAT_TOLERANCE
    assert abs(result.lean_bounds[0] - K_SENS_LEAN_BOUND) < K_FLOAT_TOLERANCE
    assert abs(result.observed_tvs[0] - K_SENS_OBSERVED_TV) < K_FLOAT_TOLERANCE
    assert result.observed_tvs[0] <= result.lean_bounds[0] + K_SENS_TOLERANCE
    assert result.status == K_STATUS_PASS


# CEP:WHAT: The likelihood perturbation 0.3/0.3/0.4 moves the posterior by the hand spread 0.1 beyond the declared tolerance (sensitive), and the tame perturbation 0.22/0.3/0.48 moves it by 0.02 inside the tolerance (insensitive).
# CEP:WHY: design.md 66.2 requires likelihood sensitivity analysis over a declared perturbation set; the uniform prior makes the posterior equal the likelihood, so the hand spreads reduce to the likelihood differences themselves.
# CEP:STATUS: complete
# CEP:FAILURE: wrong spreads or wrong verdicts fail.
# CEP:ASSUMES: the fixture prior is uniform and the likelihoods are aligned on the shared grid.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_likelihood_sensitivity_spread():
    likelihood = jnp.asarray(K_LIKELIHOOD_BASE, dtype=jnp.float32)
    prior = jnp.asarray(K_LIKELIHOOD_PRIOR, dtype=jnp.float32)
    perturbed = [jnp.asarray(one, dtype=jnp.float32) for one in K_LIKELIHOOD_PERTURBED]
    result = likelihood_sensitivity(likelihood, prior, perturbed, K_SPREAD_TOLERANCE)
    assert len(result.observed_tvs) == K_MODEL_COUNT
    assert abs(result.observed_tvs[0] - K_LIKELIHOOD_TV) < K_FLOAT_TOLERANCE
    assert abs(result.observed_tvs[1] - K_LIKELIHOOD_TAME_TV) < K_FLOAT_TOLERANCE
    assert abs(result.value - K_LIKELIHOOD_TV) < K_FLOAT_TOLERANCE
    assert result.status == K_STATUS_SENSITIVE
    tame = likelihood_sensitivity(
        likelihood, prior, perturbed[K_LIKELIHOOD_TAME_INDEX:], K_SPREAD_TOLERANCE
    )
    assert abs(tame.value - K_LIKELIHOOD_TAME_TV) < K_FLOAT_TOLERANCE
    assert tame.status == K_STATUS_INSENSITIVE


# CEP:WHAT: The alternative structures of the declared candidate set move the base posterior by the hand distances 0.02 and 0.2, the spread 0.2 exceeds the declared tolerance (sensitive), and the chain-only candidate set stays inside it (insensitive).
# CEP:WHY: design.md 66.2 requires structural sensitivity analysis over a declared candidate set of alternative graph structures; the hand distances pin the spread arithmetic and the two verdicts pin the tolerance comparison on both sides.
# CEP:STATUS: complete
# CEP:FAILURE: wrong distances or wrong verdicts fail.
# CEP:ASSUMES: the base and alternative posteriors are normalized on the shared grid; the labels align with the alternatives.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_structural_sensitivity_spread():
    base = jnp.asarray(K_STRUCTURAL_BASE, dtype=jnp.float32)
    alternatives = [
        jnp.asarray(one, dtype=jnp.float32) for one in K_STRUCTURAL_ALTERNATIVES
    ]
    result = structural_sensitivity(
        base, alternatives, list(K_STRUCTURAL_LABELS), K_SPREAD_TOLERANCE
    )
    assert len(result.observed_tvs) == K_MODEL_COUNT
    assert abs(result.observed_tvs[0] - K_STRUCTURAL_TVS[0]) < K_FLOAT_TOLERANCE
    assert abs(result.observed_tvs[1] - K_STRUCTURAL_TVS[1]) < K_FLOAT_TOLERANCE
    assert result.status == K_STATUS_SENSITIVE
    chain_only = structural_sensitivity(
        base,
        alternatives[:K_LIKELIHOOD_TAME_INDEX],
        list(K_STRUCTURAL_LABELS)[:K_LIKELIHOOD_TAME_INDEX],
        K_SPREAD_TOLERANCE,
    )
    assert abs(chain_only.value - K_STRUCTURAL_TVS[0]) < K_FLOAT_TOLERANCE
    assert chain_only.status == K_STATUS_INSENSITIVE


# CEP:WHAT: The flat likelihood leaves the posterior equal to the prior (distance zero, unidentified), and the peaked likelihood identifies the parameter with the hand posterior, distance one sixth, concentration two thirds, and the mode at cell two.
# CEP:WHY: design.md 66.2 requires identifiability analysis; the flat-likelihood fixture is the canonical unidentified grid case (the data carries no parameter information), and the peaked fixture pins the identified posterior's concentration and mode against paper arithmetic.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong flag, distance, concentration, or mode fails.
# CEP:ASSUMES: the fixtures are aligned on their grids with normalized priors.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_identifiability_flat_likelihood_flagged():
    flat = identifiability_diagnostic(
        jnp.asarray(K_FLAT_LIKELIHOOD, dtype=jnp.float32),
        jnp.asarray(K_IDENT_FLAT_PRIOR, dtype=jnp.float32),
        K_IDENT_TOLERANCE,
    )
    assert flat.status == K_STATUS_UNIDENTIFIED
    assert abs(flat.value) < K_FLOAT_TOLERANCE
    posterior = flat.posterior.tolist()
    for cell in range(len(K_IDENT_FLAT_PRIOR)):
        assert abs(posterior[cell] - K_IDENT_FLAT_PRIOR[cell]) < K_FLOAT_TOLERANCE
    peaked = identifiability_diagnostic(
        jnp.asarray(K_PEAKED_LIKELIHOOD, dtype=jnp.float32),
        jnp.asarray(K_IDENT_PEAKED_PRIOR, dtype=jnp.float32),
        K_IDENT_TOLERANCE,
    )
    assert peaked.status == K_STATUS_IDENTIFIED
    assert abs(peaked.value - K_IDENT_PEAKED_TV) < K_FLOAT_TOLERANCE
    assert abs(peaked.concentration - K_IDENT_CONCENTRATION) < K_FLOAT_TOLERANCE
    assert peaked.mode_index == K_IDENT_MODE_INDEX
    peaked_posterior = peaked.posterior.tolist()
    for cell in range(K_GRID_CELLS):
        assert abs(peaked_posterior[cell] - K_IDENT_PEAKED_POSTERIOR[cell]) < (
            K_FLOAT_TOLERANCE
        )


# CEP:WHAT: The stability verdicts of the constructed fixtures: the grid-shift family keeps the conclusion within the stable band (stable, mover grid shift), the mass tilt moves it between the bands (sensitive), and the mass flip moves it beyond the unstable band (unstable, mover mass flip), each with its hand deviation.
# CEP:WHY: design.md 66.4 requires the analyzer to classify stable, sensitive, or unstable and to name the perturbation that moves the conclusion; the three fixtures pin each verdict, its deviation, and its mover against paper means of the support (0, 1, 2).
# CEP:STATUS: complete
# CEP:FAILURE: a wrong verdict, deviation, or mover name fails.
# CEP:ASSUMES: the conclusion functional is the support mean of the declared posteriors.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_stability_verdicts():
    stable = conclusion_stability(
        jnp.asarray(K_STABLE_BASELINE, dtype=jnp.float32),
        [
            (name, jnp.asarray(one, dtype=jnp.float32))
            for name, one in K_STABLE_PERTURBATIONS
        ],
        conclusion_mean,
        K_STABLE_BAND,
        K_UNSTABLE_BAND,
    )
    assert stable.status == K_STATUS_STABLE
    assert abs(stable.value - K_STABLE_DEVIATION) < K_FLOAT_TOLERANCE
    assert stable.mover_name == K_STABLE_MOVER
    sensitive = conclusion_stability(
        jnp.asarray(K_STABLE_BASELINE, dtype=jnp.float32),
        [
            (name, jnp.asarray(one, dtype=jnp.float32))
            for name, one in K_SENSITIVE_PERTURBATIONS
        ],
        conclusion_mean,
        K_STABLE_BAND,
        K_UNSTABLE_BAND,
    )
    assert sensitive.status == K_STABILITY_STATUS_SENSITIVE
    assert abs(sensitive.value - K_SENSITIVE_DEVIATION) < K_FLOAT_TOLERANCE
    unstable = conclusion_stability(
        jnp.asarray(K_UNSTABLE_BASELINE, dtype=jnp.float32),
        [
            (name, jnp.asarray(one, dtype=jnp.float32))
            for name, one in K_UNSTABLE_PERTURBATIONS
        ],
        conclusion_mean,
        K_STABLE_BAND,
        K_UNSTABLE_BAND,
    )
    assert unstable.status == K_STATUS_UNSTABLE
    assert abs(unstable.value - K_UNSTABLE_DEVIATION) < K_FLOAT_TOLERANCE
    assert unstable.mover_name == K_UNSTABLE_MOVER


# CEP:WHAT: The model comparison reports the full model posterior (0.75, 0.25) with the decisive winner linear, the ambiguous comparison reports (6/11, 5/11) with the ambiguous status, and the averaging requirement fires on both spread posteriors but not on the single-model weights.
# CEP:WHY: design.md 66.6 requires model comparison to report the model posterior rather than only a point winner and requires averaging whenever more than one model has non-negligible mass; the fixtures pin the posterior values, both statuses, and the requirement verdicts on both sides of the negligible threshold.
# CEP:STATUS: complete
# CEP:FAILURE: a wrong posterior, winner, status, or requirement verdict fails.
# CEP:ASSUMES: the fixture evidences and priors align with the names.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_model_comparison_reports_posterior():
    decisive = compare_models(
        jnp.asarray(K_DECISIVE_EVIDENCES, dtype=jnp.float32),
        jnp.asarray(K_SELECTION_PRIORS, dtype=jnp.float32),
        list(K_SELECTION_NAMES),
        K_DECISIVE_THRESHOLD,
    )
    decisive_posterior = decisive.model_posterior.tolist()
    for model in range(K_MODEL_COUNT):
        assert abs(decisive_posterior[model] - K_DECISIVE_POSTERIOR[model]) < (
            K_FLOAT_TOLERANCE
        )
    assert decisive.status == K_STATUS_DECISIVE
    assert decisive.winner_name == K_SELECTION_NAMES[0]
    assert decisive.winner_index == 0
    required = averaging_required(
        jnp.asarray(K_DECISIVE_POSTERIOR, dtype=jnp.float32),
        K_NEGLIGIBLE_THRESHOLD,
    )
    assert required.required is True
    assert required.status == K_STATUS_AVERAGING
    assert abs(required.value - K_REQUIRED_COUNT) < K_FLOAT_TOLERANCE
    ambiguous = compare_models(
        jnp.asarray(K_AMBIGUOUS_EVIDENCES, dtype=jnp.float32),
        jnp.asarray(K_SELECTION_PRIORS, dtype=jnp.float32),
        list(K_SELECTION_NAMES),
        K_DECISIVE_THRESHOLD,
    )
    ambiguous_posterior = ambiguous.model_posterior.tolist()
    for model in range(K_MODEL_COUNT):
        assert abs(ambiguous_posterior[model] - K_AMBIGUOUS_POSTERIOR[model]) < (
            K_FLOAT_TOLERANCE
        )
    assert ambiguous.status == K_STATUS_AMBIGUOUS
    single = averaging_required(
        jnp.asarray(K_SINGLE_WEIGHTS, dtype=jnp.float32),
        K_NEGLIGIBLE_THRESHOLD,
    )
    assert single.required is False
    assert single.status == K_STATUS_SINGLE
