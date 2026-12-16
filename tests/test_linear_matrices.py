# CEP:FILE: tests/test_linear_matrices.py
# CEP:WHAT: Exact rational matrix tests: hand-computed determinant, inverse, transpose, rank, and linear-system fixtures verified against the module without using it for ground truth, inverse-product identity checks in two and three dimensions, term-by-term solution satisfaction recomputed with plain Fraction arithmetic, and the declared invalid-input raises (ragged rows, empty input, non-sequence rows, float entries, boolean and unparseable-string entries, the exact-zero singular determinant, non-square determinant, singular inverse, dimension-mismatch product, malformed transpose and rank operands, mismatched solve vector, and a non-sequence solve vector).
# CEP:WHY: design.md section 14 (Linear algebra) lists matrix multiplication, determinants, matrix inverses under valid conditions, rank, and linear systems among the initial symbolic capabilities, and design.md section 46 places matrix operations and linear systems in the PRN-Math-Linear category of PRN-MathBench; design.md section 13.1 mandates exact arithmetic with no silent floating-point replacement, so every expected value here is a hand-computed exact Fraction fixture and the term-by-term equation checks recompute the residuals independently of the module under test.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any disagreement with a hand-computed fixture or any missing declared raise fails.
# CEP:ASSUMES: fractions.Fraction is the exact rational type of the standard library.
# CEP:COST: constant-size fixtures; a handful of exact eliminations.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Exact rational linear-algebra tests (design.md sections 14 and 46)."""

from fractions import Fraction

import pytest

from prn_core.mathematics.linear.matrix import matrix_determinant
from prn_core.mathematics.linear.matrix import matrix_from_rows
from prn_core.mathematics.linear.matrix import matrix_inverse
from prn_core.mathematics.linear.matrix import matrix_product
from prn_core.mathematics.linear.matrix import matrix_rank
from prn_core.mathematics.linear.matrix import matrix_transpose
from prn_core.mathematics.linear.matrix import solve_linear_system

# The two-by-two determinant fixture rows with the hand-computed determinant minus two.
K_DET_ROWS_TWO: tuple = ((Fraction(1), Fraction(2)), (Fraction(3), Fraction(4)))
K_DET_TWO_EXPECTED: Fraction = Fraction(-2)

# The same rows given as plain ints, exercising the constructor's int conversion.
K_DET_INT_ROWS: tuple = ((1, 2), (3, 4))

# The row-exchange permutation with the hand-computed determinant minus one.
K_SWAP_ROWS: tuple = ((Fraction(0), Fraction(1)), (Fraction(1), Fraction(0)))
K_SWAP_DET_EXPECTED: Fraction = Fraction(-1)

# The three-by-three fixture rows with the hand-computed determinant minus six.
K_DET_ROWS_THREE: tuple = ((Fraction(2), Fraction(0), Fraction(1)), (Fraction(1), Fraction(3), Fraction(2)), (Fraction(0), Fraction(4), Fraction(1)))
K_DET_THREE_EXPECTED: Fraction = Fraction(-6)

# The one-by-one scalar fixture whose determinant is the entry itself.
K_SCALAR_ROWS: tuple = ((Fraction(5),),)
K_SCALAR_DET_EXPECTED: Fraction = Fraction(5)

# String literal rows exercising the constructor's str conversion, with the expected exact matrix.
K_STRING_ROWS: tuple = (("1/2", "7"),)
K_STRING_EXPECTED: tuple = ((Fraction(1, 2), Fraction(7)),)

# The diagonal inverse fixture: the inverse of diag(two, four) is diag(one half, one quarter).
K_DIAGONAL_ROWS: tuple = ((Fraction(2), Fraction(0)), (Fraction(0), Fraction(4)))
K_DIAGONAL_INVERSE: tuple = ((Fraction(1, 2), Fraction(0)), (Fraction(0), Fraction(1, 4)))

# The dense two-by-two with determinant five and its hand-computed inverse in fifths.
K_DENSE_ROWS_TWO: tuple = ((Fraction(2), Fraction(1)), (Fraction(1), Fraction(3)))
K_DENSE_INVERSE_TWO: tuple = ((Fraction(3, 5), Fraction(-1, 5)), (Fraction(-1, 5), Fraction(2, 5)))

# Identity fixtures of both tested sizes.
K_IDENTITY_TWO: tuple = ((Fraction(1), Fraction(0)), (Fraction(0), Fraction(1)))
K_IDENTITY_THREE: tuple = ((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))

# The two-by-two system with the hand-computed solution (one quarter, one quarter).
K_SOLVE_ROWS_TWO: tuple = ((Fraction(3), Fraction(1)), (Fraction(1), Fraction(3)))
K_SOLVE_VECTOR_TWO: tuple = (Fraction(1), Fraction(1))
K_SOLVE_EXPECTED_TWO: tuple = (Fraction(1, 4), Fraction(1, 4))

# The three-by-three system right side, computed by hand as the fixture matrix times the expected solution.
K_SOLVE_VECTOR_THREE: tuple = (Fraction(7, 6), Fraction(-1, 6), Fraction(-7, 6))
K_SOLVE_EXPECTED_THREE: tuple = (Fraction(1, 2), Fraction(-1, 3), Fraction(1, 6))

# Rank fixtures: full rank three, a rank-two deficient three-by-three, a rank-two nonsquare, a rank-one multiple pair, and the zero matrix.
K_RANK_DEFICIENT_ROWS: tuple = ((Fraction(1), Fraction(2), Fraction(3)), (Fraction(2), Fraction(4), Fraction(6)), (Fraction(1), Fraction(1), Fraction(1)))
K_RANK_ONE_ROWS: tuple = ((Fraction(1), Fraction(2)), (Fraction(2), Fraction(4)))
K_RANK_NONSQUARE_ROWS: tuple = ((Fraction(1), Fraction(2), Fraction(3)), (Fraction(4), Fraction(5), Fraction(6)))
K_ZERO_ROWS: tuple = ((Fraction(0), Fraction(0)), (Fraction(0), Fraction(0)))
K_RANK_ZERO: int = 0
K_RANK_ONE: int = 1
K_RANK_TWO: int = 2
K_RANK_THREE: int = 3

# The nonsquare transpose fixture with its hand-computed transpose.
K_TRANSPOSE_ROWS: tuple = ((Fraction(1), Fraction(2), Fraction(3)), (Fraction(4), Fraction(5), Fraction(6)))
K_TRANSPOSE_EXPECTED: tuple = ((Fraction(1), Fraction(4)), (Fraction(2), Fraction(5)), (Fraction(3), Fraction(6)))

# Invalid-input fixtures: ragged rows, an empty row collection, a non-sequence row, float entries, and defective solve vectors.
K_RAGGED_ROWS: tuple = ((Fraction(1), Fraction(2)), (Fraction(3),))
K_EMPTY_ROWS: tuple = ()
K_NON_SEQUENCE_ROWS: tuple = ((Fraction(1), Fraction(2)), Fraction(3))
K_FLOAT_ROWS: tuple = ((1.5, 2),)
K_SHORT_VECTOR: tuple = (Fraction(1),)
K_INT_VECTOR: tuple = (1, 1)
K_ONES_VECTOR: tuple = (Fraction(1), Fraction(1))

# Constructor-conversion fixtures: a boolean entry, an unparseable string entry, and a zero-denominator string entry.
K_BOOL_ROWS: tuple = ((True,),)
K_UNPARSEABLE_STRING_ROWS: tuple = (("not a fraction",),)
K_ZERO_DENOMINATOR_ROWS: tuple = (("1/0",),)

# The exact zero determinant of the singular rank-one fixture.
K_ZERO_DETERMINANT: Fraction = Fraction(0)

# A right-side vector that is not a list or tuple for the solve rejection probe.
K_NON_SEQUENCE_VECTOR: str = "not a list"


# CEP:ID: CS-169
# CEP:WHAT: Verifies the constructor converts int, str, and Fraction entries into exact Fractions equal to the hand-written fixture values.
# CEP:WHY: design.md section 13.1 requires exact matrices built from supported literal forms without silent inexact conversion; the constructor is the single conversion point and must yield Fractions equal to the hand-computed fixtures.
# CEP:STATUS: complete
# CEP:FAILURE: any entry type or value disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_matrix_from_rows_converts_exact_entries():
    converted_ints = matrix_from_rows(K_DET_INT_ROWS)
    assert converted_ints[0][0] == K_DET_ROWS_TWO[0][0]
    assert converted_ints[0][1] == K_DET_ROWS_TWO[0][1]
    assert converted_ints[1][0] == K_DET_ROWS_TWO[1][0]
    assert converted_ints[1][1] == K_DET_ROWS_TWO[1][1]
    assert isinstance(converted_ints[0][0], Fraction)
    converted_strings = matrix_from_rows(K_STRING_ROWS)
    assert converted_strings == [list(row) for row in K_STRING_EXPECTED]
    converted_fractions = matrix_from_rows(K_DET_ROWS_TWO)
    assert converted_fractions == [list(row) for row in K_DET_ROWS_TWO]


# CEP:WHAT: Verifies determinants against hand-computed exact values: minus two for the two-by-two int fixture, minus six for the three-by-three fixture, minus one for the row-exchange permutation, and the entry itself for the one-by-one scalar.
# CEP:WHY: design.md section 14 lists determinants among the initial linear-algebra capabilities; the fixtures are hand-expanded by cofactors, the permutation case exercises the row-swap sign tracking, and the Fraction type of the result pins exactness.
# CEP:STATUS: complete
# CEP:FAILURE: any determinant disagreement or non-Fraction result fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_determinant_matches_hand_computed_values():
    assert matrix_determinant(matrix_from_rows(K_DET_INT_ROWS)) == K_DET_TWO_EXPECTED
    assert isinstance(matrix_determinant(matrix_from_rows(K_DET_ROWS_TWO)), Fraction)
    assert matrix_determinant(matrix_from_rows(K_DET_ROWS_THREE)) == K_DET_THREE_EXPECTED
    assert matrix_determinant(matrix_from_rows(K_SWAP_ROWS)) == K_SWAP_DET_EXPECTED
    assert matrix_determinant(matrix_from_rows(K_SCALAR_ROWS)) == K_SCALAR_DET_EXPECTED


# CEP:WHAT: Verifies inverses against hand-computed exact matrices: the diagonal inverse with reciprocal entries and the dense two-by-two inverse expressed in fifths.
# CEP:WHY: design.md section 14 lists matrix inverses under valid conditions; the two fixtures are computed by hand (reciprocals of the diagonal entries and the adjugate over determinant five) so the module is never its own ground truth.
# CEP:STATUS: complete
# CEP:FAILURE: any inverse entry disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_diagonal_inverse_is_exact_reciprocal():
    inverse = matrix_inverse(matrix_from_rows(K_DIAGONAL_ROWS))
    assert inverse == [list(row) for row in K_DIAGONAL_INVERSE]
    dense_inverse = matrix_inverse(matrix_from_rows(K_DENSE_ROWS_TWO))
    assert dense_inverse == [list(row) for row in K_DENSE_INVERSE_TWO]


# CEP:WHAT: Verifies that the product of a nonsingular matrix with its computed inverse equals the identity exactly, in both the two-by-two and the three-by-three case.
# CEP:WHY: design.md section 14 lists matrix multiplication and matrix inverses; the identity fixtures are hand-written, so an inexact or wrong inverse breaks the product equality at every entry.
# CEP:STATUS: complete
# CEP:FAILURE: any off-identity entry fails.
# CEP:ASSUMES: both fixture matrices have nonzero determinant (five and minus six).
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_product_with_inverse_is_identity():
    dense_two = matrix_from_rows(K_DENSE_ROWS_TWO)
    dense_three = matrix_from_rows(K_DET_ROWS_THREE)
    product_two = matrix_product(dense_two, matrix_inverse(dense_two))
    assert product_two == [list(row) for row in K_IDENTITY_TWO]
    product_three = matrix_product(dense_three, matrix_inverse(dense_three))
    assert product_three == [list(row) for row in K_IDENTITY_THREE]


# CEP:WHAT: Recomputes each equation's left side from the returned solution with plain Fraction arithmetic and asserts equality with the original right-side entry.
# CEP:WHY: The residual check is independent of the module under test: it multiplies the fixture rows by the solution term by term, so an inexact or wrong solve cannot satisfy the hand-computed right sides.
# CEP:STATUS: complete
# CEP:FAILURE: any residual disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: quadratic in the system size.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def _assert_solution_satisfies_rows(rows, vector, solution):
    for row_index in range(len(rows)):
        left_side = Fraction(0)
        for column_index in range(len(solution)):
            left_side += rows[row_index][column_index] * solution[column_index]
        assert left_side == vector[row_index]


# CEP:WHAT: Verifies that solve returns the hand-computed exact Fractions for the two-by-two and three-by-three systems and that every original equation is satisfied term by term.
# CEP:WHY: design.md section 14 lists linear systems and design.md section 13.1 mandates exact arithmetic; the expected solutions (one quarter twice, and one half, minus one third, one sixth) are hand-computed, and the residual recomputation proves the returned values satisfy the original equations without trusting the module for verification.
# CEP:STATUS: complete
# CEP:FAILURE: any solution or residual disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_solve_returns_exact_fractions_satisfying_equations():
    solution_two = solve_linear_system(matrix_from_rows(K_SOLVE_ROWS_TWO), list(K_SOLVE_VECTOR_TWO))
    assert solution_two == list(K_SOLVE_EXPECTED_TWO)
    _assert_solution_satisfies_rows(K_SOLVE_ROWS_TWO, K_SOLVE_VECTOR_TWO, solution_two)
    solution_three = solve_linear_system(matrix_from_rows(K_DET_ROWS_THREE), list(K_SOLVE_VECTOR_THREE))
    assert solution_three == list(K_SOLVE_EXPECTED_THREE)
    _assert_solution_satisfies_rows(K_DET_ROWS_THREE, K_SOLVE_VECTOR_THREE, solution_three)
    assert isinstance(solution_three[0], Fraction)


# CEP:WHAT: Verifies exact ranks against hand-determined values: full rank three for the nonsingular three-by-three, rank two for the deficient three-by-three and for the nonsquare full-row-rank fixture, rank one for the row-multiple pair, and rank zero for the zero matrix.
# CEP:WHY: design.md section 14 lists rank among the initial linear-algebra capabilities; the fixtures carry hand-determined ranks, and the rank-deficient case proves exact zeros are detected without any tolerance.
# CEP:STATUS: complete
# CEP:FAILURE: any rank disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_matrix_rank_exact_reductions():
    assert matrix_rank(matrix_from_rows(K_DET_ROWS_THREE)) == K_RANK_THREE
    assert matrix_rank(matrix_from_rows(K_RANK_DEFICIENT_ROWS)) == K_RANK_TWO
    assert matrix_rank(matrix_from_rows(K_RANK_NONSQUARE_ROWS)) == K_RANK_TWO
    assert matrix_rank(matrix_from_rows(K_RANK_ONE_ROWS)) == K_RANK_ONE
    assert matrix_rank(matrix_from_rows(K_ZERO_ROWS)) == K_RANK_ZERO


# CEP:WHAT: Verifies the transpose of the fixed nonsquare fixture equals the hand-computed column-to-row rearrangement and that transposing twice restores the original matrix.
# CEP:WHY: design.md section 14 matrix operations include the structural dual; the round-trip property on a two-by-three fixture checks both the transpose and its involution on a shape where the dimensions genuinely swap.
# CEP:STATUS: complete
# CEP:FAILURE: any transpose entry or round-trip disagreement fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_transpose_round_trip_on_nonsquare_matrix():
    original = matrix_from_rows(K_TRANSPOSE_ROWS)
    transposed = matrix_transpose(original)
    assert transposed == [list(row) for row in K_TRANSPOSE_EXPECTED]
    assert len(transposed) == len(K_TRANSPOSE_EXPECTED)
    round_trip = matrix_transpose(transposed)
    assert round_trip == [list(row) for row in K_TRANSPOSE_ROWS]
    assert round_trip == original


# CEP:WHAT: Verifies that ragged rows, an empty row collection, and a non-sequence row raise ValueError at construction.
# CEP:WHY: design.md 13.1 exactness and the failure discipline require malformed matrices to fail loudly with a specific message rather than being accepted or silently defaulted.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_ragged_rows_raise():
    with pytest.raises(ValueError, match="rectangular"):
        matrix_from_rows(K_RAGGED_ROWS)
    with pytest.raises(ValueError, match="non-empty"):
        matrix_from_rows(K_EMPTY_ROWS)
    with pytest.raises(ValueError, match="non-empty"):
        matrix_from_rows(K_NON_SEQUENCE_ROWS)


# CEP:WHAT: Verifies that a float entry raises ValueError at construction instead of being silently converted.
# CEP:WHY: design.md section 13.1 forbids floating-point arithmetic silently replacing exact arithmetic, so the constructor must reject the inexact type loudly at the boundary.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_float_entries_raise_on_construction():
    with pytest.raises(ValueError, match="int, str, and Fraction"):
        matrix_from_rows(K_FLOAT_ROWS)


# CEP:WHAT: Verifies that the determinant and the inverse of the nonsquare two-by-three fixture raise ValueError demanding a square matrix.
# CEP:WHY: Determinants and inverses are defined for square matrices only (design.md section 14 lists inverses under valid conditions), so a shape violation must fail loudly instead of producing a meaningless value.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_non_square_determinant_raises():
    with pytest.raises(ValueError, match="square"):
        matrix_determinant(matrix_from_rows(K_TRANSPOSE_ROWS))
    with pytest.raises(ValueError, match="square"):
        matrix_inverse(matrix_from_rows(K_TRANSPOSE_ROWS))


# CEP:WHAT: Verifies that the inverse of the rank-one row-multiple fixture and the solve of the singular system on the same matrix raise ValueError naming singularity.
# CEP:WHY: design.md section 14 permits inverses only under valid conditions and the failure discipline requires the singular case to surface as a declared failure; the zero pivot appears in every remaining row, which the message states.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_singular_inverse_raises():
    with pytest.raises(ValueError, match="singular"):
        matrix_inverse(matrix_from_rows(K_RANK_ONE_ROWS))
    with pytest.raises(ValueError, match="singular"):
        solve_linear_system(matrix_from_rows(K_RANK_ONE_ROWS), list(K_ONES_VECTOR))


# CEP:WHAT: Verifies that a product whose inner dimensions disagree raises ValueError and that a matrix holding non-Fraction entries is rejected by the operand validation.
# CEP:WHY: design.md section 14 matrix multiplication is defined only when the left column count equals the right row count, and design.md section 13.1 exactness requires operand validation to reject inexact entries loudly.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_dimension_mismatch_product_raises():
    with pytest.raises(ValueError, match="inner-dimension"):
        matrix_product(matrix_from_rows(K_TRANSPOSE_ROWS), matrix_from_rows(K_DENSE_ROWS_TWO))
    with pytest.raises(ValueError, match="Fraction entries"):
        matrix_product(K_DET_INT_ROWS, K_IDENTITY_TWO)


# CEP:WHAT: Verifies that a solve vector shorter than the matrix dimension and a solve vector holding int entries both raise ValueError.
# CEP:WHY: design.md section 14 linear systems require the right side to match the square matrix dimension, and design.md section 13.1 exactness requires every vector entry to be a Fraction so no silent conversion happens.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_mismatched_solve_vector_raises():
    with pytest.raises(ValueError, match="dimension mismatch"):
        solve_linear_system(matrix_from_rows(K_DENSE_ROWS_TWO), list(K_SHORT_VECTOR))
    with pytest.raises(ValueError, match="Fraction vector entries"):
        solve_linear_system(matrix_from_rows(K_DENSE_ROWS_TWO), list(K_INT_VECTOR))


# CEP:WHAT: The constructor's conversion gate rejects a boolean entry, an unparseable string entry, and a zero-denominator string entry, each with the documented ValueError.
# CEP:WHY: design.md section 13.1 requires the single conversion point to fail loudly on every unsupported literal form: a boolean entry must not silently become a zero-or-one rational, and a string that fractions.Fraction cannot parse or that denotes a zero denominator must be rejected at construction with the module's own ValueError instead of leaking the parser's error type.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise on any of the three fixtures fails.
# CEP:ASSUMES: each fixture carries exactly the one defect it probes.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_as_fraction_rejects_bool_and_unparseable_strings():
    with pytest.raises(ValueError, match="boolean"):
        matrix_from_rows(K_BOOL_ROWS)
    with pytest.raises(ValueError, match="cannot convert"):
        matrix_from_rows(K_UNPARSEABLE_STRING_ROWS)
    with pytest.raises(ValueError, match="cannot convert"):
        matrix_from_rows(K_ZERO_DENOMINATOR_ROWS)


# CEP:WHAT: The determinant of the singular rank-one fixture (one, two, two, four) is the exact zero Fraction rather than a raise, distinct from the singular raise of the inverse.
# CEP:WHY: The module documents an exact zero return when a column has no nonzero pivot (a pivotless column means the determinant is exactly zero), and that convention must be pinned separately from the inverse's singular ValueError so the two failure modes are not confused.
# CEP:STATUS: complete
# CEP:FAILURE: any nonzero determinant value, or a raise, fails.
# CEP:ASSUMES: the fixture rows are proportional, so the determinant is exactly zero.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.
def test_matrix_determinant_returns_zero_for_singular_matrix():
    singular_determinant = matrix_determinant(matrix_from_rows(K_RANK_ONE_ROWS))
    assert singular_determinant == K_ZERO_DETERMINANT
    assert isinstance(singular_determinant, Fraction)


# CEP:WHAT: The transpose rejects a ragged matrix and the rank rejects a matrix holding non-Fraction int entries, both through their documented operand validation.
# CEP:WHY: Every public operation revalidates its operands rather than trusting the constructor, so malformed direct input must fail loudly at the operation itself; the rank's contract documents the Fraction-entry requirement explicitly, which the int-entry fixture violates while remaining a valid rectangular matrix.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: the ragged fixture and the int-entry fixture carry exactly the defects they probe.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_transpose_and_rank_reject_malformed_input():
    with pytest.raises(ValueError, match="rectangular"):
        matrix_transpose(K_RAGGED_ROWS)
    with pytest.raises(ValueError, match="Fraction entries"):
        matrix_rank(K_DET_INT_ROWS)


# CEP:WHAT: The solver rejects a right-side vector that is not a list or tuple with the documented ValueError.
# CEP:WHY: The module contract requires the vector as a list or tuple of Fractions, so a non-sequence right side must fail at the entry gate with the contract message instead of reaching the elimination and failing with an opaque error.
# CEP:STATUS: complete
# CEP:FAILURE: absence of the declared raise fails.
# CEP:ASSUMES: the matrix fixture is a valid square Fraction matrix.
# CEP:COST: constant.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: adversarial input.
def test_solve_rejects_non_sequence_vector():
    with pytest.raises(ValueError, match="list or tuple of Fractions"):
        solve_linear_system(matrix_from_rows(K_DENSE_ROWS_TWO), K_NON_SEQUENCE_VECTOR)
