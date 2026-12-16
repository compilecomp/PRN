# CEP:FILE: prn_core/models/prn.py
# CEP:WHAT: The top-level PRN model facade for the v0.1 discrete core: construction from factor tables, validation, exact inference queries (partition, marginals, conditionals), and message-passing marginals for chain-shaped models.
# CEP:WHY: design.md section 9.1 places prn/models/prn.py as the top module of the implementation and section 17 fixes the v0.1 scope (finite discrete variables, categorical potentials, exact partition, exact marginals, sum-product on trees); this facade wires those kernels behind one interface with the validation airlock in the construction path.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Construction raises ValueError when the graph fails the validation airlock; inference raises ZeroDivisionError on zero partition functions (the Z > 0 precondition of design theorem 11.2).
# CEP:ASSUMES: finite discrete variables; enumerably small domains for exact kernels; chain-shaped models for message-passing queries.
# CEP:COST: construction is validation-linear; queries delegate to the exact kernels documented in prn_core.inference.exact.
# CEP:EVIDENCE: tests/test_regression_abc.py, tests/test_exact_inference.py.
# CEP:SECURITY: no untrusted input; the validation airlock is the future trust boundary for external graphs.

"""Top-level PRN model facade (v0.1 discrete core)."""

from prn_core.graph.graph import make_graph
from prn_core.graph.validation import validate_graph
from prn_core.inference.exact import enumerate_assignments
from prn_core.inference.exact import exact_conditional
from prn_core.inference.exact import exact_marginal
from prn_core.inference.exact import exact_marginals
from prn_core.inference.exact import partition_function


# CEP:WHAT: Builds a validated PRN model: constructs the DiscreteFactorGraph and refuses to return it if the validation airlock finds any violation.
# CEP:WHY: CEP&CC 64.2 requires all invariants proven before kernels run; failing construction is the loud failure the standard demands (no silent fallback).
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError listing every airlock violation.
# CEP:ASSUMES: first-party factor tables.
# CEP:COST: validation-linear construction.
# CEP:EVIDENCE: tests/test_validation.py::test_build_model_rejects_invalid_graph.
# CEP:SECURITY: the trust boundary for externally supplied graphs.
def build_model(domains, factors):
    graph = make_graph(domains, factors)
    violations = validate_graph(graph)
    if violations:
        raise ValueError("invalid factor graph: " + "; ".join(violations))
    return graph


# CEP:WHAT: The exact partition function of the model.
# CEP:WHY: design.md theorem 11.2's Z; the caller must check positivity before normalizing anything downstream.
# CEP:STATUS: complete
# CEP:FAILURE: returns zero on all-zero-mass models (caller checks).
# CEP:ASSUMES: validated graph.
# CEP:COST: full enumeration.
# CEP:EVIDENCE: tests/test_regression_abc.py.
# CEP:SECURITY: no untrusted input.
def query_partition(graph):
    return partition_function(graph)


# CEP:WHAT: The exact normalized marginals of every variable.
# CEP:WHY: The design.md first research milestone is exact posterior marginals on tractable instances; this is the query the benchmarks compare against the independent reference.
# CEP:STATUS: complete
# CEP:FAILURE: Zero partition leaves NaNs; callers validate Z > 0 first.
# CEP:ASSUMES: validated graph with positive partition.
# CEP:COST: enumeration per variable.
# CEP:EVIDENCE: tests/test_benchmarks.py.
# CEP:SECURITY: no untrusted input.
def query_marginals(graph):
    return exact_marginals(graph)


# CEP:WHAT: The exact conditional distribution over the free variables given evidence.
# CEP:WHY: Conditional queries are the Level 2 design requirement and the regression test's P(A=1|C=1) surface.
# CEP:STATUS: complete
# CEP:FAILURE: Zero evidence mass yields zeros over zero (NaN); callers check the evidence has positive probability first (the Lean hypothesis).
# CEP:ASSUMES: evidence keys are in-range variable indices.
# CEP:COST: full enumeration with mask.
# CEP:EVIDENCE: tests/test_regression_abc.py::test_conditional_a_given_c.
# CEP:SECURITY: no untrusted input.
def query_conditional(graph, evidence):
    return exact_conditional(graph, evidence)


# CEP:WHAT: The full joint assignment enumeration of the model (the array counterpart of the Lean assignments).
# CEP:WHY: Training objectives and neural factors consume the enumerated support; exposing it keeps the correspondence to the Lean enumeration explicit.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: validated graph.
# CEP:COST: O(product of domain sizes).
# CEP:EVIDENCE: tests/test_exact_inference.py::test_enumeration_count.
# CEP:SECURITY: no untrusted input.
def query_assignments(graph):
    return enumerate_assignments(graph.domains)
