# CEP:FILE: prn_core/sbi/sequential.py
# CEP:WHAT: The sequential SBI layer of design.md section 69: simulation rounds that alternate simulate, fit (the NPE estimator of prn_core/sbi/neural.py refit on the accumulated pairs), and propose in the uncertainty region (the current posterior estimate) before resimulating, with the simulation allocation across rounds driven by the measured posterior entropy under one declared total simulation budget that the rounds exhaust exactly and stop at.
# CEP:WHY: design.md section 69.2 lists sequential simulation-based inference and adaptive simulation allocation among the required capabilities, and design.md section 69.3 requires the approximation information and the unsupported status on every result; the round records keep the per-round allocation, proposal kind, uncertainty share, posterior entropy, and fit loss auditable so the declared budget contract (the sum of the round allocations equals the budget exactly) is checkable on every run.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table yields the unsupported status with a none posterior; a declared round count below one, a declared per-round step budget below one, or a budget below the declared round count raises ValueError at entry (no degenerate run is silently supported); the accumulated dataset knowingly mixes prior and posterior-estimate proposals without an importance correction, and that approximation is recorded in the result's interpretation and conditions; the fit quality is bounded by the declared per-round step budget.
# CEP:ASSUMES: the simulator table is row-stochastic over the observation grid and the prior masses are normalized; the observed value is an observation-grid value; randomness only through the explicit jax PRNG key.
# CEP:COST: the declared budget in simulations plus the declared per-round training steps for each round.
# CEP:EVIDENCE: tests/test_sbi.py (the budget exhaustion and round count fixture, the argmax recovery, the reproducibility under one key, the degenerate-budget refusals, and the unsupported path).
# CEP:SECURITY: randomness only through the explicit key.

"""Sequential SBI rounds under a declared simulation budget (design.md section 69)."""

from typing import NamedTuple

import jax
import jax.numpy as jnp

from prn_core.certificates.records import Unguaranteed
from prn_core.certificates.records import unguaranteed_status
from prn_core.distributions.categorical import categorical_log_probabilities
from prn_core.sbi.abc import K_REASON_NO_SIMULATOR
from prn_core.sbi.abc import K_STATUS_SUPPORTED
from prn_core.sbi.abc import K_STATUS_UNSUPPORTED
from prn_core.sbi.abc import grid_index
from prn_core.sbi.neural import cross_entropy_loss
from prn_core.sbi.neural import neural_logits
from prn_core.sbi.neural import train_neural_sbi

# Method name of the sequential results (the fitting estimator is NPE).
K_METHOD_SEQUENTIAL: str = "sequential-npe"

# Per-round training step budget of the refits.
K_ROUND_TRAIN_STEPS: int = 200

# Minimum allocation of one round (every round simulates at least once).
K_MIN_ROUND_ALLOCATION: int = 1

# Minimum declared round count of a sequential run (zero rounds is degenerate).
K_MIN_ROUNDS: int = 1

# Minimum declared step budget of a round's refit (zero steps is degenerate).
K_MIN_TRAIN_STEPS: int = 1

# Full uncertainty share of the prior round (the first round proposes from the prior).
K_FULL_SHARE: float = 1.0

# Proposal kind of the first round.
K_PROPOSAL_PRIOR: str = "prior"

# Proposal kind of the resimulation rounds.
K_PROPOSAL_POSTERIOR: str = "posterior-estimate"

# Reason recorded for the assurance record of the sequential posterior.
K_REASON_SEQUENTIAL_VALUE: str = "the sequential posterior is a neural estimate over rounds with no certified bound"

# Condition recorded for the proposal weighting of the accumulated dataset.
K_REASON_PROPOSAL_WEIGHTING: str = "the accumulated dataset mixes prior and posterior-estimate proposals without an importance correction"

# Zero-mass floor of the entropy computation (the zero log zero convention).
K_ENTROPY_FLOOR: float = 1e-12

# Index of the last loss-history entry (the final-step loss of a round's refit).
K_HISTORY_LAST: int = -1


class SequentialRound(NamedTuple):
    # CEP:WHAT: One sequential round record: the round index, the simulation allocation of the round, the proposal kind, the uncertainty share that drove the allocation, the posterior entropy after the round's refit, and the final fit loss.
    # CEP:WHY: design.md section 49 (experiment records) and section 39 require the approximation path to stay auditable; the per-round record is where the adaptive allocation contract (entropy-driven shares summing to the declared budget) is checked.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the fields describe one round of a sequential_sbi run.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_sbi.py::test_sequential_rounds_exhaust_declared_budget.
    # CEP:SECURITY: no untrusted input.
    round_index: int
    simulations: int
    proposal: str
    uncertainty_share: float
    posterior_entropy: float
    final_loss: float


class SequentialSbiResult(NamedTuple):
    # CEP:WHAT: One sequential SBI result: the status, the method, the posterior over the parameter grid at the observed value, the declared budget and round count, the per-round records, the total simulation count, the final round's loss history, the interpretation, and the assurance record from the certificate subsystem.
    # CEP:WHY: design.md section 39 requires the approximation method, its budget, and its conditions on the result, and design.md section 69.3 requires the unsupported status when no simulator is declared; the record keeps the budget contract and the round records inseparable from the posterior.
    # CEP:STATUS: complete
    # CEP:FAILURE: the unsupported status carries a none posterior with no round records, the explicit refusal rather than a silent default.
    # CEP:ASSUMES: the status is one of the two shared constants of prn_core/sbi/abc.py; the assurance record comes from the certificate subsystem vocabulary.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_sbi.py::test_sequential_rounds_exhaust_declared_budget.
    # CEP:SECURITY: no untrusted input.
    status: str
    method: str
    posterior: object
    budget: int
    rounds: int
    round_records: tuple
    total_simulations: int
    loss_history: object
    interpretation: str
    assurance: object


# CEP:WHAT: The entropy of a grid mass vector under the zero log zero convention.
# CEP:WHY: The adaptive allocation across rounds is driven by the posterior estimate's entropy relative to the prior entropy; the floor implements the 0 log 0 = 0 convention of prn_core/evaluation/metrics.py so zero-mass cells never poison the measurement.
# CEP:STATUS: complete
# CEP:FAILURE: none; zero masses contribute zero.
# CEP:ASSUMES: the mass vector is nonnegative.
# CEP:COST: elementwise reduction.
# CEP:EVIDENCE: tests/test_sbi.py::test_sequential_rounds_exhaust_declared_budget.
# CEP:SECURITY: no untrusted input.
def _grid_entropy(masses):
    floored = jnp.maximum(jnp.asarray(masses, dtype=jnp.float32), K_ENTROPY_FLOOR)
    return float(-jnp.sum(floored * jnp.log(floored)))


# CEP:WHAT: THE round allocation rule: the last remaining round takes everything left, and every other round takes the even share of the remaining budget scaled by the measured uncertainty share, bounded below by one simulation and above so every later round keeps at least one.
# CEP:WHY: design.md section 69.2 requires adaptive simulation allocation across rounds under a declared budget; the entropy-driven share makes later rounds cheaper exactly when the posterior estimate has sharpened, the bounds keep the allocation feasible, and the last-round remainder makes the sum of the allocations equal the declared budget exactly so the rounds stop at the budget.
# CEP:STATUS: complete
# CEP:FAILURE: the rule never returns a negative or zero allocation while simulations remain.
# CEP:ASSUMES: the uncertainty share lies in the unit interval; the remaining budget is at least the remaining round count.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_sbi.py::test_sequential_rounds_exhaust_declared_budget.
# CEP:SECURITY: no untrusted input.
def _round_allocation(remaining, remaining_rounds, uncertainty_share):
    if remaining_rounds == 1:
        return remaining
    even_share = remaining // remaining_rounds
    scaled = max(K_MIN_ROUND_ALLOCATION, int(even_share * uncertainty_share))
    allocation_cap = remaining - (remaining_rounds - 1)
    return min(scaled, allocation_cap)


# CEP:WHAT: Simulates parameter and observation index pairs from a declared proposal mass vector through the simulator table.
# CEP:WHY: The sequential rounds resimulate from the current posterior estimate (the uncertainty region) rather than the prior; the pair draw is the same categorical forward simulation as prn_core/sbi/neural.py's simulate_pairs with the parameter draw taken from the declared proposal.
# CEP:STATUS: complete
# CEP:FAILURE: a missing simulator table raises ValueError; this helper serves only declared simulators.
# CEP:ASSUMES: the proposal masses are nonnegative and normalized; randomness only through the explicit key.
# CEP:COST: one categorical draw per pair.
# CEP:EVIDENCE: tests/test_sbi.py::test_sequential_rounds_exhaust_declared_budget.
# CEP:SECURITY: randomness only through the explicit key.
def _simulate_from_proposal(spec, proposal_masses, key, count):
    if spec.likelihood_table is None:
        raise ValueError(K_REASON_NO_SIMULATOR)
    parameter_count = proposal_masses.shape[0]
    key_parameter, key_observation = jax.random.split(key)
    parameter_logits = jnp.broadcast_to(
        jnp.log(proposal_masses[jnp.newaxis, :]), (count, parameter_count)
    )
    parameter_indices = jax.random.categorical(key_parameter, parameter_logits)
    table_rows = spec.likelihood_table[parameter_indices]
    observation_indices = jax.random.categorical(
        key_observation, jnp.log(table_rows)
    )
    return parameter_indices, observation_indices


# CEP:ID: CS-338
# CEP:WHAT: THE sequential SBI run under one declared simulation budget and round count: round one simulates from the prior, every round refits the NPE estimator on the whole accumulated pair dataset and evaluates the posterior estimate at the observed value, every later round proposes in the uncertainty region (the current posterior estimate) and resimulates with an entropy-driven share of the remaining budget, and the last round takes the remainder so the rounds stop at exactly the declared budget.
# CEP:WHY: design.md section 69.2 lists sequential simulation-based inference, adaptive simulation allocation, and simulation-budget optimization as required capabilities; this run is their v0.1 form, with the budget contract auditable through the per-round records and the approximation conditions (the proposal weighting of the accumulated dataset and the per-round fit budget) carried on the result per the design.md section 39 and 69.3 conventions.
# CEP:STATUS: complete
# CEP:FAILURE: a declared round count below one, a declared per-round step budget below one, or a budget below the round count raises ValueError at entry, before any simulator is touched, so a degenerate run can never return a supported result with a none posterior or crash mid-run; a missing simulator table yields the unsupported status with a none posterior; the fit quality of each round is bounded by the declared per-round step budget.
# CEP:ASSUMES: the prior masses are normalized, the table row-stochastic, and the observed value an observation-grid value; the posterior estimate of a round is the proposal of the next; the declared round count, step budget, and simulation budget cover the minimums of one, one, and the round count.
# CEP:COST: the declared budget in simulations plus per-round training.
# CEP:EVIDENCE: tests/test_sbi.py::test_sequential_rounds_exhaust_declared_budget, test_sequential_degenerate_budgets_fail_loudly, test_sequential_reproducible_under_one_key, and test_sequential_posterior_argmax.
# CEP:SECURITY: randomness only through the explicit key.
def sequential_sbi(
    spec, observed_value, key, budget, rounds, steps=K_ROUND_TRAIN_STEPS
):
    if rounds < K_MIN_ROUNDS:
        raise ValueError("the declared round count must be at least one")
    if steps < K_MIN_TRAIN_STEPS:
        raise ValueError("the declared per-round step budget must be at least one")
    if budget < rounds:
        raise ValueError(
            "the declared budget cannot cover one simulation per declared round"
        )
    if spec.likelihood_table is None:
        return SequentialSbiResult(
            status=K_STATUS_UNSUPPORTED,
            method=K_METHOD_SEQUENTIAL,
            posterior=None,
            budget=budget,
            rounds=rounds,
            round_records=(),
            total_simulations=0,
            loss_history=None,
            interpretation=K_REASON_NO_SIMULATOR,
            assurance=unguaranteed_status(
                Unguaranteed(conditions=(K_REASON_NO_SIMULATOR,))
            ),
        )
    observation_count = spec.observation_grid.shape[0]
    parameter_count = spec.prior_masses.shape[0]
    round_keys = jax.random.split(key, rounds)
    prior_entropy = _grid_entropy(spec.prior_masses)
    accumulated_parameters = []
    accumulated_observations = []
    remaining = budget
    records = []
    history = None
    posterior = None
    for round_index in range(rounds):
        remaining_rounds = rounds - round_index
        if round_index == 0:
            proposal_masses = spec.prior_masses
            proposal_kind = K_PROPOSAL_PRIOR
            uncertainty_share = K_FULL_SHARE
        else:
            proposal_masses = posterior
            proposal_kind = K_PROPOSAL_POSTERIOR
            uncertainty_share = min(
                K_FULL_SHARE, _grid_entropy(posterior) / prior_entropy
            )
        allocation = _round_allocation(remaining, remaining_rounds, uncertainty_share)
        key_simulation, key_fit = jax.random.split(round_keys[round_index])
        parameter_indices, observation_indices = _simulate_from_proposal(
            spec, proposal_masses, key_simulation, allocation
        )
        accumulated_parameters.append(parameter_indices)
        accumulated_observations.append(observation_indices)
        all_parameters = jnp.concatenate(accumulated_parameters)
        all_observations = jnp.concatenate(accumulated_observations)
        inputs = jnp.eye(observation_count, dtype=jnp.float32)[all_observations]
        targets = jnp.eye(parameter_count, dtype=jnp.float32)[all_parameters]

        def batch_loss(parameters):
            return cross_entropy_loss(parameters, inputs, targets)

        fitted, history = train_neural_sbi(
            key_fit, observation_count, parameter_count, batch_loss, steps
        )
        observed_index = grid_index(spec.observation_grid, observed_value)
        observed_one_hot = jnp.eye(observation_count, dtype=jnp.float32)[observed_index]
        posterior = jnp.exp(
            categorical_log_probabilities(
                neural_logits(fitted, observed_one_hot)
            )
        )
        records.append(
            SequentialRound(
                round_index=round_index,
                simulations=allocation,
                proposal=proposal_kind,
                uncertainty_share=uncertainty_share,
                posterior_entropy=_grid_entropy(posterior),
                final_loss=float(history[K_HISTORY_LAST]),
            )
        )
        remaining -= allocation
    return SequentialSbiResult(
        status=K_STATUS_SUPPORTED,
        method=K_METHOD_SEQUENTIAL,
        posterior=posterior,
        budget=budget,
        rounds=rounds,
        round_records=tuple(records),
        total_simulations=budget - remaining,
        loss_history=history,
        interpretation=(
            "the sequential NPE posterior over the parameter grid at the observed value "
            "after the declared rounds; the round allocations are entropy-driven shares "
            "of the remaining budget and exhaust it exactly"
        ),
        assurance=unguaranteed_status(
            Unguaranteed(
                conditions=(
                    K_REASON_SEQUENTIAL_VALUE,
                    K_REASON_PROPOSAL_WEIGHTING,
                )
            )
        ),
    )
