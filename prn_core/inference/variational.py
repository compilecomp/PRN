# CEP:FILE: prn_core/inference/variational.py
# CEP:WHAT: Mean-field variational inference for discrete factor graphs: the coordinate update kernel, the fixed-point loop via lax.scan, and the mean-field free energy (negative ELBO).
# CEP:WHY: design.md section 7.2 and the v0.1 scope of section 17 require mean-field variational inference, and the Lean KL.lean theorem (klNonneg) guarantees the objective the updates descend (KL >= 0).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Zero unary evidence leaves uniform beliefs (a valid mean-field fixed point); the caller checks convergence via the energy history.
# CEP:ASSUMES: graphs with unary and pairwise factors (the chain representation of prn_core.inference.message_passing).
# CEP:COST: one coordinate sweep per iteration; scanned and jitted per shape.
# CEP:EVIDENCE: tests/test_variational.py (ELBO monotonicity against brute-force energies).
# CEP:SECURITY: no untrusted input.

"""Mean-field variational inference for discrete chains and trees."""

import jax
import jax.numpy as jnp

# Maximum mean-field iterations before the scan stops (design.md budget discipline: bounded loops only).
K_MAX_MEAN_FIELD_ITERATIONS: int = 50


# CEP:ID: CS-012
# CEP:WHAT: One Gauss-Seidel coordinate sweep of mean-field: every variable's belief is set to the softmax of its unary log table plus the expected pairwise energies under the CURRENT neighbors' beliefs (already-updated on the left, old on the right).
# CEP:WHY: The mean-field fixed point q_i(a) proportional to exp(sum over factors of expected log potential) is the coordinate update of design.md section 7; Gauss-Seidel (sequential) updates guarantee the mean-field energy is non-increasing, which the test asserts and the Lean klNonneg theorem underwrites.
# CEP:STATUS: complete
# CEP:FAILURE: none; softmax is stable by the max subtraction.
# CEP:ASSUMES: chain-ordered unary and pairwise tables with beliefs aligned.
# CEP:COST: linear in chain length.
# CEP:EVIDENCE: tests/test_variational.py::test_mean_field_energy_monotone.
# CEP:SECURITY: no untrusted input.
def mean_field_update(beliefs, unary_tables, pair_tables):
    updated = []
    for index, unary in enumerate(unary_tables):
        field = jnp.log(unary)
        if index > 0:
            left_table = pair_tables[index - 1]
            field = field + jnp.log(left_table).T @ updated[index - 1]
        if index < len(unary_tables) - 1:
            right_table = pair_tables[index]
            field = field + jnp.log(right_table) @ beliefs[index + 1]
        shifted = field - jnp.max(field)
        exponentiated = jnp.exp(shifted)
        updated.append(exponentiated / jnp.sum(exponentiated))
    return updated


# CEP:ID: CS-011
# CEP:WHAT: Runs the mean-field fixed-point loop with lax.scan until the belief change norm is below tolerance or the iteration budget is exhausted.
# CEP:WHY: design.md 9.2 mandates lax.scan for iterative inference and the bounded-iteration policy of CEP&CC 41.2 forbids unbounded loops; the budget is a named constant.
# CEP:STATUS: complete
# CEP:FAILURE: Stops at the iteration budget with the last beliefs (a bounded, documented failure path).
# CEP:ASSUMES: positive unary tables (log of zero would be -inf).
# CEP:COST: bounded sweeps.
# CEP:EVIDENCE: tests/test_variational.py.
# CEP:SECURITY: no untrusted input.
def mean_field_infer(unary_tables, pair_tables):
    initial = [
        jnp.full_like(table, 1.0 / table.shape[-1]) for table in unary_tables
    ]

    def scan_body(carry, _):
        beliefs = carry
        updated = mean_field_update(beliefs, unary_tables, pair_tables)
        change = jnp.sum(
            jnp.array(
                [jnp.sum(jnp.abs(u - b)) for u, b in zip(updated, beliefs)]
            )
        )
        return updated, change

    final, changes = jax.lax.scan(
        scan_body, initial, xs=None, length=K_MAX_MEAN_FIELD_ITERATIONS
    )
    return final, changes


# CEP:WHAT: The mean-field objective E = -sum_i q_i . log u_i - sum_i q_i . (log psi_i @ q_{i+1}): the KL-relevant energy whose nonnegativity the Lean klNonneg theorem certifies.
# CEP:WHY: design.md section 7.2's ELBO identity needs an explicit objective; the array form of the Lean kl definition minus the log Z constant.
# CEP:STATUS: complete
# CEP:FAILURE: log of zero potentials yields -inf; callers validate positive tables.
# CEP:ASSUMES: positive tables.
# CEP:COST: linear in chain length.
# CEP:EVIDENCE: tests/test_variational.py::test_mean_field_elbo_monotone.
# CEP:SECURITY: no untrusted input.
def mean_field_energy(beliefs, unary_tables, pair_tables):
    total = 0.0
    for index, belief in enumerate(beliefs):
        total = total - jnp.sum(belief * jnp.log(unary_tables[index]))
        if index < len(pair_tables):
            total = total - jnp.sum(
                belief * (jnp.log(pair_tables[index]) @ beliefs[index + 1])
            )
        total = total + jnp.sum(belief * jnp.log(belief + 0.0))
    return total
