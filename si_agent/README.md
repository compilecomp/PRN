# si_agent: the isolated PRN-SI agent workspace

## Purpose

This directory is the machine learning workspace of the PRN-SI self improvement subsystem (design.md Part XX). It contains the learned hypothesis model of design.md section 82, the declared hypothesis space with the feature extraction, the seeded training pipeline whose labels the authoritative acceptance predicate computes, the candidate artifact and cycle runner of the first improvement cycle, and the directory's own test suite. The directory is experimental: nothing in it belongs to the trusted computing base, and none of its learned scores are correctness evidence (design.md Part XX preamble and section 82.1).

The directory follows the repository engineering rules (standard.md) and the documentation rules (doc standard.md) with the same force as the authoritative tree, as design.md section 81.1 requires.

## Scope

| File | Role |
|---|---|
| hypotheses.py | The declared six-feature schema, the LimitationReport and HypothesisSpec records, the feature extraction, and the seeded initial hypothesis bank. |
| hypothesis_model.py | The JAX hypothesis scorer: seeded initialization, scoring, ranking, the mean squared error loss, the fixed-epoch trainer, and float32 JSON serialization. |
| training.py | The guarded import of the acceptance side, the feature-to-gate-input mapping, the seeded synthetic corpus with acceptance-derived labels, and train_model. |
| candidates/graph_validation_candidate.py | The candidate artifact of the first cycle: the preserved baseline snapshot, the single-traversal candidate, the differential battery, the timing comparison, and the idempotent anchored promotion mechanics. |
| runner.py | The eleven-stage cycle driver of design.md section 84.4: analyze, select, hypothesize, specify, develop, prove, evaluate, compare, decide, integrate, record. |
| tests/ | The directory's own test suite (design.md section 81.1). |

## Trust boundary

The dependency direction is one direction only (design.md sections 81.1 and 81.3): si_agent imports prn_core, and prn_core never imports si_agent. The imports this directory makes of the authoritative side are the acceptance records and the acceptance controller:

- prn_core.si.records (SiGateInputs, SiObligationRecord, SiPerfRecord, SiCycleRecord, SiImprovementLedger)
- prn_core.si.acceptance (decide)

training.py uses decide for the training labels; runner.py uses decide for the cycle's decide stage and the records and ledger for the record stage. The training labels come from the acceptance predicate itself (design.md section 82.3): the corpus maps each feature vector to SiGateInputs through the one documented function gate_inputs_from_features, and the label is 1.0 if decide(...).accepted else 0.0. The model never decides acceptance, never evaluates its own candidate, and never defines correctness (design.md sections 80.4 and 82.1). The runner's only write to the authoritative tree is the explicitly allowed, anchored promotion of design.md section 84.4; a disallowed or rejected cycle leaves the tree untouched, and the ledger path is guarded against the write-forbidden trees of section 81.2. The import failure path of training.py raises ImportError with the documented contract message, and the test suite skips the training tests cleanly while the acceptance package is absent (it is present in this checkout, so the tests run).

## Determinism and pinning

- Every random draw comes from jax.random.PRNGKey with named constants: K_MODEL_SEED = 20261217 for the scorer initialization and K_CORPUS_SEED = 20261218 for the synthetic corpus.
- All tensors are float32 with explicit casts and documented shapes (the Tensor Protocol of standard.md chapter 59; the machine learning framework layer is CEP-2).
- Parameter serialization uses json.dumps with sort_keys=True, and the round trip is bitwise exact.
- No wall-clock time, no unseeded randomness, no environment or hash order dependence (standard.md chapter 28.3); ranking ties break by hypothesis_id ascending, never by input order.
- JAX is pinned at version 0.12.1 in pyproject.toml. This directory adds no dependency beyond JAX and the Python standard library.

## Running the tests

Run from the repository root:

```bash
PYTHONPATH=. python3 -m pytest si_agent/tests -q
```

test_training.py skips cleanly (pytest.importorskip on prn_core.si.records and prn_core.si.acceptance) whenever the acceptance package is absent, so the suite stays green in either state.

## Design references

- design.md Part XX: section 79 (PRN-SI), section 80 (the acceptance controller), section 81 (the agent environment and the trust boundary), section 82 (the learned hypothesis model), sections 84.2 and 84.3 (the implementation and testing requirements), and section 84.5 (the first-cycle experiment).
- self improvement idea.md (PRN-SI-001), the authoritative source document of the subsystem.
- standard.md chapter 28 (the Python determinism policy) and chapter 59 (the Tensor Protocol).
- formal/PrnCore/SI/Basic.lean: the shared finite model of the acceptance process whose SiGateInputs, SiObligation, and SiPerfVector structures the feature-to-gate-input mapping mirrors in snake_case.

## Revision history

| Version | Description |
|---|---|
| 1.0 | Initial wave: hypotheses, the model, training, and the test suite per design.md sections 84.2 and 84.3. |
| 1.1 | Cycle wave: the graph-validation candidate artifact, the eleven-stage runner, the runner test suite, and the first-cycle experiment integration per design.md sections 84.4 and 84.5. |
