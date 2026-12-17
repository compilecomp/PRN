# CEP:FILE: prn_core/certificates/__init__.py
# CEP:WHAT: Package initializer for the approximation-assurance subpackage of the PRN JAX implementation (design.md section 70, Part XVIII): the certified, measured, and unguaranteed record vocabulary and the computable bounds over grid distributions.
# CEP:WHY: Explicit initializers make the package importable and mark the subpackage boundary of the design.md 9.1 layout, matching every other prn_core subpackage.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an empty initializer.
# CEP:ASSUMES: none.
# CEP:COST: constant import time.
# CEP:EVIDENCE: the package imports in CI through tests/test_certificates.py.
# CEP:SECURITY: no untrusted input.
