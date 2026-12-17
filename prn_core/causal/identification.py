# CEP:FILE: prn_core/causal/identification.py
# CEP:WHAT: Causal identification over the finite discrete core (design.md section 67.4): backdoor_adjustment checks and reports the stated conditions of the backdoor adjustment transformation (order, coverage, and positivity) and returns the exact adjustment estimate exactly when every condition holds; identify_effect returns the certified point estimate, the Manski-style identification interval, or the UNSUPPORTED refusal, never an invented point estimate.
# CEP:WHY: design.md section 67.4 requires that the truncated factorization equals the backdoor adjustment formula when the backdoor conditions hold, that a transformation applied outside its stated conditions is a failure rather than a shortcut, and that an unidentified effect returns an identification interval with sound endpoints or the UNSUPPORTED status; the Python layer mirrors backdoorAdjustmentEq, boundLower and boundUpper, and the UNSUPPORTED verification status of design.md section 19 over exact Fraction arithmetic.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: variable_position raises KeyError for undeclared names (a loud caller error); backdoor_adjustment raises ValueError when the outcome or treatment value lies outside its variable's domain instead of silently returning zero masses; backdoor_adjustment returns estimate None whenever any stated condition fails; identify_effect returns the UNSUPPORTED status with no estimate and no interval when the order or coverage condition fails.
# CEP:ASSUMES: models passed validate_scm; treatment values inside the treatment domain; outcome values inside the outcome domain (both enforced loudly by the entry checks).
# CEP:COST: the conditions are one pass over the adjustment names, evaluated once by backdoor_adjustment and reused by identify_effect from its result for the status decision; the estimate is one stratum table plus one division per identified stratum; the bounded path adds one interventional enumeration and re-evaluates the conditions and recomputes the stratum table inside the bound construction; exact Fraction arithmetic, no sampling.
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers and test_unsupported_when_conditions_fail.
# CEP:SECURITY: no untrusted input; models are constructed by first-party code and tests.

"""Backdoor adjustment and identification statuses (design.md 67.4)."""

from fractions import Fraction
from typing import NamedTuple

from prn_core.causal.bounds import adjustment_conditions
from prn_core.causal.bounds import ConditionCheck
from prn_core.causal.bounds import K_CONDITION_COVERAGE
from prn_core.causal.bounds import K_CONDITION_ORDER
from prn_core.causal.bounds import manski_bounds
from prn_core.causal.bounds import stratum_masses
from prn_core.causal.scm import require_domain_value

# Identified status: every stated condition holds and the point estimate is certified.
K_STATUS_IDENTIFIED: str = "identified"

# Bounded status: positivity failed and the identification interval is returned.
K_STATUS_BOUNDED: str = "bounded"

# Refused status: neither the adjustment nor the bound construction is licensed.
K_STATUS_UNSUPPORTED: str = "UNSUPPORTED"

# Positivity condition name: positive joint mass of treatment and stratum.
K_CONDITION_POSITIVITY: str = "positive stratum mass"

# Zero mass reference of the estimate accumulator.
K_ZERO_MASS: Fraction = Fraction(0)


class BackdoorResult(NamedTuple):
    # CEP:WHAT: The backdoor adjustment result: the stated conditions with their verdicts, whether the transformation is identified, the adjustment estimate (None outside the conditions), and the declared adjustment set.
    # CEP:WHY: design.md section 67.4 requires the conditions to be reported with the transformation; the caller must see which of order, coverage, and positivity failed before reading the estimate field.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the conditions tuple carries one ConditionCheck per stated condition.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers.
    # CEP:SECURITY: no untrusted input.
    conditions: tuple
    identified: bool
    estimate: object
    adjustment_set: tuple


class IdentificationResult(NamedTuple):
    # CEP:WHAT: The causal effect identification result: the status (identified, bounded, or UNSUPPORTED), the certified point estimate when identified, the interval endpoints when bounded, the stated conditions with their verdicts, and a detail string naming the decision.
    # CEP:WHY: design.md section 67.4's three-way contract (point estimate, sound interval, or refusal) needs one result type a caller can branch on without guessing which fields carry meaning in which status.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: estimate is populated only in the identified status and the endpoints only in the bounded status.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_unsupported_when_conditions_fail.
    # CEP:SECURITY: no untrusted input.
    status: str
    estimate: object
    lower: object
    upper: object
    conditions: tuple
    detail: str


# CEP:ID: CS-314
# CEP:WHAT: The backdoor adjustment transformation with its stated conditions checked and reported: order (the adjustment set precedes the treatment, so no descendant of the treatment is adjusted for), coverage (the adjustment set covers the whole pre-treatment block, the finite form under which backdoorAdjustmentEq in formal/PrnCore/Causal/Identification.lean proves the formula equals the interventional distribution), and positivity (positive joint mass of the treatment value and the stratum for every enumerated stratum of the adjustment grid); the adjustment estimate is returned exactly when every condition holds and is None otherwise.
# CEP:WHY: design.md section 67.4 requires the backdoor adjustment formula as an identification transformation with its stated conditions; a caller must see which conditions hold before trusting the estimate, and the None estimate outside the conditions keeps the transformation from silently applying where it is not licensed.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the outcome or treatment value lies outside its variable's domain (the loud graph_surgery discipline instead of a silent zero mass for a value no assignment carries); variable_position raises KeyError for undeclared names; the estimate is None whenever any condition fails, and conditioning on a zero-mass stratum is never performed.
# CEP:ASSUMES: models passed validate_scm; treatment and outcome values inside their domains, enforced by the entry checks.
# CEP:COST: one condition pass, one stratum table, and one division per identified stratum.
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers and test_out_of_domain_values_raise.
# CEP:SECURITY: no untrusted input.
def backdoor_adjustment(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set):
    require_domain_value(scm, outcome, outcome_value)
    require_domain_value(scm, treatment, treatment_value)
    order_check, coverage_check = adjustment_conditions(scm, treatment, adjustment_set)
    strata = stratum_masses(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set)
    zero_strata = [
        stratum.z for stratum in strata if stratum.mass_xz == K_ZERO_MASS
    ]
    positivity_check = ConditionCheck(
        name=K_CONDITION_POSITIVITY,
        holds=not zero_strata,
        detail="strata with zero treatment and stratum mass: " + str(zero_strata),
    )
    conditions = (order_check, coverage_check, positivity_check)
    identified = all(check.holds for check in conditions)
    estimate = None
    if identified:
        estimate = sum(
            (
                stratum.mass_z * stratum.mass_xyz / stratum.mass_xz
                for stratum in strata
            ),
            K_ZERO_MASS,
        )
    return BackdoorResult(
        conditions=conditions,
        identified=identified,
        estimate=estimate,
        adjustment_set=tuple(adjustment_set),
    )


# CEP:ID: CS-315
# CEP:WHAT: The causal effect identification entry point over the three statuses of design.md section 67.4: identified (the backdoor conditions hold and the certified point estimate is returned), bounded (order and coverage hold but positivity failed, and the Manski-style identification interval with sound endpoints is returned), and UNSUPPORTED (the order or coverage condition failed, so neither the adjustment nor the bound construction is licensed and no value is returned).
# CEP:WHY: design.md section 67.4 requires that an unidentified effect returns an identification interval with sound endpoints or the UNSUPPORTED status rather than an invented point estimate; the three-way decision implements exactly that contract with the conditions carried in the result so a caller can audit why the status was chosen.
# CEP:STATUS: complete
# CEP:FAILURE: variable_position raises KeyError for undeclared names; propagates backdoor_adjustment's ValueError for out-of-domain query values; the UNSUPPORTED status carries no estimate and no interval by design.
# CEP:ASSUMES: models passed validate_scm; treatment and outcome values inside their domains, enforced by the backdoor entry checks.
# CEP:COST: one backdoor_adjustment pass whose condition checks are reused from its result for the status decision; the bounded path adds one interventional enumeration and re-evaluates the conditions and recomputes the stratum table inside the bound construction.
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers, test_unidentified_bounds_contain_true, test_unsupported_when_conditions_fail, and test_out_of_domain_values_raise.
# CEP:SECURITY: no untrusted input.
def identify_effect(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set):
    backdoor = backdoor_adjustment(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set)
    checks = {check.name: check for check in backdoor.conditions}
    order_check = checks[K_CONDITION_ORDER]
    coverage_check = checks[K_CONDITION_COVERAGE]
    if backdoor.identified:
        return IdentificationResult(
            status=K_STATUS_IDENTIFIED,
            estimate=backdoor.estimate,
            lower=None,
            upper=None,
            conditions=backdoor.conditions,
            detail="every stated condition holds; the estimate is certified",
        )
    if order_check.holds and coverage_check.holds:
        bounded = manski_bounds(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set)
        return IdentificationResult(
            status=K_STATUS_BOUNDED,
            estimate=None,
            lower=bounded.interval.lower,
            upper=bounded.interval.upper,
            conditions=backdoor.conditions,
            detail="positivity failed; returning the identification interval with sound endpoints",
        )
    failed = [check.name for check in backdoor.conditions if not check.holds]
    return IdentificationResult(
        status=K_STATUS_UNSUPPORTED,
        estimate=None,
        lower=None,
        upper=None,
        conditions=backdoor.conditions,
        detail="refused; failed conditions: " + "; ".join(failed),
    )
