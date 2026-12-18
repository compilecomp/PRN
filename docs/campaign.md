# CEP:FILE: docs/campaign.md
# CEP:WHAT: The campaign record of the P versus NP research campaign: the goal declaration wiring (the research goal of GOAL-001 in the campaign repository, distinct from the declared SI capability goal record of prn_core/si/goal.py), the Phase 0 baseline record (source revisions, toolchain versions, gate status, and the formal tree's unproven-obligation audit), the hypothesis and result ledger of plan.md section 10 (with the controlled statuses of plan.md section 10.2), the wave log (wave 1 built the Complexity tree in this repository; wave 2 relocated it byte-identical to the campaign Lean repository by the owner's directive and added the equality branch solution requirement module there), the training records (the wave 1 epoch-boxed run and the wave 2 time-boxed continuation with its progress record), and the open obligations the next wave inherits.
# CEP:WHY: plan.md section 15 (revision 1.1) requires the campaign to maintain a research hypothesis and result ledger and a campaign record inside the PRN repository following its current conventions, and section 8 Phase 0 requires a reproducible baseline with source and version provenance before any research work counts; the campaign's formal development is a deliverable of the campaign Lean repository by the owner's wave 2 relocation directive, so this record cites its modules there while the record, the training, and the weights stay here; the wave log keeps every wave's completed work auditable against the gates it claims.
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
**Status:** Phase 1 (formal complexity foundations) under way; the formal development lives in the campaign Lean repository (wave 2 relocation)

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

### Wave 2 (2026-12-18): the owner directives — the relocation, the equality branch requirement, and the training continuation

- Read the whole rules again at wave start: `standard.md` (all 15,777 lines), `doc standard.md` (all), `plan.md` (all, revision 1.1), `goal.md` (revision 1.1), `README.md`, `ci.yml` (both repositories), `.cep/cep_lint.json`.
- The owner's relocation directive executed: the campaign's Complexity tree (the ten wave 1 modules) moved from this repository's `formal/PrnCore/Complexity/` to the campaign Lean repository's `formal/PrnCore/Complexity/` **byte-identical** — the recorded evidence is the sha256 match of all ten module files against this repository's wave 1 revision `091cb51`, verified before and after the move — so the Lean proof of the campaign question lives with the campaign's plan and goal; the campaign Lean repository gained the matching Lean project (the pinned toolchain `leanprover/lean4:v4.37.0`, the single-library lakefile, the root module) and its own CI (the same `lake build PrnCore` and the same zero-unproven-obligation gate shape this repository runs, with the campaign's native_decide grep in the stricter no-allowance form and all three greps scanning the module directory and the root module); this repository's root module dropped the ten imports and its build returned to the pre-campaign 77 jobs, green. One documented post-relocation amendment: the moved `PEqualsNP.lean` gained the `CEP:FV-REFINEMENT` field its header lacked at the source revision (the wave 1 review round's record claimed the field was added to all ten headers; the source revision shows it reached nine — the missing field is the relocation copy's single amendment, disclosed in the module header itself and recorded here, with the other nine modules' byte-identity untouched).
- The owner's requirement directive wired: `goal.md` revision 1.1 (the campaign repository) fixes the equality branch deliverable requirement — a best case of O(1) and a worst case of O(N^2) — and `plan.md` revision 1.1 records it in section 1 with the plan's own safeguards (the acceptance standard of section 7.9 unchanged, the impartiality principle unchanged, a resolution meeting the standard but not the owner's bound is an intermediate result toward the deliverable); the governing plan's mirror at this repository's root stayed byte-identical with the canonical revision (sha256 match).
- Lean first (in the campaign Lean repository): the requirement module `formal/PrnCore/Complexity/Requirement.lean`, zero unproven obligations — the shared machine decision predicate `cmpDecidesIn` with its DTIME bridge `cmpInDTIMEIffDecidesIn`, the requirement definition `cmpEqualitySolutionRequirement` (the O(1) best case as a constant fuel bound realized by a member input of every length from a threshold on; the O(N^2) worst case as the explicit quadratic bound c times (n plus one) squared on every input), the P implication law `cmpEqualitySolutionRequirementImpliesInP` (the wiring into the class layer: the requirement's worst case is exactly a cmpInP witness at exponent two), the constant weakening law `cmpEqualitySolutionRequirementConstWeaken` with its arithmetic helper `cmpConstMulLe` (the O shapes are invariant under constant inflation), and the member family law `cmpEqualitySolutionRequirementMemberFamily` (the O(1) best case is an asymptotic claim, never a claim about finitely many small inputs); no satisfiability claim is made for any language, and the connection to the campaign question remains guarded by the open Cook-Levin obligation.
- The campaign Lean repository's build and gates: `lake build PrnCore` green (27 jobs: the ten moved modules, the root, and the requirement module), the three zero-unproven-obligation greps green on its tree, the `.github/workflows/ci.yml` of that repository holds the same gate shape in CI.
- The owner's training directive executed: the campaign training continuation run of `scripts/train_pvnp_campaign_model.py` (the record below).
- Gates at wave end (this repository): `lake build PrnCore` green (77 jobs); the three CI obligation greps green on the whole tree; `tests/` 404 passed and 12 skipped without the toolchain (the 11 Lean-interface tests and the pgmpy baseline row), 22 Lean-interface tests passed with the toolchain; `si_agent/tests` 56 passed; the eight benchmark gates green; the five experiments green; the three lint invocations green with the wave's files contributing zero findings.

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
  - `PrnCore.lean` (root): the ten modules registered in the single build entry point. (Wave 2 note: the tree moved byte-identical to the campaign Lean repository by the owner's relocation directive; the registration now lives in that repository's root module.)
- Five agents built in parallel (W1-A through W1-E), each reading the rules and the foundation first and reporting its reading; the orchestrator verified every module's clean compile and ran the obligations greps itself.
- Five review agents then reviewed the wave against the standards (findings recorded below).
- Gates at wave end: `lake build PrnCore` green (97 jobs); the three CI obligation greps green on the whole tree; `cep_lint` zero findings from the wave's files. The full pytest suites, the eight benchmark gates, the five experiments, and the three lint invocations are green; the counts are recorded in the Phase 0 table above and the training record below.
- Training: the hypothesis model trained on the acceptance derived corpus in plain and goal modes; parameters and provenance saved under `docs/weights/` (the training record below).

## The wave 2 training record

The campaign training continuation run of `scripts/train_pvnp_campaign_model.py` (the campaign owner's wave 2 directive: train the model for about an hour, commit the weights, inspect the progress) resumed the hypothesis model from the persisted wave 1 goal weights and trained time-boxed under the declared SI capability goal PRN-SI-GOAL-002:

| Item | Record |
|---|---|
| Resumed from | `docs/weights/hypothesis_model_goal.json` (the wave 1 goal-mode parameters; the run never restarted from a random draw) |
| Training corpus | seeded goal-mode corpus, seed 20261219, 2048 rows, the wave 1 sampling shape and the wave 1 label rule (the goal-mode acceptance decisions of the authoritative controller) |
| Held-out evaluation corpus | seed 20261220, 512 rows, drawn once, never trained on, the same label rule |
| Wall-clock budget | 3600.0 seconds (the about-one-hour directive); trained 3601.4 seconds across successive segment invocations with chunk checkpointing (the cumulative elapsed seconds are the artifact's authoritative number; the segment count is orchestrator session state, not committed) |
| Epochs reached | 30,932,992 (environment-dependent, recorded honestly; the stopping rule is the wall clock, not an epoch count) |
| Loss history | 3776 decimated entries (stride 8192; the entry count is exactly the epoch count divided by the stride) |
| Convergence | the training corpus loss fell from 0.086567 (the resumed wave 1 weights on the new corpus) to 0.003228 within the first million epochs, reached the 0.001172 value by epoch 10,002,432, and held the exact float32 fixed point 0.001171740354038775 from epoch 10,190,848 for the remaining roughly 20.7 million epochs (the decimated history's 2532 trailing entries are bitwise identical); from the fixed point on, the gradient values are subnormal and the pinned CPU backend's per-chunk wall time grew from well under a second to tens of seconds, which the run records as elapsed time rather than hiding behind the epoch count |
| Held-out progress | agreement with the controller's decisions 91.60% (wave 1 weights) to 97.46% (after the hour); held-out mean squared error 0.076802 to 0.022547 |
| Wave 1 reference | the wave 1 goal artifact's recorded final loss on its own 64-row corpus: 0.114437 |
| Artifact | `docs/weights/pvnp_campaign_model.json` (the parameters, the decimated history, the full provenance with the stopping disclosure and the environment versions, and the progress record); the CI test `tests/test_pvnp_campaign_weights.py` checks the schema, the exact float32 round trip, the history length invariant, the disclosure, and the progress ordering on every push |
| Honesty note | the training objective teaches which candidates the acceptance controller admits (plan.md section 2.1); the agreement number measures the model's fit to the controller's decisions on held-out synthetic rows, it is not evidence about P versus NP itself, and nothing in this record promotes it to one |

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
| Definitions | The campaign Lean repository's `formal/PrnCore/Complexity/Word.lean`, `Poly.lean`, `Machine.lean`, `Verdict.lean`, `Run.lean`, `Time.lean` (relocated there byte-identical from this repository's wave 1 revision). |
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
| Claim | Every language in P is in NP over the campaign's classes: `cmpPSubsetNP` of the campaign Lean repository's `formal/PrnCore/Complexity/PEqualsNP.lean` (relocated there byte-identical from this repository's wave 1 revision, with the one disclosed `CEP:FV-REFINEMENT` header amendment of the wave 2 relocation). |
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
| Definitions | The campaign Lean repository's `SAT.lean`; `Encoding.lean` (both relocated there byte-identical from this repository's wave 1 revision). |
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

### PVNP-R-001: the equality branch solution requirement (wave 2, the owner's directive)

| Field | Record |
|---|---|
| ID | PVNP-R-001 |
| Claim | The campaign owner's wave 2 deliverable requirement for the first terminal outcome — a solution algorithm with a best case of O(1) and a worst case of O(N^2) — is formalizable over the campaign's canonical classes with zero unproven obligations: `cmpEqualitySolutionRequirement` of the campaign Lean repository's `formal/PrnCore/Complexity/Requirement.lean`, with its laws (the DTIME bridge of the shared decision predicate, the P implication, the constant weakening, and the member family). |
| Direction | Foundation (the requirement wiring of plan.md section 1's outcome one, per plan revision 1.1 and GOAL-001 revision 1.1). |
| Definitions | `cmpDecidesIn`, `cmpInDTIMEIffDecidesIn`, `cmpEqualitySolutionRequirement`, `cmpEqualitySolutionRequirementImpliesInP`, `cmpConstMulLe`, `cmpEqualitySolutionRequirementConstWeaken`, `cmpEqualitySolutionRequirementMemberFamily` (the campaign Lean repository's `Requirement.lean`). |
| Assumptions | The worst case bound is the explicit quadratic c times (n plus one) squared (the campaign's bound convention at exponent two); the best case bound is a constant fuel realized by a member input of every length from a threshold on (the asymptotic reading of O(1)); the target language is a parameter, with the SAT instance stateable when the language layer lands. |
| Model | The canonical machine model and classes of PVNP-H-001 (unchanged). |
| Motivation | The campaign owner's wave 2 directive fixes the deliverable's bound; plan.md section 10 requires every hypothesis to carry its formalization. |
| Prior work | None; the requirement is the owner's directive, not a literature claim. |
| Novelty assessment | Not applicable (a requirement statement, not a mathematical claim). |
| Derivation | Direct formalization over the campaign's classes; the constant weakening law through the verdict domination law of `Time.lean`; the member family law by unpacking the best-case conjunct. |
| Falsification | The module's laws are kernel checked; the requirement itself makes no satisfiability claim for any language, so no mathematical falsification is claimed or needed. |
| Complexity | The requirement's own bounds (best case O(1), worst case O(N^2) at exponent two in the campaign's convention). |
| Barrier analysis | Not applicable (no lower bound attempt; no resolution claim). |
| Formalization | Complete and kernel checked (wave 2): `cmpEqualitySolutionRequirementImpliesInP` is the wiring into the class layer — a language meeting the requirement is in P with the exponent-two witness — and the connection from there to the campaign question remains guarded by the open Cook-Levin obligation (open obligation four below), which this record cites together with the law and never as a consequence of it alone. |
| Experiments | Not applicable. |
| Status | **Formally proven** (the module's laws), per plan.md section 10.2; the requirement's satisfiability for the SAT language is neither claimed nor implied. |

## Open obligations (inherited by the next wave)

1. **The verifier layer** (plan.md sections 3.3 and 7.3): the certificate verifier characterization with the witness-length bound and the verifier to machine equivalence, the foundational theorem plan.md section 3.3 demands. The pair encoding of `Encoding.lean` is in place for it.
2. **The reductions layer** (plan.md sections 4.1 and 7.4): many-one reductions, composition, NP hardness and completeness, P membership transfer.
3. **SAT in NP** (plan.md sections 7.5 and 14 step 11): the SAT language over the word encoding, and its NTIME membership; the formula layer of `SAT.lean` is in place. When this language layer lands, the requirement of PVNP-R-001 becomes stateable for the SAT language by substitution, with no new module needed.
4. **Cook-Levin** (plan.md sections 4 and 14 step 12) and the derived P equals NP iff SAT in P equivalence (step 13): the campaign's first milestone theorem; with it, the requirement of PVNP-R-001 connects to the campaign question (a SAT decider meeting the O(1)/O(N^2) requirement proves P equals NP through the P implication law and the completeness theorem), and until it is proven this connection stays a guarded statement of the record, never a claim.
5. **The classical-results reproduction suite** (plan.md Phase 2): closure properties, standard reductions, selected Karp reductions.
6. **The three research directions** (plan.md Phase 4) begin only after the foundations pass their semantic reviews.

## Wave 2 review round

Five review agents (R2-1 through R2-5) reviewed the wave against `standard.md`, `doc standard.md`, `plan.md` (revision 1.1), `goal.md` (revision 1.1), and the repository wiring of both repositories, each disclosing its exact reading in its report. The round produced twenty-six distinct findings after deduplication across the five reports (one dispositioned invalid, a display-pipeline artifact of the working environment); every finding was fixed or explicitly dispositioned in this wave, and every fix was rebuilt, re-tested, and re-linted before the push:

- **R2-1 (the Lean formal side).** The severity 1 finding: the moved `PEqualsNP.lean` lacked the `CEP:FV-REFINEMENT` field its header needed (an inherited wave 1 gap — the wave 1 record's "all ten" claim was off by one; fixed in the relocation copy as the single disclosed amendment, with the other nine modules' byte-identity untouched and the record corrected). The severity 2 findings: the `cmpConstMulLe` helper re-proved a core lemma by hand (fixed: it now delegates to `Nat.mul_le_mul_right`), and the lakefile's `CEP:CLASS` mislabeled build tooling as FV-0 (fixed: CEP-2). Byte-identity of all ten modules, the requirement module's semantics, and the absence of any satisfiability overclaim were verified clean.
- **R2-2 (the training continuation).** The severity 1 findings: the record's convergence row numbers did not match the artifact's own loss history (fixed with the exact milestones: 0.003228 at the first million epochs, the 0.001172 value by epoch 10,002,432, the exact fixed point from epoch 10,190,848); the CI smoke test wrote the production checkpoint path and had already clobbered the session checkpoint (fixed: the checkpoint path is now a parameter and the smoke writes its own temporary path; the completed run's artifact was unaffected); the script's atomicity claims were false for a mid-write interruption (fixed: the artifact is now written to a temporary sibling and renamed in one `os.replace`). The severity 2 findings: the recorded label rule text dropped the `.accepted else 0.0` readout (fixed in the script; the committed artifact keeps its as-run recorded text), the guard tests omitted the non-integer cases (fixed), the finiteness check admitted infinities (fixed: `math.isfinite`), the wave 1 reference was unguarded (fixed: cross-checked against the wave 1 artifact in CI), the lint configuration never scanned `scripts/` (fixed: the glob was added, and the widened coverage exposed two uncovered functions in the wave 1 script — fixed with their CEP blocks — plus a genuine lint engine defect: the definition parser consumed the whole rest of a file after a single-line docstring, hiding such functions from the definition policies; the engine now closes single-line docstrings inline, disclosed in its CEP fields and covered by two new self-test scenarios, 38 in total), and the test suite's CEP:COST miscounted its corpus builds (fixed).
- **R2-3 (the records).** The severity 1 finding: the CI branch filters were reported corrupted in both repositories — **dispositioned invalid**: the two-byte sequence the finding keyed on is eaten by the working environment's own output rendering, and the files' bytes are correct (verified by octal dump and by literal-pattern grep: `branches: [main]` twice in each file). The severity 2 findings: the revision 1.1 row promised a review round record that did not exist yet (this section closes it), the README's 0.10.1 row was above 0.10.0 with an inverted cross-reference (fixed), the design.md header version was stale (fixed: 0.10), the correspondence 1.7 row did not disclose the wave 1 module-count correction it carried (disclosed), the segment-invocation count was unverifiable from the repository (fixed: dropped the count, kept the committed evidence as authoritative), the wave 2 reading disclosure's line count was off by one (fixed to 15,777), the canonical plan's "this repository" phrasing read false in the byte-identical mirror (fixed with neutral phrasing, mirror re-synced), and the "same three greps" claim was loose (fixed to the gate-shape wording).
- **R2-4 (the governance).** The severity 1 finding: the wave 2 review round record absent (this section). The severity 2 findings: the stale design.md header (fixed), the greps wording (fixed), the correspondence deliverable was attributed to the campaign Lean repository while the artifact lives in this repository's `docs/correspondence.md` (fixed: plan.md revision 1.1 re-attributes it, mirror re-synced), and three wave 1 ledger rows cited now-moved paths without the repository qualifier (fixed). The mirror byte-identity, the secret sweep (the push credential stays outside both repositories), and the absence of any gate or acceptance-standard weakening in the plan amendments were verified clean.
- **R2-5 (the campaign Lean repository).** The severity 1 findings: the correspondence deliverable attribution (same fix as R2-4's) and the `PEqualsNP.lean` field (same fix as R2-1's). The severity 2 findings: the native_decide and axiom gates did not scan the root module (fixed in both repositories' `ci.yml` and the campaign README), the README's gate commands lacked CI's `|| exit 1` failure plumbing (fixed), and the lake-manifest ignore divergence from the PRN convention was dispositioned accepted and documented (the campaign repository's zero-dependency manifest is regenerated by `lake build` and the `.gitignore` classifies it).

The five reports are preserved in the wave's working records; the push commit message summarizes the dispositions.

## Wave 1 review round

Five review agents (R1 through R5) reviewed the wave's Lean modules, the goal document, this record, and the repository wiring against `standard.md`, `doc standard.md`, and `plan.md`. The round produced one severity 0 finding (the NP bound convention: the classes were restated over the explicit c times (n plus one) to the k bounds so an arbitrary bounded function can never starve the fuel on selected input lengths), one high clause semantics finding (the SAT clause layer was restated to the standard disjunction of literals), and documentation truthfulness findings across the modules and records; every finding was fixed in the wave and every fix rebuilt and re-linted before the push. The five reports are preserved in the wave's working records; the push commit message summarizes the dispositions.

## Revision history

| Version | Description |
|---|---|
| 1.0 | Wave 1: the goal wiring, the Phase 0 baseline, the foundation and complexity layers with the P subset NP theorem, the wave log, the ledger, and the open obligations. |
| 1.1 | Wave 2 (the owner directives): the Complexity tree relocated byte-identical to the campaign Lean repository; the equality branch solution requirement (PVNP-R-001) formalized there; the time-boxed training continuation run with its progress record; the wave log and open obligations updated; the wave 2 review round record. |
