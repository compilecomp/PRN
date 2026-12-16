# CEP:FILE: tests/test_regression_abc.py
# CEP:WHAT: The design.md section 17 regression suite: the three-variable chain A -> B -> C exact inference values, computed by the PRN exact kernels, plus the Lean-verified corrected values.
# CEP:WHY: design.md section 17 defines this network as the initial test problem and requires both the Lean and JAX implementations to agree with the exact answer.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any numeric disagreement from the exact fractions fails the test.
# CEP:ASSUMES: float32 kernels; tolerances are named constants.
# CEP:COST: full 8-assignment enumeration per query.
# CEP:EVIDENCE: this file is the evidence artifact for the milestone; the Lean counterpart is formal/PrnCore/Regression.lean.
# CEP:SECURITY: no untrusted input.

"""Design.md section 17 regression: A -> B -> C chain network.

DESIGN CORRECTION, DOCUMENTED: design.md states P(C=1) = 0.42 and
P(A=1|C=1) = 37/70. Its own four-term expansion
0.4*0.8*0.9 + 0.4*0.2*0.1 + 0.6*0.2*0.9 + 0.6*0.8*0.1
evaluates to 0.452 (= 113/250), not 0.42, and therefore
P(A=1|C=1) = 0.296/0.452 = 74/113, not 37/70 (37/70 = 0.528... while
0.296/0.42 = 0.7047...). The Lean formalization (formal/PrnCore/Regression.lean)
proves the corrected exact values 113/250, 37/125, and 74/113 by kernel-backed
evaluation, and these tests assert the same corrected values on the JAX side.
See docs/waivers/design_regression_correction.md for the waiver record.
"""

import jax.numpy as jnp
import numpy as np

from prn_core.models.prn import query_conditional
from prn_core.models.prn import query_marginals
from prn_core.models.prn import query_partition

# Exact fractions of the regression network as floats.
K_P_A_ONE: float = 0.4
K_P_A_ZERO: float = 0.6
K_P_B_ONE_GIVEN_A_ONE: float = 0.8
K_P_B_ONE_GIVEN_A_ZERO: float = 0.2
K_P_C_ONE_GIVEN_B_ONE: float = 0.9
K_P_C_ONE_GIVEN_B_ZERO: float = 0.1

# Corrected exact answers (see module docstring for the design discrepancy record).
K_P_C_ONE_EXACT: float = 113.0 / 250.0
K_P_A_ONE_C_ONE_EXACT: float = 37.0 / 125.0
K_P_A_ONE_GIVEN_C_ONE_EXACT: float = 74.0 / 113.0

# Numerical comparison tolerance for float32 kernels.
K_FLOAT_TOLERANCE: float = 1e-5

# Binary domain size of every regression variable.
K_BINARY_DOMAIN: int = 2


# CEP:ID: CS-019
# CEP:WHAT: Builds the A -> B -> C chain factor graph with the design.md CPT values.
# CEP:WHY: The regression network is one unary prior on A and two pairwise CPTs (B|A, C|B); building it in one place keeps the three tests on identical data.
# CEP:STATUS: complete
# CEP:FAILURE: none; the tables are valid by construction.
# CEP:ASSUMES: the design.md values of module constants.
# CEP:COST: constant.
# CEP:EVIDENCE: all tests in this module.
# CEP:SECURITY: no untrusted input.
def build_regression_graph():
    prior_a = np.array([K_P_A_ZERO, K_P_A_ONE], dtype=np.float32)
    cpt_b = np.array(
        [
            [1.0 - K_P_B_ONE_GIVEN_A_ZERO, K_P_B_ONE_GIVEN_A_ZERO],
            [1.0 - K_P_B_ONE_GIVEN_A_ONE, K_P_B_ONE_GIVEN_A_ONE],
        ],
        dtype=np.float32,
    )
    cpt_c = np.array(
        [
            [1.0 - K_P_C_ONE_GIVEN_B_ZERO, K_P_C_ONE_GIVEN_B_ZERO],
            [1.0 - K_P_C_ONE_GIVEN_B_ONE, K_P_C_ONE_GIVEN_B_ONE],
        ],
        dtype=np.float32,
    )
    domains = [K_BINARY_DOMAIN, K_BINARY_DOMAIN, K_BINARY_DOMAIN]
    factors = [
        ([0], prior_a),
        ([0, 1], cpt_b),
        ([1, 2], cpt_c),
    ]
    from prn_core.models.prn import build_model

    return build_model(domains, factors)


# CEP:WHAT: The partition function of a fully normalized CPT chain equals one.
# CEP:WHY: This is the sanity anchor of the Gibbs construction: normalized factors give Z = 1 so the joint is already a probability distribution.
# CEP:STATUS: complete
# CEP:FAILURE: any drift from 1.0 beyond the tolerance fails.
# CEP:ASSUMES: none.
# CEP:COST: one enumeration.
# CEP:EVIDENCE: runs in CI.
# CEP:SECURITY: no untrusted input.
def test_partition_is_one_for_normalized_cpt():
    graph = build_regression_graph()
    assert abs(float(query_partition(graph)) - 1.0) < K_FLOAT_TOLERANCE


# CEP:WHAT: P(C=1) from the exact marginal kernel equals the corrected exact value 113/250.
# CEP:WHY: The design.md initial test problem (with the documented correction: its claimed 0.42 contradicts its own four-term sum 0.452); the Lean regression_MarginalC proves marginalCOne = 113/250 by native_decide.
# CEP:STATUS: complete
# CEP:FAILURE: disagreement with the fraction fails.
# CEP:ASSUMES: float32 kernels.
# CEP:COST: one enumeration.
# CEP:EVIDENCE: CI; Lean counterpart formal/PrnCore/Regression.lean theorem regression_MarginalC.
# CEP:SECURITY: no untrusted input.
def test_marginal_c_one():
    graph = build_regression_graph()
    marginals = query_marginals(graph)
    p_c_one = float(marginals[2][1])
    assert abs(p_c_one - K_P_C_ONE_EXACT) < K_FLOAT_TOLERANCE


# CEP:WHAT: P(A=1 | C=1) through the conditional kernel equals 74/113 and the joint P(A=1, C=1) implied by the conditional times P(C=1) equals 37/125.
# CEP:WHY: The second half of the design.md initial test problem; the Lean counterpart theorems regression_JointAOneCOne and regression_ConditionalAOneGivenCOne certify the exact fractions.
# CEP:STATUS: complete
# CEP:FAILURE: disagreement with the fractions fails.
# CEP:ASSUMES: float32 kernels.
# CEP:COST: one conditional query.
# CEP:EVIDENCE: CI; formal/PrnCore/Regression.lean.
# CEP:SECURITY: no untrusted input.
def test_joint_a_one_c_one_and_conditional():
    graph = build_regression_graph()
    conditional = query_conditional(graph, {2: 1})
    p_a_one_given_c_one = float(jnp.sum(conditional[1]))
    assert abs(p_a_one_given_c_one - K_P_A_ONE_GIVEN_C_ONE_EXACT) < K_FLOAT_TOLERANCE
    joint = p_a_one_given_c_one * K_P_C_ONE_EXACT
    assert abs(joint - K_P_A_ONE_C_ONE_EXACT) < K_FLOAT_TOLERANCE
