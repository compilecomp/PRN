# CEP:FILE: si_agent/__init__.py
# CEP:WHAT: Package initializer for the isolated PRN-SI agent workspace of design.md Part XX section 81.1: it declares the submodule names in __all__ and imports nothing, so importing si_agent costs no JAX import time.
# CEP:WHY: design.md section 81.1 makes si_agent a separate top-level directory outside the authoritative prn_core tree with its own test suite, and the directory must stay importable without pulling JAX in at package import time (the submodules import JAX lazily on first use); explicit initializers also mark the package boundary of the repository layout.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; an initializer that defines __all__ only.
# CEP:ASSUMES: users import the submodules by name (si_agent.hypotheses, si_agent.hypothesis_model, si_agent.training); no submodule is re-exported here on purpose.
# CEP:COST: constant import time; no JAX import.
# CEP:EVIDENCE: si_agent/tests imports the submodules by full path in CI.
# CEP:SECURITY: no untrusted input.

"""The isolated PRN-SI agent workspace (design.md Part XX, section 81.1).

This package is the experimental machine learning workspace of the self
improvement subsystem. It is untrusted code outside the authoritative
prn_core tree: prn_core never imports it (the one-directional trust
boundary of design.md sections 81.1 and 81.3). Import the submodules by
name; nothing is re-exported here so that importing the package does not
pay the JAX import cost.
"""

# Submodule names importable from this package; importing them is the
# caller's act, which keeps the package import itself free of JAX.
__all__: list[str] = [
    "hypotheses",
    "hypothesis_model",
    "training",
    "runner",
    "goal_runner",
    "candidates",
]
