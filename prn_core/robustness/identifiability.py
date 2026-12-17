# CEP:FILE: prn_core/robustness/identifiability.py
# CEP:WHAT: The grid-based identifiability diagnostics of design.md 66.2: the distance between the posterior and the prior as the information the likelihood adds over the prior, the peak posterior mass, and the grid mode, flagged as identified or unidentified against a declared tolerance and reported with an interpretation.
# CEP:WHY: design.md 66.2 requires identifiability analysis; on a finite grid a flat likelihood leaves the posterior equal to the prior, so the distance between posterior and prior is the direct measure of whether the grid parameter is identified by the data, and the peak mass and mode report where the identified posterior concentrates.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a zero evidence yields NaN posterior masses (the caller checks positivity, mirroring the Lean positive evidence hypothesis); a likelihood that leaves the posterior within the tolerance of the prior reports the unidentified status rather than a silent identified one.
# CEP:ASSUMES: the likelihood and prior are aligned nonnegative vectors on the shared grid whose elementwise product sums positively; the prior is normalized.
# CEP:COST: one posterior, one distance, and two reductions; no sampling anywhere.
# CEP:EVIDENCE: tests/test_robustness.py.
# CEP:SECURITY: no untrusted input.

"""Grid-based identifiability diagnostics (design.md 66.2)."""

from typing import NamedTuple

import jax.numpy as jnp

from prn_core.evaluation.metrics import total_variation
from prn_core.robustness.sensitivity import grid_posterior

# Status of an identifiability report whose posterior moves beyond the tolerance away from the prior.
K_STATUS_IDENTIFIED: str = "identified"

# Status of an identifiability report whose posterior stays within the tolerance of the prior (a flat likelihood leaves it there).
K_STATUS_UNIDENTIFIED: str = "unidentified"


class IdentifiabilityResult(NamedTuple):
    # CEP:WHAT: One identifiability report: the status, the posterior to prior distance as the value, the declared tolerance, the interpretation, and the payload (the posterior, the peak posterior mass, and the grid mode index).
    # CEP:WHY: design.md section 39 requires typed result records and section 66.2 requires the identifiability flag to be a diagnostic with an interpretation; the record keeps the flag inseparable from the concentration evidence a caller would otherwise read without it.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the status field is one of the two module constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_robustness.py::test_identifiability_flat_likelihood_flagged.
    # CEP:SECURITY: no untrusted input.
    status: str
    value: float
    tolerance: float
    interpretation: str
    posterior: object
    concentration: float
    mode_index: int


# CEP:ID: CS-304
# CEP:WHAT: The grid identifiability diagnostic: the value is the total-variation distance between the posterior and the prior (the mass the likelihood moves), the concentration is the peak posterior mass, the mode is the grid cell of that peak, and the status is unidentified exactly when the distance stays within the declared tolerance (the likelihood carries no grid information).
# CEP:WHY: design.md 66.2 requires identifiability analysis; a flat likelihood fixture leaves the posterior equal to the prior and must be flagged unidentified instead of silently producing the prior as if it were an inferred posterior, while a peaked likelihood concentrates the posterior and must be flagged identified with its concentration and mode reported.
# CEP:STATUS: complete
# CEP:FAILURE: a zero evidence yields NaN masses (the caller checks positivity); a posterior within the tolerance of the prior reports the unidentified status.
# CEP:ASSUMES: the likelihood and prior are aligned nonnegative vectors on the shared grid whose elementwise product sums positively; the prior is normalized.
# CEP:COST: one posterior, one distance, and two reductions.
# CEP:EVIDENCE: tests/test_robustness.py::test_identifiability_flat_likelihood_flagged.
# CEP:SECURITY: no untrusted input.
def identifiability_diagnostic(likelihood, prior, tolerance):
    posterior = grid_posterior(jnp.asarray(likelihood), jnp.asarray(prior))
    information = float(total_variation(posterior, jnp.asarray(prior)))
    concentration = float(jnp.max(posterior))
    mode_index = int(jnp.argmax(posterior))
    if information <= tolerance:
        status = K_STATUS_UNIDENTIFIED
        interpretation = (
            "the likelihood leaves the posterior within the tolerance "
            "of the prior, so the grid parameter is not identified by the data"
        )
    else:
        status = K_STATUS_IDENTIFIED
        interpretation = (
            "the likelihood moves the posterior beyond the tolerance "
            "away from the prior, with peak mass "
            + str(concentration)
            + " at grid cell "
            + str(mode_index)
        )
    return IdentifiabilityResult(
        status=status,
        value=information,
        tolerance=tolerance,
        interpretation=interpretation,
        posterior=posterior,
        concentration=concentration,
        mode_index=mode_index,
    )
