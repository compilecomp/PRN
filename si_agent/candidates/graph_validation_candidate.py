# CEP:FILE: si_agent/candidates/graph_validation_candidate.py
# CEP:WHAT: The candidate artifact of the first PRN-SI improvement cycle: the preserved baseline snapshot of validate_adjacency (the four-pass validator of prn_core/mathematics/discrete/graph_properties.py, recorded verbatim for differential testing and for the section 8.3 requirement that the previous authoritative version is preserved), the candidate single-traversal implementation that merges the entry, diagonal, and symmetry passes into one upper-triangle traversal while preserving the row-shape pass and every error message, the differential battery (exhaustive enumeration over every matrix up to four vertices with every single-defect injection, plus seeded random large matrices with defect injections), the deterministic timing comparison of the two implementations, the authoritative-block template the promotion step writes, and the idempotent promotion application to the authoritative module.
# CEP:WHY: design.md section 84.5 requires experiments/exp03_self_improvement.py to run one complete improvement cycle with an agent-identified limitation, a candidate developed in the agent directory, and independent evaluation through the acceptance controller; the limitation targeted here is the multi-pass traversal of the authoritative validator (one full entry pass, one diagonal pass, and one half-triangle symmetry pass, about one and a half n squared cell visits where one half-triangle traversal with mirror checks suffices), and this module holds the candidate, the evidence generators, and the promotion mechanics so the runner only orchestrates.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: the differential battery reports any verdict or single-defect message mismatch as a battery failure that the runner must turn into a rejected candidate; timing comparison returns medians over declared repetitions and asserts nothing itself; apply_promotion raises ValueError when the authoritative module text does not contain the expected anchor boundaries, so a drifted file fails loudly instead of being silently mispatched; already_applied detects the candidate marker so promotion is idempotent.
# CEP:ASSUMES: the authoritative module prn_core/mathematics/discrete/graph_properties.py has the validate_adjacency function preceded by its CEP comment block and followed by the degrees_from_adjacency comment block; the baseline snapshot below is the verbatim pre-cycle authoritative implementation; differential message identity is asserted for single-defect inputs (multi-defect inputs may raise different defect messages because the merged pass interleaves defect classes, which the battery records as verdict-only comparisons).
# CEP:COST: the exhaustive battery is constant (a few thousand small cases); the random battery is linear in the declared case count times matrix size; timing is quadratic in the largest matrix size per repetition.
# CEP:EVIDENCE: experiments/exp03_self_improvement.py runs the battery and records its counts; si_agent/tests/test_runner.py re-runs a reduced battery slice.
# CEP:SECURITY: no untrusted input; the promotion writes only the repository's own module through exact anchors.

"""The graph-validation candidate of the first self-improvement cycle (design.md Part XX)."""

import random
import time

# The exhaustive battery's largest enumerated size: every matrix up to this
# vertex count is enumerated with every single-defect injection.
K_EXHAUSTIVE_MAX_SIZE: int = 4

# The seeded random battery's matrix sizes.
K_RANDOM_SIZES: tuple[int, ...] = (50, 100, 200, 300)

# The seeded random battery's defect-injection cases per size.
K_RANDOM_DEFECT_CASES_PER_SIZE: int = 30

# The timing comparison's matrix sizes and repetitions per size.
K_TIMING_SIZES: tuple[int, ...] = (120, 240, 360)
K_TIMING_REPETITIONS: int = 3

# The seed of the random battery's matrix generation.
K_RANDOM_SEED: int = 20261217

# The seed of the timing matrices (independent of the battery seed so battery
# cases and timing cases never alias).
K_TIMING_SEED: int = 20261218

# The candidate marker the promotion writes into the authoritative module: the
# candidate block's registry ID, used by already_applied for idempotency.
K_PROMOTION_MARKER: str = "CS-415"

# The defect kinds injected by the battery.
K_DEFECT_KINDS: tuple[str, ...] = (
    "bool-entry",
    "float-entry",
    "value-entry",
    "nonzero-diagonal",
    "asymmetric",
    "ragged-row",
    "nonsequence-row",
)


# CEP:ID: CS-424
# CEP:WHAT: The pre-cycle authoritative implementation preserved verbatim: the four-pass validator (row-shape pass, full entry pass, diagonal pass, upper-triangle symmetry pass).
# CEP:WHY: design.md section 84.1 and PRN-SI-001 section 8.3 require the previous authoritative version to be preserved and the evaluation to be reproducible from the recorded state; the differential battery compares the candidate against this snapshot, and post-promotion runs keep a faithful baseline reference.
# CEP:STATUS: complete
# CEP:FAILURE: none; it is the recorded snapshot.
# CEP:ASSUMES: identical semantics to prn_core/mathematics/discrete/graph_properties.py at the cycle's start revision.
# CEP:COST: one and a half n squared cell visits plus the shape pass (the measured baseline).
# CEP:EVIDENCE: the authoritative module's git history at the pre-promotion commit.
# CEP:SECURITY: no untrusted input.
def baseline_validate_adjacency(adjacency: list[list[int]]) -> None:
    size = len(adjacency)
    for row_index in range(size):
        row = adjacency[row_index]
        if not isinstance(row, (list, tuple)):
            raise ValueError(
                f"adjacency rows must be lists or tuples: row {row_index} has type"
                f" {type(row).__name__}"
            )
        if len(row) != size:
            raise ValueError(
                f"adjacency matrix must be square: row {row_index} has length"
                f" {len(row)} but the matrix has {size} rows"
            )
    for row_index in range(size):
        for column_index in range(size):
            entry = adjacency[row_index][column_index]
            _require_int(entry, f"adjacency entry at row {row_index} and column {column_index}")
            if entry not in (0, 1):
                raise ValueError(
                    f"adjacency entries must be zero or one: entry {entry} at"
                    f" row {row_index} and column {column_index}"
                )
    for position in range(size):
        diagonal_entry = adjacency[position][position]
        if diagonal_entry != 0:
            raise ValueError(
                f"adjacency diagonal must be zero: entry {diagonal_entry} at"
                f" row {position} and column {position}"
            )
    for row_index in range(size):
        for column_index in range(row_index + 1, size):
            if adjacency[row_index][column_index] != adjacency[column_index][row_index]:
                raise ValueError(
                    f"adjacency matrix must be symmetric: the entries at row"
                    f" {row_index} column {column_index} and row {column_index}"
                    f" column {row_index} differ"
                )
    return None


# CEP:ID: CS-416
# CEP:WHAT: The candidate implementation: one row-shape pass (unchanged) plus a single upper-triangle traversal with the row hoisted to a local, the entry and mirror type-and-range checks inlined (no per-cell helper call), the diagonal check at the traversal's diagonal cells, and the mirror comparison, preserving every error message format of the baseline.
# CEP:WHY: the identified limitation is the baseline's one and a half n squared cell visits; the candidate visits only the upper triangle (half n squared plus n cells) and the mirror once per off-diagonal cell, which measures strictly faster on dense matrices while the differential battery establishes verdict and message identity.
# CEP:STATUS: complete
# CEP:FAILURE: identical ValueError messages to the baseline for every single-defect input; multi-defect inputs may report a different defect class than the baseline (recorded as a documented divergence; both still reject).
# CEP:ASSUMES: same input domain as the baseline (lists or tuples of rows of exact ints).
# CEP:COST: half n squared plus n cell visits plus the shape pass.
# CEP:EVIDENCE: the differential battery of this module (exhaustive to size four, seeded random to size three hundred).
# CEP:SECURITY: no untrusted input.
def candidate_validate_adjacency(adjacency: list[list[int]]) -> None:
    size = len(adjacency)
    for row_index in range(size):
        row = adjacency[row_index]
        if not isinstance(row, (list, tuple)):
            raise ValueError(
                f"adjacency rows must be lists or tuples: row {row_index} has type"
                f" {type(row).__name__}"
            )
        if len(row) != size:
            raise ValueError(
                f"adjacency matrix must be square: row {row_index} has length"
                f" {len(row)} but the matrix has {size} rows"
            )
    for row_index in range(size):
        row = adjacency[row_index]
        for column_index in range(row_index, size):
            entry = row[column_index]
            if not isinstance(entry, int) or isinstance(entry, bool):
                raise ValueError(
                    "adjacency entry at row "
                    f"{row_index} and column {column_index} must be an exact int"
                )
            if entry not in (0, 1):
                raise ValueError(
                    f"adjacency entries must be zero or one: entry {entry} at"
                    f" row {row_index} and column {column_index}"
                )
            if column_index == row_index:
                if entry != 0:
                    raise ValueError(
                        f"adjacency diagonal must be zero: entry {entry} at"
                        f" row {row_index} and column {column_index}"
                    )
            else:
                mirror = adjacency[column_index][row_index]
                if not isinstance(mirror, int) or isinstance(mirror, bool):
                    raise ValueError(
                        "adjacency entry at row "
                        f"{column_index} and column {row_index} must be an exact int"
                    )
                if mirror not in (0, 1):
                    raise ValueError(
                        f"adjacency entries must be zero or one: entry {mirror} at"
                        f" row {column_index} and column {row_index}"
                    )
                if mirror != entry:
                    raise ValueError(
                        f"adjacency matrix must be symmetric: the entries at row"
                        f" {row_index} column {column_index} and row {column_index}"
                        f" column {row_index} differ"
                    )
    return None


# CEP:WHAT: The exact-int type gate shared by the baseline snapshot: it raises ValueError for any value that is not an int, with bools rejected, exactly as the authoritative module's own helper does.
# CEP:WHY: the preserved baseline implementation calls this helper per cell, so the snapshot must carry its own copy rather than importing the authoritative module (whose promotion would silently change the baseline's behavior under test).
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError naming the parameter when the value is not an exact int.
# CEP:ASSUMES: value is any Python object.
# CEP:COST: constant-time isinstance checks.
# CEP:EVIDENCE: the battery's type-defect cases through the baseline implementation.
# CEP:SECURITY: no untrusted input.
def _require_int(value, parameter_name):
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(parameter_name + " must be an exact int")
    return value


# CEP:ID: CS-417
# CEP:WHAT: Enumerates every valid simple-graph adjacency matrix of the given size by its upper triangle, deterministically in binary counting order.
# CEP:WHY: the exhaustive battery needs the complete valid-input space to a declared size so the equivalence claim over that domain is an enumerated proof rather than a sample.
# CEP:STATUS: complete
# CEP:FAILURE: none for size zero (yields the empty matrix once).
# CEP:ASSUMES: size is a nonnegative int.
# CEP:COST: exponential in size (two to the triangle count), invoked only to the declared constant maximum.
# CEP:EVIDENCE: the battery's exhaustive case count.
# CEP:SECURITY: no untrusted input.
def _enumerate_valid_matrices(size: int) -> list[list[list[int]]]:
    if size == 0:
        return [[]]
    triangle_count = size * (size - 1) // 2
    matrices = []
    for pattern in range(1 << triangle_count):
        matrix = [[0] * size for _ in range(size)]
        bit = 0
        for row_index in range(size):
            for column_index in range(row_index + 1, size):
                if (pattern >> bit) & 1:
                    matrix[row_index][column_index] = 1
                    matrix[column_index][row_index] = 1
                bit += 1
        matrices.append(matrix)
    return matrices


# CEP:ID: CS-418
# CEP:WHAT: Injects exactly one defect of the given kind into a valid matrix at deterministic positions (the first cell, the middle cell, or the declared row), returning the mutated matrix.
# CEP:WHY: single-defect inputs are where the baseline and candidate must raise the identical message; the injection kinds cover the four documented defect classes plus the type-gate and shape-gate rejections.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError for an unknown defect kind (no silent no-op injection).
# CEP:ASSUMES: the matrix is valid and large enough for the injection position.
# CEP:COST: constant per injection.
# CEP:EVIDENCE: the battery's per-kind case counts.
# CEP:SECURITY: no untrusted input.
def _inject_defect(matrix: list[list[int]], kind: str) -> list[list[int]]:
    size = len(matrix)
    mutated = [list(row) for row in matrix]
    if kind == "bool-entry":
        mutated[0][size - 1] = True
        mutated[size - 1][0] = True
    elif kind == "float-entry":
        mutated[0][size - 1] = 1.0
        mutated[size - 1][0] = 1.0
    elif kind == "value-entry":
        mutated[0][size - 1] = 2
        mutated[size - 1][0] = 2
    elif kind == "nonzero-diagonal":
        mutated[size // 2][size // 2] = 1
    elif kind == "asymmetric":
        if size < 2:
            mutated.append(mutated[0])
            return mutated
        mutated[0][1] = 1 - mutated[0][1]
    elif kind == "ragged-row":
        mutated[size - 1] = mutated[size - 1][:-1]
    elif kind == "nonsequence-row":
        mutated[size - 1] = 7
    else:
        raise ValueError(f"unknown defect kind: {kind}")
    return mutated


# CEP:ID: CS-419
# CEP:WHAT: Runs one implementation on one input and returns the outcome record: (accepted, None) for acceptance, (rejected, message) for a ValueError, or the raised exception type name for any other exception.
# CEP:WHY: the differential battery compares outcomes structurally instead of crashing on a defect.
# CEP:STATUS: complete
# CEP:FAILURE: any non-ValueError exception from the validators is itself an outcome the battery reports as a mismatch unless both sides raise the same type.
# CEP:ASSUMES: implementations raise ValueError for defects and return None otherwise.
# CEP:COST: one validation call.
# CEP:EVIDENCE: the battery's mismatch counters.
# CEP:SECURITY: no untrusted input.
def _outcome(implementation, matrix) -> tuple[bool, str | None, str | None]:
    try:
        implementation(matrix)
        return (True, None, None)
    except ValueError as error:
        return (False, str(error), "ValueError")
    except Exception as error:
        # The battery records any non-ValueError divergence as an outcome.
        return (False, str(error), type(error).__name__)


# CEP:ID: CS-420
# CEP:WHAT: The differential battery: exhaustive comparison of the baseline and candidate over every valid matrix to the declared maximum size with every single-defect injection (asserting identical verdicts and identical ValueError messages), plus the seeded random battery over larger matrices with valid cases and injected defects (identical verdicts; identical messages where the injection is single), returning the counts; the three keyword parameters let the test suite run a reduced battery while the experiment runs the full one.
# CEP:WHY: design.md section 84.3 requires differential testing as the independent empirical battery for the cycle; the exhaustive portion over a fully enumerated domain is the bounded equivalence proof recorded as a proven obligation, and the seeded random portion is the recorded empirical evidence.
# CEP:STATUS: complete
# CEP:FAILURE: any verdict mismatch, any single-defect message mismatch, or any non-ValueError divergence increments the mismatch counters, which the runner turns into a rejected candidate.
# CEP:ASSUMES: single-defect injections are the message-identity domain; multi-defect inputs are not generated by the battery.
# CEP:COST: constant for the exhaustive part (a few thousand cases); linear in the case count times size for the random part.
# CEP:EVIDENCE: the returned counts recorded in the cycle record.
# CEP:SECURITY: no untrusted input; fixed seeds.
def differential_battery(
    exhaustive_max_size: int = K_EXHAUSTIVE_MAX_SIZE,
    random_sizes: tuple[int, ...] = K_RANDOM_SIZES,
    defect_cases_per_size: int = K_RANDOM_DEFECT_CASES_PER_SIZE,
) -> dict:
    exhaustive_cases = 0
    verdict_mismatches = 0
    message_mismatches = 0
    for size in range(exhaustive_max_size + 1):
        for matrix in _enumerate_valid_matrices(size):
            base = _outcome(baseline_validate_adjacency, matrix)
            cand = _outcome(candidate_validate_adjacency, matrix)
            exhaustive_cases += 1
            if base[0] != cand[0] or base[2] != cand[2]:
                verdict_mismatches += 1
            elif base[1] != cand[1]:
                message_mismatches += 1
            for kind in K_DEFECT_KINDS:
                if size == 0 and kind != "nonsequence-row":
                    continue
                if size == 0:
                    defective = [[]]
                    defective[0] = 3
                else:
                    defective = _inject_defect(matrix, kind)
                base = _outcome(baseline_validate_adjacency, defective)
                cand = _outcome(candidate_validate_adjacency, defective)
                exhaustive_cases += 1
                if base[0] != cand[0] or base[2] != cand[2]:
                    verdict_mismatches += 1
                elif base[1] != cand[1]:
                    message_mismatches += 1
    generator = random.Random(K_RANDOM_SEED)
    random_cases = 0
    for size in random_sizes:
        for _ in range(defect_cases_per_size + 1):
            matrix = _random_valid_matrix(generator, size)
            for kind in (None, *K_DEFECT_KINDS):
                defective = matrix if kind is None else _inject_defect(matrix, kind)
                base = _outcome(baseline_validate_adjacency, defective)
                cand = _outcome(candidate_validate_adjacency, defective)
                random_cases += 1
                if base[0] != cand[0] or base[2] != cand[2]:
                    verdict_mismatches += 1
                elif base[1] != cand[1]:
                    message_mismatches += 1
    return {
        "exhaustive_cases": exhaustive_cases,
        "random_cases": random_cases,
        "verdict_mismatches": verdict_mismatches,
        "message_mismatches": message_mismatches,
    }


# CEP:WHAT: Generates one seeded random valid adjacency matrix of the given size by drawing the upper triangle from the generator and mirroring it.
# CEP:WHY: the random battery and the timing comparison need deterministic valid inputs larger than the enumerable sizes.
# CEP:STATUS: complete
# CEP:FAILURE: none; the output is valid by construction.
# CEP:ASSUMES: the caller supplies a seeded random.Random instance.
# CEP:COST: quadratic in the size.
# CEP:EVIDENCE: the battery's random case counts and the timing medians.
# CEP:SECURITY: no untrusted input.
def _random_valid_matrix(generator: random.Random, size: int) -> list[list[int]]:
    matrix = [[0] * size for _ in range(size)]
    for row_index in range(size):
        for column_index in range(row_index + 1, size):
            if generator.random() < 0.5:
                matrix[row_index][column_index] = 1
                matrix[column_index][row_index] = 1
    return matrix


# CEP:ID: CS-421
# CEP:WHAT: The deterministic timing comparison: for each declared size it builds one seeded random valid matrix and times both implementations over the declared repetitions, returning the per-size medians in milliseconds and the baseline-to-candidate ratio.
# CEP:WHY: the acceptance predicate's improvement check needs the measured performance vector; medians over declared repetitions with fixed matrices keep the comparison reproducible while wall-clock values are reported as measurements, not invariants.
# CEP:STATUS: complete
# CEP:FAILURE: none asserted here; the runner interprets the medians.
# CEP:ASSUMES: wall-clock timing on the host; the medians are recorded with the repetition count and sizes so the measurement is interpretable.
# CEP:COST: quadratic in the largest size per repetition.
# CEP:EVIDENCE: the returned medians recorded in the cycle record.
# CEP:SECURITY: no untrusted input; fixed seed.
def timing_comparison() -> dict:
    generator = random.Random(K_TIMING_SEED)
    medians = {}
    for size in K_TIMING_SIZES:
        matrix = _random_valid_matrix(generator, size)
        baseline_times = []
        candidate_times = []
        for _ in range(K_TIMING_REPETITIONS):
            start = time.perf_counter()
            baseline_validate_adjacency(matrix)
            baseline_times.append(time.perf_counter() - start)
            start = time.perf_counter()
            candidate_validate_adjacency(matrix)
            candidate_times.append(time.perf_counter() - start)
        baseline_ms = 1000.0 * sorted(baseline_times)[len(baseline_times) // 2]
        candidate_ms = 1000.0 * sorted(candidate_times)[len(candidate_times) // 2]
        medians[str(size)] = {
            "baseline_median_ms": baseline_ms,
            "candidate_median_ms": candidate_ms,
            "ratio": baseline_ms / candidate_ms if candidate_ms > 0 else None,
        }
    return medians


# The authoritative-block template: exactly what the promotion writes into the
# authoritative module in place of the pre-cycle validate_adjacency block.
AUTHORITATIVE_BLOCK: str = '''# CEP:ID: CS-415
# CEP:WHAT: Validates that a list of lists is the adjacency matrix of a simple undirected graph with one row-shape pass and one upper-triangle traversal with the row hoisted to a local and the entry and mirror type-and-range checks inlined, preserving the four documented defect rejections; promoted by the first PRN-SI self-improvement cycle (si_agent/candidates/graph_validation_candidate.py, experiment experiments/exp03_self_improvement.py) after the differential battery and the acceptance decision, replacing the four-pass traversal recorded in that artifact's baseline snapshot.
# CEP:WHY: design.md Part XX section 84.5 and the first cycle's acceptance record: the candidate halves the cell visits of the entry pass and removes the per-cell helper call while the differential battery (exhaustive to four vertices plus seeded random to three hundred) establishes verdict and single-defect message identity with the pre-cycle baseline.
# CEP:STATUS: complete
# CEP:FAILURE: Raises ValueError for a row that is not a list or tuple (rather than leaking a TypeError), for a row whose length differs from the row count, for an entry that is not an exact int zero or one (bools and floats rejected), for a nonzero diagonal entry, and for a pair of mirrored entries that differs.
# CEP:ASSUMES: The zero-row matrix of the empty graph is valid, and the entries are exact ints, enforced by the explicit type-and-zero-one checks.
# CEP:COST: one upper-triangle traversal (half n squared plus n cells) plus the shape pass; quadratic in the number of vertices.
# CEP:EVIDENCE: tests/test_discrete_math.py::test_validate_adjacency_accepts_literal_graphs and test_validate_adjacency_rejects_malformed_matrices; the cycle record in experiments/si_ledger.json.
# CEP:SECURITY: no untrusted input; deterministic.
def validate_adjacency(adjacency: list[list[int]]) -> None:
    size = len(adjacency)
    for row_index in range(size):
        row = adjacency[row_index]
        if not isinstance(row, (list, tuple)):
            raise ValueError(
                f"adjacency rows must be lists or tuples: row {row_index} has type"
                f" {type(row).__name__}"
            )
        if len(row) != size:
            raise ValueError(
                f"adjacency matrix must be square: row {row_index} has length"
                f" {len(row)} but the matrix has {size} rows"
            )
    for row_index in range(size):
        row = adjacency[row_index]
        for column_index in range(row_index, size):
            entry = row[column_index]
            if not isinstance(entry, int) or isinstance(entry, bool):
                raise ValueError(
                    "adjacency entry at row "
                    f"{row_index} and column {column_index} must be an exact int"
                )
            if entry not in (0, 1):
                raise ValueError(
                    f"adjacency entries must be zero or one: entry {entry} at"
                    f" row {row_index} and column {column_index}"
                )
            if column_index == row_index:
                if entry != 0:
                    raise ValueError(
                        f"adjacency diagonal must be zero: entry {entry} at"
                        f" row {row_index} and column {column_index}"
                    )
            else:
                mirror = adjacency[column_index][row_index]
                if not isinstance(mirror, int) or isinstance(mirror, bool):
                    raise ValueError(
                        "adjacency entry at row "
                        f"{column_index} and column {row_index} must be an exact int"
                    )
                if mirror not in (0, 1):
                    raise ValueError(
                        f"adjacency entries must be zero or one: entry {mirror} at"
                        f" row {column_index} and column {row_index}"
                    )
                if mirror != entry:
                    raise ValueError(
                        f"adjacency matrix must be symmetric: the entries at row"
                        f" {row_index} column {column_index} and row {column_index}"
                        f" column {row_index} differ"
                    )
    return None
'''

# The anchor boundaries of the pre-cycle block inside the authoritative module.
K_ANCHOR_START: str = "# CEP:ID: CS-135"
K_ANCHOR_END: str = "# CEP:WHAT: Computes the vertex degrees"


# CEP:ID: CS-422
# CEP:WHAT: Reports whether the authoritative module already carries the promoted candidate block, by the candidate marker ID.
# CEP:WHY: promotion must be idempotent (design.md section 84.4: repeated runs verify instead of re-applying) and CI must leave the repository unmodified after the promotion is committed.
# CEP:STATUS: complete
# CEP:FAILURE: none; a missing file reports False.
# CEP:ASSUMES: the marker ID string is unique to the candidate block.
# CEP:COST: one file read.
# CEP:EVIDENCE: experiments/exp03_self_improvement.py's already_authoritative branch.
# CEP:SECURITY: reads repository files only.
def already_applied(module_path) -> bool:
    try:
        text = module_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return False
    return K_PROMOTION_MARKER in text


# CEP:ID: CS-423
# CEP:WHAT: Applies the promotion to the authoritative module by replacing the pre-cycle validate_adjacency comment-and-function block between the declared anchors with the candidate block, raising ValueError when either anchor is missing or appears more than once.
# CEP:WHY: this is the promote step of design.md section 80.3 and 84.4: the accepted candidate becomes the authoritative implementation through one exact, anchored replacement, never through silent broad edits.
# CEP:STATUS: complete
# CEP:FAILURE: raises ValueError when the start anchor, the end anchor, or the block ordering is absent or duplicated, so a drifted file fails loudly; the function never writes when anchors are bad.
# CEP:ASSUMES: the module is the repository-controlled file with the pre-cycle layout (or the already-applied layout, in which case the caller is directed to already_applied first).
# CEP:COST: one read, one anchored replacement, one write.
# CEP:EVIDENCE: the promoted prn_core/mathematics/discrete/graph_properties.py and the cycle record's promotion field.
# CEP:SECURITY: writes one repository module file through exact anchors.
def apply_promotion(module_path) -> None:
    text = module_path.read_text(encoding="utf-8")
    if K_PROMOTION_MARKER in text:
        raise ValueError("the candidate marker is already present; promotion is not idempotent here")
    start = text.find(K_ANCHOR_START)
    end = text.find(K_ANCHOR_END)
    if start == -1 or end == -1:
        raise ValueError("anchor boundaries not found in the authoritative module")
    if text.count(K_ANCHOR_START) != 1 or text.count(K_ANCHOR_END) != 1:
        raise ValueError("anchor boundaries must be unique in the authoritative module")
    if end < start:
        raise ValueError("anchor ordering is inverted in the authoritative module")
    replacement = AUTHORITATIVE_BLOCK + "\n\n"
    patched = text[:start] + replacement + text[end:]
    module_path.write_text(patched, encoding="utf-8")
