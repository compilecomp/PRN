# CEP:FILE: docs/onboarding/architecture.md
# CEP:WHAT: The onboarding architecture guide of the PRN repository: what the system is, how the two trees fit together, where the rules live, and how a change moves from idea to merged code, including the v0.8 declared campaign goal of the self-improvement subsystem (the goal record, the goal mode of the improvement gate, and the goal-directed cycle runner) and the v0.9 third goal-directed cycle (the incremental cell reuse of the correction loop with its Lean identity base and the reuse runner).
# CEP:WHY: design.md section 9.1 places onboarding guides in docs/onboarding and the documentation standard requires documents with a purpose; new engineers need the five-minute orientation the Rosetta tier one view promises.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a document.
# CEP:ASSUMES: The reader has read README.md first.
# CEP:COST: offline document.
# CEP:EVIDENCE: The repository layout this file describes.
# CEP:SECURITY: no untrusted input.

# PRN Architecture Onboarding

## What PRN is

PRN is a probabilistic reasoning network: a factor graph defines a probability
distribution over variables; inference engines answer queries about that
distribution; and a training system fits the factors. The v0.1 scope is the
finite discrete core: exact enumeration, exact marginals and conditionals,
sum-product message passing on chains, mean-field variational inference, neural
energy factors, and mean-field Bayesian parameter posteriors.

The repository holds the same mathematics twice:

- `formal/` is a Lean 4 formalization. It defines the discrete probability
  core from first principles and proves the design's theorem list: graph
  validity, the partition function normalization (theorem 11.2), exact
  marginalization, chain sum-product correctness, message scale invariance,
  Bayes' rule, KL nonnegativity, posterior predictive normalization, and the
  regression anchor values. It has zero unproven obligations and no external
  dependencies.
- `prn_core/` is the JAX implementation. It computes the same objects with
  arrays: enumeration, weights, partitions, marginals, conditionals, message
  passing, mean-field, and the benchmark suite with an independent NumPy
  reference.

## The self-improvement subsystem (PRN-SI)

The v0.7 wave adds the PRN-SI self-improvement subsystem (design.md Part XX). Its architecture is a trust boundary. The `prn_core/si` package is the authoritative acceptance controller (sections 80 and 84.1): it evaluates candidates and nothing else. The `si_agent/` directory is the isolated agent workspace that holds the learned hypothesis model, the candidates, and the cycle runner (section 81.1), and the dependency is one-way: `si_agent` imports `prn_core.si` and the evaluation interfaces it needs, while `prn_core` never imports `si_agent`.

Acceptance is the conjunction of six decidable checks that mirror the Lean gates of `formal/PrnCore/SI/` (section 80.1): mathematical correctness, the Lean gate, implementation refinement, the numerical contract, the empirical battery, and demonstrated improvement. A check that does not apply is recorded as not applicable with a justification. No performance score can compensate a failed check (section 80.3), and a rejected candidate never modifies the authoritative tree.

The cycle runner in `si_agent/runner.py` executes the eleven stages of section 84.4: analyze, select, hypothesize, specify, develop, prove, evaluate, compare, decide, integrate, and record. Every cycle's full record, including the acceptance decision and the measurements, is appended to the improvement ledger at `experiments/si_ledger.json` (sections 84.1 and 84.4).

The first accepted improvement is the promoted graph-validation validator: the single-traversal `validate_adjacency` of `prn_core/mathematics/discrete/graph_properties.py`, accepted with the computational improvement kind after a differential battery of 602 exhaustive and 992 seeded random cases with zero mismatches (section 84.5; the experiment is `experiments/exp03_self_improvement.py`).

The v0.8 wave adds the declared campaign goal on top of the subsystem (sections 79.5 and 80.5). The authoritative goal record lives in `prn_core/si/goal.py`: PRN-SI-GOAL-002, maximum speed and thinking accuracy, with the two objective components (execution time and the thinking-accuracy error, both lower-is-better) and both declared regression limits at one, the no-regression campaign. The acceptance controller's improvement gate has a goal mode: with the declared goal passed alongside the gate inputs, the improvement gate additionally requires the goal advance, strict improvement in one objective component with the other within its declared limit times the baseline. The goal mode is a strengthening, never a weakening: acceptance under the goal implies acceptance without it, and every correctness check is untouched by the goal. The goal-directed cycle runner `si_agent/goal_runner.py` runs the campaign's goal-directed cycles with its experiment `experiments/exp04_self_improvement_goal.py` (section 84.7, the first goal-directed generation si-cycle-002).

The v0.9 wave adds the campaign's second accepted goal-directed generation (section 84.8, si-cycle-003): the incremental cell reuse of the closed correction loop of `prn_core/diagnostics/correction.py`. The third cycle's runner is `si_agent/reuse_runner.py` with its experiment `experiments/exp05_self_improvement_reuse.py`. The candidate caches the base graph's assignment enumeration and per-factor value columns once and reconstructs each candidate's corrected cell probabilities from one fresh gather of the changed or appended factor; the reuse is exact, not approximate, by the append and replace weight identities of `formal/PrnCore/Diagnostics/CorrectionReuse.lean` (Lean first), and the exact-equality differential battery (zero report-field difference) is the recorded finite evidence, with the goal advancing through the time component while the thinking-accuracy component is unchanged at the exact zero.

## The rules of the repository

`standard.md` (CEP&CC 0.4) is the binding coding standard. Its mechanically
enforced parts run in CI through `tools/cep_lint/cep_lint.py` with the
configuration in `.cep/cep_lint.json`:

- every first-party file starts with a CEP header block (WHAT, WHY, CLASS,
  STATUS, FAILURE, ASSUMES, COST, EVIDENCE);
- every nontrivial definition has a preceding CEP comment block;
- statuses come from the allowed set; non-complete statuses need an owner and
  ticket;
- work markers must be owned; no anonymous markers;
- no commented-out code; no empty branches or handlers; naming follows the
  dialect patterns;
- the configuration and the standard's rule catalog must agree (DOC-SYNC).

`doc standard.md` governs documents: purpose, structure, requirements
language, and revision history sections.

## How a change flows

1. State the mathematics in Lean first when the change touches the core
   semantics (design.md's Lean-first discipline), and prove what is provable.
2. Implement or adjust the JAX kernel.
3. Add or adjust tests, including the regression anchor when values change.
4. Run the gates locally: `lake build PrnCore` in `formal/`, `pytest` in the
   root, `python tools/cep_lint/cep_lint.py` and `--self-test`.
5. The same gates run in CI (`.github/workflows/ci.yml`); nothing merges with
   a failing severity 0 or 1 finding or any unproven Lean obligation.

## The P versus NP campaign tree

The design.md Part XXI campaign built
`formal/PrnCore/Complexity/` in this repository's wave 1: the binary word
layer, the polynomial bound convention, the multi tape deterministic and
nondeterministic machine model, the fueled verdict semantics, the deterministic
execution micro laws, the DTIME/NTIME/P/NP classes with the P equals NP
problem statement, the Boolean formula and CNF layer, the pair encoding, the
nondeterministic acceptance bridge, and the P subset NP inclusion. By the
campaign owner's wave 2 relocation directive (plan.md revision 1.1), the tree
moved byte-identical to the campaign Lean repository, which also carries the
wave 2 requirement module (`Requirement.lean`, the equality branch solution
requirement of GOAL-001 revision 1.1, with the wave 4 explicit twin
`cmpEqualityESolutionRequirement` the binding deliverable form from plan
revision 1.2 on), the wave 3 brute force model module (`BruteForce.lean`), and
the wave 4 explicit-control machine and verifier semantics modules
(`Explicit.lean` with the live classes and campaign questions, and
`Verifier.lean`), and whose CI runs the same lake build and the same three
zero-unproven-obligation gates. The campaign's research
goal, record, and ledger live in `docs/campaign.md` and the campaign
repository's `goal.md`; the governing plan is mirrored at the repository root
as `plan.md` (revision 1.2). The campaign changes no Part I through XX module:
each repository has exactly one build entry point, and neither tree imports the
other's modules.

## Where things live

- `formal/PrnCore/` - Lean modules by concern: Probability, Graph, Energy,
  Inference, Bayesian, Mathematics, Diagnostics, Robustness, Causal, Decision,
  SBI, Certificates, plus Basic and Foundations (the frozen shared core),
  Regression (the anchor theorems), and `SI` (the self-improvement theorem
  base of design.md Part XX); the P versus NP campaign tree of design.md
  Part XXI lives in the campaign Lean repository after the wave 2 relocation
  (this directory's own `Complexity/` subtree moved there byte-identical).
- `prn_core/` - the JAX package by concern: graph, distributions, energies,
  inference, bayesian, training, evaluation, models, and `si` (the
  authoritative acceptance controller of design.md Part XX).
- `si_agent/` - the isolated self-improvement agent directory of design.md
  Part XX (the hypothesis model, the candidates, and the cycle runner), with
  its own test suite; `prn_core` never imports it.
- `tests/` - the pytest suite, one module per kernel family.
- `benchmarks/` and `experiments/` - the evaluation harness and the recorded
  milestone experiment.
- `docs/` - the correspondence table, the function registry with dual-tier
  documentation, this guide, and the waiver records.
- `.cep/` - the lint configuration and waiver records.

## Revision history

| Version | Description |
| --- | --- |
| 1.0 | Initial onboarding guide for the v0.1 wave. |
| 1.1 | v0.7 wave: the PRN-SI self-improvement subsystem section and the `si_agent/` and `prn_core/si` layout entries. |
| 1.2 | v0.8 wave: the declared campaign goal paragraph (the goal record of `prn_core/si/goal.py`, the goal mode of the improvement gate, and the goal-directed cycle runner with its experiment). |
| 1.3 | v0.9 wave: the third goal-directed cycle paragraph (the incremental cell reuse of the correction loop, its Lean identity base, the reuse runner, and the exp05 experiment). |
| 1.4 | v0.10 wave: the P versus NP campaign paragraph (the Complexity tree, the campaign record, and the governing plan mirror). |
| 1.5 | v0.12 wave: the campaign paragraph updated to the fourteen module tree (the wave 3 brute force model module and the wave 4 explicit-control machine and verifier semantics modules added, the requirement module's explicit twin recorded, and the governing plan at revision 1.2). |
| 1.5 | Wave 2 (the owner directives): the relocation paragraph (the Complexity tree lives in the campaign Lean repository byte-identical, with the requirement module and the same CI gate shape there) and the corrected directory listing (the `Complexity` subtree is no longer in this repository's formal tree). |
