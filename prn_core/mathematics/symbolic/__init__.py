# CEP:FILE: prn_core/mathematics/symbolic/__init__.py
# CEP:WHAT: Package initializer for the symbolic layer: exact and float evaluation, the precondition-reporting simplifier, and the v0.1 differentiator.
# CEP:WHY: design.md section 37 places symbolic (algebra, calculus) above the expression layer, and design.md section 14 requires exact transformations that report their preconditions.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; imports only.
# CEP:ASSUMES: the algebra and calculus modules import cleanly.
# CEP:COST: constant import time; the symbolic layer depends on the expression layer and the standard library only.
# CEP:EVIDENCE: tests/test_symbolic.py.
# CEP:SECURITY: no untrusted input.

"""Symbolic layer of the PRN mathematical core (design.md section 14)."""

from prn_core.mathematics.symbolic import algebra
from prn_core.mathematics.symbolic import calculus
