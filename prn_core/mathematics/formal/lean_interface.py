# CEP:FILE: prn_core/mathematics/formal/lean_interface.py
# CEP:WHAT: The Lean 4 trust boundary of PRN: a toolchain probe, kernel claim checking through lake env lean, decidable-claim checks by decide, and counterexample refutations, each returning one of the four design.md section 19 verification statuses.
# CEP:WHY: design.md section 18 makes kernel acceptance the only path to Proven and section 19 fixes the four statuses (Proven, Disproven, Unknown, Unsupported); this module is the single place where the Python side may ask the Lean kernel anything (design.md sections 20 and 55).
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: A missing toolchain yields UNSUPPORTED, a kernel rejection, timeout, or sorry warning yields UNKNOWN (never Proven), and only a clean kernel acceptance yields PROVEN; a kernel-accepted refutation yields DISPROVEN.
# CEP:ASSUMES: The pinned Lean toolchain (leanprover/lean4:v4.37.0) and the lake package under formal/ are the intended checkers; statements and proofs are pre-elaborated Lean text supplied by the caller.
# CEP:COST: One lake env lean subprocess per claim, bounded by the compile timeout constant.
# CEP:EVIDENCE: tests/test_lean_interface.py.
# CEP:SECURITY: Executes exactly two subprocess forms, both as argument lists without a shell: the probe form "<executable> --version" and the check form "<executable> env lean <temporary .lean file>" run with the repository formal/ directory as the working directory; statement and proof text become the content of a temporary file that is removed after the run; no other input reaches the process.

"""Lean kernel interface: the formal trust boundary of design.md section 18.

A mathematical claim is formally verified only when the proof is accepted by
the trusted proof-checking kernel. Every check in this module returns one of
the four statuses defined by design.md section 19:

- PROVEN: the kernel accepted the file with no error and no sorry warning.
- DISPROVEN: the kernel accepted a refutation built from an explicit witness.
- UNKNOWN: the kernel rejected the file, timed out, or accepted it only with
  an unproven obligation; a rejection is never upgraded to Proven.
- UNSUPPORTED: the required toolchain is unavailable, so no kernel verdict
  of any kind exists.
"""

import dataclasses
import enum
import hashlib
import pathlib
import subprocess
import tempfile
import time

# Name of the lake executable used by the probe and by the kernel check.
K_LAKE_EXECUTABLE: str = "lake"

# Timeout of the toolchain probe in seconds.
K_PROBE_TIMEOUT_SECONDS: int = 30

# Timeout of one kernel check in seconds.
K_COMPILE_TIMEOUT_SECONDS: int = 120

# Name of the claim theorem inside the generated temporary file.
K_CLAIM_THEOREM_NAME: str = "prnClaimCheck"

# Name of the refutation theorem inside the generated temporary file.
K_REFUTATION_THEOREM_NAME: str = "prnRefutation"

# The tactic proof used for bounded decidable propositions.
K_DECIDE_PROOF: str = "decide"

# Marker the Lean compiler emits when a declaration carries an unproven obligation.
K_SORRY_MARKER: str = "sorry"

# Marker the Lean compiler prefixes its error lines with.
K_ERROR_MARKER: str = "error:"

# Prefix of the temporary directory holding the check file.
K_TEMP_PREFIX: str = "prn_lean_check_"

# Name of the temporary Lean file inside the temporary directory.
K_TEMP_FILE_NAME: str = "prn_claim_check.lean"

# Repository depth from this file up to the repository root.
K_REPOSITORY_DEPTH: int = 3

# The lake package directory the kernel check runs in.
K_FORMAL_DIRECTORY: pathlib.Path = (
    pathlib.Path(__file__).resolve().parents[K_REPOSITORY_DEPTH] / "formal"
)

# Diagnostics recorded when the toolchain is unavailable.
K_UNSUPPORTED_MESSAGE: str = "Lean toolchain unavailable: the claim cannot be kernel-checked."

# Diagnostics recorded when the kernel check exceeds its timeout.
K_TIMEOUT_MESSAGE: str = "Lean kernel check exceeded its timeout; no verdict was established."

# Diagnostics recorded when the kernel rejects the file without an error line.
K_KERNEL_REJECTION_MESSAGE: str = "Lean kernel rejected the proof file."

# Indentation prefix applied to every proof line inside the generated file.
K_PROOF_INDENT: str = "  "


class VerificationStatus(enum.Enum):
    """The four verification statuses of design.md section 19."""

    PROVEN = "proven"
    DISPROVEN = "disproven"
    UNKNOWN = "unknown"
    UNSUPPORTED = "unsupported"


@dataclasses.dataclass
class VerificationOutcome:
    """One kernel-verification attempt and its artifacts.

    The artifact_sha256 field is the sha256 of the exact temporary Lean file
    content the kernel consumed, so a certificate can pin the artifact it
    refers to (design.md section 24 provenance).
    """

    statement: str
    proof: str
    status: VerificationStatus
    kernel_accepted: bool
    diagnostics: str
    artifact_sha256: str
    artifact_source: str
    elapsed_seconds: float


# CEP:ID: CS-083
# CEP:WHAT: Probes the Lean toolchain by running the version query of the given executable.
# CEP:WHY: design.md section 19 requires an explicit Unsupported status when formalization is unavailable; the probe turns toolchain absence into a boolean without guessing.
# CEP:STATUS: complete
# CEP:FAILURE: False on any execution failure or probe timeout; True only on a zero exit code.
# CEP:ASSUMES: The executable name or path is provided by the caller (lake by default).
# CEP:COST: One bounded subprocess.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_probe_reports_missing_binary_false.
# CEP:SECURITY: Runs "<executable> --version" as an argument list without a shell; no untrusted input.
def toolchain_available(executable=K_LAKE_EXECUTABLE, timeout=K_PROBE_TIMEOUT_SECONDS):
    try:
        completed = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (subprocess.TimeoutExpired, OSError):
        return False
    return completed.returncode == 0


# CEP:WHAT: Indents every non-empty proof line by the fixed proof indent prefix.
# CEP:WHY: Lean tactic blocks after ':= by' require an indented first tactic; a uniform shift preserves the proof's relative structure, so callers supply proofs at a column-zero baseline.
# CEP:STATUS: complete
# CEP:FAILURE: None; pure string construction.
# CEP:ASSUMES: Proof indentation is relative, so a uniform shift cannot change the meaning.
# CEP:COST: Linear in the proof length.
# CEP:EVIDENCE: The kernel-accepted section 60 file built by this path in tests/test_lean_interface.py.
# CEP:SECURITY: No subprocess; pure string construction.
def _indent_proof(proof_attempt):
    lines = proof_attempt.split("\n")
    indented = [
        K_PROOF_INDENT + line if line.strip() != "" else line for line in lines
    ]
    return "\n".join(indented)


# CEP:WHAT: Builds the exact Lean file content for one claim check.
# CEP:WHY: The kernel input and the recorded artifact hash must be a deterministic pure function of statement and proof (design.md section 24 provenance).
# CEP:STATUS: complete
# CEP:FAILURE: None; pure string construction.
# CEP:ASSUMES: The statement is a well-formed Lean proposition and the proof is tactic-script text at a column-zero baseline.
# CEP:COST: Constant.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_section60_certificate_hash_is_stable.
# CEP:SECURITY: No subprocess; pure string construction.
def build_claim_file_content(lean_statement, proof_attempt, theorem_name=K_CLAIM_THEOREM_NAME):
    indented_proof = _indent_proof(proof_attempt)
    return f"theorem {theorem_name} : {lean_statement} := by\n{indented_proof}\n"


# CEP:WHAT: Builds the Lean file content of a refutation: the negated claim proved from an explicit witness.
# CEP:WHY: design.md section 19 defines Disproven as an established counterexample; this file shape is the kernel-checked negation instance built from the caller's witness term.
# CEP:STATUS: complete
# CEP:FAILURE: None; pure string construction; kernel acceptance is decided by check_claim.
# CEP:ASSUMES: The proposition is a universally quantified Lean statement and the witness is a valid Lean term of the bound variable's type.
# CEP:COST: Constant.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_refute_by_counterexample_natural_claim.
# CEP:SECURITY: No subprocess; pure string construction.
def build_refutation_file_content(prop_text, witness):
    statement = f"¬ ({prop_text})"
    proof = f"exact fun h => absurd (h {witness}) (by decide)"
    return build_claim_file_content(
        statement, proof, theorem_name=K_REFUTATION_THEOREM_NAME
    )


# CEP:WHAT: Joins the captured stdout and stderr of one kernel run into one diagnostics text.
# CEP:WHY: The Lean compiler writes errors to stdout and warnings to either stream, so sorry detection and error capture must consider both.
# CEP:STATUS: complete
# CEP:FAILURE: None; undecodable bytes are replaced.
# CEP:ASSUMES: The subprocess completed with captured byte output.
# CEP:COST: Linear in the output size.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_false_claim_with_bogus_proof_is_unknown.
# CEP:SECURITY: No subprocess; reads process output already in memory.
def combined_output(completed):
    stdout_text = completed.stdout.decode("utf-8", errors="replace")
    stderr_text = completed.stderr.decode("utf-8", errors="replace")
    return stdout_text + stderr_text


# CEP:WHAT: Extracts the first error line of a kernel output, falling back to the first non-empty line.
# CEP:WHY: design.md section 20 requires the failed proof attempt to be reported rather than silently discarded; the first error line is the minimal useful diagnostic.
# CEP:STATUS: complete
# CEP:FAILURE: Returns an empty string when the output is empty.
# CEP:ASSUMES: Lines are separated by newlines.
# CEP:COST: Linear in the output size.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_false_claim_with_bogus_proof_is_unknown.
# CEP:SECURITY: No untrusted input beyond the captured compiler output.
def first_error_line(output_text):
    lines = [line.strip() for line in output_text.splitlines() if line.strip() != ""]
    error_lines = [line for line in lines if K_ERROR_MARKER in line]
    if error_lines:
        return error_lines[0]
    if lines:
        return lines[0]
    return ""


# CEP:WHAT: Reports whether a kernel output mentions an unproven obligation.
# CEP:WHY: A file whose declarations use sorry exits cleanly with a warning, so exit code zero alone would misreport an unproven obligation as Proven.
# CEP:STATUS: complete
# CEP:FAILURE: None; substring check.
# CEP:ASSUMES: The sorry marker appears verbatim in the warning text.
# CEP:COST: Linear in the output size.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_output_helpers_report_sorry_and_first_error and test_sorry_proof_is_never_proven.
# CEP:SECURITY: No untrusted input beyond captured compiler output.
def output_mentions_sorry(output_text):
    return K_SORRY_MARKER in output_text


# CEP:ID: CS-084
# CEP:WHAT: Checks one Lean claim: embeds the statement with the proof attempt into a temporary .lean file and runs the kernel through lake env lean from the repository formal/ directory.
# CEP:WHY: design.md section 18: a claim is formally verified only when the trusted proof-checking kernel accepts the proof, and section 19 forbids ever converting a kernel rejection into Proven.
# CEP:STATUS: complete
# CEP:FAILURE: UNSUPPORTED when the probe cannot run the toolchain; UNKNOWN on kernel rejection, timeout, or sorry warning; PROVEN only on clean acceptance.
# CEP:ASSUMES: The formal/ lake package exists with the pinned toolchain, and the statement and proof are valid Lean text.
# CEP:COST: One bounded subprocess plus one temporary file write.
# CEP:EVIDENCE: tests/test_lean_interface.py (the Proven, Unknown, Unsupported, sorry, and timeout branches).
# CEP:SECURITY: Executes "<executable> env lean <temporary file>" as an argument list without a shell, with the repository formal/ directory as the working directory; the file content is caller-supplied Lean text that the kernel treats as untrusted source; the file is removed after the check.
def check_claim(
    lean_statement,
    proof_attempt,
    executable=K_LAKE_EXECUTABLE,
    timeout=K_COMPILE_TIMEOUT_SECONDS,
    probe=toolchain_available,
):
    if not probe(executable):
        return VerificationOutcome(
            statement=lean_statement,
            proof=proof_attempt,
            status=VerificationStatus.UNSUPPORTED,
            kernel_accepted=False,
            diagnostics=K_UNSUPPORTED_MESSAGE,
            artifact_sha256="",
            artifact_source="",
            elapsed_seconds=0.0,
        )
    lean_source = build_claim_file_content(lean_statement, proof_attempt)
    artifact_sha256 = hashlib.sha256(lean_source.encode("utf-8")).hexdigest()
    with tempfile.TemporaryDirectory(prefix=K_TEMP_PREFIX) as temp_directory:
        file_path = pathlib.Path(temp_directory) / K_TEMP_FILE_NAME
        file_path.write_text(lean_source, encoding="utf-8")
        started = time.monotonic()
        try:
            completed = subprocess.run(
                [executable, "env", "lean", str(file_path)],
                cwd=str(K_FORMAL_DIRECTORY),
                capture_output=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return VerificationOutcome(
                statement=lean_statement,
                proof=proof_attempt,
                status=VerificationStatus.UNKNOWN,
                kernel_accepted=False,
                diagnostics=K_TIMEOUT_MESSAGE,
                artifact_sha256=artifact_sha256,
                artifact_source=lean_source,
                elapsed_seconds=timeout,
            )
        except OSError as error:
            return VerificationOutcome(
                statement=lean_statement,
                proof=proof_attempt,
                status=VerificationStatus.UNSUPPORTED,
                kernel_accepted=False,
                diagnostics=f"cannot run the Lean toolchain: {error}",
                artifact_sha256=artifact_sha256,
                artifact_source=lean_source,
                elapsed_seconds=0.0,
            )
    elapsed = time.monotonic() - started
    output_text = combined_output(completed)
    kernel_accepted = completed.returncode == 0 and not output_mentions_sorry(output_text)
    if kernel_accepted:
        return VerificationOutcome(
            statement=lean_statement,
            proof=proof_attempt,
            status=VerificationStatus.PROVEN,
            kernel_accepted=True,
            diagnostics="",
            artifact_sha256=artifact_sha256,
            artifact_source=lean_source,
            elapsed_seconds=elapsed,
        )
    diagnostics_text = first_error_line(output_text)
    if diagnostics_text == "":
        diagnostics_text = K_KERNEL_REJECTION_MESSAGE
    return VerificationOutcome(
        statement=lean_statement,
        proof=proof_attempt,
        status=VerificationStatus.UNKNOWN,
        kernel_accepted=False,
        diagnostics=diagnostics_text,
        artifact_sha256=artifact_sha256,
        artifact_source=lean_source,
        elapsed_seconds=elapsed,
    )


# CEP:ID: CS-102
# CEP:WHAT: Checks a bounded decidable proposition with the kernel by supplying decide as the entire proof body.
# CEP:WHY: design.md section 21 lists expression evaluation as a formalization target; decide is the kernel-backed decision procedure for closed decidable propositions.
# CEP:STATUS: complete
# CEP:FAILURE: UNKNOWN when the proposition is not decided by the kernel (including open propositions); PROVEN when the kernel decides it true.
# CEP:ASSUMES: The proposition is a closed Lean proposition with a Decidable instance the kernel can evaluate.
# CEP:COST: One bounded subprocess.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_decidable_claim_proven_by_decide and test_open_proposition_through_decide_is_unknown.
# CEP:SECURITY: Delegates to check_claim; no additional subprocess.
def check_decidable_claim(
    prop_text,
    executable=K_LAKE_EXECUTABLE,
    timeout=K_COMPILE_TIMEOUT_SECONDS,
    probe=toolchain_available,
):
    return check_claim(
        prop_text,
        K_DECIDE_PROOF,
        executable=executable,
        timeout=timeout,
        probe=probe,
    )


# CEP:ID: CS-085
# CEP:WHAT: Refutes a universally quantified claim by building the kernel-checked negation from an explicit witness term.
# CEP:WHY: design.md section 19 defines Disproven as a valid counterexample established and accepted; only kernel acceptance of the negation file produces that status here.
# CEP:STATUS: complete
# CEP:FAILURE: UNKNOWN when the kernel rejects the refutation file; UNSUPPORTED when the toolchain is unavailable; DISPROVEN only on kernel acceptance.
# CEP:ASSUMES: The proposition is a universally quantified Lean statement whose bound variable admits the witness term, and the instance at the witness is decidable.
# CEP:COST: One bounded subprocess.
# CEP:EVIDENCE: tests/test_lean_interface.py::test_refute_by_counterexample_natural_claim and test_refutation_of_true_claim_is_unknown.
# CEP:SECURITY: Delegates to check_claim; the refutation file is caller text plus the fixed absurd shape.
def refute_by_counterexample(
    prop_text,
    witness,
    executable=K_LAKE_EXECUTABLE,
    timeout=K_COMPILE_TIMEOUT_SECONDS,
    probe=toolchain_available,
):
    negation_statement = f"¬ ({prop_text})"
    refutation_proof = f"exact fun h => absurd (h {witness}) (by decide)"
    kernel_result = check_claim(
        negation_statement,
        refutation_proof,
        executable=executable,
        timeout=timeout,
        probe=probe,
    )
    if kernel_result.status is VerificationStatus.PROVEN:
        return dataclasses.replace(
            kernel_result,
            status=VerificationStatus.DISPROVEN,
            diagnostics=f"kernel accepted the refutation at witness {witness}",
        )
    return kernel_result
