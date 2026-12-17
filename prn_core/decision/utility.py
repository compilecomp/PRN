# CEP:FILE: prn_core/decision/utility.py
# CEP:WHAT: Utility and loss function records of design.md section 68.3 over declared domains: the linear record (slope and intercept), the piecewise-linear record (clamped linear interpolation between declared knots and values), the exponential record U(lam, o) = (1 - exp(-lam * o)) / lam with the lam = 0 limit handled as the identity, the negated record that carries losses as the pointwise negation of any utility record over its declared domain, plus the domain-violation report for outcomes outside a record's declared domain.
# CEP:WHY: design.md section 68.2 lists utility functions and loss functions as the subsystem's first required capability and section 68.3 parameterizes risk sensitivity through the exponential family whose lam = 0 limit is the risk-neutral identity; records with declared domains keep the utility evaluation honest about which outcomes the record was declared for, and the negated record makes the loss capability explicit (loss minimization is utility maximization of the negated record, so one record family carries both orientations).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: the lam = 0 branch of the exponential utility returns the outcome unchanged instead of dividing by zero; domain violations are reported as an explicit list of offending outcome values (an empty list means every outcome is inside the declared domain), never silently ignored.
# CEP:ASSUMES: outcome grids are finite jax-compatible arrays; piecewise knots are strictly increasing with one value per knot (clamped interpolation outside the knot range); the declared domain covers every outcome the caller evaluates.
# CEP:COST: elementwise evaluation over the outcome grid; no sampling anywhere.
# CEP:EVIDENCE: tests/test_decision.py.
# CEP:SECURITY: no untrusted input.

"""Utility and loss records: linear, piecewise-linear, exponential (68.3)."""

import dataclasses

import jax.numpy as jnp

# The risk parameter value treated as the risk-neutral limit of the family.
K_ZERO_RISK_PARAMETER: float = 0.0


# CEP:ID: CS-319
# CEP:WHAT: The exponential utility value at one risk parameter and outcome: (1 - exp(-lam * o)) / lam evaluated through the numerically stable minus-expm1 form, with the lam = 0 limit handled as the identity utility o.
# CEP:WHY: design.md section 68.3 fixes the risk-sensitive family U_lam(o) = (1 - e^(-lam o)) / lam; the lam = 0 limit is the linear (risk-neutral) utility and dividing by an exactly-zero parameter would corrupt every risk-neutral evaluation, so the branch is explicit rather than an epsilon hack, and the minus-expm1 form avoids the catastrophic float32 cancellation of 1 - exp(-x) for small lam * o that would otherwise corrupt the lambda-limit tests.
# CEP:STATUS: complete
# CEP:FAILURE: the zero-parameter branch returns the outcome unchanged; no division by zero occurs on any parameter value.
# CEP:ASSUMES: the parameter is a finite float and the outcome is a jax-compatible scalar or array.
# CEP:COST: one expm1 evaluation per element.
# CEP:EVIDENCE: tests/test_decision.py::test_exponential_utility_lambda_limit.
# CEP:SECURITY: no untrusted input.
def exponential_utility_value(risk_parameter, outcome):
    if risk_parameter == K_ZERO_RISK_PARAMETER:
        return outcome
    return -jnp.expm1(-risk_parameter * outcome) / risk_parameter


@dataclasses.dataclass
class LinearUtility:
    """Linear utility or loss record with declared domain."""

    slope: float
    intercept: float
    domain: tuple

    # CEP:WHAT: Evaluates the linear record on an outcome grid.
    # CEP:WHY: The identity and affine utilities are the risk-neutral backbone the design's decision examples use; evaluation stays a single elementwise expression.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a pure elementwise map.
    # CEP:ASSUMES: the declared domain covers the outcomes passed.
    # CEP:COST: elementwise.
    # CEP:EVIDENCE: tests/test_decision.py.
    # CEP:SECURITY: no untrusted input.
    def evaluate(self, outcomes):
        return self.slope * outcomes + self.intercept


@dataclasses.dataclass
class PiecewiseLinearUtility:
    """Piecewise-linear utility record: clamped interpolation between knots."""

    knots: tuple
    values: tuple
    domain: tuple

    # CEP:WHAT: Evaluates the piecewise-linear record on an outcome grid by clamped linear interpolation: linear between consecutive knot-value pairs, constant at the boundary values outside the knot range.
    # CEP:WHY: design.md section 68.2 requires utility functions beyond the linear family; clamped piecewise-linear records express any finite kink pattern with hand-checkable values while staying elementwise and allocation-free per evaluation.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; outcomes outside the knot range carry the boundary values by construction, and the declared-domain contract is reported separately by domain_violations.
    # CEP:ASSUMES: knots are strictly increasing with one value per knot and the knot list is non-empty.
    # CEP:COST: one clamped interpolation per element.
    # CEP:EVIDENCE: tests/test_decision.py.
    # CEP:SECURITY: no untrusted input.
    def evaluate(self, outcomes):
        knot_array = jnp.asarray(self.knots, dtype=jnp.float32)
        value_array = jnp.asarray(self.values, dtype=jnp.float32)
        return jnp.interp(outcomes, knot_array, value_array)


@dataclasses.dataclass
class ExponentialUtility:
    """Exponential (risk-sensitive) utility record with declared domain."""

    risk_parameter: float
    domain: tuple

    # CEP:WHAT: Evaluates the exponential utility record on an outcome grid through the shared lam-limit kernel.
    # CEP:WHY: The record form lets a utility table be built once and consumed by every expected-utility kernel; delegating to exponential_utility_value keeps exactly one implementation of the zero-parameter limit.
    # CEP:STATUS: complete
    # CEP:FAILURE: the zero-parameter branch is the identity utility; see exponential_utility_value.
    # CEP:ASSUMES: the declared domain covers the outcomes passed.
    # CEP:COST: one exponential evaluation per element.
    # CEP:EVIDENCE: tests/test_decision.py::test_exponential_utility_lambda_limit.
    # CEP:SECURITY: no untrusted input.
    def evaluate(self, outcomes):
        return exponential_utility_value(self.risk_parameter, outcomes)


@dataclasses.dataclass
class NegatedUtility:
    """Loss record: the pointwise negation of a base utility record."""

    base: LinearUtility | PiecewiseLinearUtility | ExponentialUtility
    domain: tuple

    # CEP:WHAT: Evaluates the loss record on an outcome grid as the pointwise negation of the base utility record's evaluation.
    # CEP:WHY: design.md section 68.2 lists loss functions as their own required capability next to utility functions; the negation of a utility record is exactly the loss whose minimization maximizes that utility, and the closed record form keeps every expected-utility kernel usable on losses without a second family of definitions.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; the failure surface is the base record's, and the declared domain is inherited from it so the domain report stays exact.
    # CEP:ASSUMES: the base record's declared domain covers the outcomes passed.
    # CEP:COST: one base evaluation plus one elementwise negation.
    # CEP:EVIDENCE: tests/test_decision.py::test_utility_records_evaluate_on_domains.
    # CEP:SECURITY: no untrusted input.
    def evaluate(self, outcomes):
        return -self.base.evaluate(outcomes)


# CEP:WHAT: Builds the loss record of a utility record: the negated record carrying the base record and its declared domain, so evaluating it yields minus the utility at every outcome.
# CEP:WHY: design.md section 68.2 requires loss functions; the constructor makes the orientation explicit at the call site instead of relying on the caller to negate the evaluated values, which would drift silently if one path forgot the sign.
# CEP:STATUS: complete
# CEP:FAILURE: none; the domain is the base record's own tuple, so a malformed domain cannot be introduced here.
# CEP:ASSUMES: the base record is one of the declared record families and its domain is a two-tuple of bounds, the same contract domain_violations consumes.
# CEP:COST: constant construction.
# CEP:EVIDENCE: tests/test_decision.py::test_utility_records_evaluate_on_domains.
# CEP:SECURITY: no untrusted input.
def negated_record(record):
    return NegatedUtility(base=record, domain=record.domain)


# CEP:WHAT: Reports the outcome values falling outside a utility record's declared domain as an explicit list; an empty list means every value is inside.
# CEP:WHY: The records carry declared domains so that a caller cannot silently evaluate a utility where it was never declared; the design.md section 39 honesty rule requires an explicit out-of-domain report instead of a silent evaluation.
# CEP:STATUS: complete
# CEP:FAILURE: a malformed (non-pair) domain tuple raises an unpack error at the bound extraction before any comparison runs, so a malformed record never reports a plausible all-inside answer; the empty list return is the explicit all-inside answer for well-formed records, not a skipped check.
# CEP:ASSUMES: the record's domain is a two-tuple of comparable bounds and the outcomes are jax-compatible.
# CEP:COST: elementwise comparison plus a masked gather.
# CEP:EVIDENCE: tests/test_decision.py.
# CEP:SECURITY: no untrusted input.
def domain_violations(record, outcomes):
    outcome_array = jnp.asarray(outcomes, dtype=jnp.float32)
    lower, upper = record.domain
    outside = (outcome_array < lower) | (outcome_array > upper)
    return [float(value) for value in outcome_array[outside]]
