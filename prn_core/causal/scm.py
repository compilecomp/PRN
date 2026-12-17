# CEP:FILE: prn_core/causal/scm.py
# CEP:WHAT: Structural causal models of design.md section 67.3 over finite variables: CausalVariable (name, domain, parent names, structural equation, exogenous noise law), the causally ordered Scm, the validation airlock (causal order, noise law well-formedness, equation range), the mechanism mass (the noise-marginalized structural equation), and the induced joint distribution by full enumeration in the factor-graph row-major convention.
# CEP:WHY: design.md section 67.3 defines a structural causal model as a list of variables each with an exogenous noise variable and a structural equation mapping noise and parents to values, whose induced joint factorizes over the causal directed acyclic graph; this module is that representation in the Python core, with exact Fraction arithmetic mirroring the Rat arithmetic of formal/PrnCore/Causal/SCM.lean so the three levels of causation are computed exactly, not approximated.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: validate_scm returns the list of violations (an empty list means the model passed the airlock); mechanism_mass returns zero mass for values no noise state produces; joint_distribution assumes a validated model; require_domain_value raises ValueError for query values outside their variable's domain.
# CEP:ASSUMES: variables are listed in causal order with every parent strictly earlier; noise laws are finite lists of (state, mass) pairs with masses summing to one; equations are pure functions returning values inside the declared domain; the model is fully observed, meaning every variable of the causal system appears in the variables tuple, and latent-variable models whose induced joint is a marginal over unobserved variables are outside this module's scope (recorded in docs/waivers/causal_hidden_variables.md, design target intact).
# CEP:COST: joint_distribution is the product of domain sizes times the noise-law sizes; exact rational arithmetic, no sampling.
# CEP:EVIDENCE: tests/test_causal.py.
# CEP:SECURITY: no untrusted input; models are constructed by first-party code and tests.

"""Structural causal models over finite variables (design.md section 67.3)."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import product

# Trivial noise law of a surgery-fixed variable: all mass at state zero.
K_POINT_NOISE: tuple = ((0, Fraction(1)),)

# Mass contributed by noise states outside the declared law.
K_ZERO_MASS: Fraction = Fraction(0)

# Unit mass of the empty product over no factors.
K_UNIT_MASS: Fraction = Fraction(1)


@dataclass(frozen=True)
class CausalVariable:
    # CEP:WHAT: One endogenous variable: its name, finite domain size, parent names (strictly earlier variables), structural equation from parent values and one noise state to a value, and its exogenous noise law as (state, mass) pairs.
    # CEP:WHY: design.md section 67.3 defines the model per variable; a frozen dataclass keeps the equation and noise law explicit and auditable rather than hidden in a sampler.
    # CEP:STATUS: complete
    # CEP:FAILURE: construction performs no validation; run validate_scm on the enclosing model first.
    # CEP:ASSUMES: parents precede this variable in the model order; the equation returns values inside the domain for noise states in the law.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py.
    # CEP:SECURITY: no untrusted input.
    name: str
    domain: int
    parents: tuple
    equation: object
    noise: tuple


@dataclass(frozen=True)
class Scm:
    # CEP:WHAT: A structural causal model: the tuple of variables in causal order.
    # CEP:WHY: The causal order (every parent strictly earlier) is the finite encoding of the causal directed acyclic graph of design.md section 67.3; holding it as the one field keeps the model a flat immutable value.
    # CEP:STATUS: complete
    # CEP:FAILURE: construction performs no validation; run validate_scm before any query.
    # CEP:ASSUMES: the variables are listed in causal order.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_causal.py.
    # CEP:SECURITY: no untrusted input.
    variables: tuple


# CEP:ID: CS-309
# CEP:WHAT: The validation airlock of a structural causal model: unique names, positive domains, parents declared strictly earlier (the causal order, hence acyclicity), well-formed noise laws (distinct states, non-negative masses, exact normalization), and equation outputs inside the domain for every parent combination and noise state.
# CEP:WHY: CEP&CC chapter 64.2 requires all invariants proven before any causal query runs, and design.md section 67.5's formal targets are stated over well-formed models; a violated precondition must be a reported violation, never a silent wrong probability.
# CEP:STATUS: complete
# CEP:FAILURE: Returns one violation string per failed invariant; never raises. The caller must refuse to run queries when the list is non-empty.
# CEP:ASSUMES: models are built by first-party code; this validates structure only, not statistical content.
# CEP:COST: linear in variables plus the product of parent domains times noise states per variable; cold path.
# CEP:EVIDENCE: tests/test_causal.py::test_validate_scm_rejects_disordered_parents.
# CEP:SECURITY: the trust boundary for externally supplied models.
def validate_scm(scm):
    violations = []
    names = [variable.name for variable in scm.variables]
    if len(set(names)) != len(names):
        violations.append("variable names are not unique")
    earlier = {}
    for variable in scm.variables:
        if variable.domain <= 0:
            violations.append(
                f"variable {variable.name} has non-positive domain size"
            )
        for parent in variable.parents:
            if parent not in earlier:
                violations.append(
                    f"variable {variable.name} has parent {parent} that is not declared earlier"
                )
        violations.extend(validate_noise_law(variable))
        violations.extend(validate_equation_range(variable, earlier))
        earlier[variable.name] = variable.domain
    return violations


# CEP:ID: CS-358
# CEP:WHAT: Checks one variable's exogenous noise law: distinct states, non-negative masses, and masses summing to one exactly.
# CEP:WHY: The induced joint and the counterfactual abduction both consume the noise law as a distribution; an unnormalized or negative law would silently corrupt every downstream probability.
# CEP:STATUS: complete
# CEP:FAILURE: Returns one violation string per failed invariant.
# CEP:ASSUMES: the noise field is a tuple of (state, mass) pairs.
# CEP:COST: linear in the law's size.
# CEP:EVIDENCE: tests/test_causal.py.
# CEP:SECURITY: no untrusted input.
def validate_noise_law(variable):
    violations = []
    states = [state for state, _ in variable.noise]
    if len(set(states)) != len(states):
        violations.append(f"variable {variable.name} has duplicate noise states")
    total = K_ZERO_MASS
    for _, mass in variable.noise:
        if mass < K_ZERO_MASS:
            violations.append(f"variable {variable.name} has a negative noise mass")
        total = total + mass
    if total != K_UNIT_MASS:
        violations.append(
            f"variable {variable.name} noise law sums to {total} instead of one"
        )
    return violations


# CEP:ID: CS-359
# CEP:WHAT: Checks that a variable's structural equation returns values inside its domain for every parent combination and every noise state in the law.
# CEP:WHY: The rangeOk field of the Lean CausalVar carries exactly this invariant (formal/PrnCore/Causal/SCM.lean); a Python model violating it would produce joint masses that leak outside the enumerated domain.
# CEP:STATUS: complete
# CEP:FAILURE: Returns one violation string per out-of-range output; a parent not declared earlier is skipped here because validate_scm already reports it as its own violation, so the airlock reports every defect instead of crashing on the first one.
# CEP:ASSUMES: parents declared earlier carry known domains in the earlier mapping; the equation is callable.
# CEP:COST: product of parent domain sizes times the noise-law size.
# CEP:EVIDENCE: tests/test_causal.py::test_validate_scm_rejects_disordered_parents.
# CEP:SECURITY: no untrusted input.
def validate_equation_range(variable, earlier_domains):
    violations = []
    domains = [
        earlier_domains[parent]
        for parent in variable.parents
        if parent in earlier_domains
    ]
    for parent_values in product(*(range(size) for size in domains)):
        for state, _ in variable.noise:
            value = variable.equation(tuple(parent_values), state)
            if value < 0 or value >= variable.domain:
                violations.append(
                    f"variable {variable.name} equation returns {value} outside its domain"
                )
    return violations


# CEP:WHAT: The mass of one noise state under a variable's law, zero for states outside the declared law.
# CEP:WHY: The mechanism mass and the noise joint both read the law this way; a named accessor keeps the zero-outside-law contract in one place.
# CEP:STATUS: complete
# CEP:FAILURE: none; out-of-law states return the explicit zero mass.
# CEP:ASSUMES: the law is a tuple of (state, mass) pairs.
# CEP:COST: linear in the law's size.
# CEP:EVIDENCE: tests/test_causal.py.
# CEP:SECURITY: no untrusted input.
def noise_mass(variable, state):
    for law_state, mass in variable.noise:
        if law_state == state:
            return mass
    return K_ZERO_MASS


# CEP:WHAT: The mechanism mass P(x = value | parents): the noise-marginalized structural equation, the sum of the noise masses whose equation output equals the value.
# CEP:WHY: design.md section 67.3's induced joint factorizes over the causal graph as the product of these mechanisms; this is the Python counterpart of mechMass in formal/PrnCore/Causal/SCM.lean.
# CEP:STATUS: complete
# CEP:FAILURE: returns zero when no noise state produces the value.
# CEP:ASSUMES: a validated model; parent_values aligns with the parents tuple.
# CEP:COST: linear in the noise-law size.
# CEP:EVIDENCE: tests/test_causal.py::test_confounder_levels_differ_and_backdoor_recovers.
# CEP:SECURITY: no untrusted input.
def mechanism_mass(variable, parent_values, value):
    total = K_ZERO_MASS
    for state, mass in variable.noise:
        if variable.equation(tuple(parent_values), state) == value:
            total = total + mass
    return total


# CEP:WHAT: Enumerates every endogenous assignment in the row-major convention of the factor-graph core: the first variable varies slowest, matching the Lean assignments enumeration and prn_core.inference.exact.enumerate_assignments.
# CEP:WHY: The joint enumeration convention must be identical across the factor-graph and causal representations so results are comparable column for column.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: a validated model.
# CEP:COST: the product of the domain sizes.
# CEP:EVIDENCE: tests/test_causal.py::test_truncated_factorization_normalization.
# CEP:SECURITY: no untrusted input.
def enumerate_assignments(scm):
    return list(product(*(range(variable.domain) for variable in scm.variables)))


# CEP:ID: CS-310
# CEP:WHAT: The induced joint distribution: the enumeration of every endogenous assignment with the product of the mechanism masses along the causal order, in the row-major convention (first variable slowest).
# CEP:WHY: design.md section 67.3 requires the joint of the structural causal model to factorize over the causal directed acyclic graph; this is the exact rational counterpart of jointMass and inducedDist in formal/PrnCore/Causal/SCM.lean, and the reference every level 1, 2, and 3 query reads.
# CEP:STATUS: complete
# CEP:FAILURE: assumes the model passed validate_scm; masses of an invalid model are not defined.
# CEP:ASSUMES: a validated model; parents read only strictly earlier values.
# CEP:COST: the product of domain sizes times the total noise-law sizes; exact Fraction arithmetic, no sampling.
# CEP:EVIDENCE: tests/test_causal.py::test_truncated_factorization_normalization.
# CEP:SECURITY: no untrusted input.
def joint_distribution(scm):
    positions = {variable.name: index for index, variable in enumerate(scm.variables)}
    joint = []
    for assignment in enumerate_assignments(scm):
        mass = K_UNIT_MASS
        for index, variable in enumerate(scm.variables):
            parent_values = tuple(
                assignment[positions[parent]] for parent in variable.parents
            )
            mass = mass * mechanism_mass(variable, parent_values, assignment[index])
        joint.append((tuple(assignment), mass))
    return joint


# CEP:WHAT: The induced joint as a mapping from assignment tuples to masses.
# CEP:WHY: The identification and discovery queries read the joint by lookup; folding the enumeration into one dict keeps those kernels free of linear scans.
# CEP:STATUS: complete
# CEP:FAILURE: assumes a validated model.
# CEP:ASSUMES: a validated model.
# CEP:COST: one pass over the enumeration.
# CEP:EVIDENCE: tests/test_causal.py::test_discovery_recovers_chain.
# CEP:SECURITY: no untrusted input.
def joint_map(scm):
    return dict(joint_distribution(scm))


# CEP:WHAT: The position of one variable name in the model's causal order.
# CEP:WHY: Queries address variables by name; the positional index is the bridge to the assignment tuples.
# CEP:STATUS: complete
# CEP:FAILURE: raises KeyError for an unknown name (a loud caller error, not a silent default).
# CEP:ASSUMES: the name is declared.
# CEP:COST: linear in the variable count.
# CEP:EVIDENCE: tests/test_causal.py.
# CEP:SECURITY: no untrusted input.
def variable_position(scm, name):
    for index, variable in enumerate(scm.variables):
        if variable.name == name:
            return index
    raise KeyError(f"unknown variable {name}")


# CEP:WHAT: Requires that one query value lies inside its named variable's domain, raising ValueError naming the variable and the offending value otherwise; the loud domain check of the graph_surgery discipline, shared by the bound and adjustment kernels so an out-of-domain outcome or treatment value is never converted into a silent zero mass.
# CEP:WHY: design.md section 67.4 makes a transformation applied outside its stated conditions a failure rather than a shortcut; an outcome or treatment value outside its domain matches no enumerated assignment, so every downstream mass would silently read zero, and the entry check must fail loudly before any enumeration runs.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the value is negative or at least the variable's domain size, naming the variable and the offending value; in-domain values return silently.
# CEP:ASSUMES: the variable name is declared; variable_position raises KeyError for unknown names.
# CEP:COST: linear in the variable count (the position lookup).
# CEP:EVIDENCE: tests/test_causal.py::test_out_of_domain_values_raise.
# CEP:SECURITY: no untrusted input.
def require_domain_value(scm, name, value):
    domain = scm.variables[variable_position(scm, name)].domain
    if value < 0 or value >= domain:
        raise ValueError(
            f"value {value} of {name} is outside its domain"
        )
