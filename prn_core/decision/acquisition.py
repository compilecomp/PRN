# CEP:FILE: prn_core/decision/acquisition.py
# CEP:WHAT: Active information acquisition of design.md sections 68.4 and 68.5 over finite grids: the state posterior and observation marginals, the value-of-information kernel VOI(F) = E_f[max_a E[U|f,a]] - max_a E[U|a], the expected value of information of an observation model, the expected value of sample information through a noisy second-level sample likelihood, the mutual-information objective over the same grids, the dual-objective acquisition report that names which objective drove the recommendation, and the EVI-versus-cost stopping decision.
# CEP:WHY: design.md section 68.5 requires the subsystem to support both the information-gain objective and the decision-utility objective and to report which objective drove a recommendation, because maximizing information gain and maximizing decision utility are not the same objective; the stopping rule (stop when the best next observation's EVI is at most its cost) is the design's halt condition and its never-accept-negative-value guarantee is what the Lean neverAcceptsNegativeNetValue theorem certifies.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: the mutual information floors both operands of the log ratio at the zero-mass floor so an unobserved outcome yields a large finite negative contribution scaled by the true mass instead of a NaN; the stopping decision returns an explicit record with accept, net value, and reason, never a bare boolean.
# CEP:ASSUMES: state_probabilities is the (state,) prior over hidden states (a PRN posterior over the chance node's grid); likelihoods are (observation, state) observation models with each column summing to one over the observation axis; utility_values is the (action, state) utility table; the sample likelihood is (sample, observation) with, for every observation value, the sample-readout probabilities over samples summing to one (column normalization).
# CEP:COST: one posterior normalization and one broadcast reduction per value call; the dual report runs both objectives per candidate source.
# CEP:EVIDENCE: tests/test_decision.py.
# CEP:SECURITY: no untrusted input.

"""EVI, EVSI, mutual information, dual reports, stopping rule (68.4, 68.5)."""

import dataclasses

import jax.numpy as jnp

# Last-axis index of reductions over states and observations.
K_LAST_AXIS: int = -1

# First-axis index of the marginal reduction over observation values.
K_FIRST_AXIS: int = 0

# Probability floor below which a mass is treated as zero in the log ratio of
# the mutual information (the 0 log 0 = 0 convention of the KL kernel).
K_LOG_ZERO_FLOOR: float = 1e-12

# The objective name recorded as the recommendation driver of the report.
K_EVI_DRIVER: str = "expected_value_of_information"

# Reason text of an accepted observation.
K_REASON_ACQUIRE: str = (
    "acquire: the value of information exceeds its cost"
)

# Reason text of a rejected observation.
K_REASON_STOP: str = (
    "stop: the value of information is at most its cost"
)


@dataclasses.dataclass
class AcquisitionDecision:
    """The stopping decision: accept flag, net value, and reason."""

    accept: bool
    net_value: float
    reason: str


@dataclasses.dataclass
class SourceValue:
    """One candidate source: name, decision-utility value, information gain."""

    name: str
    value_of_information: float
    information_gain: float


@dataclasses.dataclass
class AcquisitionReport:
    """The dual-objective report over the candidate sources."""

    entries: tuple
    recommended_source: str
    information_gain_choice: str
    objectives_agree: bool
    driver: str


# CEP:WHAT: The marginal observation probabilities of an information source: the prior-weighted column sums of its likelihood.
# CEP:WHY: The outer expectation E_f of design.md section 68.4 runs against exactly this marginal; computing it once keeps the value kernel and the sample-information chain consistent.
# CEP:STATUS: complete
# CEP:FAILURE: none on valid inputs; a likelihood column not summing to one scales the marginal by that total.
# CEP:ASSUMES: the likelihood is (observation, state) with columns summing to one.
# CEP:COST: one broadcast multiply and one reduction.
# CEP:EVIDENCE: tests/test_decision.py.
# CEP:SECURITY: no untrusted input.
def observation_probabilities(state_probabilities, likelihood):
    weighted = state_probabilities * likelihood
    return jnp.sum(weighted, axis=K_LAST_AXIS)


# CEP:WHAT: The posterior state probabilities per observation value: the normalized rows of the joint P(f) P(s) mass.
# CEP:WHY: The posterior E[U|f,a] is the expectation of the utility table under exactly these rows; normalization by the observation marginal is the Bayesian update of the chance node given the information value, and guarding the divisor keeps the degenerate zero-mass row an explicit zero instead of a NaN that would silently poison every downstream value.
# CEP:STATUS: complete
# CEP:FAILURE: an observation value with zero marginal mass yields the explicit zero row (the unnormalized joint divided by the guarded divisor) rather than a division-by-zero NaN, and the value kernel's max treats it as the zero-utility row.
# CEP:ASSUMES: the likelihood is (observation, state) with non-negative entries and columns summing to one, so a row total at or below zero is exactly the zero-mass degeneracy.
# CEP:COST: one broadcast multiply, one reduction, one guarded division.
# CEP:EVIDENCE: tests/test_decision.py::test_voi_bounds_and_hand_values.
# CEP:SECURITY: no untrusted input.
def posterior_state_probabilities(state_probabilities, likelihood):
    joint = likelihood * state_probabilities
    total = jnp.sum(joint, axis=K_LAST_AXIS, keepdims=True)
    guarded_total = jnp.where(total > 0.0, total, 1.0)
    return joint / guarded_total


# CEP:WHAT: The value-of-information kernel: the prior-weighted best posterior expected utility minus the best prior expected utility, VOI(F) = E_f[max_a E[U|f,a]] - max_a E[U|a].
# CEP:WHY: design.md section 68.4 fixes this exact formula; stating it as one kernel over the observation marginal and the posterior expected-utility matrix keeps every caller (the expected value of information, the expected value of sample information, and the influence-diagram strategy value) on one code path whose non-negativity the Lean voiNonneg theorem certifies.
# CEP:STATUS: complete
# CEP:FAILURE: none on valid inputs; the kernel's sign is the theorem's content, not an assumption.
# CEP:ASSUMES: the observation probabilities sum to one and the posterior expected-utility matrix is aligned (observation, action).
# CEP:COST: one max, one weighted sum, one max.
# CEP:EVIDENCE: tests/test_decision.py::test_voi_bounds_and_hand_values.
# CEP:SECURITY: no untrusted input.
def value_of_information(observation_probabilities, posterior_expected_utilities):
    best_given_observation = jnp.max(posterior_expected_utilities, axis=K_LAST_AXIS)
    informed = jnp.sum(observation_probabilities * best_given_observation)
    marginal = jnp.sum(
        observation_probabilities[:, jnp.newaxis]
        * posterior_expected_utilities,
        axis=K_FIRST_AXIS,
    )
    return informed - jnp.max(marginal)


# CEP:ID: CS-326
# CEP:WHAT: The expected value of information of an observation model: the posterior state probabilities per observation value, the (observation, action) matrix of posterior expected utilities from the (action, state) utility table, and the value-of-information kernel over the observation marginal.
# CEP:WHY: design.md section 68.4 defines the expected value of information for an information source F; this is the state-grid implementation where the prior is the PRN posterior over the chance node and the likelihood is the source's observation model, so the acquisition question of section 68.5 (which measurement is worth its cost) is answered with the exact kernel.
# CEP:STATUS: complete
# CEP:FAILURE: none on valid inputs; the non-negativity of the returned value is the certified theorem, and a fully uninformative source returns exactly zero.
# CEP:ASSUMES: the prior and likelihood input contract of this module.
# CEP:COST: one posterior normalization, one broadcast reduction, one kernel.
# CEP:EVIDENCE: tests/test_decision.py::test_voi_bounds_and_hand_values.
# CEP:SECURITY: no untrusted input.
def expected_value_of_information(state_probabilities, likelihood, utility_values):
    posterior = posterior_state_probabilities(state_probabilities, likelihood)
    posterior_eu = jnp.sum(
        posterior[:, jnp.newaxis, :] * utility_values[jnp.newaxis, :, :],
        axis=K_LAST_AXIS,
    )
    marginal = observation_probabilities(state_probabilities, likelihood)
    return value_of_information(marginal, posterior_eu)


# CEP:ID: CS-327
# CEP:WHAT: The expected value of sample information: the two-level chain where the full observation f is observed only through a noisy sample z, so the per-sample action value is the posterior over observations given the sample folded into the per-observation expected utilities, and the kernel runs over the sample marginal.
# CEP:WHY: design.md section 68.2 lists the expected value of sample information next to the expected value of information; the sample level (one noisy readout of the measurement instead of the measurement itself) is genuinely a different computation - two Bayesian updates chained - and pricing it separately is what lets a caller see when a replicate is worth less than the full observation.
# CEP:STATUS: complete
# CEP:FAILURE: a sample value with zero marginal mass yields the explicit zero row of the unnormalized joint rather than a NaN.
# CEP:ASSUMES: the sample likelihood is (sample, observation) with, for every observation value, the sample-readout probabilities over samples summing to one (column normalization), on the same observation grid as the source likelihood.
# CEP:COST: two posterior normalizations, one matmul, one kernel.
# CEP:EVIDENCE: tests/test_decision.py::test_expected_value_of_sample_information.
# CEP:SECURITY: no untrusted input.
def expected_value_of_sample_information(state_probabilities, likelihood, sample_likelihood, utility_values):
    posterior = posterior_state_probabilities(state_probabilities, likelihood)
    posterior_eu = jnp.sum(
        posterior[:, jnp.newaxis, :] * utility_values[jnp.newaxis, :, :],
        axis=K_LAST_AXIS,
    )
    marginal = observation_probabilities(state_probabilities, likelihood)
    sample_marginal = observation_probabilities(marginal, sample_likelihood)
    sample_posterior = posterior_state_probabilities(marginal, sample_likelihood)
    sample_eu = sample_posterior @ posterior_eu
    return value_of_information(sample_marginal, sample_eu)


# CEP:WHAT: The mutual information between the observation and the hidden state under the prior and the source likelihood, in nats, with the 0 log 0 = 0 convention through the same probability floor as the KL kernel.
# CEP:WHY: design.md section 68.5 names mutual information as the information-gain objective, the dual of the decision-utility objective; it is computed over exactly the same grids so the two objectives of a candidate source are directly comparable in the acquisition report.
# CEP:STATUS: complete
# CEP:FAILURE: an observation value with zero marginal mass contributes nothing (the floored log ratio multiplied by the true joint mass), never a NaN.
# CEP:ASSUMES: the prior and likelihood input contract of this module.
# CEP:COST: one marginal, one floored log ratio, one sum.
# CEP:EVIDENCE: tests/test_decision.py::test_dual_objectives_rank_sources_differently.
# CEP:SECURITY: no untrusted input.
def mutual_information(state_probabilities, likelihood):
    marginal = observation_probabilities(state_probabilities, likelihood)
    guarded_marginal = jnp.maximum(marginal, K_LOG_ZERO_FLOOR)
    guarded_likelihood = jnp.maximum(likelihood, K_LOG_ZERO_FLOOR)
    weighted = state_probabilities * likelihood * (
        jnp.log(guarded_likelihood)
        - jnp.log(guarded_marginal)[:, jnp.newaxis]
    )
    return jnp.sum(weighted)


# CEP:ID: CS-328
# CEP:WHAT: The dual-objective acquisition report over the candidate sources: per source the expected value of information and the mutual information, the source the decision-utility objective recommends, the source the information-gain objective would choose, whether the two agree, and the recorded driver name.
# CEP:WHY: design.md section 68.5 requires both objectives to be supported and the recommendation to disclose which objective drove it, because the objectives rank sources differently in general; the report makes the disagreement machine-readable instead of a narrative caveat, and the driver is the decision-utility objective by the section's stopping economics.
# CEP:STATUS: complete
# CEP:FAILURE: an empty candidate list returns the empty entries tuple with empty choices and agreement True (the explicit empty-input answer); source-name ties resolve to the first candidate in declaration order, which is deterministic.
# CEP:ASSUMES: the candidate likelihoods are aligned with the source names and the utility table.
# CEP:COST: both objectives per candidate source.
# CEP:EVIDENCE: tests/test_decision.py::test_dual_objectives_rank_sources_differently.
# CEP:SECURITY: no untrusted input.
def evaluate_information_sources(state_probabilities, candidate_likelihoods, utility_values, source_names):
    entries = []
    for name, likelihood in zip(source_names, candidate_likelihoods):
        voi = float(
            expected_value_of_information(
                state_probabilities, likelihood, utility_values
            )
        )
        gain = float(mutual_information(state_probabilities, likelihood))
        entries.append(
            SourceValue(
                name=name,
                value_of_information=voi,
                information_gain=gain,
            )
        )
    if not entries:
        return AcquisitionReport(
            entries=(),
            recommended_source="",
            information_gain_choice="",
            objectives_agree=True,
            driver=K_EVI_DRIVER,
        )
    value_choice = max(
        entries, key=lambda entry: entry.value_of_information
    ).name
    gain_choice = max(
        entries, key=lambda entry: entry.information_gain
    ).name
    return AcquisitionReport(
        entries=tuple(entries),
        recommended_source=value_choice,
        information_gain_choice=gain_choice,
        objectives_agree=value_choice == gain_choice,
        driver=K_EVI_DRIVER,
    )


# CEP:WHAT: The stopping decision for one candidate observation: accept only when its expected value of information strictly exceeds its cost, with the net value and a recorded reason for both outcomes.
# CEP:WHY: design.md section 68.5's stopping question is answered by the halt condition of section 68.6 - stop when the best next observation's EVI is at most its cost - so the decision record carries the net value (EVI minus cost) whose positivity on acceptance is the certified neverAcceptsNegativeNetValue guarantee.
# CEP:STATUS: complete
# CEP:FAILURE: both branches return a full record with a reason; there is no silent default.
# CEP:ASSUMES: the EVI and the cost are commensurable floats in the same units.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_decision.py::test_stopping_rule_declines_negative_net_value.
# CEP:SECURITY: no untrusted input.
def stopping_decision(evi, cost):
    net_value = float(evi) - float(cost)
    accept = bool(float(evi) > float(cost))
    reason = K_REASON_ACQUIRE if accept else K_REASON_STOP
    return AcquisitionDecision(
        accept=accept,
        net_value=net_value,
        reason=reason,
    )
