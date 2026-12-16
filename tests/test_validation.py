# CEP:FILE: tests/test_validation.py
# CEP:WHAT: Tests of the graph validation airlock: valid graphs produce no violations and malformed graphs (scope out of range, arity mismatch, duplicate scope entries, non-positive domains) produce exactly the documented violations.
# CEP:WHY: CEP&CC 64.2 makes the airload the trust boundary; design.md Level 1 requires valid scopes and edges; these tests are the adversarial distribution of the airlock.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any missing violation text fails the test.
# CEP:ASSUMES: none.
# CEP:COST: constant-size graphs.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input tests of the future trust boundary.

"""Validation airlock tests."""

import numpy as np

from prn_core.graph.graph import make_graph
from prn_core.graph.validation import validate_graph

# Fixture constants (named per the CEP&CC magic-number ban).
K_UNIF_05: float = 0.5
K_UNIT: float = 1.0


# Binary domain size used by the test graphs.
K_BINARY_DOMAIN: int = 2


# CEP:WHAT: The design.md regression chain passes the airlock with no violations.
# CEP:WHY: The airlock must accept valid graphs (the negative tests below prove it is not vacuous).
# CEP:STATUS: complete
# CEP:FAILURE: any violation fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_valid_graph_has_no_violations():
    prior = np.ones(K_BINARY_DOMAIN, dtype=np.float32) / K_BINARY_DOMAIN
    graph = make_graph(
        [K_BINARY_DOMAIN, K_BINARY_DOMAIN], [([0], prior), ([0, 1], np.ones((2, 2)))]
    )
    assert validate_graph(graph) == []


# CEP:WHAT: A scope index beyond the variable count is reported.
# CEP:WHY: Level 1 graph correctness: every edge connects an existing variable.
# CEP:STATUS: complete
# CEP:FAILURE: a missing report fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: adversarial input.
def test_scope_out_of_range_is_reported():
    graph = make_graph([K_BINARY_DOMAIN], [([1], np.ones(2))])
    violations = validate_graph(graph)
    assert any("outside 0..0" in text for text in violations)


# CEP:WHAT: A factor table whose axis count differs from its scope arity is reported.
# CEP:WHY: The scope-adjacency contract of design.md section 2 requires table axes to match scopes exactly.
# CEP:STATUS: complete
# CEP:FAILURE: a missing report fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: adversarial input.
def test_arity_mismatch_is_reported():
    graph = make_graph([K_BINARY_DOMAIN], [([0], np.ones((2, 2)))])
    violations = validate_graph(graph)
    assert any("does not match table axes" in text for text in violations)


# CEP:WHAT: Duplicate scope entries are reported.
# CEP:WHY: A factor with a repeated variable would double-count the scope axis and break the scope-edge iff.
# CEP:STATUS: complete
# CEP:FAILURE: a missing report fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: adversarial input.
def test_duplicate_scope_entries_are_reported():
    graph = make_graph([K_BINARY_DOMAIN], [([0, 0], np.ones((2, 2)))])
    violations = validate_graph(graph)
    assert any("duplicates" in text for text in violations)


# CEP:WHAT: A non-positive domain size is reported.
# CEP:WHY: Domain sizes must be positive for the enumeration to be non-empty.
# CEP:STATUS: complete
# CEP:FAILURE: a missing report fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: adversarial input.
def test_non_positive_domain_is_reported():
    graph = make_graph([0], [([0], np.ones(1))])
    violations = validate_graph(graph)
    assert any("non-positive domain size" in text for text in violations)


# CEP:WHAT: The model facade raises ValueError on an invalid graph instead of returning a half-validated model.
# CEP:WHY: The loud-failure contract of CEP&CC 64.2 and 66.3: no silent fallback to an unvalidated kernel path.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: adversarial input through the facade.
def test_build_model_rejects_invalid_graph():
    from prn_core.models.prn import build_model

    try:
        build_model([K_BINARY_DOMAIN], [([1], np.ones(2))])
    except ValueError as error:
        assert "invalid factor graph" in str(error)
    else:
        raise AssertionError("build_model accepted an invalid graph")
