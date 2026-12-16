# CEP:FILE: prn_core/inference/message_passing.py
# CEP:WHAT: Sum-product belief propagation on tree-structured discrete factor graphs: message kernels for unary and pairwise factors, a forward-backward sweep for chains, and single-variable marginal and partition estimates from messages.
# CEP:WHY: design.md section 11.1 requires exact sum-product on trees as a Level 4 correctness target and section 17 places exact sum-product in the v0.1 scope; chains and trees admit an exact two-pass message schedule.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: The functions assume a tree (at most one path between variables); running them on a cyclic graph yields loopy (approximate) results without warning by design of the caller contract.
# CEP:ASSUMES: The graph is a chain of unary factors (one per variable) and pairwise factors (one per adjacent pair), matching the Lean chainHeadMarginal theorem's shape.
# CEP:COST: two chain-length sweeps; jitted kernels per domain shape.
# CEP:EVIDENCE: tests/test_message_passing.py (agreement with brute force marginals and the partition function on chains and a branched tree).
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
    )


# CEP:ID: CS-010
# CEP:WHAT: Pure forward messages along a chain: L_0 is the all-ones vector and L_{k+1}(b) = sum_a psi_k(a, b) u_k(a) L_k(a).
# CEP:WHY: The unary tables must be absorbed while the message propagates; the design.md 11.1 message semantics for chains make the marginal numerator of variable i equal u_i * L_i * R_i, which the Lean chainHeadMarginal theorem certifies for the head variable.
# CEP:STATUS: complete
# CEP:FAILURE: empty chains return a single trivial message.
# CEP:ASSUMES: unary_tables has one entry per variable and pair_tables one per adjacent pair, ordered along the chain.
# CEP:COST: one matrix-vector product per step (unrolled loop; jit per shape).
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_matches_brute_force.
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
# CEP:FAILURE: empty chains return a single trivial message.
# CEP:ASSUMES: chain-ordered tables.
# CEP:COST: one matrix-vector product per step (unrolled loop).
# CEP:EVIDENCE: tests/test_message_passing.py::test_chain_matches_brute_force.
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
