# CEP:FILE: README.md
# CEP:WHAT: The repository front page: what PRN is, what the v0.1 and v0.2 waves delivered, the roadmap status against design.md v0.3, how to run every gate locally, and where the rules and records live.
# CEP:WHY: The documentation standard requires a purpose statement and the repository must be usable by a reviewer on a clean machine; the design.md Part XI correspondence and the CEP&CC enforcement contracts are summarized here with links to their records.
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
  Highlights: `gibbsIsDistribution` (partition normalization),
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
  with its configuration and self-test manifest.

## What the v0.2 wave adds (design.md v0.3 roadmap Phases 2, 4, 5, and 6)

- **formal/PrnCore/Mathematics/** (Lean 4, still zero dependencies, 67 new
  theorems, zero sorry/axiom/native_decide): the typed expression fragment
  `Expr` with `eval` (`Expression.lean`), verified basic rewrite rules where
  every conditional rule carries its assumption in the theorem statement
  (`Rewrite.lean`, e.g. `divSimplify` for the design's (x*x-1)/(x-1) anchor
  under x ≠ 1), the domain-condition language with decidability and
  preservation theorems (`Domain.lean`), and interval-arithmetic soundness over
  Rat (`Interval.lean`).
- **prn_core/mathematics/** (stdlib-only Python): the typed expression AST with
  type lattice and domain tracking (`expressions/`), exact rational arithmetic
  and assumption-aware simplification with recorded rewrite preconditions plus
  symbolic differentiation (`symbolic/`), the numerical engine with rigorous
  interval arithmetic, certified bisection, quadrature with Lipschitz bounds,
  golden-section optimization, and the precision-escalation decision table
  (`numerical/`), the Lean verification interface whose PROVEN status requires
  kernel acceptance (`formal/`), and the three-stage discovery subsystem that
  never promotes a conjecture to a theorem (`discovery/`).
- **prn_core/control/**: the deterministic, inspectable computation controller
  with budget accounting and recorded stop reasons (design.md sections 33-35).
- **prn_core/inference/amortized.py** (JAX): the amortized inference network
  trained against exact-inference teacher targets (roadmap Phase 3 completion).
- **benchmarks/run_math_suite.py**: the PRN-MathBench gate with independent
  reference implementations (fractions, scipy brentq, brute force) across six
  of the eight design.md section 46 categories (Algebra, Calculus, Numerical,
  Interval, Discovery, Formal); the Linear, Discrete, and Applied categories
  are planned for the next wave.
- **experiments/exp02_math_core.py**: the mathematical-core milestone experiment
  reproducing every design.md section 60 regression problem through multiple
  backends.
- **tests/**: 8 new test files (19 total); the suite is 168 passed + 11
  skipped (the skips are the Lean-interface tests when the toolchain is
  absent; the CI Lean job runs them with the toolchain installed).

## Roadmap status against design.md v0.3 Part XIV

| Phase | Status |
| --- | --- |
| 1. Verified probabilistic foundation | Complete (v0.1) |
| 2. Initial mathematical foundation | Complete (v0.2) |
| 3. Probabilistic learning | Complete (v0.1 core + v0.2 amortized inference with exact teachers) |
| 4. Numerical mathematics | Python engine complete; interval soundness proven in Lean (Rat); remaining numerical certificates are later Lean work |
| 5. Formal mathematical reasoning | Interface complete: kernel-only PROVEN, counterexample support, certificates |
| 6. Mathematical strategy learning | Deterministic baseline controller complete; learned controller is a later wave |
| 7. Discovery and advanced inference | Discovery subsystem complete; SMC/HMC/NUTS, flows, and structural learning are deferred by design.md section 58's own scope guard |

## Running the gates

```bash
# Python environment
pip install -e ".[test]"

# Tests (the Lean-interface tests skip without the toolchain and run in the
# CI Lean job where it is installed)
PYTHONPATH=. python3 -m pytest tests/ -q

# Benchmark gates and the milestone experiments
PYTHONPATH=. python3 benchmarks/run_discrete_suite.py
PYTHONPATH=. python3 benchmarks/run_math_suite.py
PYTHONPATH=. python3 experiments/exp01_regression_chain.py
PYTHONPATH=. python3 experiments/exp02_math_core.py

# The CEP&CC lint engine: self-test, repository scan (with the DOC-SYNC
# contract), and the engine's self-lint
python3 tools/cep_lint/cep_lint.py --self-test
python3 tools/cep_lint/cep_lint.py
python3 tools/cep_lint/cep_lint.py tools/cep_lint/cep_lint.py

# Lean formalization (requires the elan toolchain manager)
cd formal
elan toolchain install leanprover/lean4:v4.37.0
lake build PrnCore
```

Every gate listed above is exactly what CI runs. The CI workflow additionally
enforces the Lean zero-unproven-obligation greps (sorry, native_decide, axiom)
and runs the Lean-interface tests in the Lean job where the toolchain is
installed.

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
| 0.2.0 | Mathematical core wave: Lean Mathematics modules (Expression, Rewrite, Domain, Interval), the Python mathematical core, the numerical engine, the Lean verification interface, discovery, the deterministic controller, amortized inference, the MathBench gate, and the exp02 milestone experiment. |
