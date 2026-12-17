# CEP:FILE: si_agent/tests/test_training.py
# CEP:WHAT: Tests of the seeded acceptance-labeled training pipeline: corpus determinism (identical rows, labels, and provenance under the fixed seed, with the declared row count and label domain), the recorded label provenance (the generator kind, the seed, the label rule, and the prn_core.si functions), recomputation of labels through the documented mapping and the authoritative acceptance predicate, and train_model determinism with an identical per-epoch loss history.
# CEP:WHY: design.md section 82.3 requires seeded synthetic cycles whose labels come from the acceptance predicate itself with recorded provenance, and section 84.3 requires testing of the training pipeline; the whole file skips cleanly while the parallel prn_core.si package is absent (pytest.importorskip, the documented contract of the sibling task), so the suite stays green before the sibling lands and exercises the corpus once it lands.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: any determinism, provenance, label-recomputation, or training assertion failing once prn_core.si is importable; before that, the file skips.
# CEP:ASSUMES: prn_core.si.records and prn_core.si.acceptance follow the documented contract (the SiGateInputs structure of formal/PrnCore/SI/Basic.lean in snake_case and decide returning a decision record with the accepted boolean); the suite runs from the repository root with PYTHONPATH=..
# CEP:COST: two corpus builds and two full trainings; bounded.
# CEP:EVIDENCE: CI run of si_agent/tests.
# CEP:SECURITY: no untrusted input.

"""Training pipeline tests (skip until prn_core.si lands)."""

import math

import pytest

pytest.importorskip("prn_core.si.records")
pytest.importorskip("prn_core.si.acceptance")

from prn_core.si.acceptance import decide

from si_agent.hypothesis_model import K_FEATURE_COUNT
from si_agent.hypothesis_model import K_TRAINING_EPOCHS
from si_agent.training import K_CORPUS_GENERATOR
from si_agent.training import K_CORPUS_ROWS
from si_agent.training import K_CORPUS_SEED
from si_agent.training import build_training_corpus
from si_agent.training import gate_inputs_from_features
from si_agent.training import train_model

# The importorskip pair above runs before the prn_core.si imports: the whole
# file skips cleanly while the parallel acceptance package is absent (the
# documented sibling contract), so the suite stays green before it lands.

# Rows whose labels the test recomputes through the documented mapping.
K_RECHECK_ROWS: int = 64

# The accepted label value.
K_LABEL_ACCEPTED: float = 1.0

# The rejected label value.
K_LABEL_REJECTED: float = 0.0

# The last entry of a loss history.
K_LAST_ENTRY: int = -1

# The first entry of a loss history.
K_FIRST_ENTRY: int = 0

# The parameter field names compared bitwise in the training test.
K_PARAM_FIELDS: tuple[str, ...] = ("w1", "b1", "w2", "b2")


# CEP:ID: CS-411
# CEP:WHAT: The corpus determinism test: two corpus builds under the fixed seed produce identical rows, labels, and provenance, every row has six features inside the unit interval and a label of exactly 1.0 or 0.0, both label values occur, and a boolean seed raises ValueError.
# CEP:WHY: design.md section 82.3 requires the seeded synthetic corpus to be deterministic; the label-domain and both-classes assertions pin the corpus as acceptance decisions rather than constants.
# CEP:STATUS: complete
# CEP:FAILURE: any row, label, or provenance drift between the two builds, an out-of-domain feature or label, or a missing label class.
# CEP:ASSUMES: decide is deterministic in its gate inputs.
# CEP:COST: two corpus builds.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_corpus_is_deterministic():
    rows_first, provenance_first = build_training_corpus(K_CORPUS_SEED)
    rows_second, provenance_second = build_training_corpus(K_CORPUS_SEED)
    assert rows_first == rows_second
    assert provenance_first == provenance_second
    assert len(rows_first) == K_CORPUS_ROWS
    labels = []
    for features, label in rows_first:
        assert len(features) == K_FEATURE_COUNT
        assert all(0.0 <= value <= 1.0 for value in features)
        assert label in (K_LABEL_ACCEPTED, K_LABEL_REJECTED)
        labels.append(label)
    assert K_LABEL_ACCEPTED in labels
    assert K_LABEL_REJECTED in labels
    with pytest.raises(ValueError):
        build_training_corpus(True)


# CEP:ID: CS-412
# CEP:WHAT: The provenance test: the corpus records the generator kind synthetic-seeded, the seed, the row count, the label rule that names decide, and the prn_core.si functions consumed.
# CEP:WHY: design.md section 82.3 requires the provenance of every training row to be recorded; the provenance dictionary is the auditable record that the corpus is synthetic and acceptance-labeled rather than model-graded.
# CEP:STATUS: complete
# CEP:FAILURE: any missing provenance key or wrong value fails the test.
# CEP:ASSUMES: the provenance schema of si_agent/training.py.
# CEP:COST: one corpus build.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_corpus_records_label_provenance():
    _rows, provenance = build_training_corpus(K_CORPUS_SEED)
    assert provenance["generator"] == K_CORPUS_GENERATOR
    assert provenance["seed"] == K_CORPUS_SEED
    assert provenance["row_count"] == K_CORPUS_ROWS
    assert "decide" in provenance["label_rule"]
    assert "prn_core.si.acceptance.decide" in provenance["prn_core_si_functions"]
    assert "prn_core.si.records.SiGateInputs" in provenance["prn_core_si_functions"]


# CEP:ID: CS-413
# CEP:WHAT: The label-origin test: for the first rows of the corpus, the stored label equals the recomputed decision of the authoritative acceptance predicate on the gate inputs that the documented mapping derives from the same features.
# CEP:WHY: design.md section 82.3 requires labels computed from the acceptance predicate, never from the model; recomputing the decision independently of the stored label proves the origin end to end.
# CEP:STATUS: complete
# CEP:FAILURE: any recomputed label differing from the stored label.
# CEP:ASSUMES: decide is deterministic in its gate inputs and the gate-input mapping follows its documented contract.
# CEP:COST: K_RECHECK_ROWS acceptance decisions.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_labels_are_acceptance_derived():
    rows, _provenance = build_training_corpus(K_CORPUS_SEED)
    for features, label in rows[:K_RECHECK_ROWS]:
        decision = decide(gate_inputs_from_features(features))
        expected = K_LABEL_ACCEPTED if decision.accepted else K_LABEL_REJECTED
        assert label == expected


# CEP:ID: CS-414
# CEP:WHAT: The train_model determinism test: two default calls produce bitwise-identical parameters and identical per-epoch loss histories of the declared epoch count, and the loss history decreases and stays finite.
# CEP:WHY: design.md section 82.2 requires deterministic training under the fixed corpus seed, the fixed initialization seed, and the fixed epoch budget; the parameter assertion is bitwise and the history assertion is exact.
# CEP:STATUS: complete
# CEP:FAILURE: any parameter-byte or history-entry drift between the two calls.
# CEP:ASSUMES: the pinned CPU backend's scan is deterministic for identical inputs.
# CEP:COST: two full trainings.
# CEP:EVIDENCE: this test.
# CEP:SECURITY: no untrusted input.
def test_train_model_is_deterministic():
    params_first, history_first = train_model()
    params_second, history_second = train_model()
    for name in K_PARAM_FIELDS:
        left = getattr(params_first, name)
        right = getattr(params_second, name)
        assert left.tobytes() == right.tobytes()
    assert history_first == history_second
    assert len(history_first) == K_TRAINING_EPOCHS
    assert all(math.isfinite(value) for value in history_first)
    assert history_first[K_LAST_ENTRY] < history_first[K_FIRST_ENTRY]
