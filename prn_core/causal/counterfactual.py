# CEP:FILE: prn_core/causal/counterfactual.py
# CEP:WHAT: The three-step counterfactual machinery of design.md section 67.1 Level 3: the deterministic forward simulation of the structural equations under an exogenous noise assignment, the exogenous noise joint (the product of the per-variable noise laws), the abduction step (the exact posterior over noise assignments given endogenous evidence), and the counterfactual query returning the abduction, action, and prediction steps as one trace with P(Y_x | X=x', Y=y').
# CEP:WHY: design.md section 67.1 requires Level 3 to be its own computation (abduction, action, prediction) distinct from conditioning an interventional distribution; this module is the Python counterpart of simulate, noiseAssignments, noiseDist, counterfactualMass, and counterfactualSurgeryNormalized in formal/PrnCore/Causal/SCM.lean, over exact Fraction arithmetic.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: abduce_posterior raises ValueError when the evidence has zero probability under the noise joint (the Lean positivity hypothesis of conditioning); counterfactual_query propagates it rather than returning an invented probability.
# CEP:ASSUMES: models passed validate_scm; evidence names are declared variables; the intervention value is in domain.
# CEP:COST: the abduction step enumerates the product of noise-law sizes; the prediction step is one simulation per posterior noise assignment; exact Fraction arithmetic, no sampling.
# CEP:EVIDENCE: tests/test_causal.py::test_counterfactual_hand_value.
# CEP:SECURITY: no untrusted input.

"""Counterfactuals by abduction, action, and prediction (design.md section 67.1)."""

from fractions import Fraction
from itertools import product
from typing import NamedTuple

from prn_core.causal.intervention import graph_surgery
from prn_core.causal.scm import variable_position

# Unit mass of the empty noise product.
K_UNIT_MASS: Fraction = Fraction(1)

# Zero mass accumulator.
K_ZERO_MASS: Fraction = Fraction(0)


class CounterfactualTrace(NamedTuple):
    # CEP:WHAT: The three-step counterfactual trace: the abduced posterior over exogenous noise assignments given the evidence, the acted model produced by the action step, and the predicted distribution of the outcome under the acted model (the prediction step), plus the queried outcome name.
    # CEP:WHY: design.md section 67.1's Level 3 is defined by its three steps; returning them as one trace keeps every intermediate auditable instead of collapsing the reasoning into one opaque probability.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; data only.
    # CEP:ASSUMES: the abduction masses sum to one; the prediction masses sum to one.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py::test_counterfactual_hand_value.
    # CEP:SECURITY: no untrusted input.
    abduction: tuple
    action: object
    prediction: tuple
    outcome: str


# CEP:WHAT: The deterministic forward simulation: runs the structural equations in causal order under one exogenous noise assignment and returns the endogenous assignment.
# CEP:WHY: The simulation is the prediction step's map from noise to values (the counterpart of simulate in formal/PrnCore/Causal/SCM.lean); every counterfactual quantity is built from it.
# CEP:STATUS: complete
# CEP:FAILURE: none; a noise assignment shorter than the variable list would raise IndexError (excluded by the noise joint's construction).
# CEP:ASSUMES: a validated model; noise_values aligns positionally with the variables.
# CEP:COST: linear in the variable count.
# CEP:EVIDENCE: tests/test_causal.py::test_counterfactual_hand_value.
# CEP:SECURITY: no untrusted input.
def simulate(scm, noise_values):
    values = []
    context = {}
    for position, variable in enumerate(scm.variables):
        parent_values = tuple(context[parent] for parent in variable.parents)
        value = variable.equation(parent_values, noise_values[position])
        context[variable.name] = value
        values.append(value)
    return tuple(values)


# CEP:WHAT: The exogenous noise joint: the enumeration of every noise assignment with the product of the per-variable noise masses.
# CEP:WHY: design.md section 67.3 gives each endogenous variable one exogenous noise variable, so the exogenous noises are jointly independent and the prior the abduction step conditions is this product (the counterpart of noiseAssignments and noiseMass in formal/PrnCore/Causal/SCM.lean).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: a validated model with normalized noise laws.
# CEP:COST: the product of the noise-law sizes.
# CEP:EVIDENCE: tests/test_causal.py::test_counterfactual_hand_value.
# CEP:SECURITY: no untrusted input.
def noise_joint(scm):
    laws = [variable.noise for variable in scm.variables]
    joint = []
    for combination in product(*laws):
        noise_values = tuple(state for state, _ in combination)
        mass = K_UNIT_MASS
        for _, state_mass in combination:
            mass = mass * state_mass
        joint.append((noise_values, mass))
    return joint


# CEP:ID: CS-312
# CEP:WHAT: The abduction step: the exact posterior over exogenous noise assignments given endogenous evidence, the noise joint restricted to assignments whose forward simulation reproduces the observed values, renormalized.
# CEP:WHY: design.md section 67.1's abduction is the exact posterior over the exogenous noise given evidence; conditioning the noise joint on the simulations that reproduce the evidence is the finite discrete form of that step, and zero-probability evidence must fail loudly rather than return a plausible-looking value.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError when the evidence has zero probability under the noise joint (the conditioning positivity hypothesis, the Python counterpart of the Lean condDist hypothesis).
# CEP:ASSUMES: a validated model; evidence keys are declared variable names.
# CEP:COST: one noise-joint enumeration with one simulation per assignment.
# CEP:EVIDENCE: tests/test_causal.py::test_counterfactual_hand_value.
# CEP:SECURITY: no untrusted input.
def abduce_posterior(scm, evidence):
    positions = {
        variable_position(scm, name): value for name, value in evidence.items()
    }
    matching = []
    for noise_values, mass in noise_joint(scm):
        values = simulate(scm, noise_values)
        if all(values[position] == value for position, value in positions.items()):
            matching.append((noise_values, mass))
    total = sum((mass for _, mass in matching), K_ZERO_MASS)
    if total <= K_ZERO_MASS:
        raise ValueError("evidence has zero probability under the noise joint")
    return [(noise_values, mass / total) for noise_values, mass in matching]


# CEP:ID: CS-313
# CEP:WHAT: The counterfactual query P(Y_x | X=x', Y=y'): abduction (the exact posterior over noise given the evidence), action (graph surgery fixing the treatment), and prediction (the forward simulation of the acted model under each abduced noise assignment), returned as one three-step trace.
# CEP:WHY: design.md section 67.1's Level 3 quantity and section 67.5's third formal target are about exactly this pipeline; returning the trace keeps the three steps inspectable and the predicted distribution the exact rational counterpart of counterfactualSurgeryNormalized's construction in formal/PrnCore/Causal/SCM.lean.
# CEP:STATUS: complete
# CEP:FAILURE: propagates the abduction ValueError for zero-probability evidence and the surgery ValueError for out-of-domain interventions.
# CEP:ASSUMES: a validated model; evidence and outcome names are declared.
# CEP:COST: one abduction enumeration plus one simulation per posterior noise assignment.
# CEP:EVIDENCE: tests/test_causal.py::test_counterfactual_hand_value.
# CEP:SECURITY: no untrusted input.
def counterfactual_query(scm, evidence, do_name, do_value, outcome):
    posterior = abduce_posterior(scm, evidence)
    acted = graph_surgery(scm, do_name, do_value)
    outcome_position = variable_position(scm, outcome)
    domain = scm.variables[outcome_position].domain
    masses = [K_ZERO_MASS] * domain
    for noise_values, mass in posterior:
        values = simulate(acted, noise_values)
        masses[values[outcome_position]] = masses[values[outcome_position]] + mass
    prediction = tuple((value, masses[value]) for value in range(domain))
    return CounterfactualTrace(
        abduction=tuple(posterior),
        action=acted,
        prediction=prediction,
        outcome=outcome,
    )
