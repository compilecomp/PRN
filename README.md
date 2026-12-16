# CEP:FILE: README.md
# CEP:WHAT: The repository front page: what PRN is, what the v0.1 wave delivered, how to run every gate locally, and where the rules and records live.
# CEP:WHY: The documentation standard requires a purpose statement and the repository must be usable by a reviewer on a clean machine; the design.md section 16 correspondence and the CEP&CC enforcement contracts are summarized here with links to their records.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a document.
# CEP:ASSUMES: The reader has Python 3.11 or later and can install the Lean toolchain pinned in formal/lean-toolchain.
# CEP:COST: offline document.
# CEP:EVIDENCE: The CI workflow (.github/workflows/ci.yml) runs every command listed here.
# CEP:SECURITY: no untrusted input.

# PRN: Probabilistic Reasoning Network

A research architecture for probabilistic reasoning, implemented twice: a
Lean 4 formalization that proves the mathematics of the finite discrete core,
and a JAX implementation that computes it. The design is `design.md`; the
binding coding standard is `standard.md` (CEP&CC 0.4); the documentation
standard is `doc standard.md`.

## What the v0.1 wave contains

- **formal/** (Lean 4, zero dependencies, toolchain `leanprover/lean4:v4.37.0`
  pinned in `formal/lean-toolchain`): the finite discrete probability core
  from first principles with a complete proof of the design's theorem list.
  Highlights: `gibbsIsDistribution` (theorem 11.2 partition normalization),
  `marginalSumTotal` (exact marginalization), `chainHeadMarginal` (sum-product
  on chains), `headMarginalScaleInvariant` (message scale invariance),
  `klNonneg` (KL nonnegativity over an abstract logarithm interface),
  `posteriorPredictiveNormalized` (theorem 11.3 in the discrete setting), and
  the regression anchor theorems with exact rational values.
- **prn_core/** (JAX): factor graph structures with a validation airlock,
  exact enumeration inference (partition, marginals, conditionals), chain
  message passing, mean-field variational inference, analytic, neural, and
  hybrid energy factors, mean-field Bayesian parameter posteriors, the exact
  NLL trainer, distribution metrics, and a benchmark generator with an
  independent NumPy reference implementation.
- **tests/**: the pytest suite (41 tests) including the design's regression
  network and the Lean-verified anchor values.
- **benchmarks/ and experiments/**: the PRN-Discrete gate and the recorded
  end-to-end milestone experiment.
- **docs/**: the Lean-to-JAX correspondence table, the function registry with
  dual-tier documentation, the onboarding guide, and waiver records.
- **.cep/ and tools/cep_lint/**: the CEP&CC 0.4 mechanical enforcement engine
  with its configuration and self-test manifest (18 configured rules,
  DOC-SYNC against `standard.md`).

## Running the gates

```bash
# Python environment
pip install -e ".[test]"

# Tests (41 tests)
PYTHONPATH=. python3 -m pytest tests/ -q

# Benchmark gate and the milestone experiment
PYTHONPATH=. python3 benchmarks/run_discrete_suite.py
PYTHONPATH=. python3 experiments/exp01_regression_chain.py

# The CEP&CC lint engine: self-test, repository scan, DOC-SYNC
python3 tools/cep_lint/cep_lint.py --self-test
python3 tools/cep_lint/cep_lint.py

# Lean formalization (requires the elan toolchain manager)
cd formal
elan toolchain install leanprover/lean4:v4.37.0
lake build PrnCore
```

All five commands are exactly what CI runs.

## The regression anchor

The design's initial test network (A to B to C) is computed on both sides.
The design's claimed values (0.42 and 37/70) contradict its own four-term
expansion (0.452); both sides implement the corrected exact values
`P(C=1) = 113/250`, `P(A=1, C=1) = 37/125`, `P(A=1|C=1) = 74/113`. The full
audit trail is in `docs/waivers/design_regression_correction.md` and the
Lean theorems are in `formal/PrnCore/Regression.lean`.

## Records

- Correspondence table: `docs/correspondence.md`
- Function registry and dual-tier documentation: `docs/registry.json` and
  `docs/functions/CS/`
- Waivers (documented deviations): `.cep/waivers/` and
  `docs/waivers/design_regression_correction.md`
- Onboarding: `docs/onboarding/architecture.md`

## Revision history

| Version | Description |
| --- | --- |
| 0.1.0 | Initial wave: Lean formalization (zero unproven obligations), JAX discrete core, lint engine, benchmark gate, and records. |
