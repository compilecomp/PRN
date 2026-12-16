# CEP:FILE: prn_core/mathematics/integration/__init__.py
# CEP:WHAT: Package initializer for the integration subpackage of the PRN mathematics package.
# CEP:WHY: Explicit initializers make the subpackage importable and mark the design.md section 27 mathematics-to-probability bridge as its own module boundary; the initializer deliberately imports nothing so the sibling mathematics modules (probability_math) and the upstream expression and symbolic layers import without cycles.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an empty initializer.
# CEP:ASSUMES: none.
# CEP:COST: constant import time.
# CEP:EVIDENCE: the package imports in CI.
# CEP:SECURITY: no untrusted input.
