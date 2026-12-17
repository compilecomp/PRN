# CEP:FILE: prn_core/diagnostics/results.py
# CEP:WHAT: The shared typed result record of the PRN diagnostics subsystem: the DiagnosticResult NamedTuple (status, value, reference, interpretation) and the status string vocabulary of design.md section 65.6 (pass, fail, unsupported).
# CEP:WHY: design.md section 65.6 requires every diagnostic to return a status, a measured value, a declared tolerance or reference, and an interpretation string, with UNSUPPORTED reported when a required diagnostic cannot be computed on the current representation; one frozen record type keeps those four fields inseparable so no diagnostic can return a bare number, and the string vocabulary matches the lowercase status style of the certificate store.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a data record module.
# CEP:ASSUMES: statuses are compared against the three string constants of this module only.
# CEP:COST: data only; constant import time.
# CEP:EVIDENCE: tests/test_diagnostics.py (every diagnostic returns this record).
# CEP:SECURITY: no untrusted input.

"""The shared diagnostic result record (design.md section 65.6)."""

from typing import NamedTuple

# Status of a computed diagnostic whose value is inside its declared tolerance.
K_STATUS_PASS: str = "pass"

# Status of a computed diagnostic whose value is outside its declared tolerance.
K_STATUS_FAIL: str = "fail"

# Status of a diagnostic that cannot be computed on the current representation.
K_STATUS_UNSUPPORTED: str = "unsupported"


class DiagnosticResult(NamedTuple):
    # CEP:WHAT: One diagnostic outcome: the status string, the measured value, the declared tolerance or reference level, and the interpretation text.
    # CEP:WHY: design.md section 65.6 makes diagnostics first-class outputs, not log lines; the NamedTuple carries the four mandatory fields so a gate can render every check uniformly and no caller can read the value without its status.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a data record.
    # CEP:ASSUMES: the status field is one of the three module constants.
    # CEP:COST: data only.
    # CEP:EVIDENCE: tests/test_diagnostics.py.
    # CEP:SECURITY: no untrusted input.
    status: str
    value: float
    reference: float
    interpretation: str
