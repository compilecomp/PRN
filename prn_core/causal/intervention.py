# CEP:FILE: prn_core/causal/intervention.py
# CEP:WHAT: The do-operator by graph surgery (design.md sections 67.1 and 67.4): graph_surgery replaces the intervened variable's structural equation with the fixed value and its noise law with the point law; interventional_distribution enumerates the surgery model's joint and marginalizes the outcome; observational_conditional conditions the induced joint on the observed treatment value; intervention_query reports P(Y|X) and P(Y|do(X)) side by side so Level 1 and Level 2 stay explicit.
# CEP:WHY: design.md section 67.1 distinguishes association from intervention and requires the subsystem never to report a Level 2 quantity as a Level 1 quantity; computing both through one explicit report makes the confounding gap a first-class output instead of an implicit accident, and the surgery construction mirrors interveneVar and surgeryJointNormalized in formal/PrnCore/Causal/SCM.lean over exact Fraction arithmetic.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: graph_surgery raises ValueError when the fixed value lies outside the intervened variable's domain (the Lean hfix hypothesis); observational_conditional raises ValueError when the conditioning value has zero probability (the Lean positivity hypothesis); both are loud failures, never silent fallbacks.
# CEP:ASSUMES: models passed validate_scm; the treatment value is in the treatment's domain; the observational evidence value has positive probability.
# CEP:COST: each query is one full joint enumeration of the product of domain sizes; exact Fraction arithmetic, no sampling.
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers and test_truncated_factorization_normalization.
# CEP:SECURITY: no untrusted input.

"""The do-operator by graph surgery and the level 1 versus level 2 report."""

from fractions import Fraction
from typing import NamedTuple

from prn_core.causal.scm import joint_distribution
from prn_core.causal.scm import variable_position
from prn_core.causal.scm import CausalVariable
from prn_core.causal.scm import Scm
from prn_core.causal.scm import K_POINT_NOISE

# Zero mass accumulator of the marginal and conditional kernels.
K_ZERO_MASS: Fraction = Fraction(0)


class InterventionReport(NamedTuple):
    # CEP:WHAT: The side-by-side level 1 versus level 2 report over one outcome: the observational conditional P(Y|X), the interventional distribution P(Y|do(X)), and the per-value difference of the two.
    # CEP:WHY: design.md section 67.1 requires the association level and the intervention level to be distinguishable outputs; a flat record with named fields keeps the two probabilities and their gap auditable side by side.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: aligned value lists of the same outcome domain.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers.
    # CEP:SECURITY: no untrusted input.
    observational: tuple
    interventional: tuple
    differences: tuple


# CEP:ID: CS-360
# CEP:WHAT: Performs graph surgery on one variable: the structural equation is replaced by the constant fixed value and the exogenous noise law by the point law, exactly the finite encoding of design.md section 67.4's surgery (removing the intervened variable's equation and fixing its value).
# CEP:WHY: The truncated factorization of formal/PrnCore/Causal/SCM.lean is stated over this surgery model; building it as a first-class Scm lets every downstream kernel run unchanged on the acted model.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError when the fixed value lies outside the intervened variable's domain (the Lean hfix hypothesis, made loud here).
# CEP:ASSUMES: a validated model and an in-domain fixed value.
# CEP:COST: one pass over the variable list.
# CEP:EVIDENCE: tests/test_causal.py::test_truncated_factorization_normalization.
# CEP:SECURITY: no untrusted input.
def graph_surgery(scm, variable_name, fixed_value):
    position = variable_position(scm, variable_name)
    domain = scm.variables[position].domain
    if fixed_value < 0 or fixed_value >= domain:
        raise ValueError(
            f"intervention value {fixed_value} is outside the domain of {variable_name}"
        )
    variables = []
    for variable in scm.variables:
        if variable.name != variable_name:
            variables.append(variable)
        else:
            variables.append(
                CausalVariable(
                    name=variable.name,
                    domain=variable.domain,
                    parents=variable.parents,
                    equation=lambda parent_values, noise: fixed_value,
                    noise=K_POINT_NOISE,
                )
            )
    return Scm(variables=tuple(variables))


# CEP:WHAT: Marginalizes an enumerated joint into the per-value masses of one variable.
# CEP:WHY: Both the interventional and the observational kernels reduce enumerated joints to one outcome variable's distribution; one shared marginalizer keeps the reduction identical for the two levels.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the joint rows align with the model's variable order.
# CEP:COST: one pass over the enumeration.
# CEP:EVIDENCE: tests/test_causal.py.
# CEP:SECURITY: no untrusted input.
def outcome_distribution(joint_rows, position, domain):
    masses = [K_ZERO_MASS] * domain
    for assignment, mass in joint_rows:
        masses[assignment[position]] = masses[assignment[position]] + mass
    return [(value, masses[value]) for value in range(domain)]


# CEP:WHAT: The interventional distribution P(Y|do(X=x)) of one outcome variable: graph surgery on the treatment, full joint enumeration of the acted model, and marginalization of the outcome.
# CEP:WHY: design.md section 67.4's do-operator is defined by surgery plus the truncated factorization; computing it by exact enumeration on the acted model makes the interventional distribution the reference the identification and bounds kernels are checked against (the counterpart of trueEffect in formal/PrnCore/Causal/Identification.lean).
# CEP:STATUS: complete
# CEP:FAILURE: propagates graph_surgery's ValueError for out-of-domain intervention values.
# CEP:ASSUMES: a validated model.
# CEP:COST: one full enumeration of the surgery model.
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers.
# CEP:SECURITY: no untrusted input.
def interventional_distribution(scm, outcome, do_name, do_value):
    surgery = graph_surgery(scm, do_name, do_value)
    position = variable_position(scm, outcome)
    domain = scm.variables[position].domain
    rows = joint_distribution(surgery)
    return outcome_distribution(rows, position, domain)


# CEP:ID: CS-361
# CEP:WHAT: The observational conditional P(Y|X=x) of one outcome variable: the induced joint conditioned on the observed treatment value and renormalized.
# CEP:WHY: design.md section 67.1's Level 1 association must be computed by the same exact enumeration machinery as Level 2 so the reported difference between the levels is a property of the model, not of two numerically different pipelines.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError when the conditioning value has zero probability (the Lean marginal-mass positivity hypothesis; conditioning on impossible observations is not claimed).
# CEP:ASSUMES: a validated model and an observable treatment value.
# CEP:COST: one full enumeration with a mask.
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers.
# CEP:SECURITY: no untrusted input.
def observational_conditional(scm, outcome, given_name, given_value):
    outcome_position = variable_position(scm, outcome)
    domain = scm.variables[outcome_position].domain
    given_position = variable_position(scm, given_name)
    rows = [
        (assignment, mass)
        for assignment, mass in joint_distribution(scm)
        if assignment[given_position] == given_value
    ]
    total = sum((mass for _, mass in rows), K_ZERO_MASS)
    if total <= K_ZERO_MASS:
        raise ValueError(
            f"observed value {given_value} of {given_name} has zero probability"
        )
    distribution = outcome_distribution(rows, outcome_position, domain)
    return [(value, mass / total) for value, mass in distribution]


# CEP:ID: CS-311
# CEP:WHAT: The level 1 versus level 2 report of one outcome under one treatment value: P(Y|X) and P(Y|do(X)) computed side by side over the same enumeration machinery, plus the per-value difference of the two.
# CEP:WHY: design.md section 67.1's three levels require different information, and the subsystem must never report a Level 2 quantity as a Level 1 quantity; one report carrying both distributions with their per-value gap makes the confounding difference explicit and auditable rather than a silent substitution.
# CEP:STATUS: complete
# CEP:FAILURE: propagates the ValueErrors of the two kernels (out-of-domain intervention, zero-probability observation).
# CEP:ASSUMES: a validated model with the treatment value in domain and positive observational probability.
# CEP:COST: two full joint enumerations (one observational, one surgical).
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers.
# CEP:SECURITY: no untrusted input.
def intervention_query(scm, outcome, treatment, treatment_value):
    observational = observational_conditional(
        scm, outcome, treatment, treatment_value
    )
    interventional = interventional_distribution(
        scm, outcome, treatment, treatment_value
    )
    differences = tuple(
        (value, level_one, level_two)
        for (value, level_one), (_, level_two) in zip(observational, interventional)
    )
    return InterventionReport(
        observational=tuple(observational),
        interventional=tuple(interventional),
        differences=differences,
    )
