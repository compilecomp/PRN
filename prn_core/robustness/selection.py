# CEP:FILE: prn_core/robustness/selection.py
# CEP:WHAT: Model comparison and selection of design.md 66.2 and 66.6 over the model posterior: compare_models reports the full model posterior together with the point winner and the decisive or ambiguous status, and averaging_required flags whether more than one model carries non-negligible posterior mass, in which case the BMA mixture must be reported rather than the winner alone.
# CEP:WHY: design.md 66.6 forbids model comparison from reporting only a point winner and forbids selection from hiding averaging when more than one model has non-negligible posterior mass; both functions exist to make those two prohibitions checkable, and the model posterior they report is the numerical counterpart of the Lean modelPosteriorDistribution over the finite model set.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: an empty model list reports the unsupported status with a NaN value instead of a silent empty posterior; a zero model normalizer yields NaN masses (the caller checks positivity, mirroring the Lean hypothesis).
# CEP:ASSUMES: evidences and model_priors are aligned nonnegative vectors whose numerators sum positively; model_names aligns with them; the decisive threshold and the negligible threshold are declared levels.
# CEP:COST: one model posterior, one argmax, and one comparison per call; no sampling anywhere.
# CEP:EVIDENCE: tests/test_robustness.py.
# CEP:SECURITY: no untrusted input.

"""Model comparison and selection over the model posterior (design.md 66.6)."""

from typing import NamedTuple

import jax.numpy as jnp

from prn_core.robustness.bma import model_posterior

# Status of a comparison whose winner holds at least the decisive threshold of the model posterior mass.
K_STATUS_DECISIVE: str = "decisive"

# Status of a comparison whose winner holds less than the decisive threshold of the model posterior mass.
K_STATUS_AMBIGUOUS: str = "ambiguous"

# Status of a comparison over an empty model list (no model posterior exists).
K_STATUS_UNSUPPORTED: str = "unsupported"

# Status of the averaging requirement when more than one model carries non-negligible posterior mass.
K_STATUS_AVERAGING: str = "averaging-required"

# Status of the averaging requirement when at most one model carries non-negligible posterior mass.
K_STATUS_SINGLE: str = "single-model"

# Sentinel index of an absent winner of an empty model list.
K_NO_WINNER_INDEX: int = -1

# Sentinel name of an absent winner of an empty model list.
K_NO_WINNER_NAME: str = "none"

# The single model count below which averaging is not required.
K_ONE_MODEL: int = 1


class ModelComparison(NamedTuple):
    # CEP:WHAT: One model comparison report: the status, the winner mass as the value, the decisive threshold as the tolerance, the interpretation, and the payload (the full model posterior, the model names, and the winner index and name).
    # CEP:WHY: design.md 66.6 requires model comparison to report the model posterior and never only a point winner; the record makes the posterior a mandatory field of every comparison result so a caller cannot read the winner without the posterior it came from.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the status field is one of the three comparison module constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_robustness.py::test_model_comparison_reports_posterior.
    # CEP:SECURITY: no untrusted input.
    status: str
    value: float
    tolerance: float
    interpretation: str
    model_posterior: object
    model_names: list
    winner_index: int
    winner_name: str


class AveragingRequirement(NamedTuple):
    # CEP:WHAT: One averaging requirement report: the status, the count of models with non-negligible posterior mass as the value, the negligible threshold as the tolerance, the interpretation, and the payload (the model masses and the requirement flag).
    # CEP:WHY: design.md 66.6 forbids selection from hiding averaging when more than one model has non-negligible posterior mass; the record carries the flag together with the masses it was computed from so the requirement is auditable.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the status field is one of the two requirement module constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_robustness.py::test_model_comparison_reports_posterior.
    # CEP:SECURITY: no untrusted input.
    status: str
    value: float
    tolerance: float
    interpretation: str
    model_masses: object
    required: bool
    nonnegligible_count: int


# CEP:ID: CS-307
# CEP:WHAT: The model comparison over the finite declared model list: the model posterior from evidences and prior model weights, the point winner as the argmax model with its mass, and the decisive or ambiguous status against the declared decisive threshold, with the full model posterior always carried in the result.
# CEP:WHY: design.md 66.6 requires model comparison to report the model posterior and never only a point winner; the record carries both, and the status separates a winner that holds decisive mass from one that merely edges out a spread field, which is exactly the distinction a caller needs before reporting a single model.
# CEP:STATUS: complete
# CEP:FAILURE: an empty model list reports the unsupported status with a NaN value and the sentinel winner; a zero model normalizer yields NaN masses (the caller checks positivity).
# CEP:ASSUMES: evidences and model_priors are aligned nonnegative vectors whose numerators sum positively; model_names aligns with them.
# CEP:COST: one model posterior and one argmax.
# CEP:EVIDENCE: tests/test_robustness.py::test_model_comparison_reports_posterior.
# CEP:SECURITY: no untrusted input.
def compare_models(evidences, model_priors, model_names, decisive_threshold):
    if len(evidences) == 0:
        return ModelComparison(
            status=K_STATUS_UNSUPPORTED,
            value=float("nan"),
            tolerance=decisive_threshold,
            interpretation=(
                "the declared model list is empty, so no model posterior exists"
            ),
            model_posterior=jnp.asarray([]),
            model_names=list(model_names),
            winner_index=K_NO_WINNER_INDEX,
            winner_name=K_NO_WINNER_NAME,
        )
    weights = model_posterior(jnp.asarray(evidences), jnp.asarray(model_priors))
    winner_index = int(jnp.argmax(weights))
    winner_name = model_names[winner_index]
    value = float(weights[winner_index])
    if value >= decisive_threshold:
        status = K_STATUS_DECISIVE
        interpretation = (
            "the model posterior is reported with the point winner; "
            + winner_name
            + " holds at least the decisive threshold of the mass"
        )
    else:
        status = K_STATUS_AMBIGUOUS
        interpretation = (
            "the model posterior is reported with the point winner; "
            + winner_name
            + " holds less than the decisive threshold, so the mass is spread"
        )
    return ModelComparison(
        status=status,
        value=value,
        tolerance=decisive_threshold,
        interpretation=interpretation,
        model_posterior=weights,
        model_names=list(model_names),
        winner_index=winner_index,
        winner_name=winner_name,
    )


# CEP:ID: CS-308
# CEP:WHAT: The averaging requirement of design.md 66.6 over the model posterior: the count of models whose mass exceeds the declared negligible threshold, and the averaging-required status exactly when that count exceeds one, with the masses carried in the result.
# CEP:WHY: design.md 66.6 forbids selection from hiding averaging when more than one model has non-negligible posterior mass; this check makes that condition a computable verdict over the model posterior so the caller must surface the BMA mixture of prn_core/robustness/bma.py whenever it fires.
# CEP:STATUS: complete
# CEP:FAILURE: an empty model list reports the single-model status with a zero count and the empty list named in the interpretation.
# CEP:ASSUMES: model_weights is a normalized vector of nonnegative masses.
# CEP:COST: one comparison and one reduction.
# CEP:EVIDENCE: tests/test_robustness.py::test_model_comparison_reports_posterior.
# CEP:SECURITY: no untrusted input.
def averaging_required(model_weights, negligible_threshold):
    weights = jnp.asarray(model_weights)
    nonnegligible = weights > negligible_threshold
    count = int(jnp.sum(nonnegligible))
    value = float(count)
    required = count > K_ONE_MODEL
    if required:
        status = K_STATUS_AVERAGING
        interpretation = (
            "more than one model carries non-negligible posterior mass, "
            "so the BMA mixture must be reported"
        )
    elif not observed_models(weights):
        status = K_STATUS_SINGLE
        interpretation = (
            "the model list is empty, so no averaging exists to require"
        )
    else:
        status = K_STATUS_SINGLE
        interpretation = (
            "at most one model carries non-negligible posterior mass, "
            "so the point winner suffices"
        )
    return AveragingRequirement(
        status=status,
        value=value,
        tolerance=negligible_threshold,
        interpretation=interpretation,
        model_masses=weights,
        required=required,
        nonnegligible_count=count,
    )


# CEP:WHAT: Whether the model mass vector enumerates at least one model.
# CEP:WHY: The averaging requirement distinguishes an empty model list from a list with one non-negligible model; the length check keeps the two interpretations apart instead of collapsing both into the single-model status.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the mass vector is a one-dimensional array.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_robustness.py::test_model_comparison_reports_posterior.
# CEP:SECURITY: no untrusted input.
def observed_models(weights):
    return len(weights) > 0
