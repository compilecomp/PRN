
# PRN: Probabilistic Reasoning Network

A research architecture for probabilistic reasoning, implemented twice: a
Lean 4 formalization that proves the mathematics of the finite discrete core,
and a JAX implementation that computes it. The design is `design.md`; the
binding coding standard is `standard.md` (CEP&CC 0.4); the documentation
standard is `doc standard.md`.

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

# The self-improvement agent suite and the first-cycle experiment (design.md
# Part XX section 84.5; the experiment's verification mode never mutates the
# repository)
PYTHONPATH=. python3 -m pytest si_agent/tests -q
PYTHONPATH=. python3 experiments/exp03_self_improvement.py --ledger /tmp/si_ledger_check.json

# The goal-directed second-cycle experiment under the declared campaign goal
# PRN-SI-GOAL-002 (design.md Part XX section 84.7; the same verification mode
# never mutates the repository)
PYTHONPATH=. python3 experiments/exp04_self_improvement_goal.py --ledger /tmp/si_goal_ledger_check.json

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
| 0.6.0 | Closed-loop capability wave: design.md v0.5 Parts XVIII and XIX (Diagnostics, Robustness, Causal, Decision, SBI, Certificates, and the AG2-targeted Part XIX upgrade), the ten new Lean modules behind them, the six new JAX/NumPy packages with 63 new tests.
| 0.7.0 | Self-improvement wave: design.md v0.6 Part XX (PRN-SI per self improvement idea.md), the six Lean SI modules (93 theorems), the trusted acceptance controller of prn_core/si, the isolated si_agent directory with the JAX hypothesis model and the eleven-stage runner, and the first accepted and promoted improvement cycle (the single-traversal adjacency validator, 3.26 to 3.55 times faster on the recorded medians, verified by 1594 differential cases). |
| 0.8.0 | Goal-directed revision wave: design.md v0.7 Part XX, the declared campaign goal PRN-SI-GOAL-002 (maximum speed and thinking accuracy) as the authoritative goal record and goal-advance predicate of prn_core/si/goal.py, the goal mode of the acceptance controller's improvement gate (a strengthening, never a weakening: acceptance under the goal implies acceptance without it), the Lean goal theorem base formal/PrnCore/SI/Goal.lean, the goal-directed hypothesis schema and cycle runner with the goal tests, and cycle si-cycle-002 (the chain-message underflow fix: the normalized sweep and the matvec kernel of the chain marginals, recorded as the first goal-directed accepted generation). |
| 0.9.0 | Third goal-directed cycle wave: design.md v0.8 section 84.8 and section 83's reuse identities, the Lean module formal/PrnCore/Diagnostics/CorrectionReuse.lean (the appended-factor and replaced-factor weight identities over the multiplicative factor-list weight, zero unproven obligations), the incremental Gibbs-cell reuse of the closed correction loop of prn_core/diagnostics/correction.py (the assignment enumeration and per-factor value columns cached once, each candidate's corrected cells reconstructed from one fresh gather; bitwise-identical reports verified by the exact-equality differential battery on the declared case sets, with the full-domain equivalence recorded as a conditional obligation), the third goal-directed cycle runner si_agent/reuse_runner.py with the exp05 CI gate, the anchored promotion with idempotent verification, and the si-cycle-003 ledger record (goal advanced through the time component: medians 1.88 to 2.68 times faster on the timing grid, the thinking-accuracy component unchanged at the exact zero). |
| 0.10.0 | P versus NP campaign wave: the goal declaration (GOAL-001 of the campaign repository, the model research goal of resolving P versus NP per the governing plan), the campaign record and research ledger (docs/campaign.md with the Phase 0 baseline, the wave log, and the plan.md section 10 hypothesis ledger), the plan.md mirror into the repository root, and the Complexity tree of the formal project (ten modules plus the root registration, zero unproven obligations: the binary word layer with the enumeration of all words, the polynomial bound convention with its closure laws, the multi tape deterministic and nondeterministic machine model with the fueled verdict semantics and the fuel monotonicity law, the deterministic execution micro laws, the DTIME and NTIME classes with P and NP as the unions over the explicit polynomial bounds and the P equals NP problem statement, the Boolean formula and CNF and 3-CNF layer with the standard clause semantics, the unambiguous pair encoding with the injectivity theorem, the nondeterministic acceptance bridge, and the P subset NP inclusion with the P differs NP problem statement), with the trained hypothesis model parameters persisted under docs/weights/ and the five agent build and review rounds recorded in the campaign record; the Complexity tree's home moved to the campaign Lean repository in the 0.10.1 wave (see the row below). |
| 0.10.1 | Campaign wave 2 (the owner directives): the campaign's Complexity tree (the ten wave 1 modules, zero unproven obligations) relocated byte-identical to the campaign Lean repository (the sha256 match against revision 091cb51 recorded in the campaign record), whose CI runs the same lake build and the same three zero-unproven-obligation gates; the equality branch deliverable requirement fixed by the campaign owner (a best case of O(1) and a worst case of O(N^2)) and formalized there as cmpEqualitySolutionRequirement (Requirement.lean: the shared machine decision predicate with its DTIME bridge, the P implication law, the constant weakening law, and the member family law, zero unproven obligations); the governing plan mirrored at revision 1.1 (the relocation and the requirement recorded as owner directives); and the campaign training continuation (scripts/train_pvnp_campaign_model.py: the goal-mode corpus labeled by the acceptance controller, time-boxed training resumed from the persisted wave 1 goal weights, checkpointed, the artifact and progress record persisted under docs/weights/pvnp_campaign_model.json). |
| 0.11.0 | Campaign wave 3 (the brute force model, the owner's directive): the brute force model module BruteForce.lean in the campaign Lean repository (the exhaustive search SAT decider with its total correctness laws, the evaluation count work measure with the exact best case of one evaluation on a satisfiable member of every variable count and the exact worst case of the full enumeration two to the parameter on the unsat family, and the verdict theorems that kernel check the model's failure of the owner's O(N^2) worst case bound in both the variable count and the formula size readings, zero unproven obligations); and in this repository the brute force model engine scripts/run_brute_force_model.py (the pure Python mirror of the module with the independent reference cross checks), the measured artifact docs/weights/brute_force_model.json (the exact family prediction rows, the seeded random 3-CNF corpus, the requirement verdict fields citing the Lean theorems, and the honesty notes), and the CI battery tests/test_brute_force_model.py, with the ledger entry PVNP-B-001 and the wave log updated in docs/campaign.md. |
| 0.12.0 | Campaign wave 4 (the model conformance repair and the verifier semantics opened): the explicit-control machine layer Explicit.lean in the campaign Lean repository (the wave 4 finding that the committed records' arbitrary-function transition reading leaves the fuel unable to measure computational work — a machine may fold every read bit into its unbounded state control and run unbounded computation on the accumulated prefix inside one transition at no cost in fuel, and the corrected length-prefixed demonstration recorded in plan.md revision 1.2 section 3.7 witnesses a linear time membership that no honest transition accounting could support — forced the repair recorded there: the table-based machine records with the first-match lookups and the missing-entry halt, the wrappers into the committed records so the whole fueled semantics applies unchanged, the live classes cmpInEP and cmpInENP, the live questions cmpEPEqualsNP and cmpEPDiffersNP, the embedding subset laws into the function-record classes so the wave 1 through 3 results keep applying, and the explicit P subset NP inclusion, zero unproven obligations); the verifier semantics module Verifier.lean there (the acceptance predicate on the encoded pair, the verifier class with the disclosed soundness strengthening, the unbounded-witness law, the rejection law, and the constant weakening law, zero unproven obligations; the equivalence with cmpInENP is the next wave's obligation); the explicit twin of the owner's deliverable requirement cmpEqualityESolutionRequirement in the amended Requirement.lean there (the binding form from plan revision 1.2 on); and here the plan mirror re-synced byte-identical to revision 1.2 (sha256 match recorded), with the goal revision 1.2 wiring in the campaign repository, and the campaign record's wave 4 wave log entry and the ledger entries PVNP-M-001 and PVNP-V-001 here. |
