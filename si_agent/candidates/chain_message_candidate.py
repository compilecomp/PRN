# CEP:FILE: si_agent/candidates/chain_message_candidate.py
# CEP:WHAT: The candidate artifact of the second, goal-directed PRN-SI improvement cycle (si-cycle-002, campaign PRN-SI-GOAL-002): the preserved baseline snapshot of the chain message kernels of prn_core/inference/message_passing.py (the broadcast-multiply-and-axis-sum pairwise kernel and the unnormalized two-pass chain_marginals and chain_partition_from_messages), the candidate implementation (per-step message normalization whose dropped scales are legitimate by the message scale invariance the Lean headMarginalScaleInvariant theorem of formal/PrnCore/Inference/BeliefPropagation.lean states, computed with the matvec pairwise kernel m_parent @ psi), the candidate log-partition kernel (the sum of the per-step log scales of the normalized forward sweep), the differential battery (exact-rational exhaustive chains to length four, seeded moderate chains, and underflow-inducing extreme chains with an independent float64 normalized-sweep reference), the deterministic timing comparison of the two implementations, and the idempotent anchored promotion mechanics to the authoritative inference module.
# CEP:WHY: design.md sections 79.5 and 84.7 require the goal-directed second cycle to run under the declared campaign goal PRN-SI-GOAL-002 (maximum speed and thinking accuracy) with an agent-identified limitation of both goal components in one kernel: the unnormalized sweep's underflow is the thinking-accuracy failure (on a float32 chain of length 240 with unary [0.5, 0.5] and pair [[0.45, 0.55], [0.55, 0.45]], every unnormalized forward message underflows to exact zeros, so chain_marginals returns NaN for all 240 variables), and the broadcast-multiply-and-axis-sum message form is the speed cost (it materializes a d-by-d intermediate per kernel the matvec avoids; the recorded gate evidence is the 1.42 to 1.55 whole-sweep median ratios); this module holds the candidate, the evidence generators, and the promotion mechanics so the goal runner only orchestrates.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: the differential battery counts any marginal or partition comparison failure into its mismatch counters (zero required for the candidate to survive) and counts the baseline's NaN variables on the extreme set as the recorded limitation evidence while reporting the candidate's maximum absolute error against the float64 reference (below the declared tolerance); timing_comparison returns medians over the declared repetitions and asserts nothing itself; apply_promotion raises ValueError when any anchored old text is absent or not unique, so a drifted module fails loudly instead of being silently mispatched, and returns without writing when the promotion is already applied; already_applied detects the promoted pairwise line together with the chain_log_partition definition so promotion is idempotent.
# CEP:ASSUMES: the authoritative module prn_core/inference/message_passing.py carries the pre-cycle pairwise_message, chain_marginals, and chain_partition_from_messages blocks with the exact texts this module anchors on; the baseline snapshots below are the verbatim pre-cycle semantics; the battery's declared domain has positive potentials, so every normalization sum is strictly positive and no division by zero occurs on it; the pairwise kernel's matvec orientation is m_parent @ psi (mathematically identical to the broadcast-multiply-and-axis-sum form within the battery's tolerance; the recorded evidence is the 1.42 to 1.55 whole-sweep median ratios), because the sum-product update m_child(b) = sum_a psi(a, b) m_parent(a) contracts the parent axis, which is the row-vector-times-matrix product.
# CEP:COST: the exhaustive battery is constant (dozens of exact-rational chains with a Fraction reference exponential in the chain length only to the declared maximum of four); the moderate battery is the declared case count times one baseline and one candidate sweep; the extreme battery is two long chains; timing is the declared repetitions per declared chain size.
# CEP:EVIDENCE: the goal runner of the second cycle runs the battery and records its counts; the exp04 gate (experiments/exp04_self_improvement_goal.py) is the CI consumer of the cycle.
# CEP:SECURITY: no untrusted input; the promotion writes only the repository's own module through exact anchors.

"""The chain-message candidate of the second, goal-directed self-improvement cycle."""

import math
import time
from fractions import Fraction
from itertools import product

import jax.numpy as jnp
import numpy as np

# The exhaustive battery's largest enumerated chain length: every chain shape up
# to this length is enumerated with exact-rational tables.
K_EXHAUSTIVE_MAX_CHAIN: int = 4

# The exhaustive battery's smallest and largest enumerated domain sizes.
K_EXHAUSTIVE_MIN_DOMAIN: int = 2
K_EXHAUSTIVE_MAX_DOMAIN: int = 3

# The exact-rational denominator of every exhaustive table entry: eighths.
K_EXHAUSTIVE_DENOMINATOR: int = 8

# The exhaustive battery's eighths numerators: positive, so every table entry
# is strictly positive and every normalization sum is strictly positive.
K_EXHAUSTIVE_NUMERATORS: tuple = (1, 2, 3, 4, 5, 6, 7)

# The exhaustive battery's cycling case count per chain shape: with the plain
# cycling offset scheme, these cases sweep every table entry of every shape
# through all seven eighths numerators.
K_EXHAUSTIVE_CASES_PER_SHAPE: int = 7

# The moderate battery's domain sizes and chain-length bounds.
K_MODERATE_DOMAINS: tuple = (2, 3, 5)
K_MODERATE_MIN_LENGTH: int = 3
K_MODERATE_MAX_LENGTH: int = 24

# The moderate battery's positive potential bounds.
K_MODERATE_UNIF_LO: float = 0.2
K_MODERATE_UNIF_HI: float = 0.8

# The extreme battery's symmetric chain: the recorded underflow witness (every
# baseline marginal NaN, every candidate marginal the exact [one half, one
# half]).
K_EXTREME_SYMMETRIC_LENGTH: int = 240
K_EXTREME_SYMMETRIC_DOMAIN: int = 2
K_EXTREME_SYMMETRIC_UNARY: float = 0.5
K_EXTREME_SYMMETRIC_PAIR_SAME: float = 0.45
K_EXTREME_SYMMETRIC_PAIR_CROSS: float = 0.55

# The extreme battery's seeded chain: small potentials that underflow the
# unnormalized sweep well inside float32 range.
K_EXTREME_SEEDED_LENGTH: int = 120
K_EXTREME_SEEDED_DOMAIN: int = 2
K_EXTREME_UNIF_LO: float = 0.05
K_EXTREME_UNIF_HI: float = 0.35

# The comparison tolerances: the exhaustive exact-rational tolerance, the
# moderate baseline-to-candidate marginal tolerance, the moderate partition
# relative tolerance, and the extreme reference tolerance.
K_EXACT_TOLERANCE: float = 1e-6
K_MARGINAL_TOLERANCE: float = 1e-5
K_PARTITION_TOLERANCE: float = 1e-4
K_EXTREME_TOLERANCE: float = 1e-5

# The seed of the battery's chain generation (moderate chains first, then the
# seeded extreme chain, drawn sequentially from one instance so the classes
# never alias).
K_RANDOM_SEED: int = 20261219

# The seed of the timing chains (independent of the battery seed so battery
# cases and timing cases never alias).
K_TIMING_SEED: int = 20261220

# The timing comparison's chain grid (domain, chain length) and repetitions.
K_TIMING_SIZES: tuple = ((2, 64), (4, 64), (8, 32), (16, 16))
K_TIMING_REPETITIONS: int = 15

# The timing comparison's warm-up calls per implementation and the
# milliseconds-per-second scale of the reported medians.
K_TIMING_WARMUP_CALLS: int = 1
K_MS_PER_SECOND: float = 1000.0

# The timing chains' positive potential bounds.
K_TIMING_UNIF_LO: float = 0.2
K_TIMING_UNIF_HI: float = 0.8

# The median index divisor of the timing medians (the middle repetition).
K_MEDIAN_INDEX_DIVISOR: int = 2

# The baseline snapshot's pairwise parent axis (the axis the snapshot's
# broadcast-multiply-and-axis-sum contracts).
K_BASELINE_PARENT_AXIS: int = 0

# The promoted pairwise kernel line: the matvec body the promotion writes into
# the authoritative module, used by already_applied as one of the two markers.
K_PROMOTED_PAIRWISE_LINE: str = (
    "return jnp.asarray(incoming_message) @ jnp.asarray(pair_table)"
)

# The promoted log-partition definition marker: the second marker of
# already_applied.
K_PROMOTED_PARTITION_MARKER: str = "def chain_log_partition"

# The excerpt length of the anchor-naming ValueError message of
# apply_promotion.
K_ANCHOR_EXCERPT_LENGTH: int = 60


# CEP:ID: CS-444
# CEP:WHAT: The pre-cycle authoritative pairwise kernel preserved verbatim: the broadcast-multiply-and-axis-sum form m_child(b) = sum_a psi(a, b) m_parent(a) of pairwise_message in prn_core/inference/message_passing.py, recorded as the differential battery's comparison reference.
# CEP:WHY: design.md section 84.1 and the cycle contract require the previous authoritative version to be preserved and the evaluation to be reproducible from the recorded state; the differential battery compares the candidate against this snapshot, and post-promotion runs keep a faithful baseline reference.
# CEP:STATUS: complete
# CEP:FAILURE: none; it is the recorded snapshot, underflow decay included (hiding the decay would falsify the battery).
# CEP:ASSUMES: identical semantics to the authoritative kernel at the cycle's start revision.
# CEP:COST: one broadcast multiply and one axis reduction per message step (the measured baseline kernel).
# CEP:EVIDENCE: the authoritative module's pre-promotion revision.
# CEP:SECURITY: no untrusted input.
def baseline_pairwise_message(pair_table, incoming_message):
    return jnp.sum(
        pair_table * incoming_message[:, jnp.newaxis], axis=K_BASELINE_PARENT_AXIS
    )


# CEP:WHAT: The pre-cycle authoritative forward sweep preserved verbatim: L_0 is the all-ones vector and L_{k+1} = the baseline pairwise kernel applied to u_k times L_k, unnormalized through the whole chain.
# CEP:WHY: the baseline chain_marginals snapshot must carry its own sweep copies rather than importing the authoritative module, whose promotion would silently change the baseline's behavior under test.
# CEP:STATUS: complete
# CEP:FAILURE: unnormalized messages decay toward float32 zero on long chains of small potentials (the recorded limitation's carrier).
# CEP:ASSUMES: chain-ordered tables; the snapshot mirrors the authoritative loop structure exactly.
# CEP:COST: one baseline kernel call per step (unrolled loop).
# CEP:EVIDENCE: the authoritative module's pre-promotion chain_forward_messages.
# CEP:SECURITY: no untrusted input.
def _baseline_forward_messages(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    messages = []
    incoming = jnp.ones_like(jnp.asarray(unary_tables[0]))
    for index in range(variable_count):
        messages.append(incoming)
        if index < variable_count - 1:
            absorbed = jnp.asarray(unary_tables[index]) * incoming
            incoming = baseline_pairwise_message(
                jnp.asarray(pair_tables[index]), absorbed
            )
    return messages


# CEP:WHAT: The pre-cycle authoritative backward sweep preserved verbatim: R_{n-1} is the all-ones vector and R_{k-1} = the baseline pairwise kernel applied to the transposed pair table and u_k times R_k, unnormalized through the whole chain.
# CEP:WHY: the baseline chain_marginals snapshot needs both sweeps as the authoritative module computes them, with the same moveaxis transpose of each pair table.
# CEP:STATUS: complete
# CEP:FAILURE: unnormalized messages decay toward float32 zero (the recorded limitation's carrier).
# CEP:ASSUMES: chain-ordered tables.
# CEP:COST: one baseline kernel call per step (unrolled loop).
# CEP:EVIDENCE: the authoritative module's pre-promotion chain_backward_messages.
# CEP:SECURITY: no untrusted input.
def _baseline_backward_messages(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    messages = [None] * variable_count
    incoming = jnp.ones_like(jnp.asarray(unary_tables[variable_count - 1]))
    for index in reversed(range(variable_count)):
        messages[index] = incoming
        if index > 0:
            absorbed = jnp.asarray(unary_tables[index]) * incoming
            incoming = baseline_pairwise_message(
                jnp.moveaxis(jnp.asarray(pair_tables[index - 1]), 0, 1), absorbed
            )
    return messages


# CEP:ID: CS-445
# CEP:WHAT: The pre-cycle authoritative chain marginal computation preserved verbatim: the two-pass unnormalized sweep (forward messages, backward messages), the per-variable numerator product of the unary table with the two messages, and the final normalization.
# CEP:WHY: design.md section 84.1 and the cycle contract require the previous authoritative version preserved; the differential battery compares the candidate against this snapshot, and the NaN marginals this snapshot yields on the extreme chains are the recorded thinking-accuracy limitation evidence.
# CEP:STATUS: complete
# CEP:FAILURE: NaN marginals on every variable whose numerator underflowed to exact zeros (the recorded limitation); the snapshot must not hide it.
# CEP:ASSUMES: identical semantics to the authoritative chain_marginals at the cycle's start revision.
# CEP:COST: two unnormalized sweeps and elementwise products (the measured baseline).
# CEP:EVIDENCE: the authoritative module's pre-promotion revision; the battery's baseline_nan_variables count.
# CEP:SECURITY: no untrusted input.
def baseline_chain_marginals(unary_tables, pair_tables):
    forward = _baseline_forward_messages(unary_tables, pair_tables)
    backward = _baseline_backward_messages(unary_tables, pair_tables)
    marginals = []
    for index, unary in enumerate(unary_tables):
        numerator = jnp.asarray(unary) * forward[index] * backward[index]
        marginals.append(numerator / jnp.sum(numerator))
    return marginals


# CEP:ID: CS-452
# CEP:WHAT: The pre-cycle authoritative partition computation preserved verbatim: the pure forward sweep of the baseline kernel, then the last-variable reduction Z = sum_b u_last(b) L_last(b) of chain_partition_from_messages.
# CEP:WHY: the battery's moderate partition comparisons need the recorded pre-cycle value; on underflow chains this snapshot underflows to exact zero (the partition half of the identified limitation, measured ad hoc at the cycle's identification), which the battery's recorded extreme datum is the marginal NaN count for, so the zero partition is design motivation rather than a recorded battery number.
# CEP:STATUS: complete
# CEP:FAILURE: exact zero or NaN on chains whose pure messages underflow (the recorded limitation's partition form).
# CEP:ASSUMES: identical semantics to the authoritative chain_partition_from_messages composed with the pure forward sweep at the cycle's start revision.
# CEP:COST: one unnormalized forward sweep plus one reduction.
# CEP:EVIDENCE: the authoritative module's pre-promotion revision.
# CEP:SECURITY: no untrusted input.
def baseline_chain_partition(unary_tables, pair_tables):
    messages = _baseline_forward_messages(unary_tables, pair_tables)
    last_index = len(unary_tables) - 1
    return jnp.sum(jnp.asarray(unary_tables[last_index]) * messages[last_index])


# CEP:WHAT: The candidate's matvec pairwise kernel: the sum-product update m_child(b) = sum_a psi(a, b) m_parent(a) computed as the row-vector-times-matrix product m_parent @ psi, mathematically identical to the baseline's broadcast-multiply-and-axis-sum within the battery's tolerance and avoiding its d-by-d broadcast intermediate (the recorded sweep-level evidence is the 1.42 to 1.55 median ratios).
# CEP:WHY: the update contracts the parent axis (rows of the canonical parent-by-child table), so the matrix-vector product with the message on the left is the exact matvec form; the orientation matters on asymmetric tables (the transposed product computes the opposite-direction message), and the battery's exact-rational and moderate comparisons verify the orientation element-by-element.
# CEP:STATUS: complete
# CEP:FAILURE: none beyond the declared float32 arithmetic; identical values to the baseline kernel up to summation order.
# CEP:ASSUMES: pair_table axes are (parent domain, child domain), exactly as the authoritative module documents.
# CEP:COST: one matrix-vector product.
# CEP:EVIDENCE: the exhaustive battery's exact-rational marginal and partition comparisons through this kernel.
# CEP:SECURITY: no untrusted input.
def _matvec_pairwise_message(pair_table, incoming_message):
    return jnp.asarray(incoming_message) @ jnp.asarray(pair_table)


# CEP:WHAT: The candidate's normalized forward sweep: the running message starts at the all-ones vector, every step absorbs the unary table, applies the matvec kernel, and rescales the outgoing message to unit sum, and the sweep returns the per-variable normalized forward messages.
# CEP:WHY: the per-step rescaling is the thinking-accuracy fix of the cycle: message scale invariance (the Lean headMarginalScaleInvariant theorem) guarantees the rescaled sweep computes the identical normalized marginals while the running message stays at order one, so positive-potential chains whose unnormalized messages decay below the float32 range (NaN marginals in the baseline) still yield finite exact marginals.
# CEP:STATUS: complete
# CEP:FAILURE: a zero message sum divides zero by zero into NaNs; the declared battery domain has positive potentials, which keeps every message sum strictly positive.
# CEP:ASSUMES: chain-ordered unary and pairwise tables with positive entries.
# CEP:COST: one matrix-vector product, one reduction, and one divide per step (unrolled loop).
# CEP:EVIDENCE: the battery's exhaustive and moderate marginal comparisons; the extreme chains' finite marginals.
# CEP:SECURITY: no untrusted input.
def _candidate_normalized_forward_messages(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    messages = []
    message = jnp.ones_like(jnp.asarray(unary_tables[0]))
    for index in range(variable_count):
        messages.append(message)
        if index < variable_count - 1:
            absorbed = jnp.asarray(unary_tables[index]) * message
            outgoing = _matvec_pairwise_message(pair_tables[index], absorbed)
            message = outgoing / jnp.sum(outgoing)
    return messages


# CEP:WHAT: The candidate's normalized backward sweep: the reversed chain's forward sweep (unary tables reversed, pair tables transposed by moveaxis), with the returned message list re-reversed to the chain order.
# CEP:WHY: the backward messages of a chain are exactly the forward messages of the reversed chain with transposed pair tables, so one normalized sweep implementation serves both directions and the matvec kernel applies unchanged; the re-reversal restores the per-variable message order the marginal numerator needs.
# CEP:STATUS: complete
# CEP:FAILURE: a zero message sum divides zero by zero into NaNs; positive potentials keep every sum strictly positive.
# CEP:ASSUMES: chain-ordered unary and pairwise tables with positive entries.
# CEP:COST: one reversed normalized forward sweep (the transpose views are free).
# CEP:EVIDENCE: the battery's exhaustive and moderate marginal comparisons; the extreme chains' finite marginals.
# CEP:SECURITY: no untrusted input.
def _candidate_normalized_backward_messages(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    reversed_pairs = [
        jnp.moveaxis(jnp.asarray(pair_tables[index]), 0, 1)
        for index in reversed(range(variable_count - 1))
    ]
    reversed_messages = _candidate_normalized_forward_messages(
        list(reversed(unary_tables)), reversed_pairs
    )
    return list(reversed(reversed_messages))


# CEP:ID: CS-446
# CEP:WHAT: The candidate implementation: exact per-variable marginals of a chain from the product of the unary table with the normalized forward message and the normalized backward message, normalized; both sweeps rescale every outgoing message to unit sum and use the matvec pairwise kernel everywhere.
# CEP:WHY: the identified limitation is the unnormalized sweep's underflow (NaN marginals on all 240 variables of the recorded witness chain) plus the broadcast-multiply-and-axis-sum kernel's cost; the normalized sweeps fix the accuracy component (by the message scale invariance the Lean headMarginalScaleInvariant theorem states, the marginals are unchanged), and the matvec kernel improves the speed component, which the differential battery and the timing comparison measure.
# CEP:STATUS: complete
# CEP:FAILURE: a zero-mass chain still yields NaN denominators by the caller contract; on the declared positive-potential domain the candidate stays finite where the baseline yields NaN.
# CEP:ASSUMES: chain-shaped unary and pairwise tables with positive entries on the declared battery domain.
# CEP:COST: two normalized sweeps (one matvec, one reduction, one divide per step) plus the per-variable numerator products.
# CEP:EVIDENCE: the differential battery of this module (exact-rational exhaustive chains, seeded moderate chains, underflow-inducing extreme chains with the float64 reference).
# CEP:SECURITY: no untrusted input.
def candidate_chain_marginals(unary_tables, pair_tables):
    forward = _candidate_normalized_forward_messages(unary_tables, pair_tables)
    backward = _candidate_normalized_backward_messages(unary_tables, pair_tables)
    marginals = []
    for index, unary in enumerate(unary_tables):
        numerator = jnp.asarray(unary) * forward[index] * backward[index]
        marginals.append(numerator / jnp.sum(numerator))
    return marginals


# CEP:ID: CS-447
# CEP:WHAT: The candidate's log partition: the sum of the per-step log scales of the normalized forward sweep plus the log of the last variable's total (its unary table times its normalized forward message), returned as the float32 log Z.
# CEP:WHY: the partition is the product of every dropped per-step scale with the last variable's total; accumulating the scales as a sum of logarithms keeps the value representable on chains whose direct product underflows float32 to exact zero (the baseline partition's recorded failure), and the exponential of the log Z recovers the partition wherever it is representable.
# CEP:STATUS: complete
# CEP:FAILURE: a zero or negative scale or total is undefined in the logarithm; positive potentials keep every scale and total strictly positive on the declared domain.
# CEP:ASSUMES: chain-ordered unary and pairwise tables with positive entries.
# CEP:COST: one normalized forward sweep with one logarithm per step and one final logarithm.
# CEP:EVIDENCE: the battery's exact-rational partition comparisons; the moderate baseline partition comparisons.
# CEP:SECURITY: no untrusted input.
def candidate_chain_log_partition(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    message = jnp.ones_like(jnp.asarray(unary_tables[0]))
    log_scale_sum = jnp.asarray(0.0)
    for index in range(variable_count - 1):
        absorbed = jnp.asarray(unary_tables[index]) * message
        outgoing = _matvec_pairwise_message(pair_tables[index], absorbed)
        scale = jnp.sum(outgoing)
        message = outgoing / scale
        log_scale_sum = log_scale_sum + jnp.log(scale)
    total = jnp.sum(jnp.asarray(unary_tables[variable_count - 1]) * message)
    return log_scale_sum + jnp.log(total)


# CEP:WHAT: The exact-rational eighths entry of the exhaustive battery: the numerator at the cycling index over the seven positive numerators, divided by the declared denominator.
# CEP:WHY: exact rational tables make the Fraction reference marginal and partition exact, so the comparison against the float32 implementations has a ground truth independent of jax; positivity keeps every normalization sum strictly positive.
# CEP:STATUS: complete
# CEP:FAILURE: none; the numerators are positive by declaration.
# CEP:ASSUMES: the cycling index is a nonnegative int.
# CEP:COST: constant.
# CEP:EVIDENCE: the exhaustive battery's case tables.
# CEP:SECURITY: no untrusted input.
def _eighths_fraction(cycle_index):
    numerator = K_EXHAUSTIVE_NUMERATORS[
        cycle_index % len(K_EXHAUSTIVE_NUMERATORS)
    ]
    return Fraction(numerator, K_EXHAUSTIVE_DENOMINATOR)


# CEP:WHAT: Builds one exhaustive battery chain as exact-rational eighths tables: every unary entry cycles with the position offset variable-times-domain-plus-value and every pair entry with the pair position and both axes, so across the declared cycling cases every entry of every shape sweeps all seven numerators.
# CEP:WHY: the exhaustive battery needs deterministic exact tables whose values are representable exactly in float32 (eighths are), so the Fraction reference and the float32 sweeps agree up to rounding alone.
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure table builder.
# CEP:ASSUMES: positive domain and chain length.
# CEP:COST: linear in the table entry count.
# CEP:EVIDENCE: the exhaustive battery's case count and comparisons.
# CEP:SECURITY: no untrusted input.
def _exact_chain_tables(chain_length, domain, case_index):
    unary_tables = [
        [
            _eighths_fraction(case_index + variable * domain + value)
            for value in range(domain)
        ]
        for variable in range(chain_length)
    ]
    pair_tables = [
        [
            [
                _eighths_fraction(
                    case_index
                    + pair_index * domain * domain
                    + row * domain
                    + column
                )
                for column in range(domain)
            ]
            for row in range(domain)
        ]
        for pair_index in range(chain_length - 1)
    ]
    return unary_tables, pair_tables


# CEP:WHAT: Converts exact-rational chain tables to float32 jax arrays.
# CEP:WHY: the battery runs the baseline and candidate on float32 arrays exactly as the authoritative module's callers pass them, while the Fraction reference consumes the exact tables.
# CEP:STATUS: complete
# CEP:FAILURE: none; eighths convert exactly to float32.
# CEP:ASSUMES: the tables hold Fraction entries.
# CEP:COST: linear in the entry count.
# CEP:EVIDENCE: the exhaustive battery's comparisons.
# CEP:SECURITY: no untrusted input.
def _exact_tables_to_arrays(unary_tables, pair_tables):
    unary_arrays = [
        jnp.asarray([float(entry) for entry in row], dtype=jnp.float32)
        for row in unary_tables
    ]
    pair_arrays = [
        jnp.asarray(
            [[float(entry) for entry in row] for row in table], dtype=jnp.float32
        )
        for table in pair_tables
    ]
    return unary_arrays, pair_arrays


# CEP:WHAT: The exact chain reference by hand-rolled Fraction sum-product: enumerates every assignment of the chain, accumulates the partition and the per-variable per-value weight sums in exact rational arithmetic, and returns the normalized exact marginals and the exact partition.
# CEP:WHY: the exhaustive battery's ground truth must be independent of jax and of both implementations, so the reference enumerates the joint directly in fractions.Fraction arithmetic with no shared code path.
# CEP:STATUS: complete
# CEP:FAILURE: none on the declared domain (positive tables keep the partition strictly positive).
# CEP:ASSUMES: chain-ordered Fraction tables.
# CEP:COST: exponential in the chain length (domain to the chain length assignments), invoked only to the declared exhaustive maximum.
# CEP:EVIDENCE: the exhaustive battery's exact comparisons.
# CEP:SECURITY: no untrusted input.
def _exact_chain_reference(unary_tables, pair_tables):
    chain_length = len(unary_tables)
    domain = len(unary_tables[0])
    marginals = [[Fraction(0) for _ in range(domain)] for _ in range(chain_length)]
    partition = Fraction(0)
    for assignment in product(range(domain), repeat=chain_length):
        weight = Fraction(1)
        for variable, value in enumerate(assignment):
            weight = weight * unary_tables[variable][value]
            if variable > 0:
                weight = weight * pair_tables[variable - 1][
                    assignment[variable - 1]
                ][value]
        partition = partition + weight
        for variable, value in enumerate(assignment):
            marginals[variable][value] = marginals[variable][value] + weight
    normalized = [
        [entry / partition for entry in row] for row in marginals
    ]
    return normalized, partition


# CEP:WHAT: Builds one seeded random chain of positive float32 tables from the given generator and bounds.
# CEP:WHY: the moderate battery and the timing comparison need deterministic chains larger than the enumerable sizes, with positive potentials so every normalization sum is strictly positive.
# CEP:STATUS: complete
# CEP:FAILURE: none; the output is positive by construction.
# CEP:ASSUMES: the caller supplies a seeded np.random.RandomState and positive bounds.
# CEP:COST: linear in the table entry count.
# CEP:EVIDENCE: the moderate battery's case count and the timing medians.
# CEP:SECURITY: no untrusted input; fixed seeds.
def _seeded_chain_tables(generator, chain_length, domain, low, high):
    unary_tables = [
        jnp.asarray(generator.uniform(low, high, domain), dtype=jnp.float32)
        for _ in range(chain_length)
    ]
    pair_tables = [
        jnp.asarray(
            generator.uniform(low, high, (domain, domain)), dtype=jnp.float32
        )
        for _ in range(chain_length - 1)
    ]
    return unary_tables, pair_tables


# CEP:WHAT: Builds the recorded underflow witness chain: the symmetric length-240 binary chain with unary [one half, one half] and pair [[0.45, 0.55], [0.55, 0.45]] whose unnormalized messages decay below float32 range (0.55 to the power 240 is about 4.9e-63, far below the 1.18e-38 minimum normal).
# CEP:WHY: this is the agent-identified limitation's witness from the live measurement: the baseline returns NaN marginals for all 240 variables while the candidate returns the exact [one half, one half] marginals everywhere.
# CEP:STATUS: complete
# CEP:FAILURE: none; a fixed table builder.
# CEP:ASSUMES: the declared symmetric constants.
# CEP:COST: linear in the chain length.
# CEP:EVIDENCE: the battery's baseline_nan_variables count and the candidate's zero error against the float64 reference on this chain.
# CEP:SECURITY: no untrusted input.
def _extreme_symmetric_chain():
    domain = K_EXTREME_SYMMETRIC_DOMAIN
    unary_row = [K_EXTREME_SYMMETRIC_UNARY for _ in range(domain)]
    unary_tables = [
        jnp.asarray(unary_row, dtype=jnp.float32)
        for _ in range(K_EXTREME_SYMMETRIC_LENGTH)
    ]
    pair_rows = [
        [
            (
                K_EXTREME_SYMMETRIC_PAIR_CROSS
                if row != column
                else K_EXTREME_SYMMETRIC_PAIR_SAME
            )
            for column in range(domain)
        ]
        for row in range(domain)
    ]
    pair_table = jnp.asarray(pair_rows, dtype=jnp.float32)
    pair_tables = [pair_table for _ in range(K_EXTREME_SYMMETRIC_LENGTH - 1)]
    return unary_tables, pair_tables


# CEP:WHAT: The independent float64 reference marginals: pure numpy normalized sweeps with the forward and backward loops written directly (no chain reversal, no jax), every step rescaled to unit sum.
# CEP:WHY: the extreme chains are too long for exact enumeration, so the reference is a float64 normalized-sweep implementation independent of both the jax baseline and the jax candidate; float64 range and epsilon keep its own error far below the declared extreme tolerance.
# CEP:STATUS: complete
# CEP:FAILURE: a zero message sum divides zero by zero into NaNs; positive potentials keep every sum strictly positive.
# CEP:ASSUMES: chain-ordered tables with positive entries.
# CEP:COST: two float64 sweeps.
# CEP:EVIDENCE: the battery's candidate_max_abs_error_extreme measurement.
# CEP:SECURITY: no untrusted input.
def _float64_reference_marginals(unary_tables, pair_tables):
    chain_length = len(unary_tables)
    domain = len(np.asarray(unary_tables[0]))
    unary64 = [np.asarray(table, dtype=np.float64) for table in unary_tables]
    pair64 = [np.asarray(table, dtype=np.float64) for table in pair_tables]
    forward = np.ones(domain, dtype=np.float64)
    forward_messages = [None] * chain_length
    for index in range(chain_length):
        forward_messages[index] = forward
        if index < chain_length - 1:
            outgoing = (unary64[index] * forward) @ pair64[index]
            forward = outgoing / np.sum(outgoing)
    backward = np.ones(domain, dtype=np.float64)
    backward_messages = [None] * chain_length
    for index in reversed(range(chain_length)):
        backward_messages[index] = backward
        if index > 0:
            outgoing = (unary64[index] * backward) @ np.transpose(
                pair64[index - 1]
            )
            backward = outgoing / np.sum(outgoing)
    marginals = []
    for index in range(chain_length):
        numerator = unary64[index] * forward_messages[index] * backward_messages[
            index
        ]
        marginals.append(numerator / np.sum(numerator))
    return marginals


# CEP:WHAT: Counts the variables whose marginal holds any NaN entry.
# CEP:WHY: the extreme battery records the baseline's underflow limitation as a count (the evidence number), not an anecdote.
# CEP:STATUS: complete
# CEP:FAILURE: none; a counter.
# CEP:ASSUMES: the marginals are array-like.
# CEP:COST: linear in the variable count.
# CEP:EVIDENCE: the battery's baseline_nan_variables output.
# CEP:SECURITY: no untrusted input.
def _nan_variable_count(marginals):
    count = 0
    for marginal in marginals:
        if bool(np.any(np.isnan(np.asarray(marginal)))):
            count += 1
    return count


# CEP:WHAT: The maximum absolute elementwise error between two marginal lists, returning infinity if any difference entry is non-finite so a NaN can never be swallowed by a comparison.
# CEP:WHY: the battery's comparisons must fail loudly on any NaN divergence instead of letting max swallow it (a hidden NaN would falsify the accuracy claim the cycle makes).
# CEP:STATUS: complete
# CEP:FAILURE: returns infinity on any non-finite difference entry.
# CEP:ASSUMES: pairwise-aligned marginal lists.
# CEP:COST: linear in the total entry count.
# CEP:EVIDENCE: the battery's mismatch counters and the extreme error output.
# CEP:SECURITY: no untrusted input.
def _max_abs_marginal_error(marginals_a, marginals_b):
    worst = 0.0
    for left, right in zip(marginals_a, marginals_b):
        difference = np.abs(np.asarray(left) - np.asarray(right))
        if not bool(np.all(np.isfinite(difference))):
            return math.inf
        worst = max(worst, float(np.max(difference)))
    return worst


# CEP:WHAT: The moderate partition comparison verdict: True when the baseline partition and the candidate exponential-logZ partition disagree beyond the declared relative tolerance, when either is non-finite, or when either is non-positive (a non-finite baseline partition on the moderate domain is itself a failure the battery must record).
# CEP:WHY: the moderate battery compares the baseline partition against the candidate exp(logZ) within the declared relative tolerance wherever both are finite, and a silent skip on a degenerate value would hide a divergence.
# CEP:STATUS: complete
# CEP:FAILURE: returns True (a mismatch) on any non-finite or non-positive value or a beyond-tolerance relative difference.
# CEP:ASSUMES: both partitions are float scalars.
# CEP:COST: constant.
# CEP:EVIDENCE: the battery's partition_mismatches counter.
# CEP:SECURITY: no untrusted input.
def _partition_mismatch(baseline_partition, candidate_partition):
    if not math.isfinite(baseline_partition) or baseline_partition <= 0.0:
        return True
    if not math.isfinite(candidate_partition) or candidate_partition <= 0.0:
        return True
    relative = abs(baseline_partition - candidate_partition) / baseline_partition
    return relative > K_PARTITION_TOLERANCE


# CEP:ID: CS-448
# CEP:WHAT: The differential battery of the goal-directed cycle: the exhaustive set (every chain shape to the declared maximum with exact-rational eighths tables whose Fraction reference is computed independently of jax, comparing the candidate marginals and exp(logZ) and the baseline marginals and partition against the exact reference within the declared exact tolerance), the moderate set (seeded positive chains over the declared domains and lengths, comparing baseline against candidate marginals within the declared marginal tolerance and the baseline partition against the candidate exp(logZ) within the declared relative tolerance), and the extreme set (the symmetric underflow witness chain and the seeded small-potential chain, counting the baseline's NaN variables and comparing the candidate against the independent float64 reference within the declared extreme tolerance); returns the case counts, the mismatch counters, the baseline NaN variable count, and the candidate's maximum absolute error on the extreme set.
# CEP:WHY: design.md sections 84.3 and 84.7 require differential testing as the independent empirical battery of the goal-directed cycle; the exhaustive portion over exact-rational tables is the bounded equivalence proof of the normalized sweep against exact ground truth, the moderate portion establishes baseline equivalence on the finite domain, and the extreme portion records the limitation evidence (the baseline's NaN count) together with the candidate's accuracy against an independent float64 reference.
# CEP:STATUS: complete
# CEP:FAILURE: any comparison beyond tolerance increments the mismatch counters, which the runner turns into a rejected candidate; the baseline's NaN variables on the extreme set are the recorded evidence class, not a mismatch; the keyword parameters reduce the case counts only, never the comparison rules or tolerances.
# CEP:ASSUMES: the declared domain has positive potentials (every normalization sum strictly positive); the exhaustive maximum keeps the Fraction reference's exponential cost trivial.
# CEP:COST: constant for the exhaustive part (dozens of exact chains); the declared case count times one baseline and one candidate sweep for the moderate part; two long chains for the extreme part.
# CEP:EVIDENCE: the returned counts recorded in the cycle record by the goal runner.
# CEP:SECURITY: no untrusted input; fixed seeds.
def differential_battery(
    exhaustive_max_chain: int = K_EXHAUSTIVE_MAX_CHAIN,
    moderate_max_length: int = K_MODERATE_MAX_LENGTH,
) -> dict:
    exhaustive_cases = 0
    moderate_cases = 0
    marginal_mismatches = 0
    partition_mismatches = 0
    for chain_length in range(1, exhaustive_max_chain + 1):
        for domain in range(K_EXHAUSTIVE_MIN_DOMAIN, K_EXHAUSTIVE_MAX_DOMAIN + 1):
            for case_index in range(K_EXHAUSTIVE_CASES_PER_SHAPE):
                unary_tables, pair_tables = _exact_chain_tables(
                    chain_length, domain, case_index
                )
                exact_marginals, exact_partition = _exact_chain_reference(
                    unary_tables, pair_tables
                )
                exact_floats = [
                    [float(entry) for entry in row] for row in exact_marginals
                ]
                unary_arrays, pair_arrays = _exact_tables_to_arrays(
                    unary_tables, pair_tables
                )
                exhaustive_cases += 1
                candidate_marginals = candidate_chain_marginals(
                    unary_arrays, pair_arrays
                )
                if (
                    _max_abs_marginal_error(candidate_marginals, exact_floats)
                    > K_EXACT_TOLERANCE
                ):
                    marginal_mismatches += 1
                candidate_log_partition = float(
                    candidate_chain_log_partition(unary_arrays, pair_arrays)
                )
                if not math.isfinite(candidate_log_partition) or (
                    abs(math.exp(candidate_log_partition) - float(exact_partition))
                    > K_EXACT_TOLERANCE
                ):
                    partition_mismatches += 1
                baseline_marginals = baseline_chain_marginals(
                    unary_arrays, pair_arrays
                )
                if (
                    _max_abs_marginal_error(baseline_marginals, exact_floats)
                    > K_EXACT_TOLERANCE
                ):
                    marginal_mismatches += 1
                baseline_partition = float(
                    baseline_chain_partition(unary_arrays, pair_arrays)
                )
                if not math.isfinite(baseline_partition) or abs(
                    baseline_partition - float(exact_partition)
                ) > (K_EXACT_TOLERANCE):
                    partition_mismatches += 1
    generator = np.random.RandomState(K_RANDOM_SEED)
    for domain in K_MODERATE_DOMAINS:
        for chain_length in range(K_MODERATE_MIN_LENGTH, moderate_max_length + 1):
            unary_tables, pair_tables = _seeded_chain_tables(
                generator, chain_length, domain, K_MODERATE_UNIF_LO, K_MODERATE_UNIF_HI
            )
            moderate_cases += 1
            baseline_marginals = baseline_chain_marginals(unary_tables, pair_tables)
            candidate_marginals = candidate_chain_marginals(unary_tables, pair_tables)
            if (
                _max_abs_marginal_error(baseline_marginals, candidate_marginals)
                > K_MARGINAL_TOLERANCE
            ):
                marginal_mismatches += 1
            baseline_partition = float(baseline_chain_partition(unary_tables, pair_tables))
            candidate_partition = math.exp(
                float(candidate_chain_log_partition(unary_tables, pair_tables))
            )
            if _partition_mismatch(baseline_partition, candidate_partition):
                partition_mismatches += 1
    extreme_chains = [_extreme_symmetric_chain()]
    seeded_unary, seeded_pairs = _seeded_chain_tables(
        generator,
        K_EXTREME_SEEDED_LENGTH,
        K_EXTREME_SEEDED_DOMAIN,
        K_EXTREME_UNIF_LO,
        K_EXTREME_UNIF_HI,
    )
    extreme_chains.append((seeded_unary, seeded_pairs))
    extreme_cases = len(extreme_chains)
    baseline_nan_variables = 0
    candidate_max_abs_error_extreme = 0.0
    for unary_tables, pair_tables in extreme_chains:
        baseline_marginals = baseline_chain_marginals(unary_tables, pair_tables)
        baseline_nan_variables += _nan_variable_count(baseline_marginals)
        candidate_marginals = candidate_chain_marginals(unary_tables, pair_tables)
        reference_marginals = _float64_reference_marginals(unary_tables, pair_tables)
        worst = _max_abs_marginal_error(candidate_marginals, reference_marginals)
        candidate_max_abs_error_extreme = max(
            candidate_max_abs_error_extreme, worst
        )
        if worst > K_EXTREME_TOLERANCE:
            marginal_mismatches += 1
    return {
        "exhaustive_cases": exhaustive_cases,
        "moderate_cases": moderate_cases,
        "extreme_cases": extreme_cases,
        "marginal_mismatches": marginal_mismatches,
        "partition_mismatches": partition_mismatches,
        "baseline_nan_variables": baseline_nan_variables,
        "candidate_max_abs_error_extreme": candidate_max_abs_error_extreme,
    }


# CEP:ID: CS-449
# CEP:WHAT: The deterministic timing comparison: for each declared chain size (domain, chain length) it builds one seeded random chain, warms both implementations up with the declared warm-up call count, then times the baseline and candidate marginal computations over the declared repetitions, returning the per-size medians in milliseconds and the baseline-to-candidate ratio under the size's key (d-domain n-length).
# CEP:WHY: the speed component of the campaign goal needs the measured performance vector; medians over declared repetitions with fixed chains keep the comparison reproducible while wall-clock values are reported as measurements, not invariants.
# CEP:STATUS: complete
# CEP:FAILURE: none asserted here; the goal runner interprets the medians against the campaign's time component.
# CEP:ASSUMES: wall-clock timing on the host; the medians are recorded with the repetition count and sizes so the measurement is interpretable.
# CEP:COST: the declared repetitions per declared chain size of one baseline and one candidate sweep each.
# CEP:EVIDENCE: the returned medians recorded in the cycle record by the goal runner.
# CEP:SECURITY: no untrusted input; fixed seed.
def timing_comparison() -> dict:
    generator = np.random.RandomState(K_TIMING_SEED)
    medians = {}
    for domain, chain_length in K_TIMING_SIZES:
        unary_tables, pair_tables = _seeded_chain_tables(
            generator, chain_length, domain, K_TIMING_UNIF_LO, K_TIMING_UNIF_HI
        )
        for _ in range(K_TIMING_WARMUP_CALLS):
            baseline_chain_marginals(unary_tables, pair_tables)
            candidate_chain_marginals(unary_tables, pair_tables)
        baseline_times = []
        candidate_times = []
        for _ in range(K_TIMING_REPETITIONS):
            start = time.perf_counter()
            baseline_chain_marginals(unary_tables, pair_tables)
            baseline_times.append(time.perf_counter() - start)
            start = time.perf_counter()
            candidate_chain_marginals(unary_tables, pair_tables)
            candidate_times.append(time.perf_counter() - start)
        baseline_ms = K_MS_PER_SECOND * sorted(baseline_times)[
            len(baseline_times) // K_MEDIAN_INDEX_DIVISOR
        ]
        candidate_ms = K_MS_PER_SECOND * sorted(candidate_times)[
            len(candidate_times) // K_MEDIAN_INDEX_DIVISOR
        ]
        medians[f"d{domain}_n{chain_length}"] = {
            "baseline_median_ms": baseline_ms,
            "candidate_median_ms": candidate_ms,
            "ratio": baseline_ms / candidate_ms if candidate_ms > 0.0 else None,
        }
    return medians


# The promoted module header's new WHAT line: mentions the normalized sweep
# path and the log-partition kernel the promotion writes.
K_PROMOTED_HEADER_WHAT = """# CEP:WHAT: Sum-product belief propagation on tree-structured discrete factor graphs: message kernels for unary and pairwise factors, forward and backward sweeps for chains with a normalized marginal path (every propagated message rescaled to unit sum, with the boundary messages all-ones; the positive-scale cancellation is the message scale invariance the Lean headMarginalScaleInvariant theorem states), and single-variable marginal, partition, and log-partition estimates from messages."""

# The pre-cycle module header's WHAT line: the anchored old text.
K_PRECYCLE_HEADER_WHAT = """# CEP:WHAT: Sum-product belief propagation on tree-structured discrete factor graphs: message kernels for unary and pairwise factors, a forward-backward sweep for chains, and single-variable marginal and partition estimates from messages."""

# The promoted module header's new EVIDENCE line: mentions the exp04 gate.
K_PROMOTED_HEADER_EVIDENCE = """# CEP:EVIDENCE: tests/test_message_passing.py (agreement with brute force marginals and the partition function on chains); the exp04 goal-directed self-improvement gate (experiments/exp04_self_improvement_goal.py) whose accepted candidate promoted the normalized sweep and the log-partition kernel."""

# The pre-cycle module header's EVIDENCE line: the anchored old text.
K_PRECYCLE_HEADER_EVIDENCE = """# CEP:EVIDENCE: tests/test_message_passing.py (agreement with brute force marginals and the partition function on chains and a branched tree)."""

# The pre-cycle pairwise block (comment and function): the anchored old text.
K_PRECYCLE_PAIRWISE_BLOCK = """
# CEP:WHAT: The message from a pairwise factor to its child variable given the incoming message on its parent variable.
# CEP:WHY: This is the sum-product update m_child(b) = sum_a psi(a,b) m_parent(a); the array counterpart of the Lean forward-message recursion whose head correctness chainHeadMarginal proves.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: pair_table axes are (parent domain, child domain).
# CEP:COST: one matrix-vector product.
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_matches_brute_force.
# CEP:SECURITY: no untrusted input.
def pairwise_message(pair_table, incoming_message):
    return jnp.sum(
        pair_table * incoming_message[:, jnp.newaxis], axis=K_PAIRWISE_PARENT_AXIS
    )"""

# The promoted pairwise block: the matvec kernel body.
K_PROMOTED_PAIRWISE_BLOCK = """
# CEP:WHAT: The message from a pairwise factor to its child variable given the incoming message on its parent variable, computed as one matrix-vector product.
# CEP:WHY: This is the sum-product update m_child(b) = sum_a psi(a,b) m_parent(a); the array counterpart of the Lean forward-message recursion whose head correctness chainHeadMarginal proves. Promoted by the second PRN-SI goal-directed cycle (si_agent/candidates/chain_message_candidate.py, experiment experiments/exp04_self_improvement_goal.py) after the differential battery and the acceptance decision: the matvec form m_parent @ psi is mathematically identical to the broadcast-multiply-and-axis-sum form it replaces (verified within the differential battery's tolerance) and removes the broadcast intermediate that form materializes, with the recorded whole-sweep medians 1.42 to 1.55 times faster (the si-cycle-002 ledger record).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: pair_table axes are (parent domain, child domain).
# CEP:COST: one matrix-vector product.
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_marginals_match_brute_force.
# CEP:SECURITY: no untrusted input.
def pairwise_message(pair_table, incoming_message):
    return jnp.asarray(incoming_message) @ jnp.asarray(pair_table)"""

# The pre-cycle chain_marginals block (comment and function): the anchored old
# text.
K_PRECYCLE_CHAIN_MARGINALS_BLOCK = """
# CEP:WHAT: Exact per-variable marginals of a chain from the product of the unary table, the forward message, and the backward message, normalized.
# CEP:WHY: The product of incoming messages equals the marginal numerator (the content of the design.md 11.1 sum-product theorem for chains); normalization gives the Level 4 exact marginal.
# CEP:STATUS: complete
# CEP:FAILURE: Zero product of messages leaves NaNs; callers validate positive mass first.
# CEP:ASSUMES: chain-shaped unary and pairwise factor lists.
# CEP:COST: two unrolled sweeps and elementwise products.
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_matches_brute_force.
# CEP:SECURITY: no untrusted input.
def chain_marginals(unary_tables, pair_tables):
    forward = chain_forward_messages(unary_tables, pair_tables)
    backward = chain_backward_messages(unary_tables, pair_tables)
    marginals = []
    for index, unary in enumerate(unary_tables):
        numerator = jnp.asarray(unary) * forward[index] * backward[index]
        marginals.append(numerator / jnp.sum(numerator))
    return marginals"""

# The promoted chain_marginals section: the two normalized-sweep private
# helpers followed by the reimplemented chain_marginals that calls them.
K_PROMOTED_CHAIN_MARGINALS_BLOCK = """
# CEP:WHAT: The normalized forward sweep: the running message starts at the all-ones vector, every step absorbs the unary table into the message, applies the pairwise kernel, and rescales the outgoing message to unit sum; the sweep returns the per-variable normalized forward messages.
# CEP:WHY: The per-step rescaling to unit sum is the thinking-accuracy fix of the second PRN-SI goal-directed cycle: message scale invariance (the Lean headMarginalScaleInvariant theorem of formal/PrnCore/Inference/BeliefPropagation.lean proves for the head marginal) supplies the same positive-scale cancellation here, so the rescaled sweep computes the same normalized marginals while the running message stays at order one, so positive-potential chains whose unnormalized messages decay below the float32 range (NaN marginals in the pre-cycle sweep) still yield finite exact marginals.
# CEP:STATUS: complete
# CEP:FAILURE: A zero message sum divides zero by zero into NaNs; the caller contract requires positive potentials, which keep every message sum strictly positive.
# CEP:ASSUMES: chain-ordered unary and pairwise tables with positive entries.
# CEP:COST: one matrix-vector product, one reduction, and one divide per step (unrolled loop).
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_marginals_match_brute_force.
# CEP:SECURITY: no untrusted input.
def _normalized_forward_messages(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    messages = []
    message = jnp.ones_like(jnp.asarray(unary_tables[0]))
    for index in range(variable_count):
        messages.append(message)
        if index < variable_count - 1:
            absorbed = jnp.asarray(unary_tables[index]) * message
            outgoing = pairwise_message(jnp.asarray(pair_tables[index]), absorbed)
            message = outgoing / jnp.sum(outgoing)
    return messages


# CEP:WHAT: The normalized backward sweep: the reversed chain's forward sweep (unary tables reversed, pair tables transposed by moveaxis), with the returned message list re-reversed to the chain order.
# CEP:WHY: The backward messages of a chain are the forward messages of the reversed chain with transposed pair tables, so one normalized sweep implementation serves both directions and the pairwise kernel applies unchanged; the moveaxis transpose orients each pair table for the reversed direction exactly as the pre-cycle backward sweep did.
# CEP:STATUS: complete
# CEP:FAILURE: A zero message sum divides zero by zero into NaNs; positive potentials keep every sum strictly positive.
# CEP:ASSUMES: chain-ordered unary and pairwise tables with positive entries.
# CEP:COST: one reversed normalized forward sweep (the transpose views are free).
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_marginals_match_brute_force.
# CEP:SECURITY: no untrusted input.
def _normalized_backward_messages(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    reversed_pairs = [
        jnp.moveaxis(jnp.asarray(pair_tables[index]), 0, 1)
        for index in reversed(range(variable_count - 1))
    ]
    reversed_messages = _normalized_forward_messages(
        list(reversed(unary_tables)), reversed_pairs
    )
    return list(reversed(reversed_messages))


# CEP:WHAT: Exact per-variable marginals of a chain from the product of the unary table, the normalized forward message, and the normalized backward message, normalized.
# CEP:WHY: The product of incoming messages equals the marginal numerator (the content of the design.md 11.1 sum-product theorem for chains); normalization gives the Level 4 exact marginal, and the normalized sweeps (whose per-step positive-scale cancellation is the message scale invariance the Lean headMarginalScaleInvariant theorem states) keep every propagated message at unit sum, so long chains of small potentials no longer underflow to NaN marginals. Promoted by the second PRN-SI goal-directed cycle (si_agent/candidates/chain_message_candidate.py, experiment experiments/exp04_self_improvement_goal.py) after the differential battery and the acceptance decision.
# CEP:STATUS: complete
# CEP:FAILURE: A zero-mass chain still yields NaN denominators by the caller contract; positive potentials keep every denominator strictly positive.
# CEP:ASSUMES: chain-shaped unary and pairwise factor lists with positive entries.
# CEP:COST: two unrolled normalized sweeps and elementwise products.
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_marginals_match_brute_force; the exp04 goal-directed self-improvement gate.
# CEP:SECURITY: no untrusted input.
def chain_marginals(unary_tables, pair_tables):
    forward = _normalized_forward_messages(unary_tables, pair_tables)
    backward = _normalized_backward_messages(unary_tables, pair_tables)
    marginals = []
    for index, unary in enumerate(unary_tables):
        numerator = jnp.asarray(unary) * forward[index] * backward[index]
        marginals.append(numerator / jnp.sum(numerator))
    return marginals"""

# The pre-cycle chain_partition_from_messages function: the anchored old text
# the log-partition insertion appends after.
K_PRECYCLE_PARTITION_FUNCTION = """def chain_partition_from_messages(unary_tables, pair_tables, messages):
    last_index = len(unary_tables) - 1
    return jnp.sum(
        jnp.asarray(unary_tables[last_index]) * messages[last_index]
    )"""

# The promoted partition section: the unchanged chain_partition_from_messages
# followed by the new public chain_log_partition.
K_PROMOTED_PARTITION_SECTION = """def chain_partition_from_messages(unary_tables, pair_tables, messages):
    last_index = len(unary_tables) - 1
    return jnp.sum(
        jnp.asarray(unary_tables[last_index]) * messages[last_index]
    )


# CEP:WHAT: The log partition of a chain: the sum of the per-step log scales of the normalized forward sweep plus the log of the last variable's total (its unary table times its normalized forward message), returned as the float32 log Z.
# CEP:WHY: The partition is the product of every dropped per-step scale with the last variable's total; accumulating the scales as a sum of logarithms keeps the value representable on chains whose direct partition product underflows float32 to exact zero (the recorded pre-cycle limitation), while the message scale invariance the Lean headMarginalScaleInvariant theorem states for the head marginal supplies the same cancellation here, so the normalized sweep the scales come from computes the same distribution. Added by the second PRN-SI goal-directed cycle (si_agent/candidates/chain_message_candidate.py, experiment experiments/exp04_self_improvement_goal.py) after the differential battery and the acceptance decision.
# CEP:STATUS: complete
# CEP:FAILURE: A zero or negative scale or total is undefined in the logarithm; the caller contract requires positive potentials, and the battery records any such degenerate chain as a divergence.
# CEP:ASSUMES: chain-ordered unary and pairwise tables with positive entries.
# CEP:COST: one normalized forward sweep with one logarithm per step and one final logarithm.
# CEP:EVIDENCE: the candidate battery's exact-rational partition comparisons; the exp04 goal-directed self-improvement gate.
# CEP:ID: CS-476
# CEP:SECURITY: no untrusted input.
def chain_log_partition(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    message = jnp.ones_like(jnp.asarray(unary_tables[0]))
    log_scale_sum = jnp.asarray(0.0)
    for index in range(variable_count - 1):
        absorbed = jnp.asarray(unary_tables[index]) * message
        outgoing = pairwise_message(jnp.asarray(pair_tables[index]), absorbed)
        scale = jnp.sum(outgoing)
        message = outgoing / scale
        log_scale_sum = log_scale_sum + jnp.log(scale)
    total = jnp.sum(jnp.asarray(unary_tables[variable_count - 1]) * message)
    return log_scale_sum + jnp.log(total)"""

# The anchored promotion replacements: each old text must appear exactly once
# in the authoritative module, and the replacement is the exact new text.
K_PROMOTION_REPLACEMENTS: tuple = (
    (K_PRECYCLE_HEADER_WHAT, K_PROMOTED_HEADER_WHAT),
    (K_PRECYCLE_HEADER_EVIDENCE, K_PROMOTED_HEADER_EVIDENCE),
    (K_PRECYCLE_PAIRWISE_BLOCK, K_PROMOTED_PAIRWISE_BLOCK),
    (K_PRECYCLE_CHAIN_MARGINALS_BLOCK, K_PROMOTED_CHAIN_MARGINALS_BLOCK),
    (K_PRECYCLE_PARTITION_FUNCTION, K_PROMOTED_PARTITION_SECTION),
)


# CEP:ID: CS-450
# CEP:WHAT: Reports whether the authoritative inference module already carries the promoted candidate: the matvec pairwise line and the chain_log_partition definition must both be present in the module text.
# CEP:WHY: promotion must be idempotent (design.md section 84.4: repeated runs verify instead of re-applying), so the runner checks this before any application and CI leaves the repository unmodified after the promotion is committed.
# CEP:STATUS: complete
# CEP:FAILURE: none; a missing file reports False.
# CEP:ASSUMES: the two markers are unique to the promoted state of the authoritative module.
# CEP:COST: one file read.
# CEP:EVIDENCE: the goal runner's already_authoritative branch of the integrate stage.
# CEP:SECURITY: reads repository files only.
def already_applied(module_path) -> bool:
    try:
        text = module_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return False
    return K_PROMOTED_PAIRWISE_LINE in text and (
        K_PROMOTED_PARTITION_MARKER in text
    )


# CEP:ID: CS-451
# CEP:WHAT: Applies the promotion to the authoritative inference module through the declared anchored replacements (the header WHAT and EVIDENCE lines, the pairwise block, the chain_marginals block, and the partition insertion), raising ValueError when any anchored old text is absent or not unique so a drifted module fails loudly instead of being silently mispatched, and returning without writing when the promotion is already applied.
# CEP:WHY: this is the promote step of design.md sections 80.3 and 84.4: the accepted candidate becomes the authoritative implementation through exact anchored replacements, never through silent broad edits; all anchor checks run before any write, so the function never writes a partially patched module.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when an anchored old text is missing or appears more than once, or when the patched text does not carry both promotion markers; the already-applied module returns without writing (idempotency through already_applied).
# CEP:ASSUMES: the module is the repository-controlled file with the pre-cycle layout or the already-promoted layout.
# CEP:COST: one read, the anchored replacements, one write.
# CEP:EVIDENCE: the promoted prn_core/inference/message_passing.py and the cycle record's promotion field.
# CEP:SECURITY: writes one repository module file through exact anchors.
def apply_promotion(module_path) -> None:
    if already_applied(module_path):
        return
    text = module_path.read_text(encoding="utf-8")
    for old_text, _new_text in K_PROMOTION_REPLACEMENTS:
        if text.count(old_text) != 1:
            raise ValueError(
                "the promotion anchor was not found exactly once in the"
                " authoritative module: "
                + old_text[:K_ANCHOR_EXCERPT_LENGTH]
            )
    for old_text, new_text in K_PROMOTION_REPLACEMENTS:
        text = text.replace(old_text, new_text)
    if not (
        K_PROMOTED_PAIRWISE_LINE in text and K_PROMOTED_PARTITION_MARKER in text
    ):
        raise ValueError(
            "the patched module does not carry both promotion markers"
        )
    module_path.write_text(text, encoding="utf-8")
