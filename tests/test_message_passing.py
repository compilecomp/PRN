# CEP:FILE: tests/test_message_passing.py
# CEP:WHAT: Tests of sum-product message passing on chains: marginals agree with brute-force enumeration, the message-based partition matches the exact partition, and normalized marginals are invariant under message scaling.
# CEP:WHY: design.md Level 4 requires sum-product correctness on trees and message normalization invariance under positive scaling; the chain is the tree class the Lean SumProduct module certifies (chainHeadMarginal and headMarginalScaleInvariant).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any numeric disagreement with brute force fails.
# CEP:ASSUMES: chain-shaped unary and pairwise tables.
# CEP:COST: chain-length sweeps.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Sum-product message passing tests (chain class)."""

import jax.numpy as jnp
import numpy as np

from prn_core.graph.graph import make_graph
from prn_core.inference.exact import exact_marginals
from prn_core.inference.message_passing import chain_forward_messages
from prn_core.inference.message_passing import chain_marginals
from prn_core.inference.message_passing import chain_partition_from_messages
from prn_core.inference.message_passing import message_scaling_invariance

# Fixture constants (named per the CEP&CC magic-number ban).
K_UNIF_LO: float = 0.2
K_UNIF_HI: float = 0.8


# Binary domain size of the chain variables.
K_BINARY_DOMAIN: int = 2

# Chain length of the test network.
K_CHAIN_LENGTH: int = 5

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-6

# Positive message scaling constant.
K_MESSAGE_SCALE: float = 7.0

# Fixed seed for the chain table generator.
K_CHAIN_SEED: int = 11


# CEP:ID: CS-018
# CEP:WHAT: Builds a random but deterministic chain of unary and pairwise tables with normalized CPT rows.
# CEP:WHY: The chain fixture is shared by the marginal, partition, and scaling tests; fixed seed per the reproducibility mandate.
# CEP:STATUS: complete
# CEP:FAILURE: none; deterministic.
# CEP:ASSUMES: numpy RandomState.
# CEP:COST: constant.
# CEP:EVIDENCE: all tests in this module.
# CEP:SECURITY: deterministic generation.
def build_chain_tables():
    rng = np.random.RandomState(K_CHAIN_SEED)
    unary_tables = [
        np.asarray(rng.uniform(K_UNIF_LO, K_UNIF_HI, 2), dtype=np.float32)
        for _ in range(K_CHAIN_LENGTH)
    ]
    unary_tables[0] = unary_tables[0] / np.sum(unary_tables[0])
    pair_tables = []
    for _ in range(K_CHAIN_LENGTH - 1):
        left = np.asarray(rng.uniform(K_UNIF_LO, K_UNIF_HI, 2), dtype=np.float32)
        right = np.asarray(rng.uniform(K_UNIF_LO, K_UNIF_HI, 2), dtype=np.float32)
        table = np.stack([left, right], axis=0)
        table = table / np.sum(table, axis=1, keepdims=True)
        pair_tables.append(table.astype(np.float32))
    return [jnp.asarray(t) for t in unary_tables], [jnp.asarray(t) for t in pair_tables]


# CEP:WHAT: Converts the chain tables into a DiscreteFactorGraph with the same semantics (every unary and pairwise factor).
# CEP:WHY: Brute-force exact marginals on the identical graph are the ground truth for the message-passing comparison; every unary table must appear as a factor or the two paths would not share semantics.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: all tests in this module.
# CEP:SECURITY: no untrusted input.
def chain_to_graph(unary_tables, pair_tables):
    factors = [([i], np.asarray(u)) for i, u in enumerate(unary_tables)]
    for index, pair in enumerate(pair_tables):
        factors.append(([index, index + 1], np.asarray(pair)))
    domains = [K_BINARY_DOMAIN] * K_CHAIN_LENGTH
    return make_graph(domains, factors)


# CEP:WHAT: The two-pass sum-product marginals equal the brute-force exact marginals on a chain.
# CEP:WHY: This is the numerical regression of the Lean chainHeadMarginal theorem (design.md 11.1 for the chain class).
# CEP:STATUS: complete
# CEP:FAILURE: any variable disagreement fails.
# CEP:ASSUMES: chain-shaped tables.
# CEP:COST: one sweep plus enumeration.
# CEP:EVIDENCE: CI; Lean counterpart formal/PrnCore/Inference/SumProduct.lean.
# CEP:SECURITY: no untrusted input.
def test_chain_marginals_match_brute_force():
    unary_tables, pair_tables = build_chain_tables()
    graph = chain_to_graph(unary_tables, pair_tables)
    brute_force = exact_marginals(graph)
    passed = chain_marginals(unary_tables, pair_tables)
    for reference, message_based in zip(brute_force, passed):
        assert jnp.allclose(reference, message_based, atol=K_FLOAT_TOLERANCE)


# CEP:WHAT: The partition computed from the pure forward messages and the last unary table equals the exact partition of the same chain.
# CEP:WHY: The message-based Z is the array counterpart of the Lean chainHeadMarginalSum corollary (marginals reassemble the chain total).
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement fails.
# CEP:ASSUMES: chain-shaped tables.
# CEP:COST: one sweep.
# CEP:EVIDENCE: CI; Lean counterpart formal/PrnCore/Inference/SumProduct.lean.
# CEP:SECURITY: no untrusted input.
def test_partition_matches_brute_force():
    from prn_core.inference.exact import partition_function

    unary_tables, pair_tables = build_chain_tables()
    graph = chain_to_graph(unary_tables, pair_tables)
    messages = chain_forward_messages(unary_tables, pair_tables)
    partition_from_messages = chain_partition_from_messages(
        unary_tables, pair_tables, messages
    )
    exact_partition = float(partition_function(graph))
    assert abs(float(partition_from_messages) - exact_partition) < K_FLOAT_TOLERANCE


# CEP:WHAT: Scaling a normalized marginal's contributing messages by a positive constant leaves the normalized marginal unchanged.
# CEP:WHY: The design.md Level 4 requirement, stated exactly by the Lean theorem headMarginalScaleInvariant; this kernel test is its numerical regression.
# CEP:STATUS: complete
# CEP:FAILURE: any drift after scaling and renormalization fails.
# CEP:ASSUMES: positive scale.
# CEP:COST: constant.
# CEP:EVIDENCE: CI; Lean counterpart formal/PrnCore/Inference/BeliefPropagation.lean.
# CEP:SECURITY: no untrusted input.
def test_message_scaling_invariance():
    marginal = jnp.asarray([0.3, 0.7], dtype=jnp.float32)
    invariant = message_scaling_invariance(marginal, K_MESSAGE_SCALE)
    assert jnp.allclose(invariant, marginal, atol=K_FLOAT_TOLERANCE)


# CEP:WHAT: The log partition of the normalized forward sweep exponentiates to the exact brute-force partition of the same chain.
# CEP:WHY: The log-partition kernel added by the goal-directed si-cycle-002 promotion must reproduce the partition exactly on the non-underflow domain: the per-step scales the sweep drops are recovered as logarithms, so exp(log Z) equals Z itself wherever Z is representable; this is the kernel's regression against the brute-force ground truth.
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement beyond the float tolerance fails.
# CEP:ASSUMES: chain-shaped tables with positive entries.
# CEP:COST: one normalized sweep.
# CEP:EVIDENCE: CI; the exp04 goal-directed self-improvement gate (experiments/exp04_self_improvement_goal.py).
# CEP:SECURITY: no untrusted input.
def test_log_partition_matches_brute_force():
    from prn_core.inference.message_passing import chain_log_partition
    from prn_core.inference.exact import partition_function

    unary_tables, pair_tables = build_chain_tables()
    graph = chain_to_graph(unary_tables, pair_tables)
    exact_partition = float(partition_function(graph))
    log_z = float(chain_log_partition(unary_tables, pair_tables))
    assert abs(float(jnp.exp(log_z)) - exact_partition) < K_FLOAT_TOLERANCE
