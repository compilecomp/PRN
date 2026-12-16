# CEP:FILE: prn_core/mathematics/__init__.py
# CEP:WHAT: Package initializer for the mathematics package of PRN, importing the expression layer (typed AST, types, domains) and the symbolic layer (algebra, calculus); the numerical, formal, discovery, linear, discrete, and integration siblings stay unimported so each subpackage is loaded on demand.
# CEP:WHY: design.md section 37 lays out the mathematics package with expressions and symbolic as the representation and transformation layers, and design.md section 52 (Phase 2) defines their initial scope; the initializer marks the package boundary while keeping sibling subpackages independent.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; imports only.
# CEP:ASSUMES: the expressions and symbolic subpackages import cleanly; sibling subpackages are imported directly by their consumers.
# CEP:COST: constant import time; the imported layers depend on the standard library only.
# CEP:EVIDENCE: tests/test_math_expressions.py and tests/test_symbolic.py import through this package.
# CEP:SECURITY: no untrusted input.

"""Mathematical core of PRN: typed expressions and symbolic algebra (design.md Part IV)."""

from prn_core.mathematics.expressions import ast
from prn_core.mathematics.expressions import domains
from prn_core.mathematics.expressions import types
from prn_core.mathematics.symbolic import algebra
from prn_core.mathematics.symbolic import calculus
