# CEP:FILE: prn_core/si/__init__.py
# CEP:WHAT: Package initializer for the authoritative PRN-SI acceptance-controller subpackage of design.md Part XX (section 84.1): the re-exported public surface of prn_core/si/records.py (the proof-status, check-name, and improvement-kind constants; the record dataclasses SiObligationRecord, SiPerfRecord, SiGateInputs, SiCheckResult, SiDecision, and SiCycleRecord; and the SiImprovementLedger) and of prn_core/si/acceptance.py (the six gate mirrors cm_pass, cl_pass, ci_pass, cn_pass, ce_pass, and improvement_kinds, the per-check evaluation evaluate_gates, and the decision function decide).
# CEP:WHY: design.md section 84.1 fixes prn_core/si as the authoritative acceptance side and section 81.1 fixes the dependency direction one-way: the isolated si_agent directory imports the acceptance controller and the evaluation interfaces it needs, while the authoritative tree never imports si_agent; a single re-export surface (from prn_core.si import ...) makes that one-way import contract explicit and keeps the runner's imports stable against the module split, matching the initializer pattern of every other prn_core subpackage (the re-export bodies keep this initializer non-empty deliberately, against the empty-initializer pattern of the sibling subpackages, because the Part XX import contract names this package's surface explicitly).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a pure re-export initializer.
# CEP:ASSUMES: none.
# CEP:COST: constant import time (pure stdlib modules, no JAX import on this path).
# CEP:EVIDENCE: the package imports in CI through tests/test_si_acceptance.py.
# CEP:SECURITY: no untrusted input.

"""The authoritative PRN-SI acceptance-controller package (design.md Part XX)."""

from prn_core.si.acceptance import ce_pass
from prn_core.si.acceptance import ci_pass
from prn_core.si.acceptance import cl_pass
from prn_core.si.acceptance import cm_pass
from prn_core.si.acceptance import cn_pass
from prn_core.si.acceptance import decide
from prn_core.si.acceptance import evaluate_gates
from prn_core.si.acceptance import improvement_kinds
from prn_core.si.records import K_CHECK_CE
from prn_core.si.records import K_CHECK_CI
from prn_core.si.records import K_CHECK_CL
from prn_core.si.records import K_CHECK_CM
from prn_core.si.records import K_CHECK_CN
from prn_core.si.records import K_CHECK_I
from prn_core.si.records import K_IMPROVEMENT_CAPABILITY
from prn_core.si.records import K_IMPROVEMENT_COMPUTATIONAL
from prn_core.si.records import K_IMPROVEMENT_NUMERICAL
from prn_core.si.records import K_STATUS_CONDITIONAL
from prn_core.si.records import K_STATUS_EMPIRICAL
from prn_core.si.records import K_STATUS_INVALID
from prn_core.si.records import K_STATUS_PROVEN
from prn_core.si.records import K_STATUS_UNPROVEN
from prn_core.si.records import SiCheckResult
from prn_core.si.records import SiCycleRecord
from prn_core.si.records import SiDecision
from prn_core.si.records import SiGateInputs
from prn_core.si.records import SiImprovementLedger
from prn_core.si.records import SiObligationRecord
from prn_core.si.records import SiPerfRecord

__all__ = [
    "K_CHECK_CE",
    "K_CHECK_CI",
    "K_CHECK_CL",
    "K_CHECK_CM",
    "K_CHECK_CN",
    "K_CHECK_I",
    "K_IMPROVEMENT_CAPABILITY",
    "K_IMPROVEMENT_COMPUTATIONAL",
    "K_IMPROVEMENT_NUMERICAL",
    "K_STATUS_CONDITIONAL",
    "K_STATUS_EMPIRICAL",
    "K_STATUS_INVALID",
    "K_STATUS_PROVEN",
    "K_STATUS_UNPROVEN",
    "SiCheckResult",
    "SiCycleRecord",
    "SiDecision",
    "SiGateInputs",
    "SiImprovementLedger",
    "SiObligationRecord",
    "SiPerfRecord",
    "ce_pass",
    "ci_pass",
    "cl_pass",
    "cm_pass",
    "cn_pass",
    "decide",
    "evaluate_gates",
    "improvement_kinds",
]
