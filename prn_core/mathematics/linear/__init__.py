# CEP:FILE: prn_core/mathematics/linear/__init__.py
# CEP:WHAT: Package initializer for the exact rational linear algebra subpackage of the PRN mathematical core: construction with exact entry conversion, matrix product, transpose, determinant, inverse, rank, and exact linear-system solve over fractions.Fraction matrices.
# CEP:WHY: design.md section 14 (Linear algebra) lists matrix multiplication, determinants, matrix inverses under valid conditions, rank, and linear systems among the initial symbolic capabilities, and design.md section 46 places matrix operations and linear systems in the PRN-Math-Linear category of PRN-MathBench; design.md section 13.1 mandates exact rational representations with no silent floating-point replacement, so the subpackage re-exports the Fraction-only operations of the matrix module from a single import site, mirroring the initializer discipline of the sibling numerical subpackage.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; imports only.
# CEP:ASSUMES: the matrix module imports cleanly and depends on the standard library only.
# CEP:COST: constant import time; the imported module uses the standard library only.
# CEP:EVIDENCE: tests/test_linear_matrices.py imports through this package's module path and the CI test job.
# CEP:SECURITY: no untrusted input.

"""Exact rational linear algebra of the PRN mathematical core (design.md section 14)."""

from .matrix import matrix_determinant
from .matrix import matrix_from_rows
from .matrix import matrix_inverse
from .matrix import matrix_product
from .matrix import matrix_rank
from .matrix import matrix_transpose
from .matrix import solve_linear_system
