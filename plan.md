# PRN P vs NP Research Campaign

**Document:** `plan.md`  
**Project:** Probabilistic Reasoning Network (PRN)  
**Research objective:** Resolve the classical P versus NP question, or establish new mathematically significant results that advance its resolution.  
**Status:** Research plan / proposed campaign baseline  
**Governing rule:** Use the existing PRN architecture. This plan does not authorize a replacement system, a parallel reasoning engine, or an architectural rebuild.

---

## 1. Mission and scope

The campaign directs the existing PRN reasoning system toward the classical computational-complexity problem:

\[
\boxed{\mathrm{P}\stackrel{?}{=}\mathrm{NP}}
\]

PRN is to investigate the problem impartially. It must not be instructed to prefer either equality or inequality, and it must not treat a plausible argument, successful experiment, model confidence score, or benchmark result as a proof.

The campaign has two possible terminal mathematical outcomes:

1. **P = NP:** establish a deterministic polynomial-time algorithm for an NP-complete problem, together with a proof of total correctness and a worst-case polynomial running-time bound.
2. **P != NP:** establish that at least one language in NP is not in P. Since SAT is NP-complete, proving that SAT has no deterministic polynomial-time decision algorithm is sufficient.

The campaign also has valuable nonterminal outcomes: new unconditional lower bounds, new algorithms, new proof techniques, new reductions, new structural theorems, and rigorously verified intermediate results.

**Campaign owner's wave 2 directive (2026-12-18), recorded as plan revision 1.1:** the deliverable for outcome 1 is held to the owner's solution requirement: the produced algorithm must achieve a best case of O(1) and a worst case of O(N^2), formalized as `cmpEqualitySolutionRequirement` in the campaign Lean repository (goal.md revision 1.1). The directive sharpens the deliverable of outcome 1; it does not weaken the acceptance standard of section 7.9, and it does not bias the campaign toward outcome 1: the impartiality principle above stands without change, and a resolution of outcome 1 meeting section 7.9 but not the owner's bound counts as a rigorously verified intermediate result toward the deliverable until the required bound is met.

**Campaign model conformance amendment (2026-12-18, wave 4, recorded as plan revision 1.2):** the deliverable requirement of outcome 1 is held from this revision on in its explicit-machine form `cmpEqualityESolutionRequirement` (the explicit twin of `cmpEqualitySolutionRequirement`, both in the campaign Lean repository's `formal/PrnCore/Complexity/Requirement.lean`), for the reason section 3.7 records: the wave 1 machine record admits a transition reading whose fuel does not measure computational work, and the deliverable must be held to the repaired model where the bounds mean what they say. Nothing else in the sharpening of revision 1.1 changes.

**Campaign input conformance amendment (2026-12-19, wave 5, recorded as plan revision 1.3):** the campaign's live classes are from this revision on the marked classes `cmpInMP` and `cmpInMNP` (the campaign Lean repository's `formal/PrnCore/Complexity/Marked.lean`), and the live campaign questions are `cmpMPEqualsNP` and `cmpMPDiffersNP`, for the reason section 3.8 records: the raw input placement cannot delimit the input (the wave 4 record's honest bound, whose kernel checked core is the equal fuel configuration equalities of `formal/PrnCore/Complexity/Degeneracy.lean`, with the one directional class level closure theorems), the recorded verifier-to-machine obligation is refuted over the raw classes by the empty word witness pair, and the marked placement restores the input boundary to the machine semantics without touching any committed definition below the placement. The deliverable requirement of outcome 1 is held in its explicit-machine form from revision 1.2 until the marked restatement lands with the wave that consumes it; the impartiality principle above stands without change.

### 1.1 What this plan does not do

- It does not replace PRN or redesign its architecture.
- It does not create a second research system alongside PRN.
- It does not redefine P, NP, polynomial time, or the standard computational models.
- It does not treat a new complexity measure as a substitute for the classical question.
- It does not assume that the answer is P = NP or P != NP.
- It does not claim that empirical scaling establishes an asymptotic complexity bound.
- It does not claim that Lean acceptance alone validates an incorrectly formalized or incorrectly encoded research statement.

New mathematical representations and new computational models may be investigated as research tools. Any result in a nonstandard model must include a precise relationship to the standard model, including the relevant simulation or translation theorem and its resource overhead.

## 2. Existing PRN architecture and responsibilities

The existing PRN architecture is retained. Its present separation principle remains authoritative:

> Learned systems propose and recognize. Mathematical systems calculate and manipulate. Formal systems verify claims. The computation controller allocates resources.

The existing components are used as follows:

| Existing PRN component | Campaign responsibility |
|---|---|
| Learned mathematical reasoning | Interpret research questions; propose conjectures, lemmas, algorithms, proof plans, reductions, and counterexample strategies. |
| Symbolic mathematics | Perform exact transformations, algebraic manipulation, combinatorial calculations, and symbolic reductions. |
| Numerical mathematics | Run numerical investigations where relevant; report precision, error, and limitations. Numerical evidence is never promoted to a theorem. |
| Formal reasoning / Lean 4 | Formalize definitions and theorems; check proof terms with the Lean kernel. |
| Mathematical discovery | Search for relationships, formulate conjectures, investigate counterexamples, and identify reusable mathematical structure. |
| Mathematical memory | Preserve definitions, references, proof dependencies, conjectures, failed approaches, counterexamples, and verified results. |
| Computation controller | Allocate the available budget across research directions and methods, based on declared objectives and evidence. |
| PRN-SI | Analyze PRN's capabilities, propose improvements to existing algorithms or mathematical capabilities, and submit candidates through the existing acceptance process. |

No learned component, strategy score, or self-assessment may determine whether a mathematical claim is true. A candidate proof is proven only when the relevant formal proposition is accepted by the trusted Lean kernel, subject to the semantic and encoding checks in Section 12.

### 2.1 PRN-SI use

PRN-SI may improve existing PRN capabilities that help the campaign, including mathematical reasoning, proof search, formalization, memory retrieval, symbolic algorithms, and resource allocation. Such improvements remain subject to PRN's existing isolation, independent evaluation, correctness checks, and acceptance controller.

A faster implementation is an engineering improvement. It is not automatically a mathematical research breakthrough. Campaign progress must be measured separately from general PRN performance improvements.

## 3. Canonical complexity model

The campaign uses classical, discrete, worst-case computational complexity as its governing model.

### 3.1 Primary model: deterministic multi-tape Turing machines

Use deterministic multi-tape Turing machines as the canonical model for P and deterministic polynomial time.

Inputs are finite binary strings. Input length is the number of input bits. Machine descriptions, transition functions, configurations, and accepting/rejecting computations must have explicit formal encodings.

For a deterministic machine \(M\), let \(T_M(x)\) be its number of transitions on input \(x\). Its worst-case time at length \(n\) is the maximum transition count over all binary inputs of length \(n\), with the convention for machines that fail to halt stated explicitly.

Define:

\[
\mathrm{P}=\bigcup_{k\geq 1}\mathrm{DTIME}(n^k)
\]

The formalization must make the polynomial-bound convention precise. It may use equivalent formulations such as \(c(n+1)^k\), with constants and exponents explicitly quantified. The selected convention must handle small input lengths without accidental edge-case gaps.

### 3.2 Nondeterministic polynomial time

Use nondeterministic multi-tape Turing machines to define NP:

\[
\mathrm{NP}=\bigcup_{k\geq 1}\mathrm{NTIME}(n^k).
\]

A nondeterministic machine accepts an input when at least one valid computation branch accepts. The formal semantics must distinguish existential acceptance from the behavior of a selected or simulated branch.

### 3.3 Verifier characterization

Also formalize the certificate-verifier characterization:

\[
L\in\mathrm{NP}
\iff
\exists V,p\;\forall x:\quad
x\in L\iff\exists w,
|w|\leq p(|x|)\land V(x,w)=1,
\]

where \(V\) is deterministic and runs in polynomial time in the encoded pair \((x,w)\). The exact pairing/encoding convention must be specified.

The equivalence between the nondeterministic-machine and verifier definitions is a foundational theorem, not an informal identification.

### 3.4 Secondary model: Boolean circuits

Use Boolean circuit complexity as a principal secondary model, especially for lower-bound research.

A circuit model must specify:

- Gate basis and gate semantics.
- Fan-in and fan-out conventions.
- Circuit size.
- Circuit depth.
- Input and output conventions.
- Uniformity condition, where applicable.
- Whether the circuit family is uniform or nonuniform.

Distinguish explicitly between:

- **Uniform polynomial-size circuits:** circuit families generated under a specified uniformity condition.
- **Nonuniform polynomial-size circuits:** arbitrary polynomial-size circuit families, commonly denoted by P/poly for the relevant language class.

A deterministic polynomial-time algorithm has polynomial-size circuit representations under the standard simulation construction. Therefore, proving that SAT is not in P/poly would imply P != NP. This is a sufficient but stronger target, not an equivalent restatement of the original problem.

A lower bound for a restricted circuit class (for example, a bounded-depth or otherwise restricted class) does not establish a lower bound for unrestricted circuits. Every theorem must state its model and restrictions.

### 3.5 Additional models used as tools

The following may be used as supporting models where mathematically appropriate:

- Deterministic and nondeterministic space complexity.
- Decision-tree complexity.
- Communication complexity.
- Algebraic circuit complexity.
- Proof complexity.
- Query complexity.
- Parameterized complexity.
- Average-case and distributional complexity.

These models can yield useful intermediate results. A theorem in one of them contributes to the P-versus-NP campaign only through a proved connection to the standard Turing-machine definitions.

### 3.6 Resource measures

Keep resource measures separate rather than collapsing them into one score:

\[
R=\langle T,S,\mathrm{size},\mathrm{depth},\mathrm{proofLength},\mathrm{work}\rangle.
\]

Not every component applies to every model. In particular:

- Time and space refer to the declared machine model.
- Circuit size and depth refer to the declared circuit model.
- Proof length refers to a named proof system and encoding.
- Work refers to an explicitly defined computational operation count.

Space complexity is an important secondary research measure, but it does not replace the time-complexity question defining P versus NP.

### 3.7 Model conformance amendment: the explicit transition reading (wave 4, plan revision 1.2)

Section 3.1 demands that machine descriptions and transition functions have explicit formal encodings. The wave 1 records satisfied that demand with machine records whose transition field is an arbitrary function from the state and the head symbols to the transition output, read by the fueled semantics as one transition per function application. Wave 4's verifier-layer design work found that over these records the fuel is not a measure of computational work: the state control is an unbounded natural number and nothing constrains the computation inside the transition function, so a machine may fold every read bit into its state control at one transition per cell and, at any step, run an unbounded computation on the accumulated prefix inside the transition function itself at no cost in fuel; the transition count then measures head movement only, never work. The wave's first recorded sketch claimed a linear time decider for a padded satisfiability language through end-of-encoding detection on the committed pair encoding; the wave 4 review round refuted that sketch (the pair encoding's blocks are [false, b], so a false bit encodes as two consecutive false symbols, and the blank symbol is false, so an encoding's end is not locally detectable at all, and the sketch's machine fails the totality conjunct on inputs with no separator). The corrected demonstration uses a length-prefixed language convention: for the right-zero-extension closed language whose fixed-length prefix declares a body length and whose declared body parses as the encoding of a satisfiable formula, the machine reads the fixed prefix, scans exactly the declared body (the countdown is state work the fuel honestly pays), and decides satisfiability of the accumulated body in one further transition by running the exhaustive search inside the transition function itself; that machine halts within a linear number of transitions on every input and witnesses a deterministic linear time membership that no honest transition accounting could support. The review round also verified the honest bound on the exploit: with the blank symbol false, no machine run can distinguish a word from its right extension by falses (a bisimulation on both machine models), so every language the committed classes decide is right-zero-extension invariant, which is why the demonstration needs the length-prefixed convention that the campaign's own SAT language layer (the open obligation recorded in the campaign record) will have to declare anyway. The consequence the campaign cannot accept follows: over the function records, a future P membership claim for the campaign's SAT language could be witnessed by such a machine, the semantic review layer of the acceptance standard could not distinguish it from an honest algorithm, and no result over those records could carry the intended question.

The campaign therefore fixes the canonical machine model as the explicit-control machines of the campaign Lean repository's `formal/PrnCore/Complexity/Explicit.lean`: machines whose transition is a finite table of complete entries (the state, the full head-symbol pattern, and the transition output or the branch group), read by first-match lookup with the documented missing-entry halt, and wrapped into the committed records so the fueled semantics, its laws, and the whole class machinery apply unchanged. The campaign's live classes are the explicit classes `cmpInEP` and `cmpInENP` of that module, the live campaign questions are `cmpEPEqualsNP` and `cmpEPDiffersNP`, and the deliverable requirement of outcome 1 is held from this revision on in the explicit form `cmpEqualityESolutionRequirement` (both twins remain in `Requirement.lean`; the wave 2 original remains a valid statement about the function-record classes). The wave 1 through 3 results keep their statements over the function-record classes, which the explicit classes embed into through the wrappers (`cmpInEPSubsetP` and `cmpInENPSubsetNP`), and the explicit inclusion `cmpEPSubsetENP` proves the classical P subset NP law over the repaired model.

No phase, gate, or acceptance standard is weakened by this amendment; the impartiality principle of section 1 stands; and the verifier characterization of section 3.3 is opened over the explicit machines with one disclosed strengthening: the verifier class `cmpHasEVerifier` of the campaign Lean repository's `formal/PrnCore/Complexity/Verifier.lean` demands soundness for every witness word, not only the bounded ones, because a verifier admitting an over-long witness for a non-member would break the verifier-to-machine construction of the next wave.

### 3.8 Input conformance amendment: the marked placement (wave 5, plan revision 1.3)

Section 3.1 demands that machine descriptions and transition functions have explicit formal encodings and that inputs be finite binary strings whose length is the bit count; the campaign's reading of that demand, made explicit here, is that the input convention must also make the input available to the computation in the way the classical theory intends (the verifier characterization of section 3.3, whose verifier reads the encoded pair, presupposes that a machine can process its own input's encoding). The wave 1 through 4 records satisfied that demand with the raw input placement: the initial configuration places the input word itself on the first tape, and the blank symbol false fills every other cell. Wave 5's verifier-layer construction work, before writing any construction, examined what that placement admits, and found that over it the classes cannot carry the campaign's own roadmap: with the blank symbol false no machine run can distinguish a word from its right extension by blanks, so every language of the four carried classes is closed under right zero extension in the one directional sense (L x implies L of the word followed by blanks: the kernel checked closure theorems `cmpInEPRightZeroClosed`, `cmpInENPRightZeroClosed`, `cmpInPRightZeroClosed`, and `cmpInNPRightZeroClosed` of the campaign Lean repository's `formal/PrnCore/Complexity/Degeneracy.lean`; the module's equal fuel configuration equalities are the kernel checked core of the wave 4 record's honest bound, and the biconditional invariance reading is provable only for the deterministic classes, where the totality conjunct closes the reverse direction, and fails for the two nondeterministic classes, which carry no totality conjunct), and therefore no machine can ever delimit its input, never write the pair encoding of its input (the encoding contains the input, whose end is exactly what the machine cannot detect), and the recorded verifier-to-machine construction of the wave 4 obligation is unexecutable as recorded. Worse, the obligation's forward direction is refuted over the committed classes: the empty word language (fun x => x = cmpWordEmpty) has an explicit verifier (the one symbol reading machine `cmpEmptyVerifier` of the same module, whose acceptance is exactly the empty first component, because the pair encoding of the empty word starts with the true separator while every nonempty first component starts with a false block start) while it is in no `cmpInENP` witness at any constants (the initial configuration on the empty word is the initial configuration on the word [false] by the definitional equality of the two initial tapes, so the fuel monotonicity forces the two memberships to agree and the language separates them), and the corollary `cmpVerifierImpliesENPRefuted` records the refutation. The refutation is independent of the wave 4 soundness strengthening: the witness verifier's acceptance does not depend on the witness word, so the refutation holds under the plan's displayed bounded soundness formula as well, and what it exploits is the raw placement, never the wave 4 class statement. The refutation carries the same standing as the wave 4 finding: a recorded obligation the committed model cannot carry, never a resolution claim; the reverse direction of the equivalence is not addressed by it and remains open mathematics.

The campaign therefore fixes the input placement convention as the marked placement of the campaign Lean repository's `formal/PrnCore/Complexity/Marked.lean`: the initial configuration places the marked form `cmpMark x` of the input word on the first tape by the unchanged placement function (each input bit carried as one true marker symbol followed by the bit itself, so the marked form has exactly twice the input length by the length law `cmpMarkLength`, satisfies the true-started block invariant `cmpMarkInvariant`, and its end is the first even position blank, detectable with constant patience), with the blank tape convention, the machine records, and the whole fueled semantics untouched, and the unmark decode recovering the input (the round trip law `cmpUnmarkMark`), so the marked classes range over the campaign's original input space and the bound parameter stays the raw input length: this is a placement repair of the same classes, not new classes over a new space. The campaign's live classes are from this revision on the marked classes `cmpInMP` and `cmpInMNP` of that module, the live campaign questions are `cmpMPEqualsNP` and `cmpMPDiffersNP`, and the repair demonstration `cmpEmptyWordRepairWitness` carries the smallest witness of the difference: the empty word language is decided by a one symbol marked machine at constant fuel (`cmpEmptyWordInMP`, the marked form of the empty word is the empty word, whose blank first cell is exactly the end marker, while every nonempty word's marked form starts with the true marker), over the same language whose raw membership the refutation above denies. The raw classes keep their theorems and their closure facts exactly as pinned; the marked P subset NP inclusion `cmpMPSubsetMNP` holds over the marked placements by the wave 4 bridge, so the classical inclusion survives the repair and the repair is guarded by it. The deliverable requirement of outcome 1 is held in its explicit-machine form from revision 1.2 until the marked restatement lands with the wave that consumes it (the first declared consumer of the marked placement is the restated verifier equivalence below; the marked restatement of the requirement itself is consumed by the SAT language layer and the Cook-Levin milestone, and the raw-to-marked per machine embedding is the campaign record's own declared obligation). No phase, gate, or acceptance standard is weakened by this amendment; the impartiality principle of section 1 stands; and the verifier characterization of section 3.3 keeps its pinned class definition `cmpHasEVerifier` unchanged, with the equivalence obligation restated over the marked classes: both directions of the equivalence between `cmpHasEVerifier` and `cmpInMNP` are the next waves' declared obligation, and the recorded constructions (the verifier-to-machine direction: guess the witness self delimitingly, delimit the input, mark and rewind the machine's own work regions, write the pair encoding of the delimited input and the witness, then simulate the verifier through the table-lifting bridge; and the machine-to-verifier direction: the witness word encodes the accepting branch choices of a table-bounded machine, and the verifier decodes the delimited input and simulates the machine following the choices with the fuel cap) are declared mechanizable over the marked placement, and the sketch carries the discipline that makes it so: never write left of the input's start on the input tape, write every self authored work region in the parity aligned marked form (a true marker at each even offset) or on the remaining tapes, track the block parity in the finite state, and rewind by the even position scan whose boundary shapes are content distinguishable under the discipline. The sketch is a falsifiable record: a proof that no marked machine implements the discipline within the declared polynomial fuel, or any unsound case of the rewind discipline (a written false cell at a scanned marker position, any work written left of the input's start), refutes it; the constructions themselves remain the next waves' declared obligation, never a landed fact.

## 4. Canonical problem target: SAT

The principal concrete target is Boolean satisfiability.

For a Boolean formula \(\varphi\), define:

\[
\mathrm{SAT}=\{\langle\varphi\rangle\mid
\exists a\;\varphi(a)=1\}.
\]

The encoding \(\langle\varphi\rangle\) must be a finite binary representation, and the input length is the bit length of that representation.

The campaign should formalize Boolean syntax, variable assignments, evaluation, satisfiability, CNF, and 3-CNF. Encodings must be unambiguous and have polynomially related sizes where a theorem relies on changing representations.

The Cook-Levin theorem establishes SAT as NP-complete. Once the required definitions and reduction are formalized, the campaign may use:

\[
\boxed{\mathrm{P}=\mathrm{NP}\iff\mathrm{SAT}\in\mathrm{P}.}
\]

This equivalence must be proved from the formal NP-completeness result and the reduction-composition theorem. It must not be treated as a primitive assumption.

### 4.1 Polynomial-time many-one reductions

For languages \(A,B\), define a polynomial-time many-one reduction \(A\leq_m^p B\) as a polynomial-time computable function \(f\) satisfying:

\[
x\in A\iff f(x)\in B.
\]

Formalize reduction correctness, composition, and preservation of NP-hardness under the appropriate conditions. Every reduction record must identify both language encodings and provide its own time/size analysis.

## 5. Research directions

After the formal foundations and baseline tests are in place, PRN should investigate three concurrent research directions. They share verified definitions and mathematical memory, but retain separate research claims and evaluation criteria.

### 5.1 Direction A: polynomial-time algorithms

**Question:** Can PRN discover a deterministic algorithm deciding arbitrary SAT instances in worst-case polynomial time?

Research topics include:

- General SAT and 3SAT algorithms.
- Boolean formula and constraint structure.
- Variable interaction graphs and related structural parameters.
- Decomposition, separators, and component structure.
- Symmetry and equivalence reduction.
- Algebraic representations of satisfiability.
- Exact symbolic transformations.
- Propagation and resolution-based methods.
- Search-space representation and compression.
- Deterministic methods for avoiding exhaustive search.
- Relationships between local consistency and global satisfiability.
- New algorithmic paradigms and provable runtime bounds.

The decisive requirement is a deterministic algorithm that is correct for every input in the declared SAT encoding and has a proven worst-case polynomial running-time bound. Practical speed, average-case behavior, and success on selected distributions are useful but insufficient.

### 5.2 Direction B: lower bounds and circuit complexity

**Question:** Can PRN prove that SAT cannot be decided in deterministic polynomial time?

Investigate:

- General Boolean circuit size lower bounds.
- Circuit depth and size-depth tradeoffs.
- Uniform and nonuniform circuit classes.
- Connections between SAT algorithms and circuit lower bounds.
- Communication-complexity methods.
- Algebraic and combinatorial lower-bound techniques.
- Pseudorandomness and hardness connections.
- Time-space tradeoffs.
- Restricted circuit lower bounds and possible extensions.
- New unconditional lower-bound methods.

A sufficient route is to prove \(\mathrm{SAT}\notin\mathrm{P/poly}\), since every language in P has polynomial-size circuit families. This is a substantially stronger statement than SAT not being in P and should be treated as one research target rather than the only possible route.

Every lower-bound theorem must specify whether it concerns unrestricted circuits, a restricted class, uniform circuits, nonuniform circuits, or another model. No restricted-model result may be promoted into an unrestricted claim without a proved extension theorem.

### 5.3 Direction C: proof complexity and structural mathematics

Investigate proof systems and the relationship between efficiently verifiable statements and efficiently checkable proofs.

Topics include:

- Resolution and its variants.
- Frege and Extended Frege systems.
- Cook-Reckhow propositional proof systems.
- Proof length and proof-search complexity.
- Lower bounds for named proof systems.
- Unsatisfiable formula structure.
- Tautologies and the relationship between SAT and coSAT/TAUT encodings.
- NP and coNP relationships.
- Connections among proof complexity, circuit complexity, and derandomization.

Formalize the Cook-Reckhow framework carefully. The existence of a polynomially bounded propositional proof system is equivalent to NP = coNP. Lower bounds for one particular proof system do not establish that no polynomially bounded proof system exists.

This direction can produce important intermediate results, but the campaign must not mistake a theorem about a restricted proof system for a resolution of P versus NP.

## 6. Known barriers and proof-technique analysis

Barrier analysis is mandatory for serious lower-bound approaches. It is a diagnostic and research constraint, not an automatic rejection rule.

### 6.1 Relativization

PRN must understand oracle machines and relativized complexity classes. The Baker-Gill-Solovay results show that there are oracles relative to which P = NP and oracles relative to which P != NP. Consequently, a proof technique that relativizes cannot by itself settle the unrelativized P-versus-NP question.

For every candidate proof, record whether its reasoning relativizes and identify exactly where oracle access affects the argument.

### 6.2 Natural proofs

PRN must formalize or use a precise external specification of the relevant natural-proof framework, including largeness and constructivity conditions and the relevant circuit-property setting. The Razborov-Rudich barrier is conditional on cryptographic hardness assumptions; do not state it as an unconditional impossibility theorem.

For every relevant circuit lower-bound candidate, record whether the argument meets the naturalness conditions and state the assumptions under which the barrier applies.

### 6.3 Algebrization

PRN must understand the algebrization framework and distinguish it from ordinary relativization. For each candidate technique, state whether the proof algebrizes under the relevant definition and whether the cited barrier applies to the target statement.

### 6.4 Barrier-report requirement

Every major lower-bound proposal must contain:

1. The exact theorem being attempted.
2. The computational model and restrictions.
3. The proof technique and its dependencies.
4. Relativization analysis.
5. Natural-proofs analysis, where relevant.
6. Algebrization analysis.
7. Assumptions and cryptographic hypotheses.
8. A precise statement of what the barrier does and does not rule out.
9. The proposed ingredient or departure that could permit progress beyond the barrier.

A resemblance to a known barrier is not enough to reject a proof. The analysis must establish that the relevant formal conditions are met.

## 7. Formalization roadmap in Lean 4

Lean 4 is the formal verification backend already used by PRN. Complexity-theory formalization lives in the campaign Lean repository (its `formal/` project) by the campaign owner's wave 2 relocation directive of 2026-12-18 (plan revision 1.1): the Complexity tree built and reviewed in the PRN repository's wave 1 moved to the campaign Lean repository byte-identical, and every later formal wave builds there. The formalization follows the established engineering, documentation, toolchain, and zero-unproven-obligation policies of the PRN formal project it was built in, and this repository's CI holds the same gates.

The module names below are proposed organizational names, not a mandate to duplicate existing definitions. Before implementation, inspect the current formal tree and reuse existing Mathlib or PRN definitions wherever appropriate.

### 7.1 Foundation layer

Formalize:

- Finite alphabets and binary strings.
- Encodings and decoding correctness.
- Machine descriptions and transition relations.
- Machine configurations.
- Single-step and multi-step execution.
- Halting, acceptance, rejection, and nontermination.
- Deterministic and nondeterministic computation semantics.
- Input length and resource accounting.

### 7.2 Complexity layer

Formalize:

- Natural-number polynomial bounds.
- Asymptotic and explicit polynomial domination lemmas.
- Worst-case time functions.
- Space usage.
- DTIME and NTIME conventions.
- P and NP.
- Time-bound monotonicity and encoding-robustness results under stated hypotheses.

Use total functions and explicit fuel/resource bounds where convenient for formal semantics. Do not silently interpret a bounded simulation as an unbounded halting computation.

### 7.3 Verifier layer

Formalize:

- Certificate/witness encodings.
- Polynomial witness-length bounds.
- Deterministic verifier semantics.
- Pair encodings.
- Verifier-to-nondeterministic-machine construction.
- Nondeterministic-machine-to-verifier construction.
- The equivalence between the verifier and machine characterizations of NP.
- (Wave 4, plan revision 1.2) The verifier semantics are stated over the explicit machines of section 3.7 as `cmpHasEVerifier`; the strengthening of the soundness conjunct is the disclosure section 3.7 records. (Wave 5, plan revision 1.3) The equivalence theorem's forward direction is refuted over the raw explicit classes (section 3.8 records the refutation and the marked placement repair); from this revision on the declared obligation is both directions of the equivalence between `cmpHasEVerifier` and `cmpInMNP`, the marked class of section 3.8, whose recorded constructions (guess the witness self delimitingly, delimit the input, write the pair encoding, simulate the verifier; and the reverse choice-encoding construction over the delimited input) are declared mechanizable over the marked placement, as the falsifiable sketch of section 3.8 records.

### 7.4 Reductions layer

Formalize:

- Many-one reductions.
- Polynomial-time computability of reduction functions.
- Reduction correctness.
- Reduction composition.
- NP-hardness and NP-completeness.
- Transfer of membership in P through reductions.

### 7.5 SAT layer

Formalize:

- Boolean variables and formula syntax.
- Assignments and evaluation.
- Satisfiability and unsatisfiability.
- CNF and 3-CNF.
- Formula encodings and size bounds.
- Membership of SAT in NP.
- Cook-Levin reduction and its polynomial construction bound.
- SAT NP-completeness.
- The derived equivalence between P = NP and SAT in P.

### 7.6 Circuit-complexity layer

Formalize:

- Circuit syntax and evaluation.
- Gate semantics, fan-in, size, and depth.
- Circuit families indexed by input length.
- Uniformity definitions.
- Nonuniform polynomial-size circuit families.
- Polynomial-time machine to polynomial-size circuit simulation.
- The implication from SAT not in P/poly to P != NP.

### 7.7 Proof-complexity layer

Formalize or integrate precise definitions for:

- Propositional proof systems.
- Proof correctness and polynomial-time proof checking.
- Proof length.
- Polynomially bounded proof systems.
- The Cook-Reckhow characterization, with exact encodings and quantifiers.
- Named proof systems such as Resolution, as the formal scope permits.

### 7.8 Barrier layer

Formalize the mathematical definitions that are practical to mechanize, and maintain a precisely referenced specification for parts whose full formalization is deferred. At minimum, the research ledger must preserve the exact assumptions and theorem scope for relativization, natural proofs, and algebrization.

### 7.9 Lean acceptance standard

Every formal claim must record:

- Exact theorem statement.
- Definitions and imported assumptions.
- Lean and Mathlib versions.
- Proof dependencies.
- Axiom inventory.
- Whether the proof depends on classical choice or other standard foundational principles.
- The result of the trusted kernel check.
- A human-readable explanation linking the formal proposition to the intended mathematical claim.

A zero-`sorry` build is necessary, but not sufficient. The project must also audit unintended axioms, unsafe declarations, admitted assumptions, incorrect encodings, and semantic mismatches.

## 8. Campaign phases and exit criteria

Phases are ordered by dependency. Once the foundations are stable, the three research directions in Section 5 proceed in parallel. No calendar estimate is attached: a phase advances only when its exit criteria are met.

### Phase 0 — Baseline and campaign initialization

**Purpose:** Establish an immutable and reproducible starting point without changing PRN's architecture.

Tasks:

- Record the authoritative PRN commit hash.
- Record Lean, Mathlib, Python, JAX, and other relevant dependency versions.
- Run and preserve the existing test and benchmark gates.
- Record formal build status, unproven obligations, and axiom audit.
- Identify the current mathematical-reasoning and discovery interfaces that the campaign will call.
- Create the campaign record and research ledger using existing PRN conventions.
- Confirm that campaign experiments and candidate code cannot silently modify the authoritative tree.

**Exit criteria:** Reproducible baseline, source/version provenance, green existing gates or explicitly documented existing failures, and an approved campaign scope.

### Phase 1 — Formal complexity foundations

**Purpose:** Give PRN precise, machine-checkable definitions of the standard problem.

Tasks:

- Complete the foundation, complexity, verifier, and reduction layers.
- Prove the equivalence of the two standard NP characterizations.
- Formalize SAT and its encodings.
- Formalize Cook-Levin and SAT NP-completeness.
- Derive the equivalence between P = NP and SAT in P.

**Exit criteria:** The foundational definitions and theorems build in Lean with no unproven obligations, and their encodings and semantic correspondence have been reviewed.

### Phase 2 — Reproduction of established results

**Purpose:** Measure PRN's ability to reconstruct and formally establish known complexity theory.

Tasks:

- Reproduce basic closure properties of P and NP.
- Reproduce standard reduction results.
- Reproduce selected Karp reductions.
- Reproduce hierarchy results within a declared scope.
- Reproduce selected circuit-complexity results.
- Reproduce selected proof-complexity results.
- Reconstruct the known barriers at an appropriate formal and explanatory level.

**Exit criteria:** A benchmark corpus with reference statements, independent proof outlines, Lean-checked results where formalized, known limitations, and no self-graded correctness labels.

### Phase 3 — Research corpus and experiment validation

**Purpose:** Establish reliable empirical tools without confusing experiments with asymptotic proofs.

Tasks:

- Build reproducible SAT and circuit experiment sets.
- Include random, structured, adversarial, and benchmark-derived instances.
- Separate training, development, and held-out evaluation data.
- Record instance generation, seeds, encodings, solver versions, resource limits, and results.
- Validate generators and reference solvers independently.
- Create scaling reports that clearly distinguish observed performance from proven bounds.

**Exit criteria:** Independent checks for data validity, repeatable experiments, documented input distributions, and reports that never infer a worst-case theorem from finite measurements.

### Phase 4 — Parallel research directions

**Purpose:** Run algorithm, lower-bound, and proof-complexity investigations concurrently.

Tasks:

- Maintain separate hypotheses and result records for each direction.
- Allocate computation adaptively through the existing controller.
- Require explicit mathematical claims and falsification plans.
- Encourage multiple independent proof/algorithm approaches.
- Share verified lemmas through mathematical memory.
- Preserve failed attempts and counterexamples to prevent repeated dead ends.

**Exit criteria:** Each direction has a reproducible research portfolio, clearly classified claims, and a stable set of open problems.

### Phase 5 — Proof-technique and barrier analysis

**Purpose:** Prevent repeated attempts at arguments already ruled out by known barriers under their applicable assumptions.

Tasks:

- Classify candidate techniques for relativization.
- Evaluate naturalness conditions for circuit lower-bound arguments.
- Evaluate algebrization where applicable.
- Identify exact assumptions and limitations.
- Track attempts to develop techniques outside the relevant barriers.

**Exit criteria:** Major candidate arguments include reviewed barrier reports and precise accounts of what remains possible.

### Phase 6 — New mathematical results

**Purpose:** Turn exploration into new theorem-quality mathematics.

Candidate results may include:

- New unconditional lower bounds for a clearly defined model.
- New deterministic algorithms with proved guarantees.
- New reduction or completeness theorems.
- New circuit or proof-complexity results.
- New structural characterizations.
- New lemmas that remove assumptions from known results.
- New proof techniques that avoid a known barrier under its relevant conditions.

**Exit criteria:** At least one result is both mathematically novel relative to the reviewed literature and independently verified at the level appropriate to its claim. Novelty is a literature/research judgment, not something Lean can decide by itself.

### Phase 7 — Formal consolidation and independent scrutiny

**Purpose:** Ensure that major results are not dependent on hidden gaps or one fragile proof path.

Tasks:

- Formalize the statement and all essential dependencies.
- Check encodings, quantifiers, model translations, and resource bounds.
- Re-run proofs in a clean pinned environment.
- Seek independent derivations or proof audits.
- Test theorem statements against edge cases and counterexample search where decidable.
- Review literature for equivalent or stronger prior results.

**Exit criteria:** A stable, independently checked formal result with complete provenance, scope, assumptions, and limitations.

### Phase 8 — Main theorem attempt

**Purpose:** Determine whether the accumulated mathematics yields a complete resolution.

For P = NP:

- Provide a deterministic SAT decision algorithm.
- Prove it always halts with the correct answer.
- Prove a worst-case polynomial running-time bound for every input.
- Verify the algorithm and the polynomial bound in Lean or in a rigorously connected formal development.
- Derive P = NP from SAT NP-completeness.

For P != NP:

- Provide a language in NP and prove it is not in P, or prove the corresponding SAT lower bound.
- Ensure the lower bound covers the full standard model, not merely a restricted class.
- Verify all reductions and model translations.
- Formalize the complete separation theorem and its assumptions.

**Exit criteria:** A complete proof accepted by the formal system, reviewed for semantic correctness and encoding fidelity, and independently scrutinized. Anything short of this remains an intermediate result.

## 9. Experimental program

Experiments guide discovery, reveal implementation defects, test conjectures, and identify promising structures. They do not establish general worst-case complexity bounds.

### 9.1 SAT experiments

Include:

- Random formulas over controlled variable/clause ratios.
- Structured formulas from independently specified generators.
- Adversarial families designed to stress particular algorithms.
- SAT and UNSAT instances.
- Instances with known certificates or known structural properties.
- Instances with controlled graph properties.
- Held-out and procedurally generated families.

Record the exact formula encoding, variable count, clause count, clause-width distribution, generator version, seed, satisfiability reference, solver configuration, machine, time limit, memory limit, and result status.

### 9.2 Circuit experiments

Include:

- Explicit circuit generation and evaluation.
- Size/depth tradeoff studies.
- Restricted circuit classes.
- Function families with known lower or upper bounds.
- Uniform circuit construction tests.
- Equivalence checks for finite instances.

Every experiment must identify its circuit basis, allowed gates, fan-in, uniformity, and restrictions.

### 9.3 Proof-complexity experiments

Include:

- Proof search for named systems.
- Proof-length measurements.
- Resolution width/size investigations where applicable.
- Formula families with known proof-complexity results.
- Proof checker validation.

Results must specify the proof system and encoding. Search failure under a finite budget is not proof that a short proof does not exist.

### 9.4 Measurement discipline

All experiments record:

- Source revision and candidate hash.
- Toolchain and environment.
- Input generator and seed.
- Input size and structural descriptors.
- Resource budget and termination reason.
- Runtime, memory, work counters, and relevant output metrics.
- Independent references and validation outcome.
- Whether the result is empirical, conditional, or formally proved.

Report medians and distributions where useful, not only best-case timings. Preserve failed runs and timeouts. Do not silently discard difficult instances.

## 10. Research hypothesis and result records

Every substantial conjecture, proposed algorithm, lower-bound approach, or mathematical discovery must be recorded before it is treated as a campaign result.

### 10.1 Required hypothesis record

Each record includes:

| Field | Required content |
|---|---|
| ID | Stable unique identifier. |
| Claim | Exact mathematical statement or algorithmic proposition. |
| Direction | Algorithm, lower bound, proof complexity, foundation, or supporting result. |
| Definitions | All relevant formal definitions and encodings. |
| Assumptions | Explicit mathematical and computational assumptions. |
| Model | Turing machine, circuit, proof system, distributional model, etc. |
| Motivation | Why the hypothesis is worth investigating. |
| Prior work | Related known theorems and references. |
| Novelty assessment | What appears new and what remains unverified. |
| Derivation | Proposed argument, proof plan, or algorithm. |
| Falsification | Counterexample strategy and ways the claim could fail. |
| Complexity | Claimed time, space, size, depth, proof length, or other resource bounds. |
| Barrier analysis | Relevant relativization, natural-proofs, and algebrization analysis. |
| Formalization | Lean theorem target, dependencies, and status. |
| Experiments | Reproducible empirical evidence, if applicable. |
| Status | One of the controlled statuses below. |

### 10.2 Controlled result statuses

Use distinct statuses:

- **Idea:** informal research direction; no precise claim yet.
- **Conjecture:** precise statement without proof.
- **Under investigation:** active proof or disproof attempt.
- **Empirically supported:** supported by specified experiments only.
- **Conditional theorem:** proved under explicitly stated assumptions.
- **Formally proven:** Lean kernel accepts the exact formal proposition.
- **Refuted:** a valid counterexample or formal contradiction to the conjecture has been established.
- **Superseded:** replaced by a stronger, corrected, or more precise result.
- **Unresolved:** investigation ended without establishing or refuting the claim.

Empirical support never changes a conjecture's status to formally proven. A conditional theorem must never be displayed as unconditional.

### 10.3 Research memory

Preserve:

- Verified theorems and proof dependencies.
- Conjectures and their exact status.
- Counterexamples and failed approaches.
- Literature references and related work.
- Algorithms and formal complexity analyses.
- Experiment configurations and raw results.
- Barrier reports.
- Duplicate or equivalent hypotheses.
- Reasons for abandoning a research direction.

Failed approaches are useful information and must not be erased merely because they did not produce a theorem.

## 11. Research loop and resource allocation

Use PRN's existing reasoning, memory, mathematical, and computation-control capabilities. No new autonomous architecture is required by this plan.

A normal research cycle is:

1. Retrieve the relevant formal definitions, known results, references, and prior campaign history.
2. Select a specific open mathematical question.
3. State a precise conjecture, algorithm, or lower-bound target.
4. Identify assumptions, encodings, and the computational model.
5. Generate independent proof strategies or algorithmic candidates.
6. Search for counterexamples and boundary cases.
7. Run finite experiments where useful.
8. Formalize the exact claim and proof obligations.
9. Submit proofs to Lean and check them in a clean environment.
10. Analyze complexity and proof barriers.
11. Compare with existing literature and independent approaches.
12. Record the outcome and update mathematical memory.
13. Allocate subsequent effort according to the quality and potential value of the surviving research directions.

### 11.1 Parallel exploration

Parallel proposals are encouraged. Independent agents or reasoning attempts may explore different proof strategies, but all share the same canonical definitions and evidence rules. Agreement among models is not proof.

### 11.2 Resource allocation

Allocate time and compute among:

- Formal foundation completion.
- Reproduction of established results.
- Algorithm discovery.
- Circuit and lower-bound research.
- Proof-complexity research.
- Counterexample search.
- Literature review.
- PRN capability improvements.

The controller may prioritize promising work, but it must preserve exploration of less obvious directions and avoid optimizing exclusively for easy benchmark wins.

### 11.3 Stopping and branching rules

A research branch may be paused when:

- Its assumptions are inconsistent or unsuitable for the target.
- A counterexample refutes its central conjecture.
- A proof barrier is shown to apply to its current technique and no relevant escape is identified.
- Its candidate result is subsumed by known work.
- Its expected value is lower than other available work.

A branch must not be declared mathematically impossible solely because PRN failed to find a proof within a time or compute budget.

## 12. Correctness, proof integrity, and acceptance

Correctness has several layers. All applicable layers must be checked.

### 12.1 Mathematical statement correctness

- Definitions match standard complexity theory.
- Quantifiers are exact.
- Encodings and input sizes are explicit.
- Worst-case and average-case claims are distinguished.
- Uniform and nonuniform models are distinguished.
- Restricted and unrestricted classes are distinguished.
- Conditional assumptions are visible.

### 12.2 Formal proof correctness

- Lean kernel accepts the proof term.
- No `sorry` or hidden admission is used.
- Axioms and foundational dependencies are audited.
- No unreviewed trust escape or unsafe shortcut is used to certify the claim.
- The complete dependency chain is available and reproducible.

### 12.3 Semantic correspondence

A formally proven proposition is useful only if it represents the intended mathematical statement. Review:

- Binary encoding fidelity.
- Machine semantics.
- Resource accounting.
- Formula evaluation semantics.
- Reduction correctness.
- The bridge from formal objects to standard mathematical objects.
- The exact relationship between the formal theorem and P versus NP.

### 12.4 Algorithm correctness

For a proposed polynomial-time SAT solver:

- It is deterministic.
- It accepts exactly satisfiable formulas.
- It rejects exactly unsatisfiable formulas.
- It halts on every valid input.
- Its worst-case transition count is bounded by a polynomial in input bit length.
- Every subroutine has a compatible bound.
- Data structures, arithmetic, and encoding costs are included.

### 12.5 Lower-bound correctness

For a proposed separation:

- The target language is correctly shown to be in NP.
- The lower bound covers the full target model.
- Any restriction on circuits, proof systems, or machines is explicit.
- The reduction and simulation overheads are proved.
- No assumption is smuggled into an unconditional theorem.
- The final implication to P != NP is formally established.

### 12.6 Independent scrutiny

Important discoveries should receive an independent proof review. Reviewers should try to find:

- Quantifier errors.
- Hidden nonuniformity.
- Invalid model conversions.
- Missing encoding costs.
- Unproven termination.
- Incorrect asymptotic bounds.
- Circular reasoning.
- Assumptions concealed in definitions.
- Incorrect claims of novelty.

For a major claimed resolution, external expert scrutiny and publication-quality exposition are required in addition to formal verification.

## 13. Progress metrics

Use a vector of measures; never collapse the campaign's scientific progress into a single scalar score.

Track separately:

1. **Formal foundation coverage:** completed definitions and theorems, with proof status.
2. **Reproduction ability:** known results independently reconstructed and checked.
3. **Mathematical novelty:** new results after literature review.
4. **Algorithmic capability:** correctness and proven bounds of new algorithms.
5. **Lower-bound capability:** strongest proven bound, with model and restrictions.
6. **Proof capability:** proof-search success, proof length, and verified proof production.
7. **Generalization:** success on held-out structures and problem families.
8. **Experimental quality:** reproducibility and independent reference agreement.
9. **Efficiency:** compute and memory cost of research operations.
10. **Verification integrity:** kernel checks, axiom audits, and semantic correspondence.

A result that increases one metric cannot compensate for a correctness failure in another.

## 14. Immediate execution order

The first campaign work should follow this order:

1. Create and approve this campaign specification as `plan.md`.
2. Capture the PRN baseline and pin the research environment.
3. Inspect the existing formal tree and Mathlib dependencies to reuse current definitions.
4. Formalize finite binary strings, encodings, machine configurations, and transitions.
5. Formalize deterministic and nondeterministic computation semantics.
6. Formalize polynomial bounds and worst-case time.
7. Define P and NP using the canonical machine model.
8. Formalize polynomial-time verifiers and prove the NP characterization.
9. Formalize polynomial-time many-one reductions.
10. Formalize Boolean formulas, SAT, and 3SAT.
11. Prove SAT is in NP.
12. Formalize and prove Cook-Levin.
13. Derive SAT NP-completeness and the P = NP iff SAT in P theorem.
14. Establish the first classical-results reproduction suite.
15. Start the three research directions in parallel.

Do not begin the main theorem attempt before the foundational definitions and reductions have passed their formal and semantic reviews.

## 15. Deliverables

By the campaign owner's wave 2 relocation directive of 2026-12-18 (plan revision 1.1), the campaign maintains the following deliverables across its two repositories, following each repository's existing organization and documentation conventions.

In the campaign Lean repository:

- `plan.md` — this governing campaign plan.
- `goal.md` — the model's goal declaration (GOAL-001).
- A formal complexity-theory development under the `formal/` project (the Complexity tree, relocated byte-identical from the PRN repository's wave 1 revision).
- Lean-checked statements and proofs for established campaign results, including the equality branch solution requirement of section 1's owner directive.

In the PRN repository:

- `plan.md` — the byte-identical mirror of this governing campaign plan.
- A documented correspondence between the campaign's formal definitions and standard complexity-theory definitions (`docs/correspondence.md`, extended to the campaign's Complexity modules by the wave 2 relocation note).
- A complexity-theory reference corpus with source provenance.
- A reproducible SAT/circuit/proof-complexity experiment suite.
- A research hypothesis and result ledger (`docs/campaign.md`, the campaign record).
- Barrier-analysis records for major lower-bound proposals.
- Research reports for new algorithms, lower bounds, and intermediate theorems.
- A final resolution report only if a complete proof is established.
- The trained hypothesis model's parameters under `docs/weights/`, with their training provenance (goal.md requirement 7).

These are deliverables of one campaign across two repositories, not a second system. Existing code and documentation conventions take precedence over creating redundant infrastructure.

## 16. Governing principles

1. **Impartiality:** PRN must not be biased toward P = NP or P != NP.
2. **Standard definitions:** The classical question is defined using standard complexity theory.
3. **Existing architecture:** Use PRN as it exists; improve it through its existing processes where justified.
4. **Proof over confidence:** Neural confidence is never mathematical evidence.
5. **Worst-case rigor:** Finite tests and average-case success do not prove polynomial worst-case time.
6. **Explicit models:** Every theorem names its machine, circuit, proof, or distributional model.
7. **No hidden assumptions:** Conditional results remain conditional.
8. **Formal soundness:** Lean kernel verification is required for claims designated formally proven.
9. **Semantic fidelity:** The formal theorem must correspond to the intended standard mathematical statement.
10. **Independent validation:** Important results receive proof, implementation, and literature scrutiny.
11. **Preserved failures:** Failed experiments, false conjectures, and counterexamples remain in the research record.
12. **No premature conclusion:** Neither equality nor separation is accepted without a complete proof.

The campaign's ultimate objective is not to produce an answer-shaped output. It is to produce a mathematically correct, independently scrutinized, and formally defensible resolution of P versus NP.

---

## References and starting literature

The following works provide core definitions, classical results, and major proof-barrier context. The campaign should maintain bibliographic metadata and consult the original papers where possible.

1. Stephen A. Cook, **“The Complexity of Theorem-Proving Procedures,”** Proceedings of the Third Annual ACM Symposium on Theory of Computing (STOC), 1971. Introduces the foundational NP-completeness result for satisfiability.
2. Richard M. Karp, **“Reducibility Among Combinatorial Problems,”** in *Complexity of Computer Computations*, 1972. Establishes many classical NP-completeness reductions.
3. Leonid A. Levin, **“Universal Sequential Search Problems,”** 1973. Independent foundational work on NP-completeness.
4. Theodore Baker, John Gill, and Robert Solovay, **“Relativizations of the P =? NP Question,”** SIAM Journal on Computing 4(4), 1975, pp. 431–442. DOI: `10.1137/0204037`.
5. Stephen A. Cook and Robert A. Reckhow, **“The Relative Efficiency of Propositional Proof Systems,”** Journal of Symbolic Logic 44(1), 1979, pp. 36–50. DOI: `10.2307/2273702`.
6. Alexander A. Razborov and Steven Rudich, **“Natural Proofs,”** Journal of Computer and System Sciences 55(1), 1997, pp. 24–35. DOI: `10.1006/jcss.1997.1494`.
7. Scott Aaronson and Avi Wigderson, **“Algebrization: A New Barrier in Complexity Theory,”** ACM Transactions on Computational Logic 11(4), 2010. DOI: `10.1145/1805950.1805954`.
8. Sanjeev Arora and Boaz Barak, ***Computational Complexity: A Modern Approach***, Cambridge University Press, 2009. Broad reference for complexity theory, circuits, pseudorandomness, and proof barriers.

The references are a starting bibliography, not an exhaustive literature review. Before asserting that a result is new, PRN's research process must search for equivalent statements, stronger results, and relevant subsequent work.

---

## Revision history

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial governing plan of the campaign (the wave 1 baseline; mirrored byte-identical into the PRN repository per section 15). |
| 1.1 | 2026-12-18 | The campaign owner's wave 2 directives recorded: the formal complexity-theory development relocates from the PRN repository to the campaign Lean repository, byte-identical (section 7 and section 15 amended), and the outcome 1 deliverable requirement (a best case of O(1) and a worst case of O(N^2)) is recorded in section 1 and formalized as `cmpEqualitySolutionRequirement` in the campaign Lean repository. No phase, gate, or acceptance standard is weakened; the impartiality principle stands. The PRN repository's `plan.md` mirror is updated to stay byte-identical with this revision. |
| 1.2 | 2026-12-18 | The wave 4 model conformance amendment recorded: the finding that the wave 1 machine record's arbitrary-function transition reading degenerates the campaign question (section 3.7 records the finding and the corrected demonstration), the canonical model fixed as the explicit-control machines of the campaign Lean repository's `formal/PrnCore/Complexity/Explicit.lean` with the live classes `cmpInEP` and `cmpInENP` and the live questions `cmpEPEqualsNP` and `cmpEPDiffersNP`, the outcome 1 deliverable requirement re-anchored to the explicit twin `cmpEqualityESolutionRequirement` (section 1 amended), and the verifier characterization opened over the explicit machines with the disclosed soundness strengthening (section 7.3 amended). No phase, gate, or acceptance standard is weakened; the impartiality principle stands. The PRN repository's `plan.md` mirror is updated to stay byte-identical with this revision. |
| 1.3 | 2026-12-19 | The wave 5 input conformance amendment recorded: the finding that the raw input placement cannot delimit the input and that the recorded verifier-to-machine obligation is refuted over the raw classes by the empty word witness pair (section 3.8 records the refutation, the kernel checked closure theorems, and the witness theorems of the campaign Lean repository's `Degeneracy.lean`), and the repair fixing the input placement as the marked form `cmpMark` with the live classes `cmpInMP` and `cmpInMNP`, the live questions `cmpMPEqualsNP` and `cmpMPDiffersNP`, the marked P subset NP inclusion, and the repair demonstration (section 3.8; the module `Marked.lean`); the verifier equivalence obligation restated over the marked classes (section 7.3 amended); the deliverable requirement held in its explicit form until the marked restatement lands (section 1 amended). No phase, gate, or acceptance standard is weakened; the impartiality principle stands. The PRN repository's `plan.md` mirror is updated to stay byte-identical with this revision. |
