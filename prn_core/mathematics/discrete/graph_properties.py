# CEP:FILE: prn_core/mathematics/discrete/graph_properties.py
# CEP:WHAT: Exact predicates of simple undirected graphs given as zero-one adjacency matrices: structural validation (square, symmetric, zero diagonal, zero-one entries), vertex degrees as row sums, the handshake-lemma evenness of the degree sum, and the edge count as half the degree sum.
# CEP:WHY: design.md section 46 category PRN-Math-Discrete lists graph theory among the benchmarked discrete capabilities and the design.md section 14 discrete mathematics block lists graph properties as a symbolic-engine capability, and the handshake lemma makes these checks finite exact predicates rather than approximations.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: validate_adjacency raises ValueError for a ragged or otherwise non-square matrix, for an entry other than zero or one, for a nonzero diagonal, and for an asymmetric pair of entries; handshake_sum_is_even and edge_count_from_degrees raise ValueError for a negative degree, and edge_count_from_degrees raises ValueError for an odd degree sum because an odd sum admits no simple graph by the handshake lemma.
# CEP:ASSUMES: The adjacency matrix of the empty graph has zero rows and is accepted; every entry is an int zero or one, enforced by the explicit entry scan, and degrees are ints validated as nonnegative by explicit checks.
# CEP:COST: validate_adjacency and degrees_from_adjacency are quadratic in the number of vertices; the degree-sum functions are linear in the number of vertices.
# CEP:EVIDENCE: tests/test_discrete_math.py (the adjacency validation, degree, handshake, and edge-count tests).
# CEP:SECURITY: no untrusted input; deterministic.

"""Exact graph predicates for design.md section 46 PRN-Math-Discrete."""

# The parity divisor of the handshake lemma: the degree sum is twice the edge count.
K_TWO: int = 2


# CEP:ID: CS-135
# CEP:WHAT: Validates that a list of lists is the adjacency matrix of a simple undirected graph by checking squareness, zero-one entries, a zero diagonal, and symmetry, in that order.
# CEP:WHY: design.md section 14 requires every transformation to report its preconditions; this validator is the explicit precondition of the degree functions below, and each structural defect raises instead of being silently accepted.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError for a row whose length differs from the row count, for an entry outside zero and one, for a nonzero diagonal entry, and for a pair of mirrored entries that differs.
# CEP:ASSUMES: The zero-row matrix of the empty graph is valid, and the entries are ints, enforced by the explicit zero-one scan.
# CEP:COST: quadratic in the number of vertices.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_validate_adjacency_accepts_literal_graphs and test_validate_adjacency_rejects_malformed_matrices.
# CEP:SECURITY: no untrusted input.
def validate_adjacency(adjacency: list[list[int]]) -> None:
    size = len(adjacency)
    for row_index in range(size):
        row = adjacency[row_index]
        if len(row) != size:
            raise ValueError(
                f"adjacency matrix must be square: row {row_index} has length"
                f" {len(row)} but the matrix has {size} rows"
            )
    for row_index in range(size):
        for column_index in range(size):
            entry = adjacency[row_index][column_index]
            if entry not in (0, 1):
                raise ValueError(
                    f"adjacency entries must be zero or one: entry {entry} at"
                    f" row {row_index} and column {column_index}"
                )
    for position in range(size):
        diagonal_entry = adjacency[position][position]
        if diagonal_entry != 0:
            raise ValueError(
                f"adjacency diagonal must be zero: entry {diagonal_entry} at"
                f" row {position} and column {position}"
            )
    for row_index in range(size):
        for column_index in range(row_index + 1, size):
            if adjacency[row_index][column_index] != adjacency[column_index][row_index]:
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
# CEP:FAILURE: A negative degree raises ValueError carrying the offending value, because no simple graph has a negative vertex degree.
# CEP:ASSUMES: degrees are ints; nonnegativity is enforced by an explicit check, and the empty sequence has sum zero and is even.
# CEP:COST: linear in the number of degrees.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_handshake_sum_is_even_for_graphical_and_odd_for_nongraphical and test_handshake_rejects_negative_degrees.
# CEP:SECURITY: no untrusted input.
def handshake_sum_is_even(degrees: list[int]) -> bool:
    for degree in degrees:
        if degree < 0:
            raise ValueError(f"degrees must be nonnegative: {degree}")
    return sum(degrees) % K_TWO == 0


# CEP:WHAT: Computes the edge count of a degree sequence as its degree sum halved, the counting half of the handshake lemma.
# CEP:WHY: design.md section 46 PRN-Math-Discrete benchmarks exact graph quantities; halving the degree sum counts the edges of a simple graph, and an odd sum is rejected because no simple graph has it.
# CEP:STATUS: complete
# CEP:FAILURE: A negative degree raises ValueError carrying the offending value, and an odd degree sum raises ValueError naming the handshake lemma, because an odd sum admits no simple graph.
# CEP:ASSUMES: degrees are ints; nonnegativity is enforced by an explicit check, and the empty sequence has sum zero and yields zero edges.
# CEP:COST: linear in the number of degrees.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_edge_count_matches_hand_computed_edge_totals and test_edge_count_rejects_odd_sum_and_negative_degrees.
# CEP:SECURITY: no untrusted input.
def edge_count_from_degrees(degrees: list[int]) -> int:
    for degree in degrees:
        if degree < 0:
            raise ValueError(f"degrees must be nonnegative: {degree}")
    total = sum(degrees)
    if total % K_TWO != 0:
        raise ValueError(
            f"degree sum {total} is odd, so no simple graph has this degree"
            " sequence by the handshake lemma"
        )
    return total // K_TWO
