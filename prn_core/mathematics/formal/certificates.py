# CEP:FILE: prn_core/mathematics/formal/certificates.py
# CEP:WHAT: Mathematical memory records for the formal subsystem: the ProofCertificate record with JSON serialization, and the CertificateStore that appends records to a JSONL file and answers queries by status with proven records kept separate from conjecture records.
# CEP:WHY: design.md section 24 requires every stored mathematical statement to retain its provenance and verification status, and requires proven statements to be stored separately from conjectures so an unverified conjecture never enters the trusted foundation.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: from_record raises ValueError when a record lacks a required field; the store raises ValueError on a malformed JSONL line; both are explicit failures, never silent drops.
# CEP:ASSUMES: The store path is a trusted repository or test-provided location; statuses are the shared string vocabulary (proven, disproven, unknown, unsupported, conjecture).
# CEP:COST: One file append per certificate; queries re-read the JSONL file.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_store_separates_proven_from_conjectures.
# CEP:SECURITY: No subprocess, no network; writes JSON lines only to the caller-provided path.

"""Proof certificates: the mathematical memory records of design.md section 24."""

import dataclasses
import json
import pathlib
import time

import prn_core.mathematics.formal.lean_interface as lean_interface

# Status of a record whose proof was accepted by the Lean kernel.
K_STATUS_PROVEN: str = "proven"

# Status of a record refuted by a kernel-accepted counterexample.
K_STATUS_DISPROVEN: str = "disproven"

# Status of a record with neither a proof nor a refutation.
K_STATUS_UNKNOWN: str = "unknown"

# Status of a record whose formalization is unavailable.
K_STATUS_UNSUPPORTED: str = "unsupported"

# Status of a discovery-produced record: evidence without a proof.
K_STATUS_CONJECTURE: str = "conjecture"

# Statuses that belong to the conjecture side of the design.md section 24 separation.
K_CONJECTURE_STATUSES: list = [K_STATUS_CONJECTURE, K_STATUS_UNKNOWN, K_STATUS_UNSUPPORTED]

# Required fields of one serialized certificate record.
K_RECORD_FIELDS: list = [
    "statement_text",
    "status",
    "lean_proof",
    "kernel_accepted",
    "artifact_sha256",
    "timestamp",
]


@dataclasses.dataclass
class ProofCertificate:
    """One stored mathematical statement with its provenance trail.

    The artifact_sha256 field pins the exact Lean file content the kernel
    consumed, so the record can point back to the artifact it was derived
    from (design.md section 24 provenance).
    """

    statement_text: str
    status: str
    lean_proof: str
    kernel_accepted: bool
    artifact_sha256: str
    timestamp: float

    # CEP:WHAT: Serializes the certificate into the record dictionary form.
    # CEP:WHY: The store persists records as one JSON line each; the record is the documented interchange form.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; pure dictionary construction.
    # CEP:ASSUMES: none.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_record_roundtrip.
    # CEP:SECURITY: no untrusted input.
    def to_record(self):
        return {
            "statement_text": self.statement_text,
            "status": self.status,
            "lean_proof": self.lean_proof,
            "kernel_accepted": self.kernel_accepted,
            "artifact_sha256": self.artifact_sha256,
            "timestamp": self.timestamp,
        }

    # CEP:ID: CS-086
    # CEP:WHAT: Rebuilds a certificate from one record dictionary, validating the required fields.
    # CEP:WHY: A store query must return the same record it was given; missing fields mean a corrupt record, which is an explicit failure per the no-silent-failure rule.
    # CEP:STATUS: complete
    # CEP:FAILURE: ValueError listing every missing field.
    # CEP:ASSUMES: The record is a dictionary with string, boolean, and float values.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_record_roundtrip and test_certificate_from_record_raises_on_missing_fields.
    # CEP:SECURITY: no untrusted input beyond the caller-provided record.
    @classmethod
    def from_record(cls, record):
        missing = [key for key in K_RECORD_FIELDS if key not in record]
        if missing:
            raise ValueError(f"certificate record is missing fields: {missing}")
        return cls(
            statement_text=record["statement_text"],
            status=record["status"],
            lean_proof=record["lean_proof"],
            kernel_accepted=record["kernel_accepted"],
            artifact_sha256=record["artifact_sha256"],
            timestamp=record["timestamp"],
        )


# CEP:ID: CS-182
# CEP:WHAT: Builds a certificate directly from one kernel-verification outcome.
# CEP:WHY: design.md section 24: the verification result and its provenance are recorded together, with the caller choosing the memory status for the outcome.
# CEP:STATUS: complete
# CEP:FAILURE: none; pure construction.
# CEP:ASSUMES: The status is one of the shared status constants; the caller is responsible for status consistency with the outcome.
# CEP:COST: constant.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_from_outcome_records_kernel_acceptance.
# CEP:SECURITY: no subprocess; pure construction.
def certificate_from_outcome(outcome, status):
    return ProofCertificate(statement_text=outcome.statement, status=status, lean_proof=outcome.proof, kernel_accepted=outcome.kernel_accepted, artifact_sha256=outcome.artifact_sha256, timestamp=time.time())


class CertificateStore:
    """A JSONL-backed mathematical memory with status-separated accessors.

    Proven records and conjecture records are retrieved through distinct
    accessors so a conjecture can never be read out of the proven side of
    the memory (design.md section 24).
    """

    # CEP:WHAT: Creates a store bound to one JSONL path.
    # CEP:WHY: The store path is the persistence boundary of the mathematical memory.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; the path is only touched on append and query.
    # CEP:ASSUMES: The caller controls the directory of the path.
    # CEP:COST: constant.
    # CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_store_separates_proven_from_conjectures.
    # CEP:SECURITY: no subprocess; the path is caller-provided.
    def __init__(self, store_path):
        self._path = pathlib.Path(store_path)

    # CEP:WHAT: Appends one certificate as a JSON line to the store file.
    # CEP:WHY: design.md section 24 stores every mathematical statement with its status; an append-only log preserves insertion order as provenance.
    # CEP:STATUS: complete
    # CEP:FAILURE: Propagates OSError when the directory cannot be created or the file cannot be written.
    # CEP:ASSUMES: The store path is writable by the caller.
    # CEP:COST: one directory check plus one file append.
    # CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_store_separates_proven_from_conjectures.
    # CEP:SECURITY: no subprocess; writes one JSON line to the caller-provided path.
    def append(self, certificate):
        record = certificate.to_record()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")

    # CEP:ID: CS-087
    # CEP:WHAT: Reads every certificate from the JSONL store file.
    # CEP:WHY: Queries answer from the persisted memory, not from an in-process copy, so the file is the single source of truth.
    # CEP:STATUS: complete
    # CEP:FAILURE: Returns an empty list when the file does not exist yet; ValueError on a malformed JSON line.
    # CEP:ASSUMES: The file, when present, contains one JSON record per line.
    # CEP:COST: linear in the number of stored records.
    # CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_store_separates_proven_from_conjectures and test_store_rejects_malformed_lines_and_skips_blank_lines.
    # CEP:SECURITY: no subprocess; reads the caller-provided file only.
    def _read_certificates(self):
        if not self._path.exists():
            return []
        certificates = []
        with self._path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip() == "":
                    continue
                record = json.loads(line)
                certificates.append(ProofCertificate.from_record(record))
        return certificates

    # CEP:WHAT: Returns every record with the requested status.
    # CEP:WHY: The generic status query of design.md section 24 for statuses outside the proven and conjecture split.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; an absent status yields an empty list.
    # CEP:ASSUMES: none.
    # CEP:COST: linear in the number of stored records.
    # CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_store_separates_proven_from_conjectures.
    # CEP:SECURITY: no subprocess; reads the store file only.
    def records_with_status(self, status):
        return [c for c in self._read_certificates() if c.status == status]

    # CEP:WHAT: Returns the proven records: status proven together with kernel acceptance.
    # CEP:WHY: design.md section 24 keeps proven statements in a collection separate from conjectures; requiring kernel acceptance here enforces the section 18 trust boundary at the memory boundary too.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; a record that claims proven without kernel acceptance is excluded.
    # CEP:ASSUMES: none.
    # CEP:COST: linear in the number of stored records.
    # CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_store_separates_proven_from_conjectures.
    # CEP:SECURITY: no subprocess; reads the store file only.
    def proven_records(self):
        return [
            c
            for c in self._read_certificates()
            if c.status == K_STATUS_PROVEN and c.kernel_accepted
        ]

    # CEP:WHAT: Returns the conjecture-side records: conjectures, unknowns, and unsupported claims.
    # CEP:WHY: design.md section 24: conjectures and empirical observations live apart from the trusted foundation; this accessor is that side of the split.
    # CEP:STATUS: complete
    # CEP:FAILURE: none; an empty list means no conjecture-side records exist.
    # CEP:ASSUMES: Disproven records are neither proven nor conjectures and are fetched through records_with_status.
    # CEP:COST: linear in the number of stored records.
    # CEP:EVIDENCE: tests/test_lean_interface.py::test_certificate_store_separates_proven_from_conjectures.
    # CEP:SECURITY: no subprocess; reads the store file only.
    def conjecture_records(self):
        return [c for c in self._read_certificates() if c.status in K_CONJECTURE_STATUSES]


# Re-exported names for callers of the formal package.
VerificationOutcome = lean_interface.VerificationOutcome
