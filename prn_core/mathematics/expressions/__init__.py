# CEP:FILE: prn_core/mathematics/expressions/__init__.py
# CEP:WHAT: Package initializer for the expression layer: the typed AST, the numeric type lattice, and the domain condition algebra.
# CEP:WHY: design.md section 37 places expressions (ast, types, domains) as the representation layer of the mathematics package, and design.md section 13 requires the typed, domain-preserving representation these modules provide.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; imports only.
# CEP:ASSUMES: the ast, types, and domains modules import cleanly.
# CEP:COST: constant import time; the expression layer depends on the standard library only.
# CEP:EVIDENCE: tests/test_math_expressions.py.
# CEP:SECURITY: no untrusted input.

"""Expression layer of the PRN mathematical core (design.md section 13)."""

from prn_core.mathematics.expressions import ast
from prn_core.mathematics.expressions import domains
from prn_core.mathematics.expressions import types
