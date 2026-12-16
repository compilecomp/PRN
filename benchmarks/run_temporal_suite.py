# CEP:FILE: benchmarks/run_temporal_suite.py
# CEP:WHAT: The PRN-Temporal benchmark gate (design.md section 45): five temporal problems (HMM smoothing marginals, a four-slice dynamic Bayesian network unrolled from a two-variable two-slice template, a switching observation model, a partially observed sequence, and one-step-ahead predictive NLL/Brier/CRPS), each reported as per-problem metric rows with declared tolerances, a summary counts table, and a non-zero exit on any breached row.
# CEP:WHY: design.md section 45 defines the PRN-Temporal suite (hidden Markov models, switching state-space models, dynamic Bayesian networks, partially observed sequences), section 44 forbids a combined score (each row carries one metric, its own tolerance, and prediction metrics NLL/Brier/CRPS stay separate from the inference metrics), and section 46.2 mandates independent references: every ground truth below is a deliberately naive plain-NumPy/stdlib loop (own forward-backward, own enumeration) that never calls prn_core, so PRN never validates itself against its own output.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero when any declared tolerance is breached (TEMPORAL GATE FAILED); zero-probability evidence rows are excluded by construction because every fixture table entry is positive, so no reference row can be all-zero mass.
# CEP:ASSUMES: enumerable temporal fixtures (HMM chains of length at most 6 over 3 states, a 4-slice DBN of 8 variables, a switching model of 10 variables unrolled to length 5); RandomState with a fixed seed only.
# CEP:COST: reference enumerations are brute force over at most 19683 assignments (the missing-evidence problem dominates: 3^4 completions of the missing emissions times the state paths); the PRN side is exact chain messages or exact enumeration; the whole gate runs in seconds.
# CEP:EVIDENCE: tests/test_temporal_suite.py and the recorded gate run of this file (CI python-core job pattern of ci.yml).
# CEP:SECURITY: no untrusted input; deterministic generation only (np.random.RandomState with the fixed seed constant below).

"""PRN-Temporal benchmark gate: temporal inference versus independent references."""

import sys
from itertools import product

import jax.numpy as jnp
import numpy as np

from benchmarks.suite_rows import outcome
from prn_core.evaluation.metrics import brier_score
from prn_core.evaluation.metrics import crps_discrete
from prn_core.evaluation.metrics import kl_divergence
from prn_core.evaluation.metrics import marginal_error
from prn_core.evaluation.metrics import negative_log_likelihood
from prn_core.evaluation.metrics import total_variation
from prn_core.inference.message_passing import chain_marginals
from prn_core.models.prn import build_model
from prn_core.models.prn import query_conditional
from prn_core.models.prn import query_marginals

# Gate tolerance for every row of every problem (float32 PRN kernels versus the
# float64 independent references; the measured worst rows are orders below it).
K_TEMPORAL_TOLERANCE: float = 1e-5

# --- HMM fixture (hmm_smoothing_marginals, partially_observed_sequence, and
# hmm_predictive_nll_and_brier share one fixed model per design.md 45) ---

# Hidden state count of the fixture HMM.
K_HMM_STATE_COUNT: int = 3

# Emission alphabet size of the fixture HMM.
K_HMM_SYMBOL_COUNT: int = 3

# Observation sequence length of the fixture HMM.
K_HMM_LENGTH: int = 6

# Fixed seed of the sampled observation sequence (determinism mandate 28.3).
K_HMM_SEQUENCE_SEED: int = 20260705

# Initial state distribution of the fixture HMM (rows positive, sums to one).
K_HMM_INITIAL: tuple = (0.6, 0.3, 0.1)

# State transition matrix of the fixture HMM (rows sum to one).
K_HMM_TRANSITION: tuple = ((0.7, 0.2, 0.1), (0.25, 0.5, 0.25), (0.1, 0.3, 0.6))

# Emission matrix of the fixture HMM (rows sum to one; symbol order is axis 1).
K_HMM_EMISSION: tuple = ((0.8, 0.15, 0.05), (0.2, 0.6, 0.2), (0.05, 0.25, 0.7))

# Time steps of the partially observed problem that carry evidence; the other
# emissions are missing and marginalized by the reference.
K_MISSING_OBSERVED_STEPS: tuple = (0, 2, 5)

# One-step-ahead prediction problem: the declared deterministic observation
# sequence, its declared next symbol, and the numeric support of the CRPS
# kernel (the symbol indices used as numeric support values).
K_PREDICTIVE_STEPS: int = 5
K_PREDICTIVE_SEQUENCE: tuple = (0, 1, 2, 1, 0)
K_PREDICTIVE_NEXT_SYMBOL: int = 2
K_PREDICTIVE_SUPPORT: tuple = (0.0, 1.0, 2.0)

# --- DBN fixture (dbn_two_slice) ---

# Slice count of the unrolled dynamic Bayesian network.
K_DBN_SLICE_COUNT: int = 4

# Domain sizes of the two variables per slice (A persistent, B conditioned).
K_DBN_DOMAIN_A: int = 2
K_DBN_DOMAIN_B: int = 3

# Variable index of B at slice zero (A variables occupy the indices below it).
K_DBN_OFFSET: int = 4

# Prior over A at the first slice.
K_DBN_INITIAL: tuple = (0.6, 0.4)

# Persistent A-chain transition (rows sum to one).
K_DBN_TRANSITION: tuple = ((0.85, 0.15), (0.1, 0.9))

# Conditional table of B given the same-slice A (rows over A sum to one).
K_DBN_EMISSION: tuple = ((0.7, 0.2, 0.1), (0.15, 0.35, 0.5))

# --- switching observation model fixture (switching_observation_model) ---

# Unrolled length of the switching model.
K_SWITCH_LENGTH: int = 5

# Domain sizes of the switching chain s and the observation y.
K_SWITCH_STATE_COUNT: int = 2
K_SWITCH_SYMBOL_COUNT: int = 3

# Variable index of y at step zero (the s variables occupy the indices below).
K_SWITCH_Y_OFFSET: int = 5

# Prior over the switch at step zero.
K_SWITCH_INITIAL: tuple = (0.65, 0.35)

# Persistent switch transition (rows sum to one).
K_SWITCH_TRANSITION: tuple = ((0.9, 0.1), (0.2, 0.8))

# First-step emission table p(y_0 | s_0); the first emission has no previous
# symbol, so the switching table applies only from step one on.
K_SWITCH_EMISSION_FIRST: tuple = ((0.6, 0.3, 0.1), (0.1, 0.2, 0.7))

# Switching emission table p(y_t | s_t, y_{t-1}) indexed as [s][y_{t-1}][y_t];
# the dependence on both the switch and the previous observed symbol is the
# switching structure that separates this problem from a plain HMM.
K_SWITCH_EMISSION: tuple = (((0.7, 0.2, 0.1), (0.15, 0.55, 0.3), (0.05, 0.25, 0.7)), ((0.1, 0.2, 0.7), (0.3, 0.4, 0.3), (0.55, 0.25, 0.2)))

# Declared observation sequence of the switching problem.
K_SWITCH_OBSERVATIONS: tuple = (0, 2, 1, 1, 2)


# CEP:WHAT: Samples the fixture HMM observation sequence with a fixed-seed RandomState (state path plus emissions; only the symbols are kept).
# CEP:WHY: The smoothing and partially-observed problems need one shared observation trajectory; design.md section 14 and standard.md 28.3 require fixed seeds rather than environment-dependent randomness.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic given the seed constant.
# CEP:ASSUMES: the fixture tables are proper stochastic rows (rng.choice validates them).
# CEP:COST: linear in the sequence length.
# CEP:EVIDENCE: the gate rows of hmm_smoothing_marginals and partially_observed_sequence.
# CEP:SECURITY: deterministic generation only.
def hmm_observation_sequence():
    rng = np.random.RandomState(K_HMM_SEQUENCE_SEED)
    state = int(rng.choice(K_HMM_STATE_COUNT, p=np.asarray(K_HMM_INITIAL)))
    observations = [int(rng.choice(K_HMM_SYMBOL_COUNT, p=np.asarray(K_HMM_EMISSION[state])))]
    for _ in range(K_HMM_LENGTH - 1):
        state = int(rng.choice(K_HMM_STATE_COUNT, p=np.asarray(K_HMM_TRANSITION[state])))
        observations.append(int(rng.choice(K_HMM_SYMBOL_COUNT, p=np.asarray(K_HMM_EMISSION[state]))))
    return observations


# CEP:ID: CS-210
# CEP:WHAT: INDEPENDENT plain-NumPy forward-backward smoother: alpha and beta recursions written as explicit Python list comprehensions, returning the normalized smoothed state marginals per step.
# CEP:WHY: design.md section 46.2 forbids PRN validating itself: the ground truth of the smoothing problem is this deliberately naive loop implementation, whose code path (plain lists, no prn_core import, no jax) shares nothing with the JAX chain machinery under test.
# CEP:STATUS: complete
# CEP:FAILURE: a zero-probability observation sequence would divide by a zero total; excluded by construction (positive fixture tables), and callers report rather than clip.
# CEP:ASSUMES: stochastic transition and emission rows plus an in-range observation list.
# CEP:COST: two length-sized sweeps of nested Python loops; quadratic in the state count per step.
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_forward_backward_matches_chain_messages and the hand anchor test of the same file.
# CEP:SECURITY: no untrusted input; pure arithmetic.
def reference_forward_backward(initial, transition, emission, observations):
    length = len(observations)
    state_count = len(initial)
    alphas = [None] * length
    alphas[0] = [
        initial[state] * emission[state][observations[0]]
        for state in range(state_count)
    ]
    for step in range(1, length):
        previous = alphas[step - 1]
        alphas[step] = [
            emission[state][observations[step]]
            * sum(
                previous[prior] * transition[prior][state]
                for prior in range(state_count)
            )
            for state in range(state_count)
        ]
    betas = [None] * length
    betas[length - 1] = [1.0] * state_count
    for step in reversed(range(length - 1)):
        following = betas[step + 1]
        betas[step] = [
            sum(
                transition[state][future]
                * emission[future][observations[step + 1]]
                * following[future]
                for future in range(state_count)
            )
            for state in range(state_count)
        ]
    marginals = []
    for step in range(length):
        weights = [
            alphas[step][state] * betas[step][state]
            for state in range(state_count)
        ]
        total = sum(weights)
        marginals.append(
            np.asarray(
                [weight / total for weight in weights], dtype=np.float64
            )
        )
    return marginals


# CEP:ID: CS-211
# CEP:WHAT: INDEPENDENT plain-NumPy enumeration of the unrolled dynamic Bayesian network: nested stdlib product loops over all assignments of A and B per slice, returning every variable's normalized marginal.
# CEP:WHY: The DBN ground truth must come from brute-force enumeration (design.md section 46.2); the loop body multiplies the A prior, the persistent A-chain transitions, and the B-given-A tables exactly as the generative story dictates, with no prn_core code involved.
# CEP:STATUS: complete
# CEP:FAILURE: a zero-total-mass fixture would divide by zero; excluded by construction (positive tables).
# CEP:ASSUMES: stochastic fixture rows and the slice-count/domain constants of this module.
# CEP:COST: O(domain product) assignments (2^4 times 3^4 = 1296 for the gate fixture) with one weight chain each.
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_dbn_enumeration_matches_prn_marginals.
# CEP:SECURITY: no untrusted input; pure arithmetic.
def reference_dbn_marginals(initial, transition, emission, slice_count):
    domain_sizes = [K_DBN_DOMAIN_A] * slice_count + [K_DBN_DOMAIN_B] * slice_count
    marginals = [np.zeros(size, dtype=np.float64) for size in domain_sizes]
    for assignment in product(*(range(size) for size in domain_sizes)):
        a_values = assignment[:slice_count]
        b_values = assignment[slice_count:]
        weight = initial[a_values[0]]
        for step in range(1, slice_count):
            weight = weight * transition[a_values[step - 1]][a_values[step]]
        for step in range(slice_count):
            weight = weight * emission[a_values[step]][b_values[step]]
        for variable, value in enumerate(assignment):
            marginals[variable][value] = marginals[variable][value] + weight
    return [row / row.sum() for row in marginals]


# CEP:ID: CS-212
# CEP:WHAT: INDEPENDENT plain-NumPy enumeration of the switching observation model posterior: loops over every switch path and every symbol path, keeps only the declared observation sequence, and accumulates the switch marginals per step.
# CEP:WHY: The switching structure (emissions that depend on the switch, the previous symbol, and the persistent switch transition) is the ground truth that the PRN conditional query is certified against; brute-force enumeration over both variable families keeps the reference path entirely separate from the PRN code path (design.md section 46.2).
# CEP:STATUS: complete
# CEP:FAILURE: an observation sequence with zero probability would leave zero-mass rows; excluded by construction (positive tables).
# CEP:ASSUMES: observations is a tuple of in-range symbol indices matching the fixture length.
# CEP:COST: O(state-count^length times symbol-count^length) masked iterations (2^5 times 3^5 = 7776 for the gate fixture).
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_switching_enumeration_matches_prn_conditional.
# CEP:SECURITY: no untrusted input; pure arithmetic.
def reference_switching_posterior(initial, transition, emission_first, emission, observations):
    length = len(observations)
    marginals = np.zeros((length, K_SWITCH_STATE_COUNT), dtype=np.float64)
    for assignment in product(range(K_SWITCH_STATE_COUNT), repeat=length):
        for symbols in product(range(K_SWITCH_SYMBOL_COUNT), repeat=length):
            if symbols != observations:
                continue
            weight = initial[assignment[0]] * emission_first[assignment[0]][symbols[0]]
            for step in range(1, length):
                weight = weight * transition[assignment[step - 1]][assignment[step]]
                weight = weight * emission[assignment[step]][symbols[step - 1]][symbols[step]]
            for step in range(length):
                marginals[step, assignment[step]] = marginals[step, assignment[step]] + weight
    return [row / row.sum() for row in marginals]


# CEP:ID: CS-213
# CEP:WHAT: INDEPENDENT plain-NumPy enumeration of the partially observed HMM: loops over every hidden state path and every completion of the missing emissions, pins the observed symbols, and returns the smoothed state marginals with the missing steps genuinely marginalized out.
# CEP:WHY: The partially-observed ground truth must marginalize the missing emissions (not drop them): the enumeration sums over every symbol value the missing steps could have taken, which certifies that unary tables of ones on unobserved steps are the exact marginalization (design.md section 46.2 independent reference).
# CEP:STATUS: complete
# CEP:FAILURE: a zero-total-mass state path set would divide by zero; excluded by construction (positive tables).
# CEP:ASSUMES: observed steps and symbols are aligned in-range pairs; the emission rows are stochastic so the marginalization is exact.
# CEP:COST: O(state-count^length times symbol-count^missing) iterations (3^6 times 3^3 = 19683 for the gate fixture).
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_missing_evidence_matches_prn.
# CEP:SECURITY: no untrusted input; pure arithmetic.
def reference_missing_marginals(initial, transition, emission, observed_steps, observed_symbols, length):
    observed_map = dict(zip(observed_steps, observed_symbols))
    missing_steps = [step for step in range(length) if step not in observed_map]
    state_count = len(initial)
    symbol_count = len(emission[0])
    marginals = np.zeros((length, state_count), dtype=np.float64)
    for states in product(range(state_count), repeat=length):
        for symbols in product(range(symbol_count), repeat=len(missing_steps)):
            full_symbols = []
            cursor = 0
            for step in range(length):
                if step in observed_map:
                    full_symbols.append(observed_map[step])
                else:
                    full_symbols.append(symbols[cursor])
                    cursor = cursor + 1
            weight = initial[states[0]] * emission[states[0]][full_symbols[0]]
            for step in range(1, length):
                weight = weight * transition[states[step - 1]][states[step]]
                weight = weight * emission[states[step]][full_symbols[step]]
            for step in range(length):
                marginals[step, states[step]] = marginals[step, states[step]] + weight
    return [row / row.sum() for row in marginals]


# CEP:ID: CS-214
# CEP:WHAT: INDEPENDENT plain-NumPy filter with one-step-ahead prediction: the alpha recursion over the observed prefix plus the transition and emission push-forwards, normalized to the predictive symbol distribution.
# CEP:WHY: The predictive ground truth of the NLL/Brier/CRPS problem is the filtered posterior times the one-step push-forward, computed by an independent plain-Python implementation of the same forward recursion the chain-message machinery encodes (the alpha recursion and the chain forward messages are the same recurrence; independence here is implementation-level, not algorithm-level, and the row's evidence is the agreement of the two independent renderings); normalizing at the end divides by the exact evidence mass of the prefix.
# CEP:STATUS: complete
# CEP:FAILURE: a zero-probability prefix would divide by zero; excluded by construction (positive tables).
# CEP:ASSUMES: stochastic transition and emission rows plus in-range observations.
# CEP:COST: quadratic in the state count per step, linear in the prefix length.
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_predictive_distributions_match.
# CEP:SECURITY: no untrusted input; pure arithmetic.
def reference_filter_predictive(initial, transition, emission, observations):
    state_count = len(initial)
    alpha = [
        initial[state] * emission[state][observations[0]]
        for state in range(state_count)
    ]
    for step in range(1, len(observations)):
        alpha = [
            emission[state][observations[step]]
            * sum(
                alpha[prior] * transition[prior][state]
                for prior in range(state_count)
            )
            for state in range(state_count)
        ]
    state_predictive = [
        sum(alpha[prior] * transition[prior][state] for prior in range(state_count))
        for state in range(state_count)
    ]
    symbol_predictive = [
        sum(state_predictive[state] * emission[state][symbol] for state in range(state_count))
        for symbol in range(len(emission[0]))
    ]
    total = sum(symbol_predictive)
    return [probability / total for probability in symbol_predictive]


# CEP:ID: CS-215
# CEP:WHAT: Builds the HMM chain factor tables for the PRN side: one unary table per step (the emission likelihood column where the step is observed, ones where it is missing, the first step multiplied by the initial distribution) and the pairwise transition table per adjacent pair.
# CEP:WHY: One table builder serves the smoothing chain (all steps observed), the partially-observed graph (ones on missing steps, the exact marginalization), and the predictive chain (a trailing unevidenced step), so the three problems share one documented encoding of evidence-as-unary-factors rather than three ad-hoc ones.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure table construction.
# CEP:ASSUMES: observed steps and symbols are aligned in-range pairs; stochastic emission rows make the ones-table the exact missing-evidence marginalization.
# CEP:COST: linear in the chain length.
# CEP:EVIDENCE: the gate rows of hmm_smoothing_marginals, partially_observed_sequence, and hmm_predictive_nll_and_brier.
# CEP:SECURITY: no untrusted input.
def hmm_evidence_tables(initial, transition, emission, observed_steps, observed_symbols, length):
    observed_map = dict(zip(observed_steps, observed_symbols))
    emission_table = np.asarray(emission, dtype=np.float32)
    unary_tables = []
    for step in range(length):
        if step in observed_map:
            table = emission_table[:, observed_map[step]].astype(np.float32)
        else:
            table = np.ones(len(initial), dtype=np.float32)
        if step == 0:
            table = table * np.asarray(initial, dtype=np.float32)
        unary_tables.append(table)
    pair_tables = [np.asarray(transition, dtype=np.float32)] * (length - 1)
    return unary_tables, pair_tables


# CEP:WHAT: Wraps the HMM chain tables into a validated PRN factor graph (unary factors plus pairwise transition factors) through the build_model facade.
# CEP:WHY: The partially-observed problem's PRN side runs query_marginals on the graph (the exact core) rather than only the chain machinery, so the tables need a graph wrapper; building it through build_model keeps the validation airlock in the tested path.
# CEP:STATUS: complete
# CEP:FAILURE: build_model raises ValueError on an invalid factor list (the airlock); the builder emits valid factors.
# CEP:ASSUMES: chain-shaped unary and pairwise tables with matching domain size.
# CEP:COST: linear in the chain length (plus validation).
# CEP:EVIDENCE: the gate row of partially_observed_sequence and the missing-evidence test.
# CEP:SECURITY: no untrusted input.
def hmm_chain_graph(unary_tables, pair_tables, length, domain_size):
    factors = []
    for step, unary in enumerate(unary_tables):
        factors.append(([step], np.asarray(unary, dtype=np.float32)))
    for step in range(length - 1):
        factors.append(([step, step + 1], np.asarray(pair_tables[step], dtype=np.float32)))
    return build_model([domain_size] * length, factors)


# CEP:WHAT: Domain sizes of the unrolled DBN (A variables first, B variables after the offset).
# CEP:WHY: The two families of per-slice variables live at fixed positional indices, and one builder keeps the layout identical on the PRN and the reference side.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the DBN constants of this module.
# CEP:COST: constant.
# CEP:EVIDENCE: the dbn_two_slice gate row.
# CEP:SECURITY: no untrusted input.
def dbn_domain_sizes():
    return [K_DBN_DOMAIN_A] * K_DBN_SLICE_COUNT + [K_DBN_DOMAIN_B] * K_DBN_SLICE_COUNT


# CEP:WHAT: Factor list of the unrolled DBN: the A prior, the persistent A-chain transitions, and the same-slice B-given-A conditionals.
# CEP:WHY: The DBN problem must run through build_model plus query_marginals on the same generative structure the reference enumerates, so one builder encodes the unrolling once.
# CEP:STATUS: complete
# CEP:FAILURE: build_model raises on malformed factors; the builder emits valid ones.
# CEP:ASSUMES: the DBN constants of this module.
# CEP:COST: linear in the slice count.
# CEP:EVIDENCE: the dbn_two_slice gate row.
# CEP:SECURITY: no untrusted input.
def dbn_factor_list():
    factors = [([0], np.asarray(K_DBN_INITIAL, dtype=np.float32))]
    for step in range(K_DBN_SLICE_COUNT - 1):
        factors.append(([step, step + 1], np.asarray(K_DBN_TRANSITION, dtype=np.float32)))
    for step in range(K_DBN_SLICE_COUNT):
        factors.append(([step, K_DBN_OFFSET + step], np.asarray(K_DBN_EMISSION, dtype=np.float32)))
    return factors


# CEP:WHAT: Domain sizes of the switching model (switch variables first, observation variables after the offset).
# CEP:WHY: The switching problem pins the observations as evidence, so the variable layout must be fixed in one builder shared by the PRN side and the reference.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: the switching constants of this module.
# CEP:COST: constant.
# CEP:EVIDENCE: the switching_observation_model gate row.
# CEP:SECURITY: no untrusted input.
def switching_domain_sizes():
    return [K_SWITCH_STATE_COUNT] * K_SWITCH_LENGTH + [K_SWITCH_SYMBOL_COUNT] * K_SWITCH_LENGTH


# CEP:WHAT: Factor list of the switching model: the switch prior, the persistent switch transitions, the first-step emission, and the switching emission tables that couple each observation to the switch and the previous symbol.
# CEP:WHY: The switching structure is the object under test, and one builder encodes it exactly once for the PRN side (the reference enumerates the same generative story independently).
# CEP:STATUS: complete
# CEP:FAILURE: build_model raises on malformed factors; the builder emits valid ones.
# CEP:ASSUMES: the switching constants of this module.
# CEP:COST: linear in the unrolled length.
# CEP:EVIDENCE: the switching_observation_model gate row.
# CEP:SECURITY: no untrusted input.
def switching_factor_list():
    factors = [([0], np.asarray(K_SWITCH_INITIAL, dtype=np.float32))]
    for step in range(K_SWITCH_LENGTH - 1):
        factors.append(([step, step + 1], np.asarray(K_SWITCH_TRANSITION, dtype=np.float32)))
    factors.append(([0, K_SWITCH_Y_OFFSET], np.asarray(K_SWITCH_EMISSION_FIRST, dtype=np.float32)))
    for step in range(1, K_SWITCH_LENGTH):
        factors.append(([step, K_SWITCH_Y_OFFSET + step - 1, K_SWITCH_Y_OFFSET + step], np.asarray(K_SWITCH_EMISSION, dtype=np.float32)))
    return factors


# CEP:WHAT: PRN-side switch posteriors: builds the switching graph, conditions on the declared observation sequence with query_conditional, and marginalizes the conditional table down to per-step switch marginals.
# CEP:WHY: The switching problem's PRN path is the conditioning surface of the exact core (design.md Level 2), so the posterior comes from the conditional query rather than from evidence-as-unary tables; the axis marginalization is plain NumPy over the returned table.
# CEP:STATUS: complete
# CEP:FAILURE: zero-probability evidence yields an all-NaN table from the zero-over-zero normalization of the exact conditional (the declared core behavior); excluded by construction (positive fixture tables).
# CEP:ASSUMES: the switching constants of this module.
# CEP:COST: one exact enumeration plus a per-step reduction of the conditional table.
# CEP:EVIDENCE: the switching_observation_model gate row.
# CEP:SECURITY: no untrusted input.
def prn_switch_posteriors():
    graph = build_model(switching_domain_sizes(), switching_factor_list())
    evidence = dict(zip(range(K_SWITCH_Y_OFFSET, K_SWITCH_Y_OFFSET + K_SWITCH_LENGTH), K_SWITCH_OBSERVATIONS))
    conditional = np.asarray(query_conditional(graph, evidence))
    posteriors = []
    for step in range(K_SWITCH_LENGTH):
        posteriors.append(np.sum(conditional, axis=tuple(axis for axis in range(K_SWITCH_LENGTH) if axis != step)))
    return posteriors


# CEP:WHAT: PRN-side one-step-ahead predictive symbol distribution: extends the evidence chain by one unevidenced step, reads the chain-marginal of the last variable, and pushes it through the emission matrix.
# CEP:WHY: The chain marginal of the trailing unevidenced variable is exactly the filtered predictive state distribution given the observed prefix, so the chain machinery computes the predictive row without a second inference path; the emission push-forward uses only the shared problem constants.
# CEP:STATUS: complete
# CEP:FAILURE: none for positive tables (the chain marginal normalizes itself).
# CEP:ASSUMES: in-range observations and stochastic fixture rows.
# CEP:COST: two chain sweeps plus one matrix-vector product.
# CEP:EVIDENCE: the hmm_predictive_nll_and_brier gate row and the predictive test.
# CEP:SECURITY: no untrusted input.
def prn_filter_predictive(initial, transition, emission, observations):
    length = len(observations)
    unary_tables, pair_tables = hmm_evidence_tables(initial, transition, emission, range(length), observations, length + 1)
    marginals = chain_marginals(unary_tables, pair_tables)
    state_predictive = np.asarray(marginals[length], dtype=np.float64)
    emission_table = np.asarray(emission, dtype=np.float64)
    return [sum(state_predictive[state] * emission_table[state][symbol] for state in range(len(initial))) for symbol in range(emission_table.shape[1])]


# CEP:WHAT: The worst marginal error, KL, and TV over a list of aligned reference/PRN marginal pairs.
# CEP:WHY: Design.md section 44 requires the three inference metrics reported separately per problem (never collapsed into one score); the worst-over-steps reduction is the per-problem aggregate the rows report.
# CEP:STATUS: complete
# CEP:FAILURE: empty input lists raise on max; every caller passes non-empty lists.
# CEP:ASSUMES: aligned non-empty lists of normalized probability vectors.
# CEP:COST: linear in the list length, constant per metric.
# CEP:EVIDENCE: the inference-metric rows of this gate.
# CEP:SECURITY: no untrusted input.
def worst_row_metrics(reference_list, prn_list):
    pairs = [
        (jnp.asarray(reference), jnp.asarray(prediction))
        for reference, prediction in zip(reference_list, prn_list)
    ]
    worst_error = max(float(marginal_error(pair[0], pair[1])) for pair in pairs)
    worst_kl = max(float(kl_divergence(pair[0], pair[1])) for pair in pairs)
    worst_tv = max(float(total_variation(pair[0], pair[1])) for pair in pairs)
    return worst_error, worst_kl, worst_tv


# CEP:ID: CS-216
# CEP:WHAT: The hmm_smoothing_marginals problem: smoothed state marginals of the fixed HMM computed by the PRN chain machinery over emission-likelihood unaries and transition pairwares, against the independent NumPy forward-backward, reported as marginal error, KL, and TV rows.
# CEP:WHY: Hidden Markov models are the first PRN-Temporal bullet of design.md section 45, and the smoothing posterior is the query the two-pass chain machinery certifies; the three metrics stay separate rows per section 44.
# CEP:STATUS: complete
# CEP:FAILURE: a breached tolerance marks the row failed and the gate exits non-zero.
# CEP:ASSUMES: the shared HMM fixture constants and the fixed-seed observation sequence.
# CEP:COST: two chain sweeps on the PRN side, two sweeps of nested loops on the reference side.
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_forward_backward_matches_chain_messages.
# CEP:SECURITY: no untrusted input.
def problem_hmm_smoothing():
    observations = hmm_observation_sequence()
    initial = np.asarray(K_HMM_INITIAL, dtype=np.float64)
    transition = np.asarray(K_HMM_TRANSITION, dtype=np.float64)
    emission = np.asarray(K_HMM_EMISSION, dtype=np.float64)
    reference = reference_forward_backward(initial, transition, emission, observations)
    unary_tables, pair_tables = hmm_evidence_tables(
        initial, transition, emission, range(K_HMM_LENGTH), observations, K_HMM_LENGTH
    )
    prn = chain_marginals(unary_tables, pair_tables)
    worst_error, worst_kl, worst_tv = worst_row_metrics(reference, prn)
    detail = (
        f"smoothed state marginals over {K_HMM_LENGTH} steps; "
        f"observations={observations}"
    )
    rows = [
        outcome(
            "hmm_smoothing_marginals/marginal_error",
            worst_error,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "hmm_smoothing_marginals/kl",
            worst_kl,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "hmm_smoothing_marginals/tv",
            worst_tv,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
    ]
    return "hmm_smoothing_marginals", rows


# CEP:ID: CS-217
# CEP:WHAT: The dbn_two_slice problem: marginals of the four-slice two-variable dynamic Bayesian network computed by build_model plus query_marginals, against the independent NumPy enumeration, reported as marginal error, KL, and TV rows.
# CEP:WHY: Dynamic Bayesian networks are the third PRN-Temporal bullet of design.md section 45; the persistent A chain plus the B-given-A slice structure is the unrolling the exact core must reproduce against the brute-force reference.
# CEP:STATUS: complete
# CEP:FAILURE: a breached tolerance marks the row failed and the gate exits non-zero.
# CEP:ASSUMES: the DBN fixture constants of this module.
# CEP:COST: full enumeration on both sides (1296 assignments on the reference side).
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_dbn_enumeration_matches_prn_marginals.
# CEP:SECURITY: no untrusted input.
def problem_dbn_two_slice():
    reference = reference_dbn_marginals(
        np.asarray(K_DBN_INITIAL, dtype=np.float64),
        np.asarray(K_DBN_TRANSITION, dtype=np.float64),
        np.asarray(K_DBN_EMISSION, dtype=np.float64),
        K_DBN_SLICE_COUNT,
    )
    graph = build_model(dbn_domain_sizes(), dbn_factor_list())
    prn = query_marginals(graph)
    worst_error, worst_kl, worst_tv = worst_row_metrics(reference, prn)
    detail = (
        f"unrolled {K_DBN_SLICE_COUNT}-slice DBN; persistent A chain "
        f"with B conditioned on A per slice"
    )
    rows = [
        outcome(
            "dbn_two_slice/marginal_error",
            worst_error,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "dbn_two_slice/kl",
            worst_kl,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "dbn_two_slice/tv",
            worst_tv,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
    ]
    return "dbn_two_slice", rows


# CEP:ID: CS-218
# CEP:WHAT: The switching_observation_model problem: the switch posterior given a declared observation sequence, computed by query_conditional on the switching graph, against the independent NumPy enumeration, reported as marginal error and KL rows.
# CEP:WHY: Switching state-space models are the second PRN-Temporal bullet of design.md section 45; the emission dependence on the switch and the previous symbol is the switching structure, and the posterior over the switch is the query both sides compute.
# CEP:STATUS: complete
# CEP:FAILURE: a breached tolerance marks the row failed and the gate exits non-zero.
# CEP:ASSUMES: the switching fixture constants and the declared observation sequence.
# CEP:COST: full enumeration on both sides (7776 masked iterations on the reference side).
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_switching_enumeration_matches_prn_conditional.
# CEP:SECURITY: no untrusted input.
def problem_switching_observation():
    reference = reference_switching_posterior(
        np.asarray(K_SWITCH_INITIAL, dtype=np.float64),
        np.asarray(K_SWITCH_TRANSITION, dtype=np.float64),
        np.asarray(K_SWITCH_EMISSION_FIRST, dtype=np.float64),
        np.asarray(K_SWITCH_EMISSION, dtype=np.float64),
        K_SWITCH_OBSERVATIONS,
    )
    prn = prn_switch_posteriors()
    worst_error, worst_kl, worst_tv = worst_row_metrics(reference, prn)
    detail = (
        f"switch posterior over {K_SWITCH_LENGTH} steps given "
        f"observations={list(K_SWITCH_OBSERVATIONS)}"
    )
    rows = [
        outcome(
            "switching_observation_model/marginal_error",
            worst_error,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "switching_observation_model/kl",
            worst_kl,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "switching_observation_model/tv",
            worst_tv,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
    ]
    return "switching_observation_model", rows


# CEP:ID: CS-219
# CEP:WHAT: The partially_observed_sequence problem: state marginals of the fixture HMM with evidence only on the declared subset of steps (unary tables of ones on the missing steps), computed by query_marginals on the wrapped graph, against the independent NumPy enumeration that marginalizes the missing emissions, reported as marginal error, KL, and TV rows.
# CEP:WHY: Partially observed sequences are the fourth PRN-Temporal bullet of design.md section 45; the row certifies that dropping the missing emission evidence equals exact marginalization of those emissions.
# CEP:STATUS: complete
# CEP:FAILURE: a breached tolerance marks the row failed and the gate exits non-zero.
# CEP:ASSUMES: the shared HMM fixture, the fixed-seed observation sequence, and the declared observed-step subset.
# CEP:COST: full enumeration on both sides (19683 weight evaluations on the reference side).
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_missing_evidence_matches_prn.
# CEP:SECURITY: no untrusted input.
def problem_partially_observed():
    observations = hmm_observation_sequence()
    observed_symbols = [observations[step] for step in K_MISSING_OBSERVED_STEPS]
    initial = np.asarray(K_HMM_INITIAL, dtype=np.float64)
    transition = np.asarray(K_HMM_TRANSITION, dtype=np.float64)
    emission = np.asarray(K_HMM_EMISSION, dtype=np.float64)
    reference = reference_missing_marginals(
        initial,
        transition,
        emission,
        K_MISSING_OBSERVED_STEPS,
        observed_symbols,
        K_HMM_LENGTH,
    )
    unary_tables, pair_tables = hmm_evidence_tables(
        initial,
        transition,
        emission,
        K_MISSING_OBSERVED_STEPS,
        observed_symbols,
        K_HMM_LENGTH,
    )
    graph = hmm_chain_graph(unary_tables, pair_tables, K_HMM_LENGTH, K_HMM_STATE_COUNT)
    prn = query_marginals(graph)
    worst_error, worst_kl, worst_tv = worst_row_metrics(reference, prn)
    detail = (
        f"observed steps {list(K_MISSING_OBSERVED_STEPS)} of {K_HMM_LENGTH}; "
        f"missing emissions marginalized"
    )
    rows = [
        outcome(
            "partially_observed_sequence/marginal_error",
            worst_error,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "partially_observed_sequence/kl",
            worst_kl,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "partially_observed_sequence/tv",
            worst_tv,
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
    ]
    return "partially_observed_sequence", rows


# CEP:ID: CS-220
# CEP:WHAT: The hmm_predictive_nll_and_brier problem: the one-step-ahead predictive symbol row from the chain machinery and from the independent NumPy filter, both scored with the section 44 prediction kernels (NLL, Brier, CRPS) against the declared next symbol, reported as the three score-difference rows with the NLL value in the detail.
# CEP:WHY: Design.md section 44 places NLL, Brier, and CRPS in the prediction dimension, distinct from the inference metrics; the rows verify the two computations of the predictive distribution agree (differences near zero) while the detail line carries the actual NLL, never a combined score.
# CEP:STATUS: complete
# CEP:FAILURE: a breached tolerance marks the row failed and the gate exits non-zero; a zero predicted probability at the next symbol would make the NLL inf (reported, never clipped).
# CEP:ASSUMES: the shared HMM fixture, the declared deterministic observation prefix, and its in-range next symbol.
# CEP:COST: two chain sweeps plus one filter sweep; the scoring kernels are constant-time reductions.
# CEP:EVIDENCE: tests/test_temporal_suite.py::test_predictive_distributions_match.
# CEP:SECURITY: no untrusted input.
def problem_predictive_scores():
    initial = np.asarray(K_HMM_INITIAL, dtype=np.float64)
    transition = np.asarray(K_HMM_TRANSITION, dtype=np.float64)
    emission = np.asarray(K_HMM_EMISSION, dtype=np.float64)
    reference_predictive = reference_filter_predictive(
        initial, transition, emission, K_PREDICTIVE_SEQUENCE
    )
    prn_predictive = prn_filter_predictive(
        initial, transition, emission, K_PREDICTIVE_SEQUENCE
    )
    prn_row = jnp.asarray([prn_predictive], dtype=jnp.float32)
    reference_row = jnp.asarray([reference_predictive], dtype=jnp.float32)
    outcomes = jnp.asarray([K_PREDICTIVE_NEXT_SYMBOL], dtype=jnp.int32)
    support = jnp.asarray(K_PREDICTIVE_SUPPORT, dtype=jnp.float32)
    prn_nll = float(negative_log_likelihood(prn_row, outcomes))
    reference_nll = float(negative_log_likelihood(reference_row, outcomes))
    prn_brier = float(brier_score(prn_row, outcomes))
    reference_brier = float(brier_score(reference_row, outcomes))
    prn_crps = float(crps_discrete(prn_row, support, outcomes))
    reference_crps = float(crps_discrete(reference_row, support, outcomes))
    detail = (
        f"one-step-ahead predictive after {K_PREDICTIVE_STEPS} observed symbols; "
        f"nll={prn_nll:.6g} next_symbol={K_PREDICTIVE_NEXT_SYMBOL}"
    )
    rows = [
        outcome(
            "hmm_predictive_nll_and_brier/nll_difference",
            abs(prn_nll - reference_nll),
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "hmm_predictive_nll_and_brier/brier_difference",
            abs(prn_brier - reference_brier),
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
        outcome(
            "hmm_predictive_nll_and_brier/crps_difference",
            abs(prn_crps - reference_crps),
            K_TEMPORAL_TOLERANCE,
            detail,
        ),
    ]
    return "hmm_predictive_nll_and_brier", rows


# CEP:ID: CS-221
# CEP:WHAT: Runs the full PRN-Temporal gate: prints the per-problem metric rows with tolerances and PASS/FAIL markers plus one detail line each, prints the summary counts table, and returns the number of breached rows as the gate verdict.
# CEP:WHY: Design.md section 44 requires per-problem reporting with no combined score (the summary aggregates counts only), and the gate contract exits non-zero exactly when a declared tolerance is breached.
# CEP:STATUS: complete
# CEP:FAILURE: returns the count of failed rows; the caller exits non-zero on a positive count.
# CEP:ASSUMES: the five problem builders of this module.
# CEP:COST: the sum of the five problem costs (seconds overall).
# CEP:EVIDENCE: the recorded gate run of this file.
# CEP:SECURITY: no untrusted input.
def run_temporal_suite():
    failed_rows = 0
    summaries = []
    print("[PRN-Temporal]")
    for problem in (
        problem_hmm_smoothing,
        problem_dbn_two_slice,
        problem_switching_observation,
        problem_partially_observed,
        problem_predictive_scores,
    ):
        name, rows = problem()
        for row in rows:
            marker = "PASS" if row.passed else "FAIL"
            print(
                f"  {row.problem}: metric={row.metric:.6g} "
                f"tolerance={row.tolerance:.6g} {marker}"
            )
            print(f"    {row.detail}")
        summaries.append((name, rows))
        failed_rows = failed_rows + len([row for row in rows if not row.passed])
    print("[PRN-Temporal summary]")
    for name, rows in summaries:
        print_summary(name, rows)
    return failed_rows


# CEP:WHAT: Prints the per-problem summary line: metric count, passed count, and failed count.
# CEP:WHY: Design.md section 44 requires the summary to stay per-problem and to aggregate counts only, never a combined score over metrics.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: rows carry their pass flag.
# CEP:COST: constant per problem.
# CEP:EVIDENCE: this suite's printed report.
# CEP:SECURITY: no untrusted input.
def print_summary(name, rows):
    passed_count = len([row for row in rows if row.passed])
    failed_count = len(rows) - passed_count
    print(
        f"  {name}: metrics={len(rows)} passed={passed_count} "
        f"failed={failed_count}"
    )


if __name__ == "__main__":
    exit_code = run_temporal_suite()
    if exit_code > 0:
        print(f"TEMPORAL GATE FAILED: {exit_code} breached rows")
        sys.exit(1)
    print("temporal gate passed: all declared tolerances held")
