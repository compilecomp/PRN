# CEP:FILE: prn_core/decision/risk.py
# CEP:WHAT: Risk-sensitive choice of design.md section 68.3 under the exponential utility family: the per-parameter chosen action with ties, and the lambda-sensitivity report that lists the chosen action for every declared risk parameter and flags whether the choice changes across them.
# CEP:WHY: design.md section 68.3 requires risk-sensitive decision-making to report the sensitivity of the chosen action to the risk parameter; the exponential family is the design's declared curvature parameterization, and the report makes an action flip across lambda explicit instead of leaving it inside a single scalar answer.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: an empty parameter list yields an empty report with chosen_action_changes False (an explicit empty-input answer); a choice flip is reported through the boolean flag, never through a silently different convention.
# CEP:ASSUMES: conditional_probabilities is (action, outcome) with rows summing to one; outcome_values is the shared outcome grid; the risk parameters are finite floats with zero carrying the risk-neutral limit.
# CEP:COST: one utility evaluation and one expected-utility pass per risk parameter.
# CEP:EVIDENCE: tests/test_decision.py::test_risk_sensitive_choice_flips_with_lambda.
# CEP:SECURITY: no untrusted input.

"""Risk-sensitive choice under exponential utility and its lambda report."""

import dataclasses

import jax.numpy as jnp
from prn_core.decision.expected_utility import expected_utilities
from prn_core.decision.expected_utility import optimal_action
from prn_core.decision.utility import ExponentialUtility


@dataclasses.dataclass
class LambdaSensitivityEntry:
    """One parameter's choice: parameter, chosen action, value, ties."""

    risk_parameter: float
    chosen_index: int
    chosen_value: float
    ties: tuple


@dataclasses.dataclass
class LambdaSensitivityReport:
    """The chosen action per risk parameter and whether it flips."""

    entries: tuple
    chosen_action_changes: bool
    distinct_chosen_actions: tuple


# CEP:ID: CS-322
# CEP:WHAT: The risk-sensitive optimal action under the exponential utility family at one risk parameter: builds the exponential utility on the outcome grid, computes the per-action expected utilities, and returns the optimal action with ties.
# CEP:WHY: design.md section 68.3 parameterizes utility curvature by U_lam; this is the single-parameter kernel the lambda-sensitivity report sweeps, and the domain is declared from the outcome grid itself so the record is always evaluated inside its declared domain.
# CEP:STATUS: complete
# CEP:FAILURE: the zero-parameter case is the risk-neutral identity through the shared kernel's explicit branch; no division by zero occurs.
# CEP:ASSUMES: the outcome grid is finite and the conditional rows sum to one.
# CEP:COST: one utility evaluation plus one expected-utility pass.
# CEP:EVIDENCE: tests/test_decision.py::test_risk_sensitive_choice_flips_with_lambda.
# CEP:SECURITY: no untrusted input.
def risk_sensitive_choice(conditional_probabilities, outcome_values, risk_parameter):
    domain = (
        float(jnp.min(outcome_values)),
        float(jnp.max(outcome_values)),
    )
    record = ExponentialUtility(risk_parameter, domain)
    utility_values = record.evaluate(outcome_values)
    action_eus = expected_utilities(conditional_probabilities, utility_values)
    return optimal_action(action_eus)


# CEP:ID: CS-323
# CEP:WHAT: The lambda-sensitivity report: for every declared risk parameter the chosen action, its value, and its ties, plus the tuple of distinct chosen actions and a flag for whether the choice flips across parameters.
# CEP:WHY: design.md section 68.3 requires reporting the sensitivity of the chosen action to the risk parameter; a flip flag and the distinct-action tuple state the sensitivity in one machine-readable record instead of a narrative caveat.
# CEP:STATUS: complete
# CEP:FAILURE: an empty parameter list returns the empty entries tuple with the change flag False (the explicit empty-input answer).
# CEP:ASSUMES: the parameter list is a finite iterable of floats.
# CEP:COST: one risk-sensitive choice per parameter.
# CEP:EVIDENCE: tests/test_decision.py::test_risk_sensitive_choice_flips_with_lambda.
# CEP:SECURITY: no untrusted input.
def lambda_sensitivity_report(conditional_probabilities, outcome_values, risk_parameters):
    entries = []
    for parameter in risk_parameters:
        choice = risk_sensitive_choice(
            conditional_probabilities, outcome_values, parameter
        )
        entries.append(
            LambdaSensitivityEntry(
                risk_parameter=float(parameter),
                chosen_index=choice.best_index,
                chosen_value=choice.best_value,
                ties=choice.ties,
            )
        )
    distinct = tuple(sorted({entry.chosen_index for entry in entries}))
    changes = len(distinct) > 1
    return LambdaSensitivityReport(
        entries=tuple(entries),
        chosen_action_changes=changes,
        distinct_chosen_actions=distinct,
    )
