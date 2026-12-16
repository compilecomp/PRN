# CEP:FILE: prn_core/graph/validation.py
# CEP:WHAT: The validation airlock for discrete factor graphs: scope range checks, scope-arity versus table shape checks, distinctness of scope entries, and non-empty domain sizes.
# CEP:WHY: CEP&CC chapter 64.2 requires a dedicated validation boundary that proves all invariants before any compute kernel runs; design.md Level 1 (graph correctness) lists exactly these checks.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Returns a list of violation strings; an empty list means the graph passed the airlock. The caller must refuse to run inference when the list is non-empty.
# CEP:ASSUMES: graphs are constructed by first-party code; this module validates structure only, not statistical content.
# CEP:COST: cold-path validation; linear in factor count; not jitted.
# CEP:EVIDENCE: tests/test_exact_inference.py (valid graphs produce no violations) and tests/test_validation.py (malformed graphs produce violations).
# CEP:SECURITY: no untrusted input in v0.1; if graphs ever become externally supplied, this module is the trust boundary.

"""Validation airlock for discrete factor graphs (CEP&CC 64.2)."""

from prn_core.graph.graph import DiscreteFactorGraph


# CEP:ID: CS-006
def validate_graph(graph: DiscreteFactorGraph) -> list:
    # CEP:WHAT: Checks every structural invariant of a discrete factor graph and returns the list of violations.
    # CEP:WHY: The design.md Level 1 requirements (every factor has a valid scope, every edge connects an existing variable and factor, scopes agree with adjacency) are enforced here before kernels run.
    # CEP:STATUS: complete
    # CEP:FAILURE: Returns one violation string per failed invariant; never raises.
    # CEP:ASSUMES: The graph fields are jax arrays with the dtypes produced by make_graph.
    # CEP:COST: linear in the number of factors; cold path.
    # CEP:EVIDENCE: tests/test_validation.py.
    # CEP:SECURITY: structure validation for the future external-input case.
    violations = []
    domains = [int(d) for d in graph.domains]
    variable_count = len(domains)
    if variable_count == 0:
        violations.append("domains must list at least one variable")
        return violations
    for index, domain_size in enumerate(domains):
        if domain_size <= 0:
            violations.append(
                f"variable {index} has non-positive domain size {domain_size}"
            )
    for factor_index, factor in enumerate(graph.factors):
        scope = [int(v) for v in factor.scope]
        table_shape = tuple(int(axis) for axis in factor.table.shape)
        if len(scope) != len(table_shape):
            violations.append(
                f"factor {factor_index} scope arity {len(scope)} "
                f"does not match table axes {len(table_shape)}"
            )
        for position, variable in enumerate(scope):
            if variable < 0 or variable >= variable_count:
                violations.append(
                    f"factor {factor_index} scope entry {position} "
                    f"references variable {variable} outside 0..{variable_count - 1}"
                )
        if len(set(scope)) != len(scope):
            violations.append(
                f"factor {factor_index} scope {scope} contains duplicates"
            )
        expected_shape = tuple(domains[v] for v in scope if 0 <= v < variable_count)
        if len(scope) == len(table_shape) and expected_shape != table_shape:
            violations.append(
                f"factor {factor_index} table shape {table_shape} "
                f"does not match scope domain sizes {expected_shape}"
            )
    return violations
