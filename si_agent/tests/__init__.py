# CEP:FILE: si_agent/tests/__init__.py
# CEP:WHAT: Package initializer for the si_agent test suite of design.md section 81.1: the directory's own test suite, run in CI separately from the authoritative tests/ tree.
# CEP:WHY: design.md section 81.1 requires si_agent/ to carry its own test suite si_agent/tests/ with the same determinism, pinning, and documentation rules as the rest of the repository, and an explicit initializer makes the suite a package importable from the repository root.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an empty initializer.
# CEP:ASSUMES: the suite runs from the repository root with PYTHONPATH=. so both prn_core and si_agent are importable.
# CEP:COST: constant import time.
# CEP:EVIDENCE: the CI run of si_agent/tests.
# CEP:SECURITY: no untrusted input.
