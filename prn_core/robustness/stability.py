# CEP:FILE: prn_core/robustness/stability.py
# CEP:WHAT: The conclusion stability analyzer of design.md 66.4: the deviations of a declared conclusion functional over the full declared perturbation set, the perturbation mover that achieves the largest deviation, and the verdict (stable within the declared stable band, sensitive between the stable and unstable bands, or unstable beyond the unstable band) with the moving perturbation named.
# CEP:WHY: design.md 66.4 requires a result that disappears after a minor modeling change to be reported with less confidence than one that remains stable, and requires the analyzer output to be a stability verdict over a declared perturbation set together with the perturbation that moves the conclusion when one exists; this module is exactly that analyzer.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: an empty perturbation set reports the stable verdict with a zero deviation and the empty set named in the interpretation rather than a silent pass; a conclusion moved beyond the unstable band reports the unstable verdict.
# CEP:ASSUMES: conclusion_fn is a pure function of a posterior vector; perturbations is a list of name and posterior pairs on the shared grid; the stable band is at most the unstable band.
# CEP:COST: one functional evaluation per perturbation; linear in perturbations times cells; no sampling anywhere.
# CEP:EVIDENCE: tests/test_robustness.py.
# CEP:SECURITY: no untrusted input.

"""The conclusion stability analyzer (design.md 66.4)."""

from typing import NamedTuple

import jax.numpy as jnp

# Verdict of a conclusion whose worst deviation stays within the declared stable band.
K_STATUS_STABLE: str = "stable"

# Verdict of a conclusion whose worst deviation lies strictly between the stable band and the unstable band.
K_STATUS_SENSITIVE: str = "sensitive"

# Verdict of a conclusion whose worst deviation moves beyond the declared unstable band.
K_STATUS_UNSTABLE: str = "unstable"

# Mover name reported when the declared perturbation set is empty (no perturbation exists to name).
K_NO_MOVER: str = "none"

# Exact zero deviation of an empty perturbation set.
K_ZERO_DEVIATION: float = 0.0


class MoverRecord(NamedTuple):
    # CEP:WHAT: One perturbation mover: the index and name of the perturbation that moves the conclusion most, and the deviation it achieves.
    # CEP:WHY: design.md 66.4 requires the analyzer to name the perturbation that moves the conclusion when one exists; the record keeps the name and its deviation together so the verdict's evidence is auditable.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the index is in range for the aligned names.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_robustness.py::test_stability_verdicts.
    # CEP:SECURITY: no untrusted input.
    index: int
    name: str
    deviation: float


class StabilityResult(NamedTuple):
    # CEP:WHAT: One conclusion stability report: the verdict as the status, the worst deviation as the value, the declared stable band as the tolerance, the interpretation, and the payload (the baseline conclusion value, the unstable band, every deviation, every perturbation name, and the mover name).
    # CEP:WHY: design.md section 39 requires typed result records and section 66.4 requires the verdict over the full declared perturbation set with the mover named; the record keeps the verdict inseparable from the deviation evidence and the set it was computed over.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the status field is one of the three module constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_robustness.py::test_stability_verdicts.
    # CEP:SECURITY: no untrusted input.
    status: str
    value: float
    tolerance: float
    interpretation: str
    baseline_value: float
    unstable_band: float
    deviations: list
    perturbation_names: list
    mover_name: str


# CEP:ID: CS-305
# CEP:WHAT: The perturbation mover: the index and name of the perturbation with the largest deviation of the conclusion, together with that deviation.
# CEP:WHY: design.md 66.4 requires the analyzer to name the perturbation that moves the conclusion when one exists; selecting the argmax deviation over the declared set is that selection, reported with its value so the named move is auditable.
# CEP:STATUS: complete
# CEP:FAILURE: an empty deviation list has no mover (the caller handles the empty set before calling); the index is assumed in range for the aligned names.
# CEP:ASSUMES: deviations and perturbation_names are aligned and non-empty.
# CEP:COST: one argmax reduction.
# CEP:EVIDENCE: tests/test_robustness.py::test_stability_verdicts.
# CEP:SECURITY: no untrusted input.
def perturbation_mover(deviations, perturbation_names):
    index = int(jnp.argmax(jnp.asarray(deviations)))
    return MoverRecord(
        index=index,
        name=perturbation_names[index],
        deviation=float(deviations[index]),
    )


# CEP:ID: CS-306
# CEP:WHAT: The conclusion stability analyzer: evaluates the declared conclusion functional over the full declared perturbation set, measures every deviation from the baseline conclusion value, names the perturbation mover, and classifies the verdict stable (worst deviation within the stable band), sensitive (between the bands), or unstable (beyond the unstable band).
# CEP:WHY: design.md 66.4 requires the stability verdict over the declared perturbation set together with the perturbation that moves the conclusion when one exists; the analyzer output is that verdict, and a conclusion that disappears under a minor perturbation lands in the unstable class instead of being presented with the confidence of a stable one.
# CEP:STATUS: complete
# CEP:FAILURE: an empty perturbation set reports the stable verdict with a zero deviation and the empty set named in the interpretation; a deviation beyond the unstable band reports the unstable verdict with the mover named.
# CEP:ASSUMES: conclusion_fn is a pure function of a posterior vector; perturbations is a list of name and posterior pairs; the stable band is at most the unstable band.
# CEP:COST: one functional evaluation per perturbation plus one argmax.
# CEP:EVIDENCE: tests/test_robustness.py::test_stability_verdicts.
# CEP:SECURITY: no untrusted input.
def conclusion_stability(
    baseline_posterior, perturbations, conclusion_fn, stable_band, unstable_band
):
    baseline_value = float(conclusion_fn(jnp.asarray(baseline_posterior)))
    perturbation_names = []
    deviations = []
    for name, perturbed in perturbations:
        perturbation_names.append(name)
        perturbed_value = float(conclusion_fn(jnp.asarray(perturbed)))
        deviations.append(abs(perturbed_value - baseline_value))
    if not deviations:
        return StabilityResult(
            status=K_STATUS_STABLE,
            value=K_ZERO_DEVIATION,
            tolerance=stable_band,
            interpretation=(
                "the declared perturbation set is empty, "
                "so the conclusion cannot move"
            ),
            baseline_value=baseline_value,
            unstable_band=unstable_band,
            deviations=deviations,
            perturbation_names=perturbation_names,
            mover_name=K_NO_MOVER,
        )
    mover = perturbation_mover(deviations, perturbation_names)
    value = mover.deviation
    if value <= stable_band:
        status = K_STATUS_STABLE
        interpretation = (
            "the conclusion survives every declared perturbation within "
            "the stable band; the largest move is "
            + mover.name
        )
    elif value <= unstable_band:
        status = K_STATUS_SENSITIVE
        interpretation = (
            "the conclusion moves within the unstable band; "
            "the mover is "
            + mover.name
        )
    else:
        status = K_STATUS_UNSTABLE
        interpretation = (
            "the conclusion moves beyond the unstable band under "
            + mover.name
        )
    return StabilityResult(
        status=status,
        value=value,
        tolerance=stable_band,
        interpretation=interpretation,
        baseline_value=baseline_value,
        unstable_band=unstable_band,
        deviations=deviations,
        perturbation_names=perturbation_names,
        mover_name=mover.name,
    )
