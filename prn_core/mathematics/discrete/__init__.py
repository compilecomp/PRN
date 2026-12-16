# CEP:FILE: prn_core/mathematics/discrete/__init__.py
# CEP:WHAT: Package initializer for the discrete mathematics subpackage of the PRN mathematics package.
# CEP:WHY: design.md section 46 category PRN-Math-Discrete and the design.md section 14 discrete mathematics block collect combinatorics, number theory, recurrences, and graph properties into one subsystem; the initializer deliberately imports nothing so the four sibling modules (combinatorics, number_theory, recurrences, graph_properties) import without cycles and the subpackage stays importable with the standard library only.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an empty initializer.
# CEP:ASSUMES: none.
# CEP:COST: constant import time; the four sibling modules depend on the standard library only.
# CEP:EVIDENCE: tests/test_discrete_math.py imports the four sibling modules through this package.
# CEP:SECURITY: no untrusted input; deterministic.
