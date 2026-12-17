# CEP:FILE: prn_core/sbi/__init__.py
# CEP:WHAT: Package initializer for the simulation-based inference subpackage of the PRN JAX implementation (design.md section 69, Part XVIII): rejection and exact ABC, NPE, NLE, NRE, and the sequential rounds under a declared simulation budget.
# CEP:WHY: Explicit initializers make the package importable and mark the subpackage boundary of the design.md 9.1 layout, matching every other prn_core subpackage.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an empty initializer.
# CEP:ASSUMES: none.
# CEP:COST: constant import time.
# CEP:EVIDENCE: the package imports in CI through tests/test_sbi.py.
# CEP:SECURITY: no untrusted input.
