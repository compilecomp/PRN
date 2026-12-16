# CEP:FILE: prn_core/graph/graph.py
# CEP:WHAT: The factor graph data structures of the PRN JAX implementation: FactorSpec (a scope plus a categorical potential table) and DiscreteFactorGraph (positional variable domains plus the factor list).
# CEP:WHY: design.md section 2 makes the factor graph the canonical probabilistic model representation and section 9.1 places this module at prn/graph/graph.py; the structures are immutable PyTrees (NamedTuple plus a list of tables) so JAX transformations stay functional per section 9.2.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Construction performs no validation; validation lives in prn_core.graph.validation (the validation airlock) and callers must run it before inference.
# CEP:ASSUMES: Domains are finite and positional (variable i has domains[i] states); factor tables have one axis per scope variable in scope order.
# CEP:COST: data structures only; every later kernel is jax.jit compiled per shape.
# CEP:EVIDENCE: tests/test_exact_inference.py and tests/test_regression_abc.py.
# CEP:SECURITY: no untrusted input; graphs are constructed by first-party code and tests.

"""Factor graph structures for the PRN discrete core.

This module is the JAX counterpart of the Lean structures ``Factor`` and
``FactorGraph`` in ``formal/PrnCore/Basic.lean``. See ``docs/correspondence.md``
for the definition-by-definition mapping.
"""

from typing import NamedTuple

import jax.numpy as jnp

# Padding value for flattened scope representations; never a valid variable index.
K_SCOPE_PAD: int = -1


class FactorSpec(NamedTuple):
    # CEP:WHAT: One factor: variable scope indices and the categorical potential table with one axis per scope variable.
    # CEP:WHY: A flat NamedTuple keeps the factor a PyTree leaf pair so vmap and jit can close over it without wrapper classes.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; validation is external by design.
    # CEP:ASSUMES: scope entries are distinct and below the variable count; table shape equals the domain sizes of the scope.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_exact_inference.py.
    # CEP:SECURITY: no untrusted input.
    scope: jnp.ndarray
    table: jnp.ndarray


class DiscreteFactorGraph(NamedTuple):
    # CEP:WHAT: A discrete factor graph: variable domain sizes and the list of factor specifications.
    # CEP:WHY: design.md section 2 defines G = (V, F, E) with scopes; the positional domains list plus the factor list is the minimal PyTree encoding of it.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; run prn_core.graph.validation.validate_graph before inference.
    # CEP:ASSUMES: positional variables; all domains finite.
    # CEP:COST: data only; inference kernels jit per shape.
    # CEP:EVIDENCE: tests/test_exact_inference.py, tests/test_message_passing.py.
    # CEP:SECURITY: no untrusted input.
    domains: jnp.ndarray
    factors: list


# CEP:WHAT: Builds a DiscreteFactorGraph from a domain size list and factor specifications, normalizing both to jax arrays.
# CEP:WHY: A single constructor keeps array dtype normalization (int32 scopes, float32 tables) in one place so kernels see uniform shapes.
# CEP:STATUS: complete
# CEP:FAILURE: Raises no error of its own; invalid inputs surface in validation.
# CEP:ASSUMES: inputs are trusted first-party data.
# CEP:COST: constant-time construction; no jit benefit at this size.
# CEP:EVIDENCE: used by every test module.
# CEP:SECURITY: no untrusted input.
def make_graph(domains, factors):
    domains_array = jnp.asarray(domains, dtype=jnp.int32)
    factor_specs = [
        FactorSpec(
            scope=jnp.asarray(scope, dtype=jnp.int32),
            table=jnp.asarray(table, dtype=jnp.float32),
        )
        for scope, table in factors
    ]
    return DiscreteFactorGraph(domains=domains_array, factors=factor_specs)
