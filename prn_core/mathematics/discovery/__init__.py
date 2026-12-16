# CEP:FILE: prn_core/mathematics/discovery/__init__.py
# CEP:WHAT: Package initializer for the mathematical discovery subpackage of the PRN mathematics package.
# CEP:WHY: Explicit initializers make the subpackage importable and mark the design.md section 23 discovery subsystem as its own module boundary; the initializer deliberately imports nothing so the three sibling modules (conjectures, counterexamples, invariants) import without cycles.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an empty initializer.
# CEP:ASSUMES: none.
# CEP:COST: constant import time.
# CEP:EVIDENCE: the package imports in CI.
# CEP:SECURITY: no untrusted input.
