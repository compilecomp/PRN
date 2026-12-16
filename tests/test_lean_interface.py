# CEP:FILE: tests/test_lean_interface.py
# CEP:WHAT: Tests of the Lean trust boundary: the toolchain probe, kernel claim checking, decidable claims, counterexample refutations, rewrite-rule verification including the design.md section 60 regression, and the certificate store.
# CEP:WHY: design.md section 18 (kernel-only rule), section 19 (the four statuses), section 24 (proven records stored separately from conjectures), section 55 (Phase 5), and section 60 (the domain-preservation regression) are verified here.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: Any status, kernel flag, hash, or record disagreement fails.
# CEP:ASSUMES: Kernel-backed tests are skipped when the Lean toolchain is not installed; the UNSUPPORTED branch runs without a spawned process everywhere.
# CEP:COST: One or two lake env lean subprocesses per kernel-backed test.
# CEP:EVIDENCE: CI run of this file.
# CEP:SECURITY: Exercises the two documented subprocess forms of prn_core.mathematics.formal.lean_interface only; the absent-toolchain tests point the probe at a binary path that never exists.

"""Lean interface, certificate store, and rewrite-rule verification tests."""

import hashlib

import pytest

from prn_core.mathematics.formal.certificates import CertificateStore
from prn_core.mathematics.formal.certificates import ProofCertificate
from prn_core.mathematics.formal.certificates import certificate_from_outcome
from prn_core.mathematics.formal.lean_interface import VerificationOutcome
from prn_core.mathematics.formal.lean_interface import VerificationStatus
from prn_core.mathematics.formal.lean_interface import check_claim
from prn_core.mathematics.formal.lean_interface import check_decidable_claim
from prn_core.mathematics.formal.lean_interface import first_error_line
from prn_core.mathematics.formal.lean_interface import output_mentions_sorry
from prn_core.mathematics.formal.lean_interface import refute_by_counterexample
from prn_core.mathematics.formal.lean_interface import toolchain_available
from prn_core.mathematics.formal.verification import verify_rewrite_rule
from prn_core.mathematics.formal.verification import verify_section60_regression

# Path of a binary that never exists; the unsupported-toolchain branch uses it.
K_MISSING_TOOLCHAIN_PATH: str = "/nonexistent/prn-lake-binary"

# A false rational identity used on kernel rejection paths.
K_FALSE_STATEMENT: str = "∀ x : Rat, x + 0 = x + 1"

# A true natural-number statement used on the sorry and timeout branches.
K_TRUE_NAT_STATEMENT: str = "∀ x : Nat, x = x"

# A valid tactic proof of the true natural-number statement.
K_NAT_REFLEXIVE_PROOF: str = "intro x\nexact rfl"

# A proof body that only closes the goal through the sorry escape.
K_SORRY_PROOF: str = "sorry"

# The text of the sorry warning the kernel emits for unproven obligations.
K_SORRY_WARNING_LINE: str = "warning: declaration uses `sorry`"

# Kernel output with no sorry marker.
K_CLEAN_OUTPUT_LINE: str = "info: declaration checks out"

# Kernel output with one info line and two error lines.
K_OUTPUT_WITH_ERRORS: str = "info: one\nerror: two\nerror: three"

# The first error line of the multi-error output.
K_FIRST_ERROR_LINE: str = "error: two"

# Empty output text of the pure output helpers.
K_EMPTY_OUTPUT: str = ""

# A timeout short enough that no kernel check completes within it.
K_TINY_TIMEOUT_SECONDS: float = 0.05

# A true universally quantified claim that no witness can refute.
K_UNREFUTABLE_NAT_CLAIM: str = "∀ n : Nat, n + 0 = n"

# The kernel error marker expected in rejection diagnostics.
K_KERNEL_ERROR_TEXT: str = "error"

# The sorry marker expected in sorry-warning diagnostics.
K_SORRY_MARKER_TEXT: str = "sorry"

# The timeout note expected in timeout diagnostics.
K_TIMEOUT_TEXT: str = "timeout"

# A bogus proof: the kernel must reject it on the false statement.
K_BOGUS_PROOF: str = "exact rfl"

# A bounded decidable truth over Nat.
K_DECIDABLE_TRUE: str = "(2 + 2 : Nat) = 4"

# A bounded decidable falsehood over Nat.
K_DECIDABLE_FALSE: str = "(2 + 2 : Nat) = 5"

# A universally quantified false claim over Nat.
K_REFUTABLE_NAT_CLAIM: str = "∀ n : Nat, n + 0 = n + 1"

# The witness of the refutable claim.
K_REFUTATION_WITNESS: str = "0"

# A true stored rational statement.
K_STORED_PROVEN_STATEMENT: str = "∀ x : Rat, x + 0 = x"

# A stored conjecture statement.
K_STORED_CONJECTURE_STATEMENT: str = "∀ n : Nat, 1 * odd_cumulative(n) = 1 * square(n)"

# The sha256 of the empty string, used as a pinned artifact hash in record tests.
K_FAKE_ARTIFACT_HASH: str = (
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
)

# Number of records the store writes with the proven status (one accepted, one not).
K_STORED_PROVEN_STATUS_COUNT: int = 2

# File name of a store whose lines are all blank.
K_BLANK_STORE_FILE_NAME: str = "blank.jsonl"

# Content of the blank-line store file.
K_BLANK_STORE_CONTENT: str = "\n\n"

# File name of a store whose single line is malformed JSON.
K_MALFORMED_STORE_FILE_NAME: str = "malformed.jsonl"

# A malformed JSONL record line.
K_MALFORMED_RECORD_LINE: str = "{broken json"

# Marker of the from_record validation error message.
K_MISSING_FIELDS_MARKER: str = "missing fields"

# The statement-text field name of a certificate record.
K_FIELD_STATEMENT_TEXT: str = "statement_text"

# Whether the pinned Lean toolchain is available in this environment.
K_TOOLCHAIN_PRESENT: bool = toolchain_available()

# Skip reason for the kernel-backed tests.
K_SKIP_REASON: str = "Lean toolchain not installed"


# CEP:WHAT: The missing-binary probe must report the toolchain as absent.
# CEP:WHY: The UNSUPPORTED status of design.md section 19 is driven by this boolean, so a nonexistent executable path must never read as present.
# CEP:STATUS: complete
# CEP:FAILURE: A True result fails the test.
# CEP:ASSUMES: The path never exists on the test host.
# CEP:COST: One failed exec, no spawned process.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: No process is spawned; the exec of a nonexistent path fails in the parent.
def test_probe_reports_missing_binary_false():
    assert toolchain_available(executable=K_MISSING_TOOLCHAIN_PATH) is False


# CEP:WHAT: The default probe must find the installed lake toolchain.
# CEP:WHY: The PROVEN branch of every other test depends on the probe succeeding first.
# CEP:STATUS: complete
# CEP:FAILURE: A False result fails the test.
# CEP:ASSUMES: The pinned toolchain is installed.
# CEP:COST: One version query subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: Runs "lake --version" as an argument list without a shell.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_probe_finds_toolchain():
    assert toolchain_available() is True


# CEP:WHAT: The sorry marker detection and the first-error extraction run as pure functions on kernel output text.
# CEP:WHY: The sorry detection is what keeps an unproven obligation out of the PROVEN status, so its trigger must be pinned independently of any kernel run.
# CEP:STATUS: complete
# CEP:FAILURE: A sorry warning that goes undetected, or the wrong error line returned, fails the test.
# CEP:ASSUMES: The kernel writes one message per line and prefixes errors with the error marker.
# CEP:COST: Constant; no subprocess.
# CEP:EVIDENCE: CI (this branch runs without the toolchain installed).
# CEP:SECURITY: no untrusted input; pure string inspection.
def test_output_helpers_report_sorry_and_first_error():
    assert output_mentions_sorry(K_SORRY_WARNING_LINE) is True
    assert output_mentions_sorry(K_CLEAN_OUTPUT_LINE) is False
    assert first_error_line(K_OUTPUT_WITH_ERRORS) == K_FIRST_ERROR_LINE
    assert first_error_line(K_EMPTY_OUTPUT) == K_EMPTY_OUTPUT


# CEP:WHAT: A claim check against a missing toolchain must return UNSUPPORTED with no kernel acceptance.
# CEP:WHY: design.md section 19: unavailable formalization is Unsupported, an explicit and non-silent status.
# CEP:STATUS: complete
# CEP:FAILURE: Any other status or a kernel acceptance flag fails the test.
# CEP:ASSUMES: The probe path never exists, so no process is spawned.
# CEP:COST: One failed exec in the probe.
# CEP:EVIDENCE: CI (this branch must pass without Lean installed).
# CEP:SECURITY: No process is spawned; the failed exec happens in the parent.
def test_unsupported_when_toolchain_absent():
    outcome = check_claim(K_FALSE_STATEMENT, K_BOGUS_PROOF, executable=K_MISSING_TOOLCHAIN_PATH)
    assert outcome.status is VerificationStatus.UNSUPPORTED
    assert outcome.kernel_accepted is False
    assert outcome.diagnostics != ""


# CEP:WHAT: The design.md section 60 regression verified through the real Lean kernel: status PROVEN with kernel acceptance.
# CEP:WHY: design.md section 60 fixes the guarded rational rewrite (x*x - 1)/(x - 1) = x + 1 with x ≠ 1, and section 18 allows PROVEN only through kernel acceptance.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than PROVEN or a false kernel flag fails the test.
# CEP:ASSUMES: The pinned toolchain and the formal/ package are the checker.
# CEP:COST: One lake env lean subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_section60_rewrite_rule_proven():
    outcome = verify_section60_regression()
    assert outcome.status is VerificationStatus.PROVEN
    assert outcome.kernel_accepted is True
    assert "sorry" not in outcome.artifact_source
    assert outcome.diagnostics == ""


# CEP:WHAT: The certificate artifact hash of the section 60 verification is stable and matches its source content.
# CEP:WHY: design.md section 24 provenance: a certificate must pin the exact kernel artifact it refers to.
# CEP:STATUS: complete
# CEP:FAILURE: Any hash disagreement between runs or with the source content fails the test.
# CEP:ASSUMES: The file content is a deterministic function of statement and proof.
# CEP:COST: Two lake env lean subprocesses plus two sha256 computations.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_section60_certificate_hash_is_stable():
    first = verify_section60_regression()
    second = verify_section60_regression()
    expected_hash = hashlib.sha256(first.artifact_source.encode("utf-8")).hexdigest()
    assert first.status is VerificationStatus.PROVEN
    assert second.status is VerificationStatus.PROVEN
    assert first.artifact_sha256 == expected_hash
    assert second.artifact_sha256 == expected_hash
    assert "theorem prnClaimCheck" in first.artifact_source


# CEP:WHAT: A syntactically false claim with a bogus proof must be UNKNOWN with the compiler error captured.
# CEP:WHY: design.md section 19: the system must never convert Unknown into Proven; a kernel rejection is recorded with its first error line.
# CEP:STATUS: complete
# CEP:FAILURE: A PROVEN or DISPROVEN status, or empty diagnostics, fails the test.
# CEP:ASSUMES: The kernel rejects the bogus proof.
# CEP:COST: One lake env lean subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_false_claim_with_bogus_proof_is_unknown():
    outcome = verify_rewrite_rule("x + 0 = x + 1", conditions=[], proof_hint=K_BOGUS_PROOF)
    assert outcome.status is VerificationStatus.UNKNOWN
    assert outcome.kernel_accepted is False
    assert "error" in outcome.diagnostics


# CEP:WHAT: A true claim whose only proof body is sorry stays UNKNOWN: the kernel accepts the file with an unproven obligation, and that must never read as PROVEN.
# CEP:WHY: design.md section 18: only kernel acceptance establishes a proof, and sorry is an explicit unproven obligation; exit code zero alone must not decide the status.
# CEP:STATUS: complete
# CEP:FAILURE: A PROVEN or DISPROVEN status, a true kernel flag, or missing sorry diagnostics fails the test.
# CEP:ASSUMES: The kernel emits its sorry warning into the captured output.
# CEP:COST: One lake env lean subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_sorry_proof_is_never_proven():
    outcome = check_claim(K_TRUE_NAT_STATEMENT, K_SORRY_PROOF)
    assert outcome.status is VerificationStatus.UNKNOWN
    assert outcome.kernel_accepted is False
    assert K_SORRY_MARKER_TEXT in outcome.diagnostics


# CEP:WHAT: A kernel check that exceeds its timeout is UNKNOWN with the timeout message recorded, even for a claim that would otherwise be provable.
# CEP:WHY: design.md section 19: no kernel verdict arrived, so no status may claim one; the timeout branch must be exercised on a genuinely provable statement.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than UNKNOWN, or diagnostics without the timeout note, fails the test.
# CEP:ASSUMES: The kernel check takes longer than the tiny timeout constant on every realistic host.
# CEP:COST: One lake env lean subprocess, killed by the timeout.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py; the process is killed on timeout.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_timeout_is_unknown_not_proven():
    outcome = check_claim(K_TRUE_NAT_STATEMENT, K_NAT_REFLEXIVE_PROOF, timeout=K_TINY_TIMEOUT_SECONDS)
    assert outcome.status is VerificationStatus.UNKNOWN
    assert outcome.kernel_accepted is False
    assert K_TIMEOUT_TEXT in outcome.diagnostics


# CEP:WHAT: A rewrite rule without a proof hint is UNKNOWN, without contacting any toolchain.
# CEP:WHY: No proof candidate means no kernel attempt; design.md section 20 only changes a status after a candidate is kernel-checked.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than UNKNOWN fails the test.
# CEP:ASSUMES: The branch must run in environments without Lean.
# CEP:COST: No subprocess at all.
# CEP:EVIDENCE: CI without the toolchain installed.
# CEP:SECURITY: No subprocess is executed on this branch.
def test_rewrite_without_proof_hint_is_unknown():
    outcome = verify_rewrite_rule("x + 0 = x + 1", conditions=[])
    assert outcome.status is VerificationStatus.UNKNOWN
    assert outcome.kernel_accepted is False
    assert "no proof attempt" in outcome.diagnostics


# CEP:WHAT: A rewrite rule outside the translatable fragment is UNSUPPORTED.
# CEP:WHY: design.md section 19: Unsupported means the required formalization is unavailable; an over-limit exponent is exactly that.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than UNSUPPORTED fails the test.
# CEP:ASSUMES: The fragment limit rejects the exponent used here.
# CEP:COST: No subprocess: the fragment check precedes any toolchain contact.
# CEP:EVIDENCE: CI without the toolchain installed.
# CEP:SECURITY: No subprocess is executed on this branch.
def test_rewrite_outside_fragment_is_unsupported():
    outcome = verify_rewrite_rule("x ^ 9 = x", conditions=[], proof_hint=K_BOGUS_PROOF)
    assert outcome.status is VerificationStatus.UNSUPPORTED
    assert outcome.kernel_accepted is False
    assert "fragment" in outcome.diagnostics


# CEP:WHAT: A bounded decidable truth is PROVEN by decide through the kernel.
# CEP:WHY: design.md section 21 lists expression evaluation as a formalization target; decide is the kernel-backed decision path.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than PROVEN fails the test.
# CEP:ASSUMES: The proposition is closed and decidable.
# CEP:COST: One lake env lean subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_decidable_claim_proven_by_decide():
    outcome = check_decidable_claim(K_DECIDABLE_TRUE)
    assert outcome.status is VerificationStatus.PROVEN
    assert outcome.kernel_accepted is True


# CEP:WHAT: A bounded decidable falsehood stays UNKNOWN: the kernel rejection is never converted to PROVEN.
# CEP:WHY: design.md section 19: only an accepted proof makes Proven; a decided falsehood has no accepted proof of the stated proposition.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than UNKNOWN fails the test.
# CEP:ASSUMES: The kernel rejects the false proposition.
# CEP:COST: One lake env lean subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_decidable_false_claim_is_unknown():
    outcome = check_decidable_claim(K_DECIDABLE_FALSE)
    assert outcome.status is VerificationStatus.UNKNOWN
    assert outcome.kernel_accepted is False
    assert "error" in outcome.diagnostics


# CEP:WHAT: An open proposition stays UNKNOWN through decide: the kernel cannot synthesize a decision procedure, and that is not acceptance.
# CEP:WHY: design.md section 19: decide is only a proof for closed decidable propositions; an undecidable instance must surface as Unknown with the compiler error.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than UNKNOWN, or a true kernel flag, fails the test.
# CEP:ASSUMES: The universally quantified proposition admits no Decidable instance.
# CEP:COST: One lake env lean subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_open_proposition_through_decide_is_unknown():
    outcome = check_decidable_claim(K_UNREFUTABLE_NAT_CLAIM)
    assert outcome.status is VerificationStatus.UNKNOWN
    assert outcome.kernel_accepted is False
    assert K_KERNEL_ERROR_TEXT in outcome.diagnostics


# CEP:WHAT: A kernel-accepted counterexample yields DISPROVEN with kernel acceptance.
# CEP:WHY: design.md section 19: Disproven is a valid counterexample established and accepted; the refutation file is kernel-checked here.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than DISPROVEN or a false kernel flag fails the test.
# CEP:ASSUMES: The witness term is valid for the bound variable.
# CEP:COST: One lake env lean subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_refute_by_counterexample_natural_claim():
    outcome = refute_by_counterexample(K_REFUTABLE_NAT_CLAIM, K_REFUTATION_WITNESS)
    assert outcome.status is VerificationStatus.DISPROVEN
    assert outcome.kernel_accepted is True
    assert "witness" in outcome.diagnostics


# CEP:WHAT: A refutation attempt on a true claim stays UNKNOWN: the kernel rejects the negation file, so no counterexample was established.
# CEP:WHY: design.md section 19: Disproven requires a kernel-accepted refutation; a rejected refutation file is a failed proof attempt, recorded as Unknown with its error line.
# CEP:STATUS: complete
# CEP:FAILURE: A DISPROVEN or PROVEN status, or a true kernel flag, fails the test.
# CEP:ASSUMES: The kernel rejects the false negation.
# CEP:COST: One lake env lean subprocess.
# CEP:EVIDENCE: CI with the toolchain installed.
# CEP:SECURITY: The subprocess form documented in lean_interface.py.
@pytest.mark.skipif(not K_TOOLCHAIN_PRESENT, reason=K_SKIP_REASON)
def test_refutation_of_true_claim_is_unknown():
    outcome = refute_by_counterexample(K_UNREFUTABLE_NAT_CLAIM, K_REFUTATION_WITNESS)
    assert outcome.status is VerificationStatus.UNKNOWN
    assert outcome.kernel_accepted is False
    assert K_KERNEL_ERROR_TEXT in outcome.diagnostics


# CEP:WHAT: A refutation against a missing toolchain is UNSUPPORTED without spawning a process.
# CEP:WHY: The Disproven status must never appear without a kernel; the absent-toolchain branch keeps the trust boundary explicit.
# CEP:STATUS: complete
# CEP:FAILURE: Any status other than UNSUPPORTED fails the test.
# CEP:ASSUMES: The probe path never exists.
# CEP:COST: One failed exec in the probe.
# CEP:EVIDENCE: CI without the toolchain installed.
# CEP:SECURITY: No process is spawned; the failed exec happens in the parent.
def test_refute_with_absent_toolchain_is_unsupported():
    outcome = refute_by_counterexample(K_REFUTABLE_NAT_CLAIM, K_REFUTATION_WITNESS, executable=K_MISSING_TOOLCHAIN_PATH)
    assert outcome.status is VerificationStatus.UNSUPPORTED
    assert outcome.kernel_accepted is False


# CEP:WHAT: A certificate record survives the to_record and from_record roundtrip unchanged.
# CEP:WHY: design.md section 24: stored statements keep their provenance; the serialization must be lossless.
# CEP:STATUS: complete
# CEP:FAILURE: Any field drift fails the test.
# CEP:ASSUMES: none.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_certificate_record_roundtrip():
    certificate = ProofCertificate(statement_text=K_STORED_PROVEN_STATEMENT, status="proven", lean_proof="intro x", kernel_accepted=True, artifact_sha256=K_FAKE_ARTIFACT_HASH, timestamp=0.0)
    record = certificate.to_record()
    rebuilt = ProofCertificate.from_record(record)
    assert rebuilt == certificate
    assert record["kernel_accepted"] is True


# CEP:WHAT: A record dictionary that lacks required fields is rejected with a ValueError that names the problem.
# CEP:WHY: design.md section 24 provenance: a silently defaulted or partially rebuilt record would lose its provenance, so a corrupt record must be an explicit failure.
# CEP:STATUS: complete
# CEP:FAILURE: No ValueError, or an error message without the missing-fields note, fails the test.
# CEP:ASSUMES: The record omits every field but the statement text.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_certificate_from_record_raises_on_missing_fields():
    incomplete_record = {K_FIELD_STATEMENT_TEXT: K_STORED_PROVEN_STATEMENT}
    with pytest.raises(ValueError, match=K_MISSING_FIELDS_MARKER):
        ProofCertificate.from_record(incomplete_record)


# CEP:WHAT: The store skips blank lines and raises ValueError on a malformed record line instead of silently dropping it.
# CEP:WHY: The no-silent-failure rule: an unreadable memory line must surface, while blank lines are the documented ignorable separator.
# CEP:STATUS: complete
# CEP:FAILURE: A malformed line that is swallowed, or a blank-line file that errors, fails the test.
# CEP:ASSUMES: The pytest temporary directory is writable.
# CEP:COST: two file reads.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no subprocess; reads files under the pytest temporary directory only.
def test_store_rejects_malformed_lines_and_skips_blank_lines(tmp_path):
    blank_store_path = tmp_path / K_BLANK_STORE_FILE_NAME
    blank_store_path.write_text(K_BLANK_STORE_CONTENT, encoding="utf-8")
    assert CertificateStore(blank_store_path).records_with_status("proven") == []
    malformed_store_path = tmp_path / K_MALFORMED_STORE_FILE_NAME
    malformed_store_path.write_text(K_MALFORMED_RECORD_LINE, encoding="utf-8")
    with pytest.raises(ValueError):
        CertificateStore(malformed_store_path).records_with_status("proven")


# CEP:ID: CS-100
# CEP:WHAT: The certificate store appends records, answers status queries, and keeps proven records separate from conjecture records.
# CEP:WHY: design.md section 24: proven statements live apart from conjectures, and an unverified conjecture must never be read from the proven side.
# CEP:STATUS: complete
# CEP:FAILURE: A conjecture record appearing in proven_records, or a proven-status record without kernel acceptance appearing there, fails the test.
# CEP:ASSUMES: The temporary store path is writable.
# CEP:COST: linear in the number of appended records.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no subprocess; writes one JSONL file under the pytest temporary directory.
def test_certificate_store_separates_proven_from_conjectures(tmp_path):
    store = CertificateStore(tmp_path / "memory.jsonl")
    proven = ProofCertificate(statement_text=K_STORED_PROVEN_STATEMENT, status="proven", lean_proof="intro x", kernel_accepted=True, artifact_sha256=K_FAKE_ARTIFACT_HASH, timestamp=0.0)
    conjecture = ProofCertificate(statement_text=K_STORED_CONJECTURE_STATEMENT, status="conjecture", lean_proof="", kernel_accepted=False, artifact_sha256=K_FAKE_ARTIFACT_HASH, timestamp=0.0)
    unaccepted = ProofCertificate(statement_text=K_STORED_PROVEN_STATEMENT, status="proven", lean_proof="intro x", kernel_accepted=False, artifact_sha256=K_FAKE_ARTIFACT_HASH, timestamp=0.0)
    store.append(proven)
    store.append(conjecture)
    store.append(unaccepted)
    assert len(store.proven_records()) == 1
    assert store.proven_records()[0].statement_text == K_STORED_PROVEN_STATEMENT
    assert len(store.conjecture_records()) == 1
    assert store.conjecture_records()[0].statement_text == K_STORED_CONJECTURE_STATEMENT
    assert len(store.records_with_status("proven")) == K_STORED_PROVEN_STATUS_COUNT
    assert len(store.records_with_status("conjecture")) == 1


# CEP:WHAT: A certificate built from a kernel outcome records the statement, the proof, the kernel flag, and the artifact hash.
# CEP:WHY: design.md section 24: verification results and provenance are recorded together.
# CEP:STATUS: complete
# CEP:FAILURE: Any field drift fails the test.
# CEP:ASSUMES: The outcome is well formed.
# CEP:COST: constant.
# CEP:EVIDENCE: CI.
# CEP:SECURITY: no untrusted input.
def test_certificate_from_outcome_records_kernel_acceptance():
    outcome = VerificationOutcome(statement=K_STORED_PROVEN_STATEMENT, proof="intro x", status=VerificationStatus.PROVEN, kernel_accepted=True, diagnostics="", artifact_sha256=K_FAKE_ARTIFACT_HASH, artifact_source=K_STORED_PROVEN_STATEMENT, elapsed_seconds=0.0)
    certificate = certificate_from_outcome(outcome, "proven")
    assert certificate.kernel_accepted is True
    assert certificate.statement_text == K_STORED_PROVEN_STATEMENT
    assert certificate.lean_proof == "intro x"
    assert certificate.artifact_sha256 == K_FAKE_ARTIFACT_HASH
    assert certificate.timestamp > 0.0
