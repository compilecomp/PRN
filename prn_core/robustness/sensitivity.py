# CEP:FILE: prn_core/robustness/sensitivity.py
# CEP:WHAT: The sensitivity analyses of design.md 66.2 over declared perturbation sets: the shared grid posterior kernel, prior sensitivity (a declared set of perturbed priors with the Lean perturbation bound of delta times the summed likelihood over the evidence per perturbation), likelihood sensitivity (a declared set of perturbed likelihoods with the posterior spread from the base), and structural sensitivity (a declared candidate set of alternative graph structures with the posterior spread from the base structure).
# CEP:WHY: design.md 66.6 requires sensitivity analyses to operate over declared perturbation sets that are part of the reported result, and design.md 66.5 requires a prior perturbation to move the posterior by at most a computable bound; the Lean sensPosteriorTvBound theorem of formal/PrnCore/Robustness/Sensitivity.lean proves the bound delta * sum(likelihood) / evidence, and prior_sensitivity reports the observed distances against exactly that bound. The design.md 66.2 capabilities are covered explicitly: prior_sensitivity with that Lean bound is the robust Bayesian inference over the declared prior neighborhood, and structural_sensitivity is the alternative-model exploration, probing the design.md 66.1 misspecification class (an underlying model missing an important relationship) through the declared candidate set of alternative structures.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a zero evidence or zero perturbed evidence yields NaN posterior masses (the caller checks positivity, mirroring the Lean hypotheses); an empty perturbation set reports a zero spread with the empty set named in the interpretation rather than a silent pass; a prior perturbation whose observed distance exceeds the Lean bound by more than the tolerance reports the violated status.
# CEP:ASSUMES: the likelihood, prior, and every perturbation are aligned nonnegative vectors on the same shared grid; priors and perturbed priors are normalized; labels align with the alternative structures.
# CEP:COST: one posterior per perturbation; linear in perturbations times cells; no sampling anywhere.
# CEP:EVIDENCE: tests/test_robustness.py.
# CEP:SECURITY: no untrusted input.

"""Sensitivity analyses over declared perturbation sets (design.md 66.2)."""

from typing import NamedTuple

import jax.numpy as jnp

from prn_core.evaluation.metrics import total_variation

# Status of a sensitivity report whose posterior spread stays within the declared tolerance.
K_STATUS_INSENSITIVE: str = "insensitive"

# Status of a sensitivity report whose posterior spread exceeds the declared tolerance.
K_STATUS_SENSITIVE: str = "sensitive"

# Status of a prior sensitivity report whose every observed distance respects the Lean perturbation bound.
K_STATUS_PASS: str = "pass"

# Status of a prior sensitivity report where an observed distance exceeds the Lean bound by more than the tolerance.
K_STATUS_VIOLATED: str = "violated"

# Exact zero spread of an empty perturbation set.
K_ZERO_SPREAD: float = 0.0


class PriorSensitivityResult(NamedTuple):
    # CEP:WHAT: One prior sensitivity report: the status, the largest observed distance as the value, the declared tolerance, the interpretation, and the payload (the base posterior, the perturbed posteriors, the per-perturbation cell deltas, the Lean bounds, and the observed distances).
    # CEP:WHY: design.md 66.6 requires the declared perturbation set to be part of the reported result; the record carries every perturbation's delta, bound, and distance so the Lean sensPosteriorTvBound check is auditable per perturbation instead of collapsed into one scalar.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the status field is one of the four module constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_robustness.py::test_prior_sensitivity_respects_lean_bound.
    # CEP:SECURITY: no untrusted input.
    status: str
    value: float
    tolerance: float
    interpretation: str
    base_posterior: object
    perturbed_posteriors: list
    cell_deltas: list
    lean_bounds: list
    observed_tvs: list


class SpreadResult(NamedTuple):
    # CEP:WHAT: One posterior spread report of the likelihood and structural sensitivity analyzers: the status, the largest observed distance as the value, the declared tolerance, the interpretation, and the payload (the base posterior, the perturbed posteriors, and the observed distances).
    # CEP:WHY: design.md 66.6 requires the declared perturbation set to be part of the reported result; the record keeps the per-perturbation distances alongside the spread verdict so the set is auditable.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the status field is one of the two spread module constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_robustness.py.
    # CEP:SECURITY: no untrusted input.
    status: str
    value: float
    tolerance: float
    interpretation: str
    base_posterior: object
    perturbed_posteriors: list
    observed_tvs: list


# CEP:WHAT: The shared grid posterior kernel: the elementwise likelihood times prior product normalized by its evidence sum.
# CEP:WHY: Every robustness analyzer on grids consumes the same finite-support Bayes update; this kernel is the numerical counterpart of the Lean sensNumerator, sensEvidence, and sensPosterior definitions of the sensitivity layer.
# CEP:STATUS: complete
# CEP:FAILURE: a zero evidence yields NaN masses; the caller checks positivity, mirroring the Lean positive evidence hypothesis.
# CEP:ASSUMES: likelihood and prior are aligned nonnegative vectors whose elementwise product sums positively.
# CEP:COST: one elementwise product and one reduction.
# CEP:EVIDENCE: tests/test_robustness.py::test_prior_sensitivity_respects_lean_bound.
# CEP:SECURITY: no untrusted input.
def grid_posterior(likelihood, prior):
    numerators = likelihood * prior
    return numerators / jnp.sum(numerators)


# CEP:ID: CS-301
# CEP:WHAT: The prior sensitivity analysis over the declared perturbation set: the base posterior, each perturbed posterior, the per-perturbation cell delta (the largest prior mass change), the Lean perturbation bound delta times the summed likelihood over the evidence, and the observed distance of each perturbed posterior from the base, with the pass or violated status of the bound.
# CEP:WHY: design.md 66.5 requires perturbing the prior within a declared neighborhood to move the posterior by at most a computable bound; the Lean sensPosteriorTvBound theorem proves the exact bound delta * sum(likelihood) / evidence, and this analyzer checks every declared perturbation against it so the theorem's guarantee is exercised numerically instead of trusted.
# CEP:STATUS: complete
# CEP:FAILURE: a zero evidence yields NaN masses (the caller checks positivity); an empty perturbation set reports the pass status with a zero value and the empty set named in the interpretation; an observed distance beyond the Lean bound by more than the tolerance reports the violated status.
# CEP:ASSUMES: the likelihood, prior, and every perturbed prior are aligned nonnegative vectors on the shared grid; priors and perturbed priors are normalized.
# CEP:COST: one posterior, one cell delta, and one distance per perturbation.
# CEP:EVIDENCE: tests/test_robustness.py::test_prior_sensitivity_respects_lean_bound.
# CEP:SECURITY: no untrusted input.
def prior_sensitivity(likelihood, prior, perturbed_priors, tolerance):
    likelihood_array = jnp.asarray(likelihood)
    prior_array = jnp.asarray(prior)
    base_posterior = grid_posterior(likelihood_array, prior_array)
    likelihood_total = float(jnp.sum(likelihood_array))
    evidence = float(jnp.sum(likelihood_array * prior_array))
    perturbed_posteriors = []
    cell_deltas = []
    observed_tvs = []
    lean_bounds = []
    for perturbed in perturbed_priors:
        perturbed_posterior = grid_posterior(likelihood_array, jnp.asarray(perturbed))
        cell_delta = float(
            jnp.max(jnp.abs(prior_array - jnp.asarray(perturbed)))
        )
        perturbed_posteriors.append(perturbed_posterior)
        cell_deltas.append(cell_delta)
        observed_tvs.append(
            float(total_variation(base_posterior, perturbed_posterior))
        )
        lean_bounds.append(cell_delta * likelihood_total / evidence)
    if not observed_tvs:
        return PriorSensitivityResult(
            status=K_STATUS_PASS,
            value=K_ZERO_SPREAD,
            tolerance=tolerance,
            interpretation=(
                "the declared prior perturbation set is empty, "
                "so the posterior spread is zero"
            ),
            base_posterior=base_posterior,
            perturbed_posteriors=perturbed_posteriors,
            cell_deltas=cell_deltas,
            lean_bounds=lean_bounds,
            observed_tvs=observed_tvs,
        )
    excesses = [
        observed_tvs[index] - lean_bounds[index]
        for index in range(len(observed_tvs))
    ]
    worst = excesses.index(max(excesses))
    value = max(observed_tvs)
    if max(excesses) <= tolerance:
        status = K_STATUS_PASS
        interpretation = (
            "every declared prior perturbation moves the posterior within "
            "the Lean bound; the largest bound excess is at perturbation "
            "number " + str(worst)
        )
    else:
        status = K_STATUS_VIOLATED
        interpretation = (
            "prior perturbation number " + str(worst)
            + " moves the posterior beyond the Lean bound"
        )
    return PriorSensitivityResult(
        status=status,
        value=value,
        tolerance=tolerance,
        interpretation=interpretation,
        base_posterior=base_posterior,
        perturbed_posteriors=perturbed_posteriors,
        cell_deltas=cell_deltas,
        lean_bounds=lean_bounds,
        observed_tvs=observed_tvs,
    )


# CEP:ID: CS-302
# CEP:WHAT: The likelihood sensitivity analysis over the declared perturbation set of likelihoods: the base posterior, each posterior under a perturbed likelihood, the observed distance of each from the base, and the insensitive or sensitive status against the declared spread tolerance.
# CEP:WHY: design.md 66.2 requires likelihood sensitivity analysis and 66.6 requires the declared perturbation set in the reported result; the posterior spread under perturbed likelihoods is the direct grid measure of how much the observation model, rather than the prior, drives the conclusion.
# CEP:STATUS: complete
# CEP:FAILURE: a zero evidence under any perturbed likelihood yields NaN masses (the caller checks positivity); an empty perturbation set reports the insensitive status with a zero value and the empty set named in the interpretation.
# CEP:ASSUMES: the likelihood, prior, and every perturbed likelihood are aligned nonnegative vectors on the shared grid; the prior is normalized.
# CEP:COST: one posterior and one distance per perturbation.
# CEP:EVIDENCE: tests/test_robustness.py::test_likelihood_sensitivity_spread.
# CEP:SECURITY: no untrusted input.
def likelihood_sensitivity(likelihood, prior, perturbed_likelihoods, tolerance):
    base_posterior = grid_posterior(jnp.asarray(likelihood), jnp.asarray(prior))
    perturbed_posteriors = []
    observed_tvs = []
    for perturbed in perturbed_likelihoods:
        perturbed_posterior = grid_posterior(jnp.asarray(perturbed), jnp.asarray(prior))
        perturbed_posteriors.append(perturbed_posterior)
        observed_tvs.append(
            float(total_variation(base_posterior, perturbed_posterior))
        )
    if not observed_tvs:
        return SpreadResult(
            status=K_STATUS_INSENSITIVE,
            value=K_ZERO_SPREAD,
            tolerance=tolerance,
            interpretation=(
                "the declared likelihood perturbation set is empty, "
                "so the posterior spread is zero"
            ),
            base_posterior=base_posterior,
            perturbed_posteriors=perturbed_posteriors,
            observed_tvs=observed_tvs,
        )
    value = max(observed_tvs)
    worst = observed_tvs.index(value)
    if value <= tolerance:
        status = K_STATUS_INSENSITIVE
        interpretation = (
            "every declared likelihood perturbation keeps the posterior within "
            "the declared tolerance; the largest move is perturbation number "
            + str(worst)
        )
    else:
        status = K_STATUS_SENSITIVE
        interpretation = (
            "perturbed likelihood number " + str(worst)
            + " moves the posterior beyond the declared tolerance"
        )
    return SpreadResult(
        status=status,
        value=value,
        tolerance=tolerance,
        interpretation=interpretation,
        base_posterior=base_posterior,
        perturbed_posteriors=perturbed_posteriors,
        observed_tvs=observed_tvs,
    )


# CEP:ID: CS-303
# CEP:WHAT: The structural sensitivity analysis over the declared candidate set of alternative graph structures: the base structure posterior, each alternative structure posterior on the shared grid, the observed distance of each from the base, and the insensitive or sensitive status against the declared spread tolerance, naming the alternative with the largest move.
# CEP:WHY: design.md 66.2 requires structural sensitivity analysis (is A connected to B or C) and 66.6 requires the declared candidate set in the reported result; the posterior spread across the alternative structures is the direct grid measure of whether the conclusion depends on the declared graph structure.
# CEP:STATUS: complete
# CEP:FAILURE: an empty candidate set reports the insensitive status with a zero value and the empty set named in the interpretation; the labels are assumed aligned with the candidate posteriors.
# CEP:ASSUMES: base_posterior and every alternative posterior are normalized vectors on the shared grid; labels align with alternative_posteriors.
# CEP:COST: one distance per alternative structure.
# CEP:EVIDENCE: tests/test_robustness.py::test_structural_sensitivity_spread.
# CEP:SECURITY: no untrusted input.
def structural_sensitivity(base_posterior, alternative_posteriors, labels, tolerance):
    base_array = jnp.asarray(base_posterior)
    perturbed_posteriors = []
    observed_tvs = []
    for alternative in alternative_posteriors:
        alternative_array = jnp.asarray(alternative)
        perturbed_posteriors.append(alternative_array)
        observed_tvs.append(
            float(total_variation(base_array, alternative_array))
        )
    if not observed_tvs:
        return SpreadResult(
            status=K_STATUS_INSENSITIVE,
            value=K_ZERO_SPREAD,
            tolerance=tolerance,
            interpretation=(
                "the declared alternative structure set is empty, "
                "so the posterior spread is zero"
            ),
            base_posterior=base_array,
            perturbed_posteriors=perturbed_posteriors,
            observed_tvs=observed_tvs,
        )
    value = max(observed_tvs)
    worst = observed_tvs.index(value)
    if value <= tolerance:
        status = K_STATUS_INSENSITIVE
        interpretation = (
            "every declared alternative structure keeps the posterior within "
            "the declared tolerance; the largest move is " + labels[worst]
        )
    else:
        status = K_STATUS_SENSITIVE
        interpretation = (
            "the alternative structure " + labels[worst]
            + " moves the posterior beyond the declared tolerance"
        )
    return SpreadResult(
        status=status,
        value=value,
        tolerance=tolerance,
        interpretation=interpretation,
        base_posterior=base_array,
        perturbed_posteriors=perturbed_posteriors,
        observed_tvs=observed_tvs,
    )
