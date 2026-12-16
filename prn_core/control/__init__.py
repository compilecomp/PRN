# CEP:FILE: prn_core/control/__init__.py
# CEP:WHAT: Package initializer for the computation control subpackage of PRN.
# CEP:WHY: Explicit initializers make the subpackage importable and mark the design.md section 3 controller boundary; the initializer deliberately imports nothing so budget and controller import without cycles.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an empty initializer.
# CEP:ASSUMES: none.
# CEP:COST: constant import time.
# CEP:EVIDENCE: the package imports in CI.
# CEP:SECURITY: no untrusted input.
