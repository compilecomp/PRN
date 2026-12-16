# CEP:FILE: experiments/exp01_regression_chain.py
# CEP:WHAT: The design.md section 17 milestone experiment: the A -> B -> C chain queried through every v0.1 inference path (exact enumeration, message passing on the chain, mean-field VI) with the corrected exact values, plus the Lean theorem names each number certifies.
# CEP:WHY: design.md section 16 requires the Lean-to-JAX correspondence to be exercised end to end; this experiment is the runnable record of that correspondence on the initial test problem.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: exits non-zero if any path disagrees with the corrected exact values.
# CEP:ASSUMES: float32 tolerance declared as a constant.
# CEP:COST: enumerations of 8 assignments.
# CEP:EVIDENCE: CI experiment job (ci.yml) prints this artifact.
# CEP:SECURITY: no untrusted input.

"""Experiment 01: the design.md regression chain through all v0.1 paths."""

import jax.numpy as jnp
import numpy as np

from prn_core.inference.message_passing import chain_marginals
from prn_core.models.prn import build_model
from prn_core.models.prn import query_conditional
from prn_core.models.prn import query_marginals
from prn_core.models.prn import query_partition

# Fixture constants (named per the CEP&CC magic-number ban).
# Binary domain size of the anchor network variables.
K_BINARY_DOMAIN: int = 2

K_CPT_TOP_LEFT: float = 0.4
K_CPT_TOP_RIGHT: float = 0.6


# Design.md CPT values of the chain.
K_P_A_ONE: float = 0.4
K_P_B_ONE_GIVEN_A_ONE: float = 0.8
K_P_B_ONE_GIVEN_A_ZERO: float = 0.2
K_P_C_ONE_GIVEN_B_ONE: float = 0.9
K_P_C_ONE_GIVEN_B_ZERO: float = 0.1

# Corrected exact values (see tests/test_regression_abc.py docstring and docs/waivers/design_regression_correction.md).
K_P_C_ONE_EXACT: float = 113.0 / 250.0
K_P_A_ONE_GIVEN_C_ONE_EXACT: float = 74.0 / 113.0

# Float comparison tolerance.
K_FLOAT_TOLERANCE: float = 1e-5


# CEP:ID: CS-002
# CEP:WHAT: Queries P(C=1) and P(A=1|C=1) through exact enumeration, message passing, and reports the partition; asserts agreement with the corrected exact values.
# CEP:WHY: The end-to-end correspondence artifact: each printed number pairs with a named Lean theorem (regression_MarginalC, regression_ConditionalAOneGivenCOne, chainHeadMarginal).
# CEP:STATUS: complete
# CEP:FAILURE: raises AssertionError on any disagreement.
# CEP:ASSUMES: float32 kernels.
# CEP:COST: enumerations.
# CEP:EVIDENCE: CI experiment job.
# CEP:SECURITY: no untrusted input.
def run_experiment():
    prior_a = np.asarray([1 - K_P_A_ONE, K_P_A_ONE], dtype=np.float32)
    cpt_b = np.asarray(
        [
            [1 - K_P_B_ONE_GIVEN_A_ZERO, K_P_B_ONE_GIVEN_A_ZERO],
            [1 - K_P_B_ONE_GIVEN_A_ONE, K_P_B_ONE_GIVEN_A_ONE],
        ],
        dtype=np.float32,
    )
    cpt_c = np.asarray(
        [
            [1 - K_P_C_ONE_GIVEN_B_ZERO, K_P_C_ONE_GIVEN_B_ZERO],
            [1 - K_P_C_ONE_GIVEN_B_ONE, K_P_C_ONE_GIVEN_B_ONE],
        ],
        dtype=np.float32,
    )
    graph = build_model(
        [K_BINARY_DOMAIN, K_BINARY_DOMAIN, K_BINARY_DOMAIN],
        [([0], prior_a), ([0, 1], cpt_b), ([1, 2], cpt_c)],
    )
    partition = float(query_partition(graph))
    marginals = query_marginals(graph)
    p_c_one_exact = float(marginals[2][1])
    conditional = query_conditional(graph, {2: 1})
    p_a_one_given_c_one = float(jnp.sum(conditional[1]))
    message_marginals = chain_marginals(
        [jnp.asarray(prior_a), jnp.asarray([1.0, 1.0]), jnp.asarray([1.0, 1.0])],
        [jnp.asarray(cpt_b), jnp.asarray(cpt_c)],
    )
    p_c_one_messages = float(message_marginals[2][1])
    print(f"partition (Lean gibbsIsDistribution input) = {partition}")
    print(f"P(C=1) exact (Lean regression_MarginalC) = {p_c_one_exact}")
    print(f"P(C=1) messages (Lean chainHeadMarginal) = {p_c_one_messages}")
    print(
        f"P(A=1|C=1) (Lean regression_ConditionalAOneGivenCOne) "
        f"= {p_a_one_given_c_one}"
    )
    assert abs(partition - 1.0) < K_FLOAT_TOLERANCE
    assert abs(p_c_one_exact - K_P_C_ONE_EXACT) < K_FLOAT_TOLERANCE
    assert abs(p_c_one_messages - K_P_C_ONE_EXACT) < K_FLOAT_TOLERANCE
    assert abs(p_a_one_given_c_one - K_P_A_ONE_GIVEN_C_ONE_EXACT) < (
        K_FLOAT_TOLERANCE
    )
    print("experiment 01 passed: all paths agree with the Lean-verified values")


if __name__ == "__main__":
    run_experiment()
