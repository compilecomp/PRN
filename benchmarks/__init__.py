# CEP:FILE: benchmarks/__init__.py
# CEP:WHAT: package initializer for the benchmarks gate modules of PRN
# CEP:WHY: an explicit initializer makes `from benchmarks import ...` a regular package import rather than an implicit namespace package that depends on the current working directory (CEP&CC 28.3 no-cwd-dependence rule, standard.md chapter 28)
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; imports only
# CEP:ASSUMES: none; imports only
# CEP:COST: constant import time
# CEP:EVIDENCE: the gate imports in CI
# CEP:SECURITY: no untrusted input
