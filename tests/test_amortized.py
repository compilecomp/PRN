# CEP:FILE: tests/test_amortized.py
# CEP:WHAT: Tests of amortized inference with exact-inference teacher targets: deterministic initialization from one seed, teacher-NLL reduction by a declared factor within the step budget, held-out KL(amortized || exact) below a declared bound, bit-for-bit reproducibility under one explicit key, and a monotonically non-increasing loss-history tail after a declared warm-up window.
# CEP:WHY: design.md section 53 (Phase 3) and section 32 item 4 require the amortized network to be trained against exact posterior targets and evaluated against them; design.md section 44 lists KL as the primary inference-accuracy metric and section 38 requires explicit PRNG keys, so every reproducibility claim is tested under one key.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any NLL factor, KL bound, reproducibility, or monotonicity assertion failing.
# CEP:ASSUMES: the design.md section 16 teacher chain with the declared train/held-out evidence splits of prn_core/inference/amortized.py.
# CEP:COST: three amortized training runs (the cached shared run plus the two reproducibility runs) at K_TRAIN_STEPS steps each.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: no untrusted input.

"""Amortized inference tests: exact-teacher training and held-out KL."""

import functools
import math

import jax
import jax.numpy as jnp

from prn_core.inference.amortized import amortized_posterior
from prn_core.inference.amortized import build_teacher_chain
from prn_core.inference.amortized import build_teacher_dataset
from prn_core.inference.amortized import init_amortized_parameters
from prn_core.inference.amortized import K_AMORTIZED_SEED
from prn_core.inference.amortized import run_amortized_training

# Fixture constants (named per the CEP&CC magic-number ban).
# Declared teacher-NLL reduction factor: the initial-network NLL must be at
# least this multiple of the trained NLL. The irreducible floor of the loss is
# the mean teacher entropy (measured 0.5422 on the 7-row training split), so
# the raw NLL reduction factor is bounded by entropy; the declared 1.2 sits
# below the measured 1.379 with margin.
K_NLL_REDUCTION_FACTOR: float = 1.2

# Declared upper bound of the held-out worst KL(amortized || exact) (measured
# worst 0.0069 on the held-out complete-evidence split).
K_HELDOUT_KL_BOUND: float = 0.05

# Warm-up window of the monotone-tail check: loss-history entries at or after
# this step index must be non-increasing within the slack below.
K_WARMUP_WINDOW: int = 100

# Allowed per-step rise of the loss tail after the warm-up window (measured
# worst rise 4.8e-7; float32 plateau noise dominates).
K_MONOTONE_SLACK: float = 1e-5

# Cache depth of the shared trained-run fixture.
K_CACHE_SIZE: int = 1

# Slice bounds of the monotone-tail difference computation.
K_SLICE_FROM: int = 1
K_SLICE_TO: int = -1


# CEP:WHAT: Builds the shared trained-run fixture once per test session from the module seed key.
# CEP:WHY: The NLL, KL, and monotonicity tests consume the identical deterministic artifact; caching keeps the suite at one shared training cost.
# CEP:STATUS: complete
# CEP:FAILURE: propagates training failures.
# CEP:ASSUMES: jax.random.PRNGKey(K_AMORTIZED_SEED) is the canonical key.
# CEP:COST: one amortized training run.
# CEP:EVIDENCE: this module's tests.
# CEP:SECURITY: no untrusted input.
@functools.lru_cache(maxsize=K_CACHE_SIZE)
def trained_run():
    key = jax.random.PRNGKey(K_AMORTIZED_SEED)
    return run_amortized_training(key)


# CEP:WHAT: The same seed key produces identical recognition-network parameters (bit-for-bit equality over every weight and bias leaf).
# CEP:WHY: Deterministic initialization is the design.md section 38 explicit-key rule's baseline guarantee before any training is trusted; bit-for-bit equality is the strongest form available and holds because the initializer draws only from the explicit key.
# CEP:STATUS: complete
# CEP:FAILURE: any leaf pair differing at all (a single differing entry fails the check).
# CEP:ASSUMES: same key material.
# CEP:COST: two initializations.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_deterministic_init():
    key = jax.random.PRNGKey(K_AMORTIZED_SEED)
    parameters_a = init_amortized_parameters(key)
    parameters_b = init_amortized_parameters(key)
    leaves_a = parameters_a.weights + parameters_a.biases
    leaves_b = parameters_b.weights + parameters_b.biases
    assert all(
        bool(jnp.array_equal(leaf_a, leaf_b))
        for leaf_a, leaf_b in zip(leaves_a, leaves_b)
    )


# CEP:WHAT: Training within the declared step budget reduces the exact-teacher NLL by at least the declared factor.
# CEP:WHY: design.md section 32 item 4 (amortized networks trained on exact posterior targets) is only meaningful if the training demonstrably descends the teacher objective; the raw NLL floor is the teacher entropy itself.
# CEP:STATUS: complete
# CEP:FAILURE: the initial NLL falling below the declared multiple of the final NLL.
# CEP:ASSUMES: the shared deterministic run.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_training_reduces_teacher_nll():
    run = trained_run()
    assert (
        run.initial_teacher_nll
        >= K_NLL_REDUCTION_FACTOR * run.final_teacher_nll
    )


# CEP:WHAT: The held-out worst KL(amortized || exact) is finite and below the declared bound.
# CEP:WHY: design.md section 44 requires KL between the approximation and the exact reference on data outside the training split; finiteness guards the absolute-continuity precondition of the Lean klNonneg theorem's hypothesis.
# CEP:STATUS: complete
# CEP:FAILURE: an inf/NaN KL or a KL above the bound.
# CEP:ASSUMES: strictly positive held-out targets.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_heldout_kl_bounded():
    run = trained_run()
    assert math.isfinite(run.heldout_worst_kl)
    assert run.heldout_worst_kl <= K_HELDOUT_KL_BOUND


# CEP:WHAT: Two full training runs under the same explicit key produce bit-for-bit identical amortized predictions on the held-out evidence.
# CEP:WHY: design.md section 38 forbids hidden random state; bit-for-bit equality of two independent runs is the strongest reproducibility evidence available.
# CEP:STATUS: complete
# CEP:FAILURE: any differing prediction entry.
# CEP:ASSUMES: no hidden state anywhere in the pipeline.
# CEP:COST: two amortized training runs.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_explicit_key_reproducibility():
    key = jax.random.PRNGKey(K_AMORTIZED_SEED)
    run_a = run_amortized_training(key)
    run_b = run_amortized_training(key)
    graph = build_teacher_chain()
    _, _, holdout_evidence, _ = build_teacher_dataset(graph)
    predictions_a = jax.vmap(lambda row: amortized_posterior(run_a.parameters, row))(holdout_evidence)
    predictions_b = jax.vmap(lambda row: amortized_posterior(run_b.parameters, row))(holdout_evidence)
    assert bool(jnp.array_equal(predictions_a, predictions_b))
    assert bool(jnp.array_equal(run_a.loss_history, run_b.loss_history))


# CEP:WHAT: The loss history is monotonically non-increasing over the tail after the declared warm-up window, within the declared slack.
# CEP:WHY: A descending objective history is the sanity bound of the design.md section 29/30 optimization discipline before any evaluation numbers are quoted; the warm-up window and slack absorb the measured float32 plateau noise of Adam on the teacher batch.
# CEP:STATUS: complete
# CEP:FAILURE: any tail step rising more than the slack.
# CEP:ASSUMES: the shared deterministic run.
# CEP:COST: cached.
# CEP:EVIDENCE: CI run of this test.
# CEP:SECURITY: no untrusted input.
def test_loss_history_monotone_tail():
    run = trained_run()
    history = jnp.asarray(run.loss_history)
    tail = history[K_WARMUP_WINDOW:]
    rises = tail[K_SLICE_FROM:] - tail[:K_SLICE_TO]
    assert bool(jnp.all(rises <= K_MONOTONE_SLACK))
    assert float(tail[K_SLICE_TO]) <= float(history[K_WARMUP_WINDOW])
