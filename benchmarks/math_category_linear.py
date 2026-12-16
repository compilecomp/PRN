# CEP:FILE: benchmarks/math_category_linear.py
# CEP:WHAT: The PRN-Math-Linear category of PRN-MathBench (design.md section 46): exact rational matrix determinant, inverse, rank, linear system solution, and matrix product, each checked against an independent NumPy linear-algebra reference (design.md section 47) and, where the answer is exactly known, against hand-computed Fraction references.
# CEP:WHY: design.md section 46 defines the PRN-Math-Linear category (matrix operations, linear systems, decompositions, vector spaces) and section 46.2 mandates independent references (NumPy here, never prn_core itself); the exact rational core is exercised through the shared adapter so the references share no code with the system they judge.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any deviation above its declared tolerance fails the corresponding row; a missing linear subsystem raises a RuntimeError from the adapter naming the module.
# CEP:ASSUMES: the prn_core.mathematics.linear subsystem is present on disk and reached only through benchmarks/math_suite_adapter.py; NumPy's float linear algebra is accurate well below the declared tolerances for these fixed small matrices.
# CEP:COST: five small constant-size matrix computations plus one NumPy call per row.
# CEP:EVIDENCE: the linear rows of the PRN-MathBench gate report.
# CEP:SECURITY: no untrusted input; deterministic (fixed fixture constants only).

"""PRN-Math-Linear: exact rational linear algebra against NumPy references."""

from fractions import Fraction

import numpy

from benchmarks import math_suite_adapter as adapter
from benchmarks.math_suite_rows import outcome

# The fixed 3x3 integer matrix of the determinant, inverse, and rank rows.
K_MATRIX_3: tuple = ((2, 0, 1), (1, 3, 2), (0, 1, 1))

# The exact Fraction determinant of K_MATRIX_3 (hand-computed reference).
K_DET_3: Fraction = Fraction(3)

# The fixed right-hand side of the linear system row (exact Fractions).
K_VECTOR_3: tuple = (Fraction(5), Fraction(13), Fraction(4))

# The exact Fraction solution of K_MATRIX_3 times x equals K_VECTOR_3.
K_SOLUTION_3: tuple = (Fraction(2), Fraction(3), Fraction(1))

# The fixed rank-deficient 3x3 matrix (row 2 is twice row 1).
K_RANK_MATRIX: tuple = ((1, 2, 3), (2, 4, 6), (1, 1, 1))

# The rank of K_RANK_MATRIX (hand-computed reference).
K_RANK_EXPECTED: int = 2

# The fixed singular 2x2 matrix of the loud-failure row (row 2 is twice row 1).
K_SINGULAR_MATRIX_2: tuple = ((1, 2), (2, 4))

# The fixed 2x3 and 3x2 matrices of the product row.
K_PRODUCT_LEFT: tuple = ((1, 2, 3), (4, 5, 6))
K_PRODUCT_RIGHT: tuple = ((7, 8), (9, 10), (11, 12))

# The exact Fraction product of the fixed matrices (hand-computed reference).
K_PRODUCT_EXPECTED: tuple = ((Fraction(58), Fraction(64)), (Fraction(139), Fraction(154)))

# Tolerance of the exact-versus-float comparisons (exact values must agree to zero).
K_EXACT_TOLERANCE: float = 0.0

# Boolean-problem encoding: metric 0 passes against tolerance 0, metric 1 fails.
K_BOOLEAN_PASS: float = 0.0
K_BOOLEAN_FAIL: float = 1.0
K_BOOLEAN_TOLERANCE: float = 0.0

# Tolerance of the NumPy-reference comparisons (float agreement of small values).
K_NUMPY_TOLERANCE: float = 1e-9


# CEP:WHAT: Converts one tuple-of-tuples integer matrix into the NumPy float array reference.
# CEP:WHY: The NumPy reference (design.md section 47) must be built independently of the exact rational path, so the suite converts the same fixture constants itself.
# CEP:STATUS: complete
# CEP:FAILURE: none.
# CEP:ASSUMES: rows is a rectangular tuple of int tuples.
# CEP:COST: quadratic in entries.
# CEP:EVIDENCE: the linear rows of the gate report.
# CEP:SECURITY: no untrusted input.
def reference_array(rows):
    return numpy.array([list(row) for row in rows], dtype=float)


# CEP:WHAT: Converts one exact Fraction matrix into a float deviation matrix against a NumPy array.
# CEP:WHY: The per-row metric is the maximum absolute deviation of the exact entries from the reference entries.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the exact and reference matrices differ in row count, differ in any row's column count, or are both empty, so a mis-shaped or empty pairing can never silently return a passing deviation of zero.
# CEP:ASSUMES: exact and reference are non-empty matrices of matching row and column counts, enforced by the explicit length checks rather than silently assumed.
# CEP:COST: linear in entries.
# CEP:EVIDENCE: the linear rows of the gate report.
# CEP:SECURITY: no untrusted input.
def matrix_deviation(exact, reference):
    if len(exact) != len(reference):
        raise ValueError(
            "matrix_deviation requires matching row counts: "
            + str(len(exact))
            + " versus "
            + str(len(reference))
        )
    if len(exact) == 0:
        raise ValueError("matrix_deviation requires non-empty matrices; both are empty")
    for row, ref_row in zip(exact, reference):
        if len(row) != len(ref_row):
            raise ValueError(
                "matrix_deviation requires matching column counts: "
                + str(len(row))
                + " versus "
                + str(len(ref_row))
            )
    deviations = [
        abs(float(value) - float(ref))
        for row, ref_row in zip(exact, reference)
        for value, ref in zip(row, ref_row)
    ]
    return max(deviations)


# CEP:ID: CS-174
# CEP:WHAT: Runs the PRN-Math-Linear category: exact determinant, inverse, rank, linear system, and matrix product rows plus the singular-inverse loud-failure row, each with a per-problem metric against a NumPy reference and, where exact, a Fraction reference.
# CEP:WHY: design.md section 46 PRN-Math-Linear (matrix operations, linear systems, exact rank determination by row-echelon reduction) with NumPy as the independent solver baseline of section 47 and hand-computed Fraction references wherever the answer is exactly computable (section 46.2); the singular-inverse row exercises the core's documented loud failure path per design.md section 50 (invalid inputs tested as aggressively as valid ones).
# CEP:STATUS: complete
# CEP:FAILURE: any exact deviation above 0 or any NumPy deviation above the declared tolerance fails its row; the singular-inverse loud-failure row fails when the core does not raise its documented ValueError; a strict pairing length mismatch raises ValueError before the rows are built.
# CEP:ASSUMES: the adapter's linear wrappers delegate to the exact rational linear module.
# CEP:COST: constant per problem.
# CEP:EVIDENCE: the linear rows of the gate report.
# CEP:SECURITY: no untrusted input.
def category_linear():
    matrix = adapter.fraction_matrix(K_MATRIX_3)
    determinant = adapter.matrix_determinant(matrix)
    det_reference = numpy.linalg.det(reference_array(K_MATRIX_3))
    inverse = adapter.matrix_inverse(matrix)
    inverse_reference = numpy.linalg.inv(reference_array(K_MATRIX_3))
    inverse_exact_check = adapter.matrix_product(matrix, inverse)
    inverse_identity_deviation = matrix_deviation(
        inverse_exact_check,
        reference_array(((1, 0, 0), (0, 1, 0), (0, 0, 1))),
    )
    rank = adapter.matrix_rank(adapter.fraction_matrix(K_RANK_MATRIX))
    solution = adapter.solve_linear_system(matrix, list(K_VECTOR_3))
    solution_reference = numpy.linalg.solve(
        reference_array(K_MATRIX_3), [float(v) for v in K_VECTOR_3]
    )
    product = adapter.matrix_product(
        adapter.fraction_matrix(K_PRODUCT_LEFT),
        adapter.fraction_matrix(K_PRODUCT_RIGHT),
    )
    product_reference = numpy.matmul(
        reference_array(K_PRODUCT_LEFT), reference_array(K_PRODUCT_RIGHT)
    )
    solution_deviation = max(
        abs(float(value) - ref) for value, ref in zip(solution, solution_reference)
    )
    if len(solution) != len(K_SOLUTION_3):
        raise ValueError(
            "linear_system_exact pairing requires equal lengths: "
            + str(len(solution))
            + " versus "
            + str(len(K_SOLUTION_3))
        )
    if len(product) != len(K_PRODUCT_EXPECTED):
        raise ValueError(
            "matrix_product_exact pairing requires equal row counts: "
            + str(len(product))
            + " versus "
            + str(len(K_PRODUCT_EXPECTED))
        )
    for row, ref_row in zip(product, K_PRODUCT_EXPECTED):
        if len(row) != len(ref_row):
            raise ValueError(
                "matrix_product_exact pairing requires equal column counts: "
                + str(len(row))
                + " versus "
                + str(len(ref_row))
            )
    singular_inverse_raised = False
    try:
        adapter.matrix_inverse(adapter.fraction_matrix(K_SINGULAR_MATRIX_2))
    except ValueError:
        singular_inverse_raised = True
    rows = [
        outcome(
            "determinant_exact",
            abs(float(determinant - K_DET_3)),
            K_EXACT_TOLERANCE,
            f"exact determinant {determinant} reference {K_DET_3}",
        ),
        outcome(
            "determinant_numpy_reference",
            abs(float(determinant) - float(det_reference)),
            K_NUMPY_TOLERANCE,
            f"exact {determinant} versus numpy {det_reference}",
        ),
        outcome(
            "inverse_numpy_reference",
            matrix_deviation(inverse, inverse_reference),
            K_NUMPY_TOLERANCE,
            "exact inverse entries versus numpy.linalg.inv",
        ),
        outcome(
            "inverse_product_identity",
            inverse_identity_deviation,
            K_EXACT_TOLERANCE,
            "exact A times A inverse equals the identity",
        ),
        outcome(
            "singular_inverse_raises",
            K_BOOLEAN_PASS if singular_inverse_raised else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            "matrix_inverse of the singular fixture raised the documented ValueError: "
            + str(singular_inverse_raised),
        ),
        outcome(
            "rank_deficient_matrix",
            K_BOOLEAN_PASS if rank == K_RANK_EXPECTED else K_BOOLEAN_FAIL,
            K_BOOLEAN_TOLERANCE,
            f"exact rank {rank} reference {K_RANK_EXPECTED}",
        ),
        outcome(
            "linear_system_exact",
            max(
                abs(value - expected)
                for value, expected in zip(solution, K_SOLUTION_3)
            ),
            K_EXACT_TOLERANCE,
            "exact solution equals (2, 3, 1) as Fractions",
        ),
        outcome(
            "linear_system_numpy_reference",
            solution_deviation,
            K_NUMPY_TOLERANCE,
            "exact solution versus numpy.linalg.solve",
        ),
        outcome(
            "matrix_product_exact",
            max(
                abs(value - expected)
                for row, ref_row in zip(product, K_PRODUCT_EXPECTED)
                for value, expected in zip(row, ref_row)
            ),
            K_EXACT_TOLERANCE,
            "exact product equals the hand-computed Fractions",
        ),
        outcome(
            "matrix_product_numpy_reference",
            matrix_deviation(product, product_reference),
            K_NUMPY_TOLERANCE,
            "exact product versus numpy.matmul",
        ),
    ]
    return "PRN-Math-Linear", rows
