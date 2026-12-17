# CEP:FILE: prn_core/robustness/bma.py
# CEP:WHAT: Bayesian model averaging over a finite declared model list on shared grids (design.md 66.3): the model posterior from evidences and prior model weights, the BMA mixture as the model posterior weighted sum of the per-model posterior rows, and the full BMA report whose per-component total-variation distances from the mixture are checked against the total weight of the other components.
# CEP:WHY: design.md 66.3 requires the averaging p(theta|D) = sum_m p(theta|D,M_m) p(M_m|D) instead of silent commitment to one model, and design.md 66.5 makes the mixture normalization, the model posterior normalization, and the mixture-to-component distance bound the formal targets; the kernels here are the numerical counterparts of the Lean bmaNormalized, modelPosteriorNormalized, and bmaTvToComponent theorems of formal/PrnCore/Robustness/ModelAveraging.lean, so the reported mixture, weights, and bounds are regressions against kernel-checked facts.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a zero model normalizer yields NaN masses (the caller checks positivity, mirroring the Lean positive normalizer hypothesis of modelPosteriorNormalized); an empty model list reports the unsupported status with a NaN value instead of a silent empty mixture; a component distance beyond its bound by more than the tolerance reports the violated status instead of a silent mixture.
# CEP:ASSUMES: posteriors is (model, cell) with nonnegative rows normalized on the shared grid; evidences and model_priors are aligned nonnegative vectors whose numerators sum positively.
# CEP:COST: linear in models times cells; one distance per model; no sampling anywhere.
# CEP:EVIDENCE: tests/test_robustness.py.
# CEP:SECURITY: no untrusted input.

"""Bayesian model averaging over a declared finite model list (design.md 66.3)."""

from typing import NamedTuple

import jax.numpy as jnp

from prn_core.evaluation.metrics import total_variation

# Status of a BMA report whose every mixture-to-component distance respects the component weight bound within the declared tolerance.
K_STATUS_PASS: str = "pass"

# Status of a BMA report where a mixture-to-component distance exceeds the bound by more than the tolerance.
K_STATUS_VIOLATED: str = "violated"

# Status of a BMA report over an empty model list (no mixture exists).
K_STATUS_UNSUPPORTED: str = "unsupported"

# Model axis of the (model, cell) posterior matrix.
K_MODEL_AXIS: int = 0

# Exact unit total of normalized mass rows and model posteriors.
K_UNIT_TOTAL: float = 1.0


class BmaResult(NamedTuple):
    # CEP:WHAT: One Bayesian model averaging report: the status, the largest mixture-to-component distance as the value, the declared tolerance, the interpretation, and the payload (the model posterior, the mixture, the per-component distances, and the per-component weight bounds).
    # CEP:WHY: design.md section 39 requires typed result records and section 66.6 requires the averaging context to be part of the reported result; the NamedTuple keeps the status inseparable from the arrays a caller would otherwise read without the bound check.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the status field is one of the three module constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_robustness.py.
    # CEP:SECURITY: no untrusted input.
    status: str
    value: float
    tolerance: float
    interpretation: str
    model_posterior: object
    mixture: object
    component_tvs: object
    component_bounds: object


# CEP:ID: CS-300
# CEP:WHAT: The model posterior over the finite declared model list: evidence times prior model weight, normalized by the summed numerators.
# CEP:WHY: design.md 66.3 defines p(M_m|D) = p(D|M_m) p(M_m) / sum of the numerators; this kernel is the numerical counterpart of the Lean modelPosteriorMass, and its normalization is the modelPosteriorNormalized theorem, the second formal target of design.md 66.5.
# CEP:STATUS: complete
# CEP:FAILURE: a zero normalizer (all numerators zero) yields NaN masses; the caller checks positivity, mirroring the Lean positive normalizer hypothesis.
# CEP:ASSUMES: evidences and model_priors are aligned nonnegative vectors of equal length whose elementwise product sums positively.
# CEP:COST: one elementwise product and one reduction.
# CEP:EVIDENCE: tests/test_robustness.py::test_bma_mixture_matches_hand_value.
# CEP:SECURITY: no untrusted input.
def model_posterior(evidences, model_priors):
    numerators = evidences * model_priors
    return numerators / jnp.sum(numerators)


# CEP:WHAT: The BMA mixture mass vector on the shared grid: the model posterior weighted sum of the per-model posterior rows.
# CEP:WHY: design.md 66.3 defines p(theta|D) = sum_m w_m p(theta|D,M_m); this kernel is the numerical counterpart of the Lean bmaMass definition, and its normalization under unit total weight is the bmaNormalized theorem, the first formal target of design.md 66.5.
# CEP:STATUS: complete
# CEP:FAILURE: none on the caller contract (nonnegative weights summing to one, rows normalized on the same grid).
# CEP:ASSUMES: model_weights is a normalized vector aligned with the rows of posteriors.
# CEP:COST: one broadcast product and one reduction over the model axis.
# CEP:EVIDENCE: tests/test_robustness.py::test_bma_mixture_matches_hand_value.
# CEP:SECURITY: no untrusted input.
def bma_mixture(model_weights, posteriors):
    weighted = model_weights[:, jnp.newaxis] * posteriors
    return jnp.sum(weighted, axis=K_MODEL_AXIS)


# CEP:ID: CS-299
# CEP:WHAT: The full Bayesian model averaging report over the declared model list: the model posterior, the BMA mixture on the shared grid, the per-component total-variation distances from the mixture to each posterior, and the pass or violated status of the component bound (each distance at most the total weight of the other components).
# CEP:WHY: design.md 66.3 requires the averaging mixture rather than silent commitment to one model, and design.md 66.5 makes the mixture-to-component bound the third formal target (the Lean bmaTvToComponent theorem); reporting every distance together with its weight bound keeps the theorem checkable on each call instead of trusted.
# CEP:STATUS: complete
# CEP:FAILURE: an empty model list reports the unsupported status with a NaN value; a zero model normalizer yields NaN masses (the caller checks positivity); a component distance beyond its bound by more than the tolerance reports the violated status.
# CEP:ASSUMES: posteriors is (model, cell) with normalized rows on the shared grid; evidences and model_priors are aligned nonnegative vectors whose numerators sum positively.
# CEP:COST: one model posterior, one mixture, and one distance per model.
# CEP:EVIDENCE: tests/test_robustness.py::test_bma_mixture_matches_hand_value and test_bma_tv_bound_respected.
# CEP:SECURITY: no untrusted input.
def bayesian_model_averaging(posteriors, evidences, model_priors, tolerance):
    if len(posteriors) == 0:
        return BmaResult(
            status=K_STATUS_UNSUPPORTED,
            value=float("nan"),
            tolerance=tolerance,
            interpretation="the declared model list is empty, so no mixture exists",
            model_posterior=jnp.asarray([]),
            mixture=jnp.asarray([]),
            component_tvs=jnp.asarray([]),
            component_bounds=jnp.asarray([]),
        )
    weights = model_posterior(evidences, model_priors)
    mixture = bma_mixture(weights, posteriors)
    component_tvs = jnp.asarray(
        [
            total_variation(mixture, posteriors[index])
            for index in range(len(posteriors))
        ]
    )
    component_bounds = K_UNIT_TOTAL - weights
    excess = float(jnp.max(component_tvs - component_bounds))
    value = float(jnp.max(component_tvs))
    if excess <= tolerance:
        status = K_STATUS_PASS
        interpretation = (
            "every mixture-to-component distance respects the total weight "
            "of the other components"
        )
    else:
        status = K_STATUS_VIOLATED
        interpretation = (
            "a mixture-to-component distance exceeds the total weight "
            "of the other components by more than the tolerance"
        )
    return BmaResult(
        status=status,
        value=value,
        tolerance=tolerance,
        interpretation=interpretation,
        model_posterior=weights,
        mixture=mixture,
        component_tvs=component_tvs,
        component_bounds=component_bounds,
    )
