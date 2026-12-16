# PRN Benchmark Results and External Baselines — v0.5 Record

Recorded 2026-12-17. This document is the recorded run of the Part XII
benchmark program (design.md sections 44 through 47): the eight internal
gates, the two milestone experiments, and the external-baseline
comparison gate (`benchmarks/run_baseline_suite.py`) that completes the
design.md section 47 follow-up item recorded in the v0.4 README.

Everything in this document is reproducible with the commands in
README.md; the machine-readable records are `docs/benchmarks/
gate_timing.json` and `docs/benchmarks/baseline_results.json`.

## 1. Environment

| Component | Version |
| --- | --- |
| Python | 3.12.16 (CPython) |
| jax | 0.12.1 (CPU) |
| numpy | 2.5.5 |
| scipy | 1.18.1 |
| numpyro | 0.22.0 |
| pgmpy | 1.1.2 |
| sympy | 1.14.0 |
| mpmath | 1.3.0 |
| Lean toolchain | leanprover/lean4:v4.37.0 (CI Lean job; absent locally, the Lean-interface tests are the 11 recorded skips) |

Test suite verdict for this run: 298 passed + 11 skipped (the baseline-suite
tests are the 13 new ones; the skips are the Lean-interface tests without
the toolchain, which the CI Lean job runs).

## 2. The eight internal gates (design.md sections 45 and 46)

Every gate is per-problem rows with one metric and one declared tolerance
(design.md section 44 forbids a combined score); wall times are one
sequential run on the recording machine.

| Gate | Rows (families) | Verdict | Wall |
| --- | --- | --- | --- |
| PRN-Discrete | 9 networks, 3 metrics each | passed, worst marginal error 1.79e-07 | 4.53 s |
| PRN-MathBench | 63 rows over 8 categories | passed, all tolerances held | 0.67 s |
| PRN-Continuous | 10 rows, 4 families | passed | 2.45 s |
| PRN-Structured | 35 rows, 3 families | passed | 4.09 s |
| PRN-Temporal | 21 rows, 4 families | passed | 4.31 s |
| PRN-Bayesian | 5 rows | passed | 8.76 s |
| PRN-Energy | 10 rows, 4 families | passed | 4.17 s |
| PRN-Generalization | 33 rows, 5 families | passed | 7.06 s |
| exp01 regression chain | 4 problems | passed | 1.67 s |
| exp02 math core | 4 problems | passed | 0.05 s |

Total wall for the full program: under 40 seconds, single-threaded CPU.

## 3. The external-baseline gate (design.md section 47)

`benchmarks/run_baseline_suite.py`, 52 rows over six families, all passed
in the recorded run. Every row: one metric, one declared tolerance, a
recorded budget, and PASS/FAIL; the process exits non-zero on any breach.
Ground truth is always an independent reference (design.md section 46.2):
the dense NumPy precision inversion, the scipy quadrature, the exhaustive
enumeration, the conjugate closed form, or exact Fractions — never PRN
itself and never the baseline under test.

### 3.1 NumPyro — continuous (PRN-Continuous fixtures)

Fixture: the five-node Gaussian chain (means -2.0..2.4, variances 0.6..1.5,
transition variances 0.4..0.9); the tanh latent problem (21-point grid over
[-2, 2], noise variance 0.04, observation 0.35).

| Method | Budget | Metric | Value | PRN exact | PRN wall |
| --- | --- | --- | --- | --- | --- |
| NUTS (Gaussian chain) | 2 chains x (500 warmup + 1000 draws), min ESS 1319 | max mean error | 0.0128 | 5.61e-08 | 0.20 s |
| NUTS (Gaussian chain) | same | max std error | 0.0150 | 5.61e-08-class | — |
| SVI AutoNormal (mean-field) | 3000 steps, Adam 0.01 | max loc error | 0.0697 | 5.61e-08 | — |
| SVI AutoNormal (mean-field) | same | max scale error | 0.1552 | ~1e-07 | — |
| SVI AutoMultivariateNormal (structured) | 3000 steps | max std error | 0.0448 | ~1e-07 | — |
| NUTS (tanh latent) | 2 x (500 + 1000), min ESS 303 | mean error vs quadrature exact (0.4576) | 0.0095 | 0.0022 (grid discretization) | — |
| SVI AutoNormal (tanh latent) | 3000 steps | mean error | 0.0479 | — | — |
| PRN grid model | 21-point enumeration | discretization error vs continuous exact | 0.0022 | — | ms-class |

Readings. The SOTA Hamiltonian sampler, given a 6000-iteration budget
(5.9 s wall), lands within 0.013 of the exact marginals that PRN computes
exactly in 0.2 s. The mean-field SVI guide underestimates every marginal
standard deviation (q stds 0.573/0.500/0.561/0.485/0.534 vs exact
0.709/0.617/0.668/0.580/0.689) — the classic mean-field variance bias
that design.md section 47 asks to see quantified. The full-covariance
(structured) guide recovers the Gaussian posterior far better (0.045) but
still does not reach exactness, because SVI optimizes an ELBO rather than
solving the linear system.

### 3.2 NumPyro — Bayesian (PRN-Bayesian fixture)

Fixture: 40 fixed Bernoulli flips (seed 20260704, true p 0.7, 26
successes), Beta(1, 1) prior, conjugate posterior Beta(27, 15).

| Method | Metric | Value |
| --- | --- | --- |
| NUTS, min ESS 786, 5.2 s | posterior mean error (exact 0.6429) | 0.0022 |
| NUTS | q10 error (exact 0.5471) | 0.0049 |
| NUTS | q90 error (exact 0.7356) | 0.0005 |
| SVI AutoNormal, 3000 steps, 0.8 s | posterior mean error | 0.0047 |

### 3.3 pgmpy — discrete (PRN-Discrete fixtures)

Fixture: the nine random binary networks (n = 5, 6, 7 x seeds 2021, 2022,
2023), identical parents and CPTs handed to pgmpy through the same scope
convention PRN uses.

| Method | Budget | Worst error over 9 networks | Wall per network |
| --- | --- | --- | --- |
| pgmpy variable elimination (exact) | full elimination | 2.2e-16 | 0.001–0.002 s |
| pgmpy ApproxInference (sampling) | 10,000 draws per variable | 0.0107 | 0.07–0.51 s |
| PRN exact query (for contrast) | full enumeration | 1.7e-07 (float32) | 0.001–0.14 s |

Readings. Two independent exact implementations (PRN's float32
sum-product and pgmpy's float64 variable elimination) agree with the
independent enumeration reference to 1e-16/1e-7 respectively — the
cross-validation design.md section 46.2 asks for. The 10k-sample
likelihood-weighting baseline carries a ~0.005–0.01 Monte Carlo error at
this budget. One implementation subtlety is recorded in the gate: pgmpy's
sampled factors list states in appearance order, so the gate maps them
back through the factor's own state_names before comparing (the state
permutation otherwise masquerades as a 0.15 error).

### 3.4 Loopy BP and mean field — energy (PRN-Energy fixture)

Fixture: the 3x3 Ising grid (coupling 0.5, field 0.2), exact ground truth
by exhaustive enumeration of 512 states.

| Method | Budget | Metric | Value |
| --- | --- | --- | --- |
| PRN exact kernels (control row) | enumeration | max marginal error | 9.12e-08 |
| Loopy BP (independent NumPy) | 300 iterations, damping 0.5 | max marginal error | 0.0414 |
| Mean field (independent NumPy) | 300 coordinate-ascent sweeps | max marginal error | 0.0943 |
| Mean-field log Z bound | at the MF optimum | bound violation, max(0, logZ_MF - logZ) | 0 (gap 0.2482) |

Readings. The two classic approximate methods of design.md section 47 sit
exactly where the theory predicts: loopy BP is more accurate than mean
field on the loopy grid but is approximate by method; mean field
over-concentrates beliefs; and the mean-field partition value 8.3519 is a
rigorous lower bound on the exact 8.6001 — the soundness row that the
energy-based-model baseline must satisfy.

### 3.5 SymPy — the CAS baseline (design.md section 60 and MathBench rows)

Thirteen rows, all exact-value checks against the same references the
MathBench gate uses.

- Rational arithmetic: sympy `Rational(1,3) + Rational(1,6) == 1/2`.
- `sqrt(x^2)` normalization: for a real symbol sympy returns `Abs(x)`
  (matching PRN's unconditional form); under `x >= 0` it returns `x`
  (matching PRN's assumption-aware form); with a default (complex) symbol
  it stays conservative (`sqrt(z**2)`).
- Rational rewrite: `cancel((x^2-1)/(x-1)) == x + 1` at the probes — the
  CAS cancels silently and records no pole precondition; PRN records
  `x != 1` (the gate's `rational_rewrite_condition` row). This is the
  one measured semantic difference between the CAS and PRN on the shared
  problems, and it is by design: PRN's rewrites carry their assumptions.
- Calculus: `diff(x^3 + 2x) == 3x^2 + 2` exactly; `integrate(x^2, 0, 2)
  == 8/3` exactly; `solve(x^2 - 2) == {±sqrt(2)}` exactly.
- Linear: the Matrix product `[[58, 64], [139, 154]]` and rank 2, both
  exact.
- Discrete: `gcd(1071, 462) == 21`, `isprime(97) and not isprime(91)`,
  `binomial(20, 7) == 77520`.
- Applied: the section 59 regression chain in sympy Rationals reproduces
  the corrected anchors `P(C=1) = 113/250`, `P(A=1, C=1) = 37/125`,
  `P(A=1|C=1) = 74/113`.

### 3.6 mpmath — the precision baseline

| Row | Metric | Value |
| --- | --- | --- |
| mpmath findroot, 50 digits | error vs 50-digit sqrt(2) | 1.25e-51 |
| mpmath quad, 50 digits | error vs 8/3 | 0.0 |
| PRN certified bisection | forward error vs 50-digit sqrt(2) | 2.16e-13 |
| PRN composite quadrature (2048 subintervals) | forward error vs 50-digit 8/3 | 1.59e-07 (declared tolerance 1e-06) |
| Interval soundness | PRN and mpmath.iv enclosures contain every probed true difference and product | pass |

Readings. PRN's float64 certified numerics sit at their declared
precisions (bisection at machine-epsilon class, quadrature at its declared
1e-6-class tolerance); the arbitrary-precision baseline reaches 50 digits
on demand — a complementary capability, not a competing one on PRN's
declared problems.

## 4. What the comparison says (synthesis)

1. **On enumerable problems, PRN is exact and the samplers are estimators.**
   On every shared fixture the exact references and PRN agree to float
   precision (1e-16 to 1e-7), while the SOTA sampling baselines carry
   method errors of 1e-3 to 1e-1 at budgets of seconds. That is the
   correct trade-off to see: sampling buys unbounded problem size; PRN's
   exact kernels buy zero method error at bounded problem size.

2. **The classic approximate-inference biases are quantified, not folklore.**
   Mean-field underestimates the Gaussian-chain marginal stds by 0.155 in
   the worst case and over-concentrates Ising beliefs by 0.094; loopy BP
   is 0.041 off on the loopy grid; the mean-field log-partition bound
   is verified sound (0 violation, gap 0.248).

3. **Two exact engines cross-validated each other.** PRN (JAX float32
   sum-product) and pgmpy (NumPy float64 variable elimination) agree with
   the independent enumeration on the identical nine networks — the
   strongest available check that PRN's "exact" claim is an engineering
   fact, not a self-assessment.

4. **The formal side is a different capability class from all of the
   above.** The Lean 4 formalization's theorems (partition normalization,
   marginal sum, KL nonnegativity, numerical certificates) are
   kernel-checked with zero unproven obligations — no baseline in this
   gate offers anything comparable; the comparison class for that side is
   section 5.3 below, not NumPyro or SymPy.

## 5. Positioning against current state of the art

The comparisons in section 3 are the direct, same-fixture measurements.
This section adds the external context required to read them honestly
(design.md section 46.1: external resources are complementary measures,
not interchangeable ones).

### 5.1 Probabilistic programming and approximate inference

NumPyro 0.22 (pyro-ppl/numpyro) is the current open-source SOTA PPL on
JAX and the design's named baseline; BlackJAX and PyMC (via NumPyro's
NUTS) are the same algorithmic family. On the fixtures here, NUTS with a
6-second budget is 0.01-accurate where PRN is 1e-7-accurate in 0.2
seconds — but NUTS scales to models PRN's exact enumeration cannot touch
(thousands of latent dimensions). PRN's honest position: exact,
verified kernels for enumerable models, with the sampling operators
deferred by design.md section 58's scope guard. For the discrete side,
pgmpy's variable elimination is the SOTA exact-inference library and it
agrees with PRN to machine precision — PRN's differentiator there is not
accuracy but the factor-graph/energy formulation with the validation
airlock and the Lean-verified mathematics beneath it.

### 5.2 Energy-based models and partition estimation

The design's EBM baseline row is mean-field/loopy-BP partition
estimation, measured sound (bound verified) and 0.25 loose on the 3x3
grid. For large lattices the actual SOTA for Ising/Potts partition
functions is tensor-network contraction (TRG/CTMRG; see Fishman and
White, PRB 98, 235148 (2018), and current work on variational
tensor-network approaches, arXiv:2506.19339) — approximate but with
controllable bond-dimension error, and far beyond exhaustive enumeration
in scale. PRN's exact enumeration is exact only up to 2^9-2^20-class
state spaces; the recorded design decision (section 58 scope guard)
keeps the sampling and tensor-network scale-out out of the core.

### 5.3 Formal mathematical reasoning

The PRN-Math-Formal category's external comparison class is the formal
proving ecosystem, not CAS. Current SOTA numbers on the standard formal
benchmarks: on miniF2F-v2 the best reported full-pipeline accuracy is
about 70% (miniF2F-Lean Revisited, arXiv:2511.03108, 2025), and
leaderboard-class provers (Goedel-Prover, DeepSeek-Prover derivatives)
sit in the 50-62% range at Pass@32 on miniF2F-v1. PRN's formal side
solves none of those problems — it proves its own core theorems (24
probabilistic + 67 mathematical + numerical certificates, zero sorry,
zero axiom, zero native_decide, Lean 4 v4.37.0). The honest statement is
scope: PRN's Lean development is a verified foundation for its kernels,
not a competition prover; the kernel-accepted proof rate on its own
obligation list is 100%, which no learned prover can claim on its own
statements.

### 5.4 Natural-language mathematical reasoning

For context only (design.md section 46.1 treats these as complementary
measures): the MATH-500 benchmark's top models now score above 99%
(Artificial Analysis MATH-500 leaderboard; GPT-5 (High) 99.4%, o3
99.2%), i.e. ceiling-saturated. PRN is not in that race: its math system
answers exactly (Fraction/Rational arithmetic, certified bisection,
interval soundness) or reports UNSUPPORTED, with the design's hard rule
that an unverified claim is never inflated to PROVEN. The measured
contrast that matters: a CAS cancels (x^2-1)/(x-1) silently; PRN
records the precondition; the SOTA LLMs do not offer that contract at
all.

### 5.5 What PRN is not

- Not a sampler: no NUTS/HMC/SMC operators yet (design.md section 58
  scope guard).
- Not a large-lattice partition engine: no TRG/CTMRG; exact only within
  enumerable state spaces.
- Not a competition prover: the Lean side proves the design's obligation
  list, not miniF2F-class statements.
- Not an arbitrary-precision CAS: float64 declared tolerances, with
  mpmath as the recorded high-precision reference.

## 6. Benchmark integrity (design.md section 46.2)

- **Ground truth independence**: every reference in this record is plain
  NumPy/SciPy/stdlib code that never calls prn_core (the same contract as
  the eight gates); PRN is never its own ground truth, and neither is
  any baseline.
- **Contamination / leakage**: all fixtures are generated from fixed
  seeds (2021-2023, 20260704) or declared constants; no training data
  of any external system is involved; the amortized network of the
  generalization gate is trained inside the recorded run.
- **Equivalent problems (section 47)**: the baseline gate reuses the
  exact fixture constants of the section 45/46 gates (recorded in both
  files) and declares its budgets (chains, draws, steps, iterations,
  seeds) as module constants.
- **Duplicate problems**: the pgmpy family reuses the gate's nine
  networks deliberately — they are the shared benchmark instances, not
  accidental duplication; each method is judged separately against the
  reference.
- **Difficulty and assumptions**: every row's assumptions are declared
  in the source (CEP:ASSUMES fields); tolerances are declared with the
  measured worst values recorded here.

## 7. Baselines required but not run in this record

| Baseline (design.md section 47) | Status | Reason recorded |
| --- | --- | --- |
| Bayesian neural network baselines (torch-family) | not run | the in-repo Bayesian-network analogue is the neural energy factor trained by the exact NLL trainer (PRN-Bayesian gate); an external torch BNN would compare on a different problem, which section 47 forbids ("equivalent problem definitions") |
| Annealed importance sampling / tensor-network partition baselines | not run | the enumerable fixtures are solved exactly; AIS/TRG are the scale-out tools for lattices beyond enumeration, recorded in section 5.2 as positioning context |
| Mathematica / Maple (commercial CAS) | not run | license unavailable in the recording environment; SymPy 1.14 is the recorded open-source CAS baseline |
| miniF2F / PutnamBench / MATH-500 external runs | not run | design.md section 46.1: complementary resources, not interchangeable measures; cited as positioning context in section 5 |
| Loopy-BP on the Potts grid | covered | the loopy-BP row runs on the Ising grid; the Potts fixture is covered by the PRN-Energy gate against enumeration |

## 8. Files of record

- `benchmarks/run_baseline_suite.py` — the gate (CI: the
  external-baselines job).
- `tests/test_baseline_suite.py` — 13 tests pinning the references and
  the structural facts.
- `docs/benchmarks/gate_timing.json` — the recorded internal-gate wall
  times.
- `docs/benchmarks/baseline_results.json` — the recorded baseline-gate
  rows.
- `scripts/run_gates_timed.py` — the timing wrapper (reproduces the
  gate_timing record).
- `scripts/merge_registry_wave5.py` — the wave-5 registry merge (CS-260
  through CS-286).
- `docs/functions/CS/CS-260.md` … `CS-286.md` — the dual-tier function
  documentation of the wave.

## 9. Verdict

The Part XII benchmark program is now complete through design.md section
47: eight internal gates with independent references, and an external
baseline gate in which the current SOTA PPL (NumPyro), the maintained
discrete-PGM library (pgmpy), the classic approximate methods (loopy BP,
mean field), the open-source CAS (SymPy), and the arbitrary-precision
numerics library (mpmath) all solve the identical fixtures under
declared budgets, with every result judged against independent exact
references. Fifty-two external-baseline rows, all passing; 298 tests
passing; zero unproven obligations on the formal side.
