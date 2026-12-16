# CEP:FILE: prn_core/mathematics/linear/matrix.py
# CEP:WHAT: Exact rational matrix operations over list-of-lists of fractions.Fraction: construction with int, str, and Fraction entry conversion, matrix product, transpose, determinant by fraction Gaussian elimination with row-swap sign tracking, inverse by exact Gauss-Jordan elimination, rank by exact row-echelon reduction, and exact linear-system solve.
# CEP:WHY: design.md section 14 (Linear algebra) lists matrix multiplication, determinants, matrix inverses under valid conditions, rank, and linear systems among the initial symbolic capabilities, and design.md section 46 places matrix operations and linear systems in the PRN-Math-Linear category of PRN-MathBench; design.md section 13.1 mandates exact representations and forbids floating-point arithmetic silently replacing exact arithmetic, so every algorithm here runs over Fraction with no floats anywhere, and plain fraction elimination is chosen over floating-point pivoting schemes because exact pivots need no tolerance thresholds and keep results deterministic.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: matrix_from_rows raises ValueError on empty input, on non-sequence rows, on empty rows, on ragged rows, and on entries _as_fraction rejects (booleans, floats, unparseable strings, zero-denominator strings, and other unsupported types); matrix_product raises ValueError on inner-dimension mismatch and on operands that fail validation; matrix_transpose raises ValueError on invalid input; matrix_determinant and matrix_inverse raise ValueError on non-square input, and matrix_inverse additionally raises ValueError on singular matrices; matrix_rank raises ValueError on invalid input; solve_linear_system raises ValueError on non-square matrices, on vector length mismatch, on non-Fraction vector entries, and on singular systems.
# CEP:ASSUMES: matrices are non-empty rectangular list-or-tuple rows of Fraction entries, built by matrix_from_rows; every public operation revalidates shape and entry types with explicit checks, so the assumption is enforced rather than trusted.
# CEP:COST: matrix_product is cubic in the shared inner dimension; determinant, inverse, rank, and solve are cubic in the matrix dimension over exact Fraction arithmetic, whose operand growth between reductions is bounded by the determinant magnitude.
# CEP:EVIDENCE: tests/test_linear_matrices.py.
# CEP:SECURITY: no untrusted input; deterministic.

"""Exact rational matrix operations for the PRN symbolic engine (design.md 14).

Matrices are non-empty rectangular rows of exact Fractions. matrix_from_rows is
the constructor that converts int, str, and Fraction entries; the remaining
operations demand Fraction entries and revalidate shape on every call, so a
float entry or a ragged row fails loudly instead of contaminating an exact
result (design.md 13.1: floating-point arithmetic must not silently replace
exact arithmetic). The determinant tracks row-swap permutation signs; inverse
and solve share one exact Gauss-Jordan reduction with a zero-pivot gate that
detects singular input exactly.
"""

from fractions import Fraction


# CEP:ID: CS-143
# CEP:WHAT: Converts one matrix entry to an exact Fraction, accepting Fraction, int, and str values and rejecting every other type loudly, floats and booleans included.
# CEP:WHY: design.md section 13.1 forbids silent floating-point replacement of exact arithmetic, so a float entry must fail at construction instead of being coerced through an inexact conversion, and a boolean entry is a caller bug that must not silently become a zero-or-one rational.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError on boolean entries, on float and other unsupported types, and on strings that Fraction cannot parse or that denote a zero denominator.
# CEP:ASSUMES: none.
# CEP:COST: constant per entry.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_matrix_from_rows_converts_exact_entries and test_float_entries_raise_on_construction.
# CEP:SECURITY: no untrusted input.
def _as_fraction(entry):
    if isinstance(entry, bool):
        raise ValueError(f"matrix_from_rows rejects boolean entries; got {entry}")
    if isinstance(entry, Fraction):
        return entry
    if isinstance(entry, int):
        return Fraction(entry)
    if isinstance(entry, str):
        try:
            return Fraction(entry)
        except (ValueError, ZeroDivisionError) as conversion_error:
            raise ValueError(
                f"matrix_from_rows cannot convert the string entry {entry!r} to an exact Fraction: {conversion_error}"
            ) from conversion_error
    raise ValueError(
        f"matrix_from_rows converts int, str, and Fraction entries only; got {type(entry).__name__} {entry!r}"
    )


# CEP:ID: CS-145
# CEP:WHAT: Validates that an operand is a non-empty rectangular collection of non-empty list-or-tuple rows holding only Fraction entries, returning the row and column counts.
# CEP:WHY: Every public operation revalidates its operands so that ragged input, empty matrices, and non-exact entries fail loudly with a message naming the operation, per the failure discipline that no invalid input is silently accepted.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when the operand is not a list or tuple, is empty, holds a non-sequence or empty row, holds rows of differing lengths, or holds an entry that is not a Fraction.
# CEP:ASSUMES: none.
# CEP:COST: linear in the entry count.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_ragged_rows_raise and test_dimension_mismatch_product_raises.
# CEP:SECURITY: no untrusted input.
def _require_fraction_matrix(matrix, operation_name):
    if not isinstance(matrix, (list, tuple)) or len(matrix) == 0:
        raise ValueError(f"{operation_name} requires a non-empty list or tuple of rows")
    for row in matrix:
        if not isinstance(row, (list, tuple)) or len(row) == 0:
            raise ValueError(f"{operation_name} requires every row to be a non-empty list or tuple")
    column_count = len(matrix[0])
    for row in matrix:
        if len(row) != column_count:
            raise ValueError(
                f"{operation_name} requires rectangular rows; a row of length {len(row)} disagrees with the leading row length {column_count}"
            )
        for entry in row:
            if not isinstance(entry, Fraction):
                raise ValueError(
                    f"{operation_name} requires Fraction entries; got {type(entry).__name__} {entry!r}"
                )
    return len(matrix), column_count


# CEP:ID: CS-147
# CEP:WHAT: Builds an exact Fraction matrix from rows of int, str, and Fraction entries, validating non-emptiness and rectangularity while converting every entry to a Fraction.
# CEP:WHY: design.md section 13.1 requires exact matrices over supported coefficient fields with no silent inexact conversion, so the constructor is the single entry point where mixed exact literal forms are normalized and every shape failure is raised loudly.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError on empty input, on non-sequence rows, on empty rows, on ragged rows, and on any entry _as_fraction rejects.
# CEP:ASSUMES: none.
# CEP:COST: linear in the entry count.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_matrix_from_rows_converts_exact_entries and test_ragged_rows_raise.
# CEP:SECURITY: no untrusted input.
def matrix_from_rows(rows):
    if not isinstance(rows, (list, tuple)) or len(rows) == 0:
        raise ValueError("matrix_from_rows requires a non-empty list or tuple of rows; the given row collection is empty")
    column_count = None
    normalized = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) == 0:
            raise ValueError("matrix_from_rows requires every row to be a non-empty list or tuple")
        if column_count is None:
            column_count = len(row)
        if len(row) != column_count:
            raise ValueError(
                f"matrix_from_rows requires rectangular rows; a row of length {len(row)} disagrees with the leading row length {column_count}"
            )
        normalized.append([_as_fraction(entry) for entry in row])
    return normalized


# CEP:ID: CS-149
# CEP:WHAT: Computes the exact matrix product of two Fraction matrices as the Fraction dot products of the left rows with the right columns, raising on inner-dimension mismatch.
# CEP:WHY: design.md section 14 lists matrix multiplication among the initial linear-algebra capabilities and the PRN-Math-Linear category of design.md section 46 exercises matrix operations; the Fraction-only accumulation keeps every entry exact with no floating-point rounding anywhere.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when either operand fails _require_fraction_matrix or when the left column count differs from the right row count.
# CEP:ASSUMES: none.
# CEP:COST: cubic in the shared inner dimension; one Fraction multiplication and one Fraction addition per contributing term.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_product_with_inverse_is_identity and test_dimension_mismatch_product_raises.
# CEP:SECURITY: no untrusted input.
def matrix_product(left, right):
    _, left_columns = _require_fraction_matrix(left, "matrix_product left operand")
    right_rows, right_columns = _require_fraction_matrix(right, "matrix_product right operand")
    if left_columns != right_rows:
        raise ValueError(
            f"matrix_product inner-dimension mismatch: the left operand has {left_columns} columns but the right operand has {right_rows} rows"
        )
    product = []
    for left_row in left:
        product_row = []
        for right_column_index in range(right_columns):
            total = Fraction(0)
            for shared_index in range(left_columns):
                total += left_row[shared_index] * right[shared_index][right_column_index]
            product_row.append(total)
        product.append(product_row)
    return product


# CEP:ID: CS-151
# CEP:WHAT: Builds the exact transpose of a Fraction matrix, with the output row count equal to the input column count and each output row holding one input column.
# CEP:WHY: design.md section 14 lists matrix operations generally; the transpose is the structural dual that the transpose round-trip property verifies and that callers use to assemble column views of row data, so it is a first-class operation rather than an ad hoc zip at call sites.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when the operand fails _require_fraction_matrix.
# CEP:ASSUMES: none.
# CEP:COST: linear in the entry count.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_transpose_round_trip_on_nonsquare_matrix.
# CEP:SECURITY: no untrusted input.
def matrix_transpose(matrix):
    row_count, column_count = _require_fraction_matrix(matrix, "matrix_transpose operand")
    transposed = []
    for column_index in range(column_count):
        transposed_row = []
        for row_index in range(row_count):
            transposed_row.append(matrix[row_index][column_index])
        transposed.append(transposed_row)
    return transposed


# CEP:ID: CS-146
# CEP:WHAT: Computes the exact determinant of a square Fraction matrix by Gaussian elimination over Fractions, multiplying the pivots and tracking the row-swap permutation sign, with an exact zero determinant returned when a column has no nonzero pivot.
# CEP:WHY: design.md section 14 lists determinants among the initial linear-algebra capabilities and the PRN-Math-Linear category of design.md section 46 exercises them; fraction elimination needs no pivoting tolerances because exact zero tests are decisive, and the row-swap sign tracking keeps permutations such as the row-exchange matrix exact at minus one.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when the operand fails _require_fraction_matrix or is not square; a missing pivot in any column yields the exact zero determinant instead of raising.
# CEP:ASSUMES: none.
# CEP:COST: cubic in the dimension with exact Fraction arithmetic; the pivot product magnitude is the determinant magnitude.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_determinant_matches_hand_computed_values and test_non_square_determinant_raises.
# CEP:SECURITY: no untrusted input.
def matrix_determinant(matrix):
    row_count, column_count = _require_fraction_matrix(matrix, "matrix_determinant operand")
    if row_count != column_count:
        raise ValueError(
            f"matrix_determinant requires a square matrix; got {row_count} rows and {column_count} columns"
        )
    working = [list(row) for row in matrix]
    sign = 1
    determinant = Fraction(1)
    for pivot_column in range(row_count):
        pivot_row = None
        for candidate in range(pivot_column, row_count):
            if working[candidate][pivot_column] != 0:
                pivot_row = candidate
                break
        if pivot_row is None:
            return Fraction(0)
        if pivot_row != pivot_column:
            working[pivot_column], working[pivot_row] = working[pivot_row], working[pivot_column]
            sign = -sign
        pivot = working[pivot_column][pivot_column]
        determinant *= pivot
        for target in range(pivot_column + 1, row_count):
            factor = working[target][pivot_column] / pivot
            if factor != 0:
                for column in range(pivot_column, column_count):
                    working[target][column] -= factor * working[pivot_column][column]
    return determinant * sign


# CEP:ID: CS-144
# CEP:WHAT: Reduces an augmented Fraction matrix in place so the leading square block becomes the identity: it swaps each pivot row into place, normalizes the pivot row, and eliminates every other row; a column with no nonzero pivot in the remaining rows raises.
# CEP:WHY: matrix_inverse and solve_linear_system share the identical exact Gauss-Jordan core; factoring it defines the singularity gate and the elimination order once, and the in-place mutation stays confined to the caller-built augmented copy so no operand of a public function is mutated.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when a pivot column has a zero entry in every remaining row, naming the operation and the failing column.
# CEP:ASSUMES: the augmented argument is a non-empty list of equal-length Fraction rows built by the two call sites of this module.
# CEP:COST: cubic in the row count over the augmented width.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_singular_inverse_raises and test_solve_returns_exact_fractions_satisfying_equations.
# CEP:SECURITY: no untrusted input.
def _gauss_jordan_reduce(augmented, operation_name):
    row_count = len(augmented)
    for pivot_column in range(row_count):
        pivot_row = None
        for candidate in range(pivot_column, row_count):
            if augmented[candidate][pivot_column] != 0:
                pivot_row = candidate
                break
        if pivot_row is None:
            raise ValueError(
                f"{operation_name} requires a nonsingular matrix; column {pivot_column} has a zero pivot in every remaining row, so the matrix is singular"
            )
        if pivot_row != pivot_column:
            augmented[pivot_column], augmented[pivot_row] = augmented[pivot_row], augmented[pivot_column]
        pivot = augmented[pivot_column][pivot_column]
        augmented[pivot_column] = [entry / pivot for entry in augmented[pivot_column]]
        for target in range(row_count):
            if target == pivot_column:
                continue
            factor = augmented[target][pivot_column]
            if factor != 0:
                for column in range(len(augmented[target])):
                    augmented[target][column] -= factor * augmented[pivot_column][column]
    return augmented


# CEP:ID: CS-148
# CEP:WHAT: Computes the exact inverse of a square nonsingular Fraction matrix by Gauss-Jordan elimination on the identity-augmented matrix, returning the reduced right half.
# CEP:WHY: design.md section 14 lists matrix inverses under valid conditions among the initial linear-algebra capabilities; the valid condition is nonsingularity, and the zero-pivot-in-every-remaining-row gate detects it exactly so a singular input fails loudly instead of producing a wrong matrix, while the Fraction arithmetic keeps every inverse entry exact (an inverse in fifths stays in fifths).
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when the operand fails _require_fraction_matrix, is not square, or is singular.
# CEP:ASSUMES: none.
# CEP:COST: cubic in the dimension over twice the width of the augmented matrix.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_diagonal_inverse_is_exact_reciprocal, test_product_with_inverse_is_identity, and test_singular_inverse_raises.
# CEP:SECURITY: no untrusted input.
def matrix_inverse(matrix):
    row_count, column_count = _require_fraction_matrix(matrix, "matrix_inverse operand")
    if row_count != column_count:
        raise ValueError(
            f"matrix_inverse requires a square matrix; got {row_count} rows and {column_count} columns"
        )
    augmented = []
    for row_index in range(row_count):
        identity_row = []
        for unit_index in range(row_count):
            identity_row.append(Fraction(1) if unit_index == row_index else Fraction(0))
        augmented.append(list(matrix[row_index]) + identity_row)
    _gauss_jordan_reduce(augmented, "matrix_inverse")
    inverse = []
    for row in augmented:
        inverse.append(row[row_count:])
    return inverse


# CEP:ID: CS-150
# CEP:WHAT: Computes the exact rank of a Fraction matrix by row-echelon reduction, counting one pivot per column that has a nonzero entry at or below the current row and skipping pivotless columns.
# CEP:WHY: design.md section 14 lists rank among the initial linear-algebra capabilities and the PRN-Math-Linear category of design.md section 46 exercises matrix operations; the exact Fraction reduction distinguishes true rank deficiency from floating-point near-deficiency with no tolerance threshold, so a rank-deficient matrix is detected by exact zeros alone.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when the operand fails _require_fraction_matrix.
# CEP:ASSUMES: none.
# CEP:COST: at most cubic in the larger dimension; the reduction stops after row_count pivots.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_matrix_rank_exact_reductions.
# CEP:SECURITY: no untrusted input.
def matrix_rank(matrix):
    row_count, column_count = _require_fraction_matrix(matrix, "matrix_rank operand")
    working = [list(row) for row in matrix]
    rank = 0
    pivot_row_index = 0
    for pivot_column in range(column_count):
        pivot_row = None
        for candidate in range(pivot_row_index, row_count):
            if working[candidate][pivot_column] != 0:
                pivot_row = candidate
                break
        if pivot_row is None:
            continue
        if pivot_row != pivot_row_index:
            working[pivot_row_index], working[pivot_row] = working[pivot_row], working[pivot_row_index]
        pivot = working[pivot_row_index][pivot_column]
        for target in range(pivot_row_index + 1, row_count):
            factor = working[target][pivot_column] / pivot
            if factor != 0:
                for column in range(pivot_column, column_count):
                    working[target][column] -= factor * working[pivot_row_index][column]
        rank += 1
        pivot_row_index += 1
        if pivot_row_index == row_count:
            break
    return rank


# CEP:ID: CS-172
# CEP:WHAT: Solves a square nonsingular Fraction linear system exactly by Gauss-Jordan elimination on the vector-augmented matrix, returning the solution as a list of exact Fractions.
# CEP:WHY: design.md section 14 lists linear systems among the initial linear-algebra capabilities and the PRN-Math-Linear category of design.md section 46 exercises them; Gauss-Jordan over Fractions terminates with the solution in the augmented column, exact for solutions that are non-terminating decimals such as one quarter, and the singularity gate raises loudly rather than returning an arbitrary value.
# CEP:STATUS: complete
# CEP:FAILURE: ValueError when the matrix fails _require_fraction_matrix or is not square, when the vector is not a list or tuple of Fractions of the matching length, and when the system is singular.
# CEP:ASSUMES: none.
# CEP:COST: cubic in the dimension over the augmented width.
# CEP:EVIDENCE: tests/test_linear_matrices.py::test_solve_returns_exact_fractions_satisfying_equations and test_mismatched_solve_vector_raises.
# CEP:SECURITY: no untrusted input.
def solve_linear_system(matrix, vector):
    row_count, column_count = _require_fraction_matrix(matrix, "solve_linear_system matrix")
    if row_count != column_count:
        raise ValueError(
            f"solve_linear_system requires a square matrix; got {row_count} rows and {column_count} columns"
        )
    if not isinstance(vector, (list, tuple)):
        raise ValueError("solve_linear_system requires the vector as a list or tuple of Fractions")
    if len(vector) != row_count:
        raise ValueError(
            f"solve_linear_system dimension mismatch: the matrix has {row_count} rows but the vector has {len(vector)} entries"
        )
    for entry in vector:
        if not isinstance(entry, Fraction):
            raise ValueError(
                f"solve_linear_system requires Fraction vector entries; got {type(entry).__name__} {entry!r}"
            )
    augmented = []
    for row_index in range(row_count):
        augmented.append(list(matrix[row_index]) + [vector[row_index]])
    _gauss_jordan_reduce(augmented, "solve_linear_system")
    solution = []
    for row in augmented:
        solution.append(row[row_count])
    return solution
