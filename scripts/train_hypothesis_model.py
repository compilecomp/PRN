# CEP:FILE: scripts/train_hypothesis_model.py
# CEP:WHAT: The training persistence run of the P versus NP campaign's goal wiring (design.md Part XXI section 85.4 and docs/campaign.md): trains the PRN-SI hypothesis model twice on the seeded acceptance derived corpus (the plain corpus with no goal declared, and the goal mode corpus under the declared SI capability campaign goal PRN-SI-GOAL-002 of prn_core/si/goal.py) and persists the trained parameters, the per epoch loss history, and the full training provenance of both runs as JSON artifacts under docs/weights/ so the trained model continues across runs and waves exactly as GOAL-001 requirement 7 mandates.
# CEP:WHY: design.md section 85.4 and the campaign record require the trained hypothesis model parameters to be persisted in the repository with their provenance; the training pipeline of si_agent/training.py is in memory only (its deterministic seeds make every run reproducible, but the campaign's goal wiring requires the artifacts themselves in the tree), and this script is the one place the two runs are executed and recorded, reusing the authoritative corpus builder and trainer without duplicating any training logic.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: raises ImportError through the guarded import of si_agent/training.py if the authoritative acceptance side is not importable; raises FileNotFoundError if the repository root or the docs/weights output directory cannot be resolved or created; exits nonzero on either so the wave never records a partial training.
# CEP:ASSUMES: the repository root is the parent of scripts/; PYTHONPATH covers the repository root; CPU-only JAX with the pinned versions; the corpus seed K_CORPUS_SEED and the model seed K_MODEL_SEED of si_agent make both runs bitwise deterministic, so re-running the script reproduces byte identical artifacts.
# CEP:COST: two corpus builds (64 rows each) plus two trainings of 300 full batch epochs on a 7 input 8 hidden 1 output model; seconds on one CPU core.
# CEP:EVIDENCE: the JSON artifacts under docs/weights/ and the training record of docs/campaign.md; the determinism is the one si_agent/tests/test_training.py::test_train_model_is_deterministic already proves.
# CEP:SECURITY: no untrusted input; no network; the goal record is the repository's declared policy data, never operator input.

"""Train the hypothesis model in plain and goal modes and persist the artifacts."""

from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from si_agent.hypothesis_model import (  # noqa: E402
    K_MODEL_SEED,
    K_TRAINING_EPOCHS,
    _fit,
    init_params,
    params_to_json,
)
from si_agent.training import K_CORPUS_SEED, build_training_corpus  # noqa: E402
from prn_core.si.goal import campaign_goal  # noqa: E402

OUT_DIR = REPO / "docs" / "weights"

PLAIN_ARTIFACT = "hypothesis_model_plain.json"
GOAL_ARTIFACT = "hypothesis_model_goal.json"

ARTIFACT_VERSION = "1.0"


def _artifact(params_json, history, provenance):
    """Assemble one training artifact record."""
    return {
        "version": ARTIFACT_VERSION,
        "params": json.loads(params_json),
        "loss_history": history,
        "provenance": provenance,
    }


def _train_one(goal):
    """Run one seeded training on the corpus the acceptance controller labels."""
    rows, provenance = build_training_corpus(K_CORPUS_SEED, goal=goal)
    features = [[float(value) for value in row[0]] for row in rows]
    labels = [float(row[1]) for row in rows]
    import jax.numpy as jnp

    features_matrix = jnp.asarray(features, dtype=jnp.float32)
    labels_vector = jnp.asarray(labels, dtype=jnp.float32)
    initial = init_params(K_MODEL_SEED)
    final, history = _fit(initial, features_matrix, labels_vector, K_TRAINING_EPOCHS)
    return params_to_json(final), [float(value) for value in history], provenance


def main():
    """Train both modes and write the two artifacts."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    goal = campaign_goal()

    plain_params, plain_history, plain_provenance = _train_one(None)
    goal_params, goal_history, goal_provenance = _train_one(goal)

    plain_record = _artifact(
        plain_params,
        plain_history,
        {
            **plain_provenance,
            "model_seed": K_MODEL_SEED,
            "epochs": K_TRAINING_EPOCHS,
            "goal_name": "",
        },
    )
    goal_record = _artifact(
        goal_params,
        goal_history,
        {
            **goal_provenance,
            "model_seed": K_MODEL_SEED,
            "epochs": K_TRAINING_EPOCHS,
            "goal_name": goal.name,
        },
    )

    plain_path = OUT_DIR / PLAIN_ARTIFACT
    goal_path = OUT_DIR / GOAL_ARTIFACT
    plain_path.write_text(json.dumps(plain_record, indent=2, sort_keys=True) + "\n")
    goal_path.write_text(json.dumps(goal_record, indent=2, sort_keys=True) + "\n")

    print(f"wrote {plain_path} (final loss {plain_history[-1]:.6f})")
    print(f"wrote {goal_path} (final loss {goal_history[-1]:.6f})")


if __name__ == "__main__":
    main()
