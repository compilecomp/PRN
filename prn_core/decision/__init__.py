# CEP:FILE: prn_core/decision/__init__.py
# CEP:WHAT: Package initializer for the PRN-Decision subpackage of design.md section 68: utility and loss records, expected-utility maximization, risk-sensitive choice, sequential backward induction, single-decision influence diagrams, active information acquisition, and one-way decision sensitivity analysis over declared perturbations.
# CEP:WHY: Explicit initializers make the package importable and mark the subpackage boundary of the design.md section 3 subsystem split; the initializer deliberately imports nothing so the decision modules import without cycles.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an empty initializer.
# CEP:ASSUMES: none.
# CEP:COST: constant import time.
# CEP:EVIDENCE: the package imports in CI through tests/test_decision.py.
# CEP:SECURITY: no untrusted input.

"""PRN-Decision: decision theory and value of information (design.md section 68)."""
