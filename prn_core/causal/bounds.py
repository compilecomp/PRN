# CEP:FILE: prn_core/causal/bounds.py
# CEP:WHAT: The finite-grid adjustment layer of causal identification (design.md section 67.4): the ConditionCheck record, the order and coverage conditions of a declared adjustment set against the model's causal order, the observational stratum masses of the adjustment grid (the stratum prior, the stratum plus treatment mass, and the stratum plus treatment plus outcome mass), the Manski-style partial identification interval with sound endpoints over that grid, and the containment self-audit of the interval against the true interventional effect.
# CEP:WHY: design.md section 67.4 requires that when an effect is not identified the subsystem returns an identification interval with sound endpoints rather than an invented point estimate; the interval is the exact Python counterpart of boundLower and boundUpper in formal/PrnCore/Causal/Identification.lean (identified strata contribute the adjustment term, unidentified strata are clamped to zero at the lower endpoint and to their full stratum weight at the upper endpoint) and the containment audit mirrors boundsContainTrueEffect; everything runs over exact Fraction arithmetic so the endpoints and the containment verdict are decided exactly, never sampled.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: variable_position raises KeyError for undeclared adjustment, treatment, or outcome names (a loud caller error); manski_bounds raises ValueError when the outcome or treatment value lies outside its variable's domain (the graph_surgery discipline) instead of silently returning zero masses; the stratum masses of a model that failed validate_scm are not defined; the interval is sound only under the reported order and coverage conditions, which are returned with the result rather than assumed silently.
# CEP:ASSUMES: models passed validate_scm; adjustment set names are declared variables; the treatment value lies inside the treatment domain and the outcome value inside the outcome domain (enforced loudly by manski_bounds).
# CEP:COST: the stratum table is the adjustment grid size times the joint enumeration size; the interval is one pass over the stratum table; the containment audit adds one interventional enumeration; exact Fraction arithmetic, no sampling.
# CEP:EVIDENCE: tests/test_causal.py::test_unidentified_bounds_contain_true.
# CEP:SECURITY: no untrusted input; models are constructed by first-party code and tests.

"""Partial identification intervals over finite adjustment grids (design.md 67.4)."""

from fractions import Fraction
from itertools import product
from typing import NamedTuple

from prn_core.causal.intervention import interventional_distribution
from prn_core.causal.scm import joint_distribution
from prn_core.causal.scm import require_domain_value
from prn_core.causal.scm import variable_position

# Zero mass accumulator of the stratum kernels.
K_ZERO_MASS: Fraction = Fraction(0)

# Order condition name: the adjustment set contains no treatment descendant.
K_CONDITION_ORDER: str = "adjustment set precedes the treatment"

# Coverage condition name: the adjustment set covers the pre-treatment block.
K_CONDITION_COVERAGE: str = "adjustment set covers the pre-treatment block"


class ConditionCheck(NamedTuple):
    # CEP:WHAT: One stated condition of an identification transformation: its name, whether it holds, and a detail string naming the offending variables.
    # CEP:WHY: design.md section 67.4 treats identification as a transformation with stated conditions; a condition that is checked must also be reported so a caller can never mistake an out-of-conditions result for a certified one.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the detail names the failed inputs.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_unsupported_when_conditions_fail.
    # CEP:SECURITY: no untrusted input.
    name: str
    holds: bool
    detail: str


class StratumMass(NamedTuple):
    # CEP:WHAT: One adjustment stratum row: the stratum values, the observational prior mass of the stratum, the joint mass of the stratum and the treatment value, and the joint mass of the stratum, the treatment value, and the outcome value.
    # CEP:WHY: The backdoor quotient, the positivity condition, and the Manski clamps all read exactly these three masses per stratum; bundling them keeps the quotient and the clamp decisions auditable row by row.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the masses come from the induced joint of a validated model.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_unidentified_bounds_contain_true.
    # CEP:SECURITY: no untrusted input.
    z: tuple
    mass_z: Fraction
    mass_xz: Fraction
    mass_xyz: Fraction


class BoundInterval(NamedTuple):
    # CEP:WHAT: A partial identification interval: its sound lower and upper endpoints over the adjustment grid.
    # CEP:WHY: design.md section 67.4 requires an identification interval with sound endpoints when an effect is not identified; a named pair keeps the endpoints and their order explicit at every call site.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the lower endpoint is at most the upper endpoint under the stated conditions.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_unidentified_bounds_contain_true.
    # CEP:SECURITY: no untrusted input.
    lower: Fraction
    upper: Fraction


class ManskiResult(NamedTuple):
    # CEP:WHAT: The Manski-style bound result: the interval, the true interventional effect of the outcome value, the containment verdict of the interval against that true effect, and the order and coverage conditions of the declared adjustment set.
    # CEP:WHY: design.md section 67.5's fourth formal target is that the returned identification interval contains the true effect under the bound construction's assumptions; carrying the verdict and the conditions in the result makes the containment an explicit output a caller must read, not a silent property.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; the contained flag is False exactly when the interval misses the true effect, which outside the stated conditions is a reported fact and not an error.
    # CEP:ASSUMES: models passed validate_scm.
    # CEP:COST: one stratum table, one interventional enumeration, and the containment comparison.
    # CEP:EVIDENCE: tests/test_causal.py::test_unidentified_bounds_contain_true.
    # CEP:SECURITY: no untrusted input.
    interval: BoundInterval
    true_effect: Fraction
    contained: bool
    conditions: tuple


# CEP:ID: CS-362
# CEP:WHAT: The order and coverage conditions of a declared adjustment set against the model's causal order: the order condition holds exactly when every adjustment variable strictly precedes the treatment (no descendant of the treatment is adjusted for), and the coverage condition holds exactly when the adjustment set covers the whole pre-treatment block, the finite stated form under which the backdoor and bound theorems of formal/PrnCore/Causal/Identification.lean apply.
# CEP:WHY: design.md section 67.4 makes an identification transformation applied outside its stated conditions a failure rather than a shortcut; checking both conditions against the causal order and reporting them keeps the Python kernel honest about when its estimates are certified.
# CEP:STATUS: complete
# CEP:FAILURE: variable_position raises KeyError for undeclared names; the checks themselves never fail.
# CEP:ASSUMES: models passed validate_scm.
# CEP:COST: one pass over the adjustment names and the variable list.
# CEP:EVIDENCE: tests/test_causal.py::test_unsupported_when_conditions_fail.
# CEP:SECURITY: no untrusted input.
def adjustment_conditions(scm, treatment, adjustment_set):
    treatment_position = variable_position(scm, treatment)
    late = [
        name
        for name in adjustment_set
        if variable_position(scm, name) >= treatment_position
    ]
    order_check = ConditionCheck(
        name=K_CONDITION_ORDER,
        holds=not late,
        detail="adjustment variables not before the treatment: " + str(late),
    )
    pre_names = [
        variable.name
        for variable in scm.variables[:treatment_position]
    ]
    declared = set(adjustment_set)
    missing = [name for name in pre_names if name not in declared]
    coverage_check = ConditionCheck(
        name=K_CONDITION_COVERAGE,
        holds=not missing,
        detail="pre-treatment variables not adjusted for: " + str(missing),
    )
    return order_check, coverage_check


# CEP:ID: CS-363
# CEP:WHAT: The observational stratum masses over the full cartesian grid of the adjustment domains: for each enumerated stratum, its prior mass, its joint mass with the treatment value, and its joint mass with the treatment value and the outcome value, read off the induced joint of the model.
# CEP:WHY: The backdoor quotient, the positivity condition, and the Manski clamps all read exactly these three masses per stratum; computing them once over the grid keeps the three kernels consistent with one another by construction.
# CEP:STATUS: complete
# CEP:FAILURE: variable_position raises KeyError for undeclared names; the stratum masses of an unvalidated model are not defined.
# CEP:ASSUMES: models passed validate_scm; the grid enumerates the adjustment variables in declared order.
# CEP:COST: the adjustment grid size times the joint enumeration size.
# CEP:EVIDENCE: tests/test_causal.py::test_unidentified_bounds_contain_true.
# CEP:SECURITY: no untrusted input.
def stratum_masses(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set):
    positions = [variable_position(scm, name) for name in adjustment_set]
    outcome_position = variable_position(scm, outcome)
    treatment_position = variable_position(scm, treatment)
    grid = [scm.variables[position] for position in positions]
    joint = joint_distribution(scm)
    rows = []
    for combo in product(*(range(variable.domain) for variable in grid)):
        mass_z = K_ZERO_MASS
        mass_xz = K_ZERO_MASS
        mass_xyz = K_ZERO_MASS
        for assignment, mass in joint:
            matches = all(
                assignment[positions[slot]] == combo[slot]
                for slot in range(len(positions))
            )
            if matches:
                mass_z = mass_z + mass
                if assignment[treatment_position] == treatment_value:
                    mass_xz = mass_xz + mass
                    if assignment[outcome_position] == outcome_value:
                        mass_xyz = mass_xyz + mass
        rows.append(
            StratumMass(
                z=combo,
                mass_z=mass_z,
                mass_xz=mass_xz,
                mass_xyz=mass_xyz,
            )
        )
    return rows


# CEP:WHAT: The Manski-style partial identification interval over the adjustment grid: the lower endpoint sums the adjustment term over identified strata (positive joint mass of the stratum and the treatment value) and zero over unidentified strata; the upper endpoint adds the full stratum weight of every unidentified stratum.
# CEP:WHY: design.md section 67.4's interval with sound endpoints is exactly this construction in formal/PrnCore/Causal/Identification.lean (boundLower and boundUpper); the Python version computes the same rational endpoints so an unidentifiable effect is bracketed rather than guessed.
# CEP:STATUS: complete
# CEP:FAILURE: assumes the order and coverage conditions hold for soundness; callers read them from adjustment_conditions rather than from this function.
# CEP:ASSUMES: models passed validate_scm.
# CEP:COST: one pass over the stratum table with one division per identified stratum.
# CEP:EVIDENCE: tests/test_causal.py::test_unidentified_bounds_contain_true.
# CEP:SECURITY: no untrusted input.
def partial_identification_bounds(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set):
    lower = K_ZERO_MASS
    unidentified = K_ZERO_MASS
    strata = stratum_masses(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set)
    for stratum in strata:
        if stratum.mass_xz > K_ZERO_MASS:
            lower = lower + stratum.mass_z * stratum.mass_xyz / stratum.mass_xz
        else:
            unidentified = unidentified + stratum.mass_z
    return BoundInterval(lower=lower, upper=lower + unidentified)


# CEP:ID: CS-316
# CEP:WHAT: The Manski-style bound result with its containment self-audit: the interval over the adjustment grid, the true interventional effect of the outcome value computed by graph surgery, the containment verdict of the interval against that true effect, and the order and coverage conditions of the declared adjustment set.
# CEP:WHY: design.md section 67.5's fourth formal target states the returned identification interval contains the true effect whenever the bound construction's assumptions hold; computing the true effect by the do-operator and carrying the containment verdict in the result makes the target an auditable output of the Python kernel, matching boundsContainTrueEffect in formal/PrnCore/Causal/Identification.lean.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the outcome or treatment value lies outside its variable's domain (the loud graph_surgery discipline instead of the silent zero mass or zero effect); the contained flag is False exactly when the interval misses the true effect, which outside the stated conditions is a reported fact rather than a raised error; variable_position raises KeyError for undeclared names.
# CEP:ASSUMES: models passed validate_scm; the treatment and outcome values lie inside their domains, enforced by the entry check.
# CEP:COST: one stratum table plus one interventional enumeration.
# CEP:EVIDENCE: tests/test_causal.py::test_unidentified_bounds_contain_true and test_out_of_domain_values_raise.
# CEP:SECURITY: no untrusted input.
def manski_bounds(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set):
    require_domain_value(scm, outcome, outcome_value)
    require_domain_value(scm, treatment, treatment_value)
    order_check, coverage_check = adjustment_conditions(scm, treatment, adjustment_set)
    interval = partial_identification_bounds(scm, outcome, outcome_value, treatment, treatment_value, adjustment_set)
    interventional = interventional_distribution(scm, outcome, treatment, treatment_value)
    true_effect = K_ZERO_MASS
    for value, mass in interventional:
        if value == outcome_value:
            true_effect = mass
    contained = interval.lower <= true_effect and true_effect <= interval.upper
    return ManskiResult(
        interval=interval,
        true_effect=true_effect,
        contained=contained,
        conditions=(order_check, coverage_check),
    )
