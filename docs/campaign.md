# CEP:FILE: docs/campaign.md
# CEP:WHAT: The campaign record of the P versus NP research campaign: the goal declaration wiring (the research goal of GOAL-001 in the campaign repository, distinct from the declared SI capability goal record of prn_core/si/goal.py), the Phase 0 baseline record (source revisions, toolchain versions, gate status, and the formal tree's unproven-obligation audit), the hypothesis and result ledger of plan.md section 10 (with the controlled statuses of plan.md section 10.2), the wave log, and the open obligations the next wave inherits.
# CEP:WHY: plan.md section 15 requires the campaign to maintain a research hypothesis and result ledger and a campaign record inside the PRN repository following its current conventions, and section 8 Phase 0 requires a reproducible baseline with source and version provenance before any research work counts; this document is that record, and the wave log keeps every wave's completed work auditable against the gates it claims.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; a record document. A record that disagrees with the repository state is a defect of the record, to be corrected in the next wave, never silently.
# CEP:ASSUMES: The Lean tree builds with lake build and the gates of README.md pass in CI. The campaign goal of the research campaign is declared in GOAL-001 of the campaign repository; the declared SI capability goal PRN-SI-GOAL-002 of design.md Part XX remains a separate, unchanged record.
# CEP:COST: offline document.
# CEP:EVIDENCE: The Phase 0 baseline below was produced by the wave 1 run recorded in the wave log; the CI gates re-verify the tree on every push.
# CEP:SECURITY: no untrusted input; no secrets.

# The P versus NP Campaign Record

**Document:** `docs/campaign.md`
**Governing plan:** `plan.md` (mirrored from the campaign repository)
**Goal declaration:** GOAL-001, `goal.md` of the campaign repository (the model's research goal)
**Status:** Phase 0 recorded complete; Phase 1 (formal complexity foundations) under way

## Purpose

This document is the campaign record and research ledger inside the PRN repository. It records what the campaign declared, what the baseline was, what each wave proved, and which obligations remain open. It never substitutes for the Lean kernel: formal statuses here restate the build state, they do not create it.

## The goal wiring

1. The research goal is GOAL-001 of the campaign repository: resolve P versus NP per `plan.md` section 1, impartially, with the two terminal outcomes and the nonterminal outcomes as scope.
2. The formal acceptance standard is `plan.md` section 7.9 (Lean kernel acceptance, zero unproven obligations, axiom audit, semantic correspondence review) and section 12 (its correctness layers, statement, proof, semantic, algorithm, and lower bound as applicable).
3. The wave discipline is the goal document's section 4 item 5 (with its requirements 4 through 6): read the whole rules, Lean first, five build agents, testing, five review agents, every finding fixed, every gate green, push at the end of the wave.
4. The training objective wiring: the hypothesis model trains on decisions of the acceptance controller (`si_agent/training.py`); the trained parameters are saved in `docs/weights/` with their provenance so training persists across runs and waves.
5. The declared SI capability goal of design.md Part XX (PRN-SI-GOAL-002, maximum speed and thinking accuracy) is unchanged and separate: it governs self-improvement acceptance, not research truth.

## The Phase 0 baseline (recorded 2026-12-18)

| Item | Record |
|---|
| PRN source revision at wave start | `1622bfb` (PRN v0.9.0, the third goal-directed cycle) |
| Campaign repository source revision at wave start | `335225e` (the plan and standards commit); `goal.md` lands with the wave 1 push |
| Lean toolchain | `leanprover/lean4:v4.37.0` (pinned in `formal/lean-toolchain`) |
| Mathlib | none; the formal project is Lean 4 core only (`formal/lakefile.lean`) |
| Python | environment 3.12.16; pinned in `pyproject.toml`: jax 0.12.1, numpy 2.5.5, scipy 1.18.1, pytest 9.0.2 |
| Formal build at baseline | `lake build PrnCore` green: 77 jobs, zero unproven obligations |
| Baseline test suite | `tests/` 397 passed, 12 skipped without the toolchain; with the toolchain the 11 previously skipped Lean interface tests pass (408 passed, 1 skipped, the pgmpy baseline row); `si_agent/tests` 56 passed |
| Unproven obligations at baseline | zero: the CI greps (sorry, native_decide beyond the disclosed set, axiom) pass on the whole tree |
| Authoritative tree protection | the campaign adds the `formal/PrnCore/Complexity/` tree and this record; no v0.9.0 module body changes, and the wave's edits to existing files are registration and wiring only (the root module's import block, the version bump of `pyproject.toml`, and the documentation rows of `README.md`, `design.md`, `docs/correspondence.md`, and `docs/onboarding/architecture.md`) |

## The wave log

### Wave 1 (2026-12-18): Phase 0 recorded; Phase 1 opened; the foundation, complexity, SAT syntax, and pair encoding layers

- Read the whole rules: `standard.md` (all 15,778 lines, cover to cover), `doc standard.md` (all), `plan.md` (all), `README.md`, `ci.yml`, `.cep/cep_lint.json`. Each build agent and each review agent additionally read the mandated chapters of `standard.md` and disclosed its exact reading in its report.
- Goal specified: GOAL-001 in the campaign repository; `plan.md` mirrored into the PRN repository as the governing plan deliverable of `plan.md` section 15.
- Lean first: the `formal/PrnCore/Complexity/` tree, ten modules plus the root registration, all zero unproven obligations:
  - `Word.lean` (foundation layer): binary words, length laws, the all-words enumeration of every input length with soundness and completeness (plan.md sections 3.1 and 7.1).
  - `Poly.lean` (complexity layer): the c times (n plus one) to the k polynomial bound convention with the domination, addition, multiplication, successor, and maximum closure laws (plan.md sections 3.1 and 7.2).
  - `Machine.lean` (foundation layer): the multi-tape deterministic and nondeterministic machine records, the explicit tape semantics with the two boundary conventions, the total transition functions, the accept and reject halting states, the single-step functions with the documented malformed-machine guard, the initial configurations, and the deterministic to nondeterministic conversion (plan.md sections 3.1, 3.2, and 7.1).
  - `Verdict.lean` (foundation layer): the fueled deterministic verdict and the fueled existential nondeterministic acceptance, with the accept-state and reject-state stability laws and the fuel monotonicity law (plan.md sections 7.1 and 7.2; the fuel keeps a bounded run never silently read as an unbounded one).
  - `Run.lean` (agent W1-A): the tape step boundary laws, the action application length law, the step's tape count preservation, the step determinism, and the initial configuration laws.
  - `Time.lean` (agent W1-B): the DTIME and NTIME classes over the canonical models with the halting and acceptance conjuncts, the P and NP classes as the unions over the explicit polynomial bounds of the c times (n plus one) to the k form, the P equals NP problem statement, the bound domination law, and the witness unpacking laws.
  - `SAT.lean` (agent W1-C): the Boolean formula syntax, assignments, evaluation, satisfiability and unsatisfiability, the constructor evaluation laws, the literal, clause, and CNF layer with the standard clause semantics (a clause is a disjunction of literals) and its any and all iff laws, the 3-CNF width predicate, and the concrete satisfiability witness decided by the kernel.
  - `Encoding.lean` (agent W1-D): the unambiguous pair encoding (bit doubling with the true separator), the block invariant, the decoder, the injectivity theorem (the unambiguity of plan.md section 3.3's pairing convention), the length law, and the polynomial bound of the worst case encoded length.
  - `NTIME.lean` (agent W1-E): the nondeterministic acceptance stability and monotonicity laws, the conversion step law, the initial configuration equality, and the deterministic to nondeterministic acceptance bridge.
  - `PEqualsNP.lean` (orchestrator): the P subset NP inclusion theorem (the first machine checked class relation of the campaign, exactly the single branch reading of a deterministic machine) and the P differs NP problem statement.
  - `PrnCore.lean` (root): the ten modules registered in the single build entry point.
- Five agents built in parallel (W1-A through W1-E), each reading the rules and the foundation first and reporting its reading; the orchestrator verified every module's clean compile and ran the obligations greps itself.
- Five review agents then reviewed the wave against the standards (findings recorded below).
- Gates at wave end: `lake build PrnCore` green (97 jobs); the three CI obligation greps green on the whole tree; `cep_lint` zero findings from the wave's files. The full pytest suites, the eight benchmark gates, the five experiments, and the three lint invocations are green; the counts are recorded in the Phase 0 table above and the training record below.
- Training: the hypothesis model trained on the acceptance derived corpus in plain and goal modes; parameters and provenance saved under `docs/weights/` (the training record below).

## The wave 1 training record

The training persistence run of `scripts/train_hypothesis_model.py` (design.md section 85.4) trained the hypothesis model twice on the seeded corpus (`K_CORPUS_SEED` 20261218, 64 rows, 7 features, 300 full batch epochs, `K_MODEL_SEED` 20261217) and persisted the artifacts under `docs/weights/`:

| Artifact | Corpus labels | Final loss | Provenance goal |
|---|---|---|---|
| `docs/weights/hypothesis_model_plain.json` | plain acceptance decisions of the authoritative controller | 0.114437 | no goal declared |
| `docs/weights/hypothesis_model_goal.json` | goal mode acceptance decisions under the declared SI capability goal PRN-SI-GOAL-002 | 0.114437 | PRN-SI-GOAL-002 |

Both artifacts carry the parameters (the 7 to 8 to 1 model's weights and bias), the full per epoch loss history, and the complete provenance (the generator kind, the corpus seed, the row count, the label rule text, the model seed, the epoch count, and the goal name). The two label sets coincide on this seed (nine accepted rows in both corpora: every accepted row also goal-advances under this seed's draws), so the persisted parameter sets are equal; the artifacts are kept separate because their label rules and provenance differ, and later goal-directed cycles train on corpora whose labels may diverge. The runs are bitwise deterministic (the si_agent training determinism test is the CI evidence), so re-running the script reproduces byte identical artifacts.

## The hypothesis and result ledger (plan.md section 10)

### PVNP-H-001: the campaign's formal foundation

| Field | Record |
|---|
| ID | PVNP-H-001 |
| Claim | The foundation and complexity layers of plan.md sections 7.1 and 7.2 (binary words, polynomial bounds, multi tape machines, fueled semantics, DTIME, NTIME) are formalizable in the existing Lean project with zero unproven obligations, with P and NP stated as the unions over the explicit polynomial bounds of the c times (n plus one) to the k form (the formulation plan.md section 3.1 permits; the wave 1 review round's severity 0 finding forced the explicit form on the nondeterministic side, where an arbitrary bounded function could otherwise starve the fuel on selected input lengths). |
| Direction | Foundation (supporting result). |
| Definitions | `formal/PrnCore/Complexity/Word.lean`, `Poly.lean`, `Machine.lean`, `Verdict.lean`, `Run.lean`, `Time.lean`. |
| Assumptions | Lean 4 core only; binary alphabet; the c times (n plus one) to the k bound convention; fuel semantics (plan.md section 7.2's total-with-fuel requirement). |
| Model | Deterministic and nondeterministic multi-tape Turing machines (plan.md sections 3.1 and 3.2). |
| Motivation | plan.md section 14 orders these layers before every other formal step. |
| Prior work | Standard complexity theory (Cook 1971; Karp 1972; Arora and Barak 2009, referenced in plan.md). |
| Novelty assessment | Not novel; this is the campaign's own foundation, required for all later claims. |
| Derivation | Direct formalization; the fuel monotonicity law by structural induction; the enumeration of all words by the symbol extension recursion. |
| Falsification | Any failed build or obligation grep refutes the zero obligation claim mechanically. |
| Complexity | Not applicable (definitions). |
| Barrier analysis | Not applicable (no lower bound attempt). |
| Formalization | Complete and kernel checked (wave 1); proof dependencies: Lean 4 core only; axiom inventory: Lean's standard three (propext, Classical.choice, Quot.sound) via core lemmas; no sorry, no native_decide beyond the disclosed set, no new axioms. |
| Experiments | Not applicable. |
| Status | **Formally proven** (the layer theorems), per plan.md section 10.2. |

### PVNP-T-001: the P subset NP inclusion

| Field | Record |
|---|
| ID | PVNP-T-001 |
| Claim | Every language in P is in NP over the campaign's classes: `cmpPSubsetNP` of `formal/PrnCore/Complexity/PEqualsNP.lean`. |
| Direction | Supporting result (a classical reproduction, the first class relation). |
| Definitions | `cmpInP`, `cmpInNP` of `Time.lean`; `cmpOfDet` of `Machine.lean`; the bridge `cmpOfDetVerdictIff` of `NTIME.lean`. |
| Assumptions | The deterministic machine read as a single branch nondeterministic machine; no simulation overhead (the inclusion is the bridge itself). |
| Model | The canonical models of plan.md sections 3.1 and 3.2. |
| Motivation | plan.md section 14 step 7 requires the classes over the canonical model, and the section's preamble orders the relations after them; the inclusion is the piece provable without the verifier characterization. |
| Prior work | Standard (every textbook; plan.md assumes it). |
| Novelty assessment | Not novel; recorded as the campaign's first reproduced class fact. |
| Derivation | The single branch reading: nondeterministic acceptance of `cmpOfDet m` equals the deterministic verdict within every fuel, and the two initial configurations agree. |
| Falsification | A bridge counterexample (a machine whose single branch acceptance diverges from its verdict) would refute it; none exists by the kernel check. |
| Complexity | Not applicable (a class inclusion, not a running time claim). |
| Barrier analysis | Not applicable. |
| Formalization | Complete: kernel checked, zero obligations, axioms as PVNP-H-001. |
| Experiments | Not applicable. |
| Status | **Formally proven**, per plan.md section 10.2. |

### PVNP-C-001: the SAT layer and the pair encoding

| Field | Record |
|---|---|
| ID | PVNP-C-001 |
| Claim | The Boolean formula, CNF, and 3-CNF syntax and semantics of plan.md section 7.5, and the unambiguous pair encoding of plan.md section 3.3, are formalized with the encoding's injectivity theorem proven. |
| Direction | Foundation (supporting result). |
| Definitions | `SAT.lean`; `Encoding.lean`. |
| Assumptions | Clause semantics: a clause is a disjunction of its literals and a CNF a conjunction of its clauses, the standard convention (stated in the modules' CEP:ASSUMES fields; the wave 1 review round's clause semantics finding forced the standard disjunction over the initially drafted conjunction); the bit doubling, true separator pair encoding convention. |
| Model | Formula-level (the language-level SAT encoding over words arrives with the Cook-Levin wave per plan.md section 7.5). |
| Motivation | plan.md sections 3.3 and 7.3 require the pair convention before the verifier layer; section 7.5 requires the SAT layer before SAT in NP. |
| Prior work | Standard. |
| Novelty assessment | Not novel. |
| Derivation | Structural evaluation; the decoder route to injectivity (the separator lemma, the prefix cancellation, the decode of both components). |
| Falsification | A pair of distinct words with equal encodings would refute the injectivity theorem; none exists by the kernel check. |
| Complexity | The encoded pair length is at most 4n plus 1 at input length n (the polynomial bound theorem). |
| Barrier analysis | Not applicable. |
| Formalization | Complete: kernel checked, zero obligations. |
| Experiments | Not applicable. |
| Status | **Formally proven**, per plan.md section 10.2. |

## Open obligations (inherited by the next wave)

1. **The verifier layer** (plan.md sections 3.3 and 7.3): the certificate verifier characterization with the witness-length bound and the verifier to machine equivalence, the foundational theorem plan.md section 3.3 demands. The pair encoding of `Encoding.lean` is in place for it.
2. **The reductions layer** (plan.md sections 4.1 and 7.4): many-one reductions, composition, NP hardness and completeness, P membership transfer.
3. **SAT in NP** (plan.md sections 7.5 and 14 step 11): the SAT language over the word encoding, and its NTIME membership; the formula layer of `SAT.lean` is in place.
4. **Cook-Levin** (plan.md sections 4 and 14 step 12) and the derived P equals NP iff SAT in P equivalence (step 13): the campaign's first milestone theorem.
5. **The classical-results reproduction suite** (plan.md Phase 2): closure properties, standard reductions, selected Karp reductions.
6. **The three research directions** (plan.md Phase 4) begin only after the foundations pass their semantic reviews.

## Wave 1 review round

Five review agents (R1 through R5) reviewed the wave's Lean modules, the goal document, this record, and the repository wiring against `standard.md`, `doc standard.md`, and `plan.md`. The round produced one severity 0 finding (the NP bound convention: the classes were restated over the explicit c times (n plus one) to the k bounds so an arbitrary bounded function can never starve the fuel on selected input lengths), one high clause semantics finding (the SAT clause layer was restated to the standard disjunction of literals), and documentation truthfulness findings across the modules and records; every finding was fixed in the wave and every fix rebuilt and re-linted before the push. The five reports are preserved in the wave's working records; the push commit message summarizes the dispositions.

## Revision history

| Version | Description |
|---|---|
| 1.0 | Wave 1: the goal wiring, the Phase 0 baseline, the foundation and complexity layers with the P subset NP theorem, the wave log, the ledger, and the open obligations. |
