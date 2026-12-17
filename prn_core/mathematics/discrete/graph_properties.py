# CEP:FILE: prn_core/mathematics/discrete/graph_properties.py
# CEP:WHAT: Exact predicates of simple undirected graphs given as zero-one adjacency matrices: structural validation (square, symmetric, zero diagonal, zero-one entries), vertex degrees as row sums, the handshake-lemma evenness of the degree sum, and the edge count as half the degree sum.
# CEP:WHY: design.md section 46 category PRN-Math-Discrete lists graph theory among the benchmarked discrete capabilities and the design.md section 14 discrete mathematics block lists graph properties as a symbolic-engine capability, and the handshake lemma makes these checks finite exact predicates rather than approximations.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: validate_adjacency raises ValueError for a non-sequence row (rather than leaking a TypeError), for a ragged or otherwise non-square matrix, for an entry that is not an exact int zero or one (bools and floats are rejected rather than silently coerced), for a nonzero diagonal, and for an asymmetric pair of entries; handshake_sum_is_even and edge_count_from_degrees raise ValueError for a non-int or negative degree, and edge_count_from_degrees raises ValueError for an odd degree sum because an odd sum admits no simple graph by the handshake lemma.
# CEP:ASSUMES: The adjacency matrix of the empty graph has zero rows and is accepted; every entry is an int zero or one, enforced by the explicit entry type-and-value scan, and degrees are ints validated by the type-and-nonnegativity checks.
# CEP:COST: validate_adjacency and degrees_from_adjacency are quadratic in the number of vertices; the degree-sum functions are linear in the number of vertices.
# CEP:EVIDENCE: tests/test_discrete_math.py (the adjacency validation, degree, handshake, and edge-count tests).
# CEP:SECURITY: no untrusted input; deterministic.

"""Exact graph predicates for design.md section 46 PRN-Math-Discrete."""

# The parity divisor of the handshake lemma: the degree sum is twice the edge count.
K_TWO: int = 2


# CEP:WHAT: The exact-int type gate shared by this module's public functions: it raises ValueError for any input that is not an int, with bools and floats explicitly rejected.
# CEP:WHY: Python treats True == 1 and 1.0 == 1 as equal, so an equality-only zero-one scan would silently accept boolean and float adjacency entries and then return float degrees from a module documented as exact-integer predicates; the explicit type gate keeps the claimed enforcement real.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the parameter when the value is not an int (bools are ints by subclassing and are rejected by their own check).
# CEP:ASSUMES: value is any Python object; the check is total.
# CEP:COST: constant-time isinstance checks.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_validate_adjacency_rejects_malformed_matrices and the type-rejection tests.
# CEP:SECURITY: no untrusted input.
def _require_int(value, parameter_name):
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(parameter_name + " must be an exact int")
    return value


# CEP:ID: CS-415
# CEP:WHAT: Validates that a list of lists is the adjacency matrix of a simple undirected graph with one row-shape pass and one upper-triangle traversal with the row hoisted to a local and the entry and mirror type-and-range checks inlined, preserving the four documented defect rejections; promoted by the first PRN-SI self-improvement cycle (si_agent/candidates/graph_validation_candidate.py, experiment experiments/exp03_self_improvement.py) after the differential battery and the acceptance decision, replacing the four-pass traversal recorded in that artifact's baseline snapshot.
# CEP:WHY: design.md Part XX section 84.5 and the first cycle's acceptance record: the candidate halves the cell visits of the entry pass and removes the per-cell helper call while the differential battery (exhaustive to four vertices plus seeded random to three hundred) establishes verdict and single-defect message identity with the pre-cycle baseline.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError for a row that is not a list or tuple (rather than leaking a TypeError), for a row whose length differs from the row count, for an entry that is not an exact int zero or one (bools and floats rejected), for a nonzero diagonal entry, and for a pair of mirrored entries that differs.
# CEP:ASSUMES: The zero-row matrix of the empty graph is valid, and the entries are exact ints, enforced by the explicit type-and-zero-one checks.
# CEP:COST: one upper-triangle traversal (half n squared plus n cells) plus the shape pass; quadratic in the number of vertices.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_validate_adjacency_accepts_literal_graphs and test_validate_adjacency_rejects_malformed_matrices; the cycle record in experiments/si_ledger.json.
# CEP:SECURITY: no untrusted input; deterministic.
def validate_adjacency(adjacency: list[list[int]]) -> None:
    size = len(adjacency)
    for row_index in range(size):
        row = adjacency[row_index]
        if not isinstance(row, (list, tuple)):
            raise ValueError(
                f"adjacency rows must be lists or tuples: row {row_index} has type"
                f" {type(row).__name__}"
            )
        if len(row) != size:
            raise ValueError(
                f"adjacency matrix must be square: row {row_index} has length"
                f" {len(row)} but the matrix has {size} rows"
            )
    for row_index in range(size):
        row = adjacency[row_index]
        for column_index in range(row_index, size):
            entry = row[column_index]
            if not isinstance(entry, int) or isinstance(entry, bool):
                raise ValueError(
                    "adjacency entry at row "
                    f"{row_index} and column {column_index} must be an exact int"
                )
            if entry not in (0, 1):
                raise ValueError(
                    f"adjacency entries must be zero or one: entry {entry} at"
                    f" row {row_index} and column {column_index}"
                )
            if column_index == row_index:
                if entry != 0:
                    raise ValueError(
                        f"adjacency diagonal must be zero: entry {entry} at"
                        f" row {row_index} and column {column_index}"
                    )
            else:
                mirror = adjacency[column_index][row_index]
                if not isinstance(mirror, int) or isinstance(mirror, bool):
                    raise ValueError(
                        "adjacency entry at row "
                        f"{column_index} and column {row_index} must be an exact int"
                    )
                if mirror not in (0, 1):
                    raise ValueError(
                        f"adjacency entries must be zero or one: entry {mirror} at"
                        f" row {column_index} and column {row_index}"
                    )
                if mirror != entry:
                    raise ValueError(
                        f"adjacency matrix must be symmetric: the entries at row"
                        f" {row_index} column {column_index} and row {column_index}"
                        f" column {row_index} differ"
                    )
    return None


# CEP:WHAT: Computes the vertex degrees of a validated adjacency matrix as its row sums.
# CEP:WHY: design.md section 14 discrete mathematics lists graph properties; the degree sequence is the input of the handshake-lemma predicates, and validation first keeps the row sums meaningful.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError exactly when validate_adjacency does, because validation runs first.
# CEP:ASSUMES: The adjacency matrix passes validate_adjacency, enforced by calling it before the row sums.
# CEP:COST: quadratic in the number of vertices.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_degrees_match_hand_computed_sums.
# CEP:SECURITY: no untrusted input.
def degrees_from_adjacency(adjacency: list[list[int]]) -> list[int]:
    validate_adjacency(adjacency)
    return [sum(row) for row in adjacency]


# CEP:WHAT: Decides whether a degree sequence has an even degree sum, the parity half of the handshake lemma.
# CEP:WHY: design.md section 46 PRN-Math-Discrete benchmarks graph-theoretic predicates; the handshake lemma states that the degree sum of every simple graph is even, so this predicate is the cheap first graphicality check.
# CEP:STATUS: complete
# CEP:FAILURE: A non-int or negative degree raises ValueError carrying the offending value, because no simple graph has a negative vertex degree.
# CEP:ASSUMES: degrees are ints enforced by the type gate; nonnegativity is enforced by an explicit check, and the empty sequence has sum zero and is even.
# CEP:COST: linear in the number of degrees.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_handshake_sum_is_even_for_graphical_and_odd_for_nongraphical and test_handshake_rejects_negative_degrees.
# CEP:SECURITY: no untrusted input.
def handshake_sum_is_even(degrees: list[int]) -> bool:
    for degree in degrees:
        _require_int(degree, "degree")
        if degree < 0:
            raise ValueError(f"degrees must be nonnegative: {degree}")
    return sum(degrees) % K_TWO == 0


# CEP:ID: CS-180
# CEP:WHAT: Computes the edge count of a degree sequence as its degree sum halved, the counting half of the handshake lemma.
# CEP:WHY: design.md section 46 PRN-Math-Discrete benchmarks exact graph quantities; halving the degree sum counts the edges of a simple graph, and an odd sum is rejected because no simple graph has it.
# CEP:STATUS: complete
# CEP:FAILURE: A non-int or negative degree raises ValueError carrying the offending value, and an odd degree sum raises ValueError naming the handshake lemma, because an odd sum admits no simple graph.
# CEP:ASSUMES: degrees are ints enforced by the type gate; nonnegativity is enforced by an explicit check, and the empty sequence has sum zero and yields zero edges.
# CEP:COST: linear in the number of degrees.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_edge_count_matches_hand_computed_edge_totals and test_edge_count_rejects_odd_sum_and_negative_degrees.
# CEP:SECURITY: no untrusted input.
def edge_count_from_degrees(degrees: list[int]) -> int:
    for degree in degrees:
        _require_int(degree, "degree")
        if degree < 0:
            raise ValueError(f"degrees must be nonnegative: {degree}")
    total = sum(degrees)
    if total % K_TWO != 0:
        raise ValueError(
            f"degree sum {total} is odd, so no simple graph has this degree"
            " sequence by the handshake lemma"
        )
    return total // K_TWO
