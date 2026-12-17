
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

## What the v0.3 wave adds (design.md v0.3 roadmap completion)

- **formal/PrnCore/Mathematics/Numerical.lean** (Lean 4, zero dependencies,
  zero sorry/axiom/native_decide): the numerical-soundness certificates of
  roadmap Phase 4, all over Rat.
  - Bisection bracket preservation and nested containment.
  - The exact bracket-halving width bound and midpoint containment.
  - The monotone quadrature left-right ordering.
- **prn_core/mathematics/linear/** (stdlib-only): exact rational matrix
  algebra - determinant, inverse, rank, exact system solve, and product -
  over fractions.Fraction with loud singular and malformed-input failures.
- **prn_core/mathematics/discrete/** (stdlib-only): exact combinatorics,
  number theory (gcd, extended gcd, modular inverse, primality, factorization),
  integer linear recurrences, and graph property checks (the handshake lemma).
- **prn_core/mathematics/integration/probability_math.py**: the design.md
  section 27 bridge - chain marginals, joints, and conditionals derived
  through the expression AST and evaluated exactly, plus exact expectations
  and the section 25 exact constraint indicator semantics.
- **prn_core/control/learned.py** (JAX): the Phase 6 learned mathematical
  strategy controller - a bounded MLP over problem features.
  - Trained against exact teacher targets with jax.lax.scan.
  - Emits proposals explicitly marked as proposals, never guarantees
    (design.md section 31).
  - The deterministic-baseline comparison harness keeps separate counts.
- **benchmarks/run_math_suite.py**: the PRN-MathBench gate now covers all
  eight design.md section 46 categories.
  - The Linear, Discrete, and Applied categories were added with independent
    references: NumPy linear algebra, the standard library, brute-force
    loops, scipy.integrate.quad, and analytic constants.
  - The interval soundness rows are kept as their own family.
- **tests/**: 4 new test files (23 total); the suite is 237 passed + 11
  skipped (the skips are the Lean-interface tests when the toolchain is
  absent; the CI Lean job runs them with the toolchain installed).

## What the v0.4 wave adds (design.md Part XII benchmark suite completion)

- **prn_core/evaluation/metrics.py** (JAX): the design.md section 44 prediction
  metrics - mean negative log-likelihood, multiclass Brier score, and the
  discrete CRPS over numeric supports (exact pairwise-distance arithmetic,
  no sampling).
- **prn_core/evaluation/calibration.py** (JAX): the calibration dimension of
  design.md section 44 - reliability bins over the confidence scale, expected
  calibration error, and empirical interval coverage.
- **prn_core/distributions/gaussian.py** (JAX): the Gaussian chain in
  information form - unary and pairwise information potentials, Schur
  elimination messages (the continuous analogue of the discrete chain
  message-passing module), exact per-node marginal means and variances,
  the normal log density, mixture component posteriors, and scale-mixture
  moments.
- **benchmarks/**: the six remaining design.md section 45 probabilistic
  suites, all with independent plain-NumPy/SciPy references (never
  prn_core as its own ground truth, section 46.2) and per-problem rows with
  declared tolerances (no combined score, section 44).
  - **PRN-Continuous** (`run_continuous_suite.py`): Gaussian chain
    marginals versus a dense NumPy precision-inverse reference, multimodal
    mixture posteriors, Student-t scale-mixture moments versus the closed
    form, and a nonlinear (tanh) latent grid inferred exactly.
  - **PRN-Structured** (`run_structured_suite.py`): random tree and cyclic
    families, the sparse-versus-dense contrast, partition and marginal
    agreement against an independent variable-elimination reference, and
    structural uncertainty as model averaging over two declared structures.
  - **PRN-Temporal** (`run_temporal_suite.py`): HMM smoothing against an
    independent NumPy forward-backward, an unrolled DBN, a switching
    observation model, partially observed sequences with marginalized
    missing emissions, and one-step-ahead predictive NLL/Brier/CRPS rows.
  - **PRN-Bayesian** (`run_bayesian_suite.py`): parameter estimation via
    the exact NLL trainer against the conjugate Beta posterior, posterior
    prediction and prior sensitivity through mean-field Gaussian samples
    against an independent Monte Carlo, and coverage/ECE rows through the
    new calibration kernels.
  - **PRN-Energy** (`run_energy_suite.py`): 1D Ising partition versus an
    independent transfer-matrix reference, 2D Ising and 3-state Potts
    grid partitions and marginals versus exhaustive enumeration, and the
    bimodal double-well fixture with a mass-share witness.
  - **PRN-Generalization** (`run_generalization_suite.py`): unseen
    topologies (stars, bipartite, layered), skewed-table distribution
    shift with a predictive-NLL row, deliberately misspecified factors
    computed identically on both sides, incomplete and impossible
    evidence, and the amortized network's in-distribution versus
    parameter-shifted KL.
- **tests/**: 8 new test files (31 total); the suite is 285 passed + 11
  skipped (the skips are the Lean-interface tests when the toolchain is
  absent; the CI Lean job runs them with the toolchain installed).
- **docs/registry.json and docs/functions/CS/**: 73 new function entries
  (CS-184 through CS-257) with dual-tier documentation.

## What the v0.5 wave adds (design.md section 47: the external baselines)

- **benchmarks/run_baseline_suite.py**: the external-baseline gate completing
  the documented v0.4 follow-up. Six families, 52 rows, every one judged
  against the same independent references as the section 45/46 gates
  (never PRN or the baseline itself, section 46.2):
  - **NumPyro 0.22**: NUTS and mean-field/structured SVI on the Gaussian-chain
    and tanh-latent fixtures (equivalent problem definitions: the identical
    constants, models expressed in the library's own DSL).
  - **pgmpy 1.1.2**: variable elimination and fixed-budget sampling on the
    nine random binary networks of PRN-Discrete (the CPT scope convention is
    mapped explicitly; the sampled factors' state order is mapped back
    through the factor's own state_names).
  - **Independent loopy BP and mean-field VI** on the 3x3 Ising fixture,
    including the mean-field log-partition lower bound as a soundness row.
  - **SymPy 1.14**: the section 60 regression problems and MathBench-flavored
    algebra, calculus, linear, discrete, and applied rows, with the
    silent-cancellation-versus-recorded-precondition difference reported in
    the rewrite row's detail.
  - **mpmath 1.3**: 50-digit references, the PRN float64 forward errors
    against them, and the interval-soundness rows of mpmath's mpi.
  - Absent baseline dependencies map to the design.md section 19
    UNSUPPORTED status exactly as the MathBench formal category does for an
    absent Lean toolchain (never a silent skip).
- **docs/benchmarks/**: the recorded results of the wave — the gate timing
  record, the baseline-gate JSON record, and `results_v0.5.md`, the full
  benchmark documentation: internal gate results, the external-baseline
  tables with budgets and readings, the SOTA positioning (NumPyro/BlackJAX,
  tensor-network partition methods, miniF2F/MATH-500 context, each with
  cited sources), the integrity statement, and the not-run table with
  reasons.
- **pyproject.toml**: the pinned `baselines` optional dependency group
  (numpyro, pgmpy, sympy, mpmath) — the dependency budget the v0.4 README
  deferred is now justified by the recorded external-baseline gate.
- **.github/workflows/ci.yml**: a dedicated external-baselines CI job that
  installs the extra and runs the gate plus its 13-test file.
- **tests/**: 1 new test file (13 tests; 31 total files, 298 passed + 11
  skipped with the recorded environment).
- **docs/registry.json and docs/functions/CS/**: 27 new function entries
  (CS-260 through CS-286) with dual-tier documentation.

## What the v0.6 wave adds (design.md v0.5 Parts XVIII and XIX)

- **design.md**: upgraded to v0.5. Part XVIII (sections 65 through 70) adds
  the six closed-loop capability subsystems; Part XIX (sections 71 through 78)
  adds the AlphaGeometry2 competitive positioning and the seven mathematical
  upgrades (GEO, ACS, ICR, MIU, CPS, SMF, and the specialization layer).
- **formal/PrnCore/** (Lean 4, zero dependencies, zero
  sorry/axiom/native_decide, ten new modules): the Part XVIII theorem base —
  predictive-check and SBC rank-uniformity theorems
  (`Diagnostics/PredictiveChecks.lean`, `Diagnostics/SBC.lean`), BMA
  normalization with the mixture-to-component TV bound and the prior
  perturbation continuity corollary (`Robustness/ModelAveraging.lean`,
  `Robustness/Sensitivity.lean`), structural causal models with truncated
  factorization, surgery normalization, and identification
  (`Causal/SCM.lean`, `Causal/Identification.lean`), expected utility,
  finite-horizon backward induction, EVI nonnegativity, and the stopping
  rule (`Decision/ExpectedUtility.lean`, `Decision/ValueOfInformation.lean`),
  ABC posterior soundness (`SBI/AbcPosterior.lean`), and the type-level
  certified/measured/unguaranteed classification with TV and composition
  bounds (`Certificates/ApproximationCertificate.lean`).
- **prn_core/diagnostics/** (JAX/NumPy): prior and posterior predictive
  checking, SBC rank masses and uniformity, credible-interval coverage,
  prior-data conflict and OOD detection, and the closed-loop model-correction
  engine of design.md 65.4 (detect, identify, propose, evaluate, compare,
  report) — the single most valuable subsystem of the extension.
- **prn_core/robustness/**: Bayesian model averaging with the model
  posterior and the Lean-verified mixture-to-component bound, prior /
  likelihood / structural sensitivity over declared perturbation sets,
  identifiability diagnostics, model comparison that never hides averaging,
  and the conclusion stability analyzer (stable / sensitive / unstable with
  the named mover).
- **prn_core/causal/**: structural causal models with exact-fraction joints,
  the do-operator by graph surgery (Level 1 versus Level 2 reported side by
  side), abduction-action-prediction counterfactual traces, backdoor
  adjustment with checked conditions, Manski bounds with containment audit,
  and greedy discovery over declared candidate sets.
- **prn_core/decision/**: utility records with the exponential family and
  its zero-parameter limit, expected utilities and constrained optima,
  risk-sensitive choice with the reported flip analysis, exact backward
  induction, single-decision influence diagrams, EVI/EVSI, the dual
  information-gain objective, the stopping rule, and one-way decision
  sensitivity analysis with exact switchover thresholds.
- **prn_core/sbi/**: rejection ABC with the exact grid posterior and
  acceptance rate, NPE/NLE/NRE under one fixed-seed JAX trainer, and
  sequential SBI that exhausts a declared simulation budget exactly.
- **prn_core/certificates/**: the single authority for the
  certified / measured / unguaranteed vocabulary, Lean-referenced TV and
  Linf bounds, honest KL bounds, certified composition, and measured
  estimates with variance.
- **tests/**: 6 new test files (63 new tests; the suite is 361 passed +
  11 skipped with the recorded environment).
- **docs/registry.json and docs/functions/CS/**: 80 new function entries
  (CS-287 through CS-366) with dual-tier documentation.
- **Review round**: five review agents read the standards and reviewed the
  six subsystems file by file; every finding (major, minor, and the
  pre-existing directory-target crash in the lint engine's glob matcher)
  was fixed and re-verified. Two scope decisions are recorded as waivers:
  `docs/waivers/sbc_rank_uniformity_scope.md` (the SBC uniformity theorem's
  single-draw scope) and `docs/waivers/causal_hidden_variables.md`
  (v0.6 implements fully observed SCMs; latent-variable marginal joints are
  deferred with the design target intact).

## Roadmap status against design.md v0.3 Part XIV

| Phase | Status |
| --- | --- |
| 1. Verified probabilistic foundation | Complete (v0.1) |
| 2. Initial mathematical foundation | Complete (v0.2) |
| 3. Probabilistic learning | Complete (v0.1 core + v0.2 amortized inference with exact teachers) |
| 4. Numerical mathematics | Complete (v0.2 Python engine + v0.3 Lean numerical certificates: bisection bracket soundness, nested containment, the halving width bound, and quadrature ordering) |
| 5. Formal mathematical reasoning | Complete (v0.2 interface: kernel-only PROVEN, counterexample support, certificates) |
| 6. Mathematical strategy learning | Complete (v0.2 deterministic controller + v0.3 learned controller evaluated against the deterministic baseline) |
| 7. Discovery and advanced inference | Discovery subsystem complete; SMC/HMC/NUTS, flows, and structural learning remain deferred by design.md section 58's own scope guard |

The Part XII benchmark program (sections 44 through 46) is complete as of
v0.4: all eight mathematical benchmark categories and all seven
probabilistic suite members run as gates with independent references. The
section 47 external-baseline comparison is complete as of v0.5: NumPyro,
pgmpy, loopy BP, mean-field VI, SymPy, and mpmath run as a gate against
the same fixtures and references under declared budgets (the recorded
run and the SOTA positioning are in `docs/benchmarks/results_v0.5.md`).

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
PYTHONPATH=. python3 benchmarks/run_continuous_suite.py
PYTHONPATH=. python3 benchmarks/run_structured_suite.py
PYTHONPATH=. python3 benchmarks/run_temporal_suite.py
PYTHONPATH=. python3 benchmarks/run_bayesian_suite.py
PYTHONPATH=. python3 benchmarks/run_energy_suite.py
PYTHONPATH=. python3 benchmarks/run_generalization_suite.py
PYTHONPATH=. python3 experiments/exp01_regression_chain.py
PYTHONPATH=. python3 experiments/exp02_math_core.py

# The external-baseline gate (design.md section 47; requires the baselines
# extra: pip install -e ".[baselines]" — absent dependencies are reported as
# UNSUPPORTED rows, never a silent skip)
PYTHONPATH=. python3 benchmarks/run_baseline_suite.py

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
| 0.3.0 | Roadmap completion wave: Lean Numerical certificates (Phase 4), the learned strategy controller with its deterministic-baseline evaluation (Phase 6), the exact linear algebra and discrete mathematics subsystems, the mathematics-to-probability bridge, and the Linear, Discrete, and Applied PRN-MathBench categories. |
| 0.4.0 | Benchmark suite completion wave: the Part XII prediction and calibration metrics, the Gaussian information-form kernels, and the six remaining section 45 probabilistic suites (Continuous, Structured, Temporal, Bayesian, Energy, Generalization) with independent references, wired into CI. |
| 0.5.0 | External-baseline wave: the design.md section 47 comparison gate (NumPyro NUTS/SVI, pgmpy VE and sampling, independent loopy BP and mean field, SymPy, mpmath), the pinned baselines dependency group, the dedicated CI job, the 13-test baseline-suite file, the recorded gate and baseline JSON records, and results_v0.5.md (benchmark documentation and SOTA positioning). |
| 0.6.0 | Closed-loop capability wave: design.md v0.5 Parts XVIII and XIX (Diagnostics, Robustness, Causal, Decision, SBI, Certificates, and the AG2-targeted Part XIX upgrade), the ten new Lean modules behind them, the six new JAX/NumPy packages with 63 new tests and the five-agent review round with every finding fixed, and 80 registry entries (CS-287 through CS-366). |
