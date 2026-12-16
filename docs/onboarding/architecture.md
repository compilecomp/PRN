# CEP:FILE: docs/onboarding/architecture.md
# CEP:WHAT: The onboarding architecture guide of the PRN repository: what the system is, how the two trees fit together, where the rules live, and how a change moves from idea to merged code.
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

## Where things live

- `formal/PrnCore/` - Lean modules by concern: Probability, Graph, Energy,
  Inference, Bayesian, plus Basic and Foundations (the frozen shared core) and
  Regression (the anchor theorems).
- `prn_core/` - the JAX package by concern: graph, distributions, energies,
  inference, bayesian, training, evaluation, models.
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
