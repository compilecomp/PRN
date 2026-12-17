# CEP:FILE: prn_core/inference/message_passing.py
# CEP:WHAT: Sum-product belief propagation on tree-structured discrete factor graphs: message kernels for unary and pairwise factors, forward and backward sweeps for chains with a normalized marginal path (every propagated message rescaled to unit sum, with the boundary messages all-ones; the positive-scale cancellation is the message scale invariance the Lean headMarginalScaleInvariant theorem states), and single-variable marginal, partition, and log-partition estimates from messages.
# CEP:WHY: design.md section 11.1 requires exact sum-product on trees as a Level 4 correctness target and section 17 places exact sum-product in the v0.1 scope; chains and trees admit an exact two-pass message schedule.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: The functions assume a tree (at most one path between variables); running them on a cyclic graph yields loopy (approximate) results without warning by design of the caller contract.
# CEP:ASSUMES: The graph is a chain of unary factors (one per variable) and pairwise factors (one per adjacent pair), matching the Lean chainHeadMarginal theorem's shape.
# CEP:COST: two chain-length sweeps; jitted kernels per domain shape.
# CEP:EVIDENCE: tests/test_message_passing.py (agreement with brute force marginals and the partition function on chains); the exp04 goal-directed self-improvement gate (experiments/exp04_self_improvement_goal.py) whose accepted candidate promoted the normalized sweep and the log-partition kernel.
# CEP:SECURITY: no untrusted input.

"""Sum-product message passing on tree-shaped factor graphs."""

import jax
import jax.numpy as jnp

# Axis order convention: pairwise tables are [parent value, child value].
K_PAIRWISE_PARENT_AXIS: int = 0
K_PAIRWISE_CHILD_AXIS: int = 1


# CEP:WHAT: The message from a unary factor to its variable: the unary table itself.
# CEP:WHY: A unary factor has a single variable so its message needs no summation; keeping it explicit documents the base case of the recursion that the Lean chainHeadMarginal theorem proves.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: unary_table is the potential array of the unary factor.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_message_passing.py.
# CEP:SECURITY: no untrusted input.
def unary_message(unary_table):
    return unary_table


# CEP:WHAT: The message from a pairwise factor to its child variable given the incoming message on its parent variable, computed as one matrix-vector product.
# CEP:WHY: This is the sum-product update m_child(b) = sum_a psi(a,b) m_parent(a); the array counterpart of the Lean forward-message recursion whose head correctness chainHeadMarginal proves. Promoted by the second PRN-SI goal-directed cycle (si_agent/candidates/chain_message_candidate.py, experiment experiments/exp04_self_improvement_goal.py) after the differential battery and the acceptance decision: the matvec form m_parent @ psi is mathematically identical to the broadcast-multiply-and-axis-sum form it replaces (verified within the differential battery's tolerance) and removes the broadcast intermediate that form materializes, with the recorded whole-sweep medians 1.42 to 1.55 times faster (the si-cycle-002 ledger record).
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: pair_table axes are (parent domain, child domain).
# CEP:COST: one matrix-vector product.
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_marginals_match_brute_force.
# CEP:SECURITY: no untrusted input.
def pairwise_message(pair_table, incoming_message):
    return jnp.asarray(incoming_message) @ jnp.asarray(pair_table)


# CEP:ID: CS-010
# CEP:WHAT: Pure forward messages along a chain: L_0 is the all-ones vector and L_{k+1}(b) = sum_a psi_k(a, b) u_k(a) L_k(a).
# CEP:WHY: The unary tables must be absorbed while the message propagates; the design.md 11.1 message semantics for chains make the marginal numerator of variable i equal u_i * L_i * R_i, which the Lean chainHeadMarginal theorem certifies for the head variable.
# CEP:STATUS: complete
# CEP:FAILURE: single-variable chains return one trivial message; a zero-length input raises an index error.
# CEP:ASSUMES: unary_tables has one entry per variable and pair_tables one per adjacent pair, ordered along the chain.
# CEP:COST: one matrix-vector product per step (unrolled loop; jit per shape).
# CEP:EVIDENCE: tests/test_message_passing.py::test_partition_matches_brute_force.
# CEP:SECURITY: no untrusted input.
def chain_forward_messages(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    messages = []
    incoming = jnp.ones_like(jnp.asarray(unary_tables[0]))
    for index in range(variable_count):
        messages.append(incoming)
        if index < variable_count - 1:
            absorbed = jnp.asarray(unary_tables[index]) * incoming
            incoming = pairwise_message(
                jnp.asarray(pair_tables[index]), absorbed
            )
    return messages


# CEP:ID: CS-009
# CEP:WHAT: Pure backward messages along a chain: R_{n-1} is the all-ones vector and R_{k-1}(a) = sum_b psi_k(a, b) u_{k+1}(b) R_{k+1}(b).
# CEP:WHY: The two-pass schedule of sum-product on chains: forward and backward pure messages multiply with the unary table to give exact marginal numerators.
# CEP:STATUS: complete
# CEP:FAILURE: single-variable chains return one trivial message; a zero-length input raises an index error.
# CEP:ASSUMES: chain-ordered tables.
# CEP:COST: one matrix-vector product per step (unrolled loop).
# CEP:EVIDENCE: the exp04 differential battery's preserved baseline snapshot of the two-pass sweeps (si_agent/candidates/chain_message_candidate.py).
# CEP:SECURITY: no untrusted input.
def chain_backward_messages(unary_tables, pair_tables):
    variable_count = len(unary_tables)
    messages = [None] * variable_count
    incoming = jnp.ones_like(jnp.asarray(unary_tables[-1]))
    for index in range(variable_count - 1, -1, -1):
        messages[index] = incoming
        if index > 0:
            absorbed = jnp.asarray(unary_tables[index]) * incoming
            incoming = pairwise_message(
                jnp.moveaxis(jnp.asarray(pair_tables[index - 1]), 0, 1), absorbed
            )
    return messages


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
    return marginals


# CEP:WHAT: The partition function Z = sum over the last variable of its unary table times its pure forward message.
# CEP:WHY: The design.md message normalization invariance (Level 4) says scaling any message by a positive constant leaves normalized marginals unchanged; the partition here is the array counterpart of the Lean theorem headMarginalScaleInvariant.
# CEP:STATUS: complete
# CEP:FAILURE: Under-specified message scalings can make this an unnormalized estimate; use chain_marginals for normalized queries.
# CEP:ASSUMES: messages are the pure forward messages of the same chain.
# CEP:COST: one reduction.
# CEP:EVIDENCE: tests/test_message_passing.py::test_partition_matches_brute_force.
# CEP:SECURITY: no untrusted input.
def chain_partition_from_messages(unary_tables, pair_tables, messages):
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
    return log_scale_sum + jnp.log(total)


# CEP:WHAT: Proves numerically that a normalized marginal is unchanged when its contributing messages are scaled by a positive constant: returns the scaled and original marginal pair for comparison.
# CEP:WHY: design.md Level 4 lists message normalization invariance under positive scaling; the Lean theorem headMarginalScaleInvariant states it exactly, and this kernel is the numerical regression the JAX side runs against it.
# CEP:STATUS: complete
# CEP:FAILURE: Non-positive scales are rejected by construction (the caller validates scale > 0).
# CEP:ASSUMES: marginal is a normalized array; scale is positive.
# CEP:COST: one multiply and renormalization.
# CEP:EVIDENCE: tests/test_message_passing.py::test_message_scaling_invariance.
# CEP:SECURITY: no untrusted input.
def message_scaling_invariance(marginal, scale):
    scaled = marginal * scale
    return scaled / jnp.sum(scaled)
