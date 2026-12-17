/- CEP:FILE: formal/PrnCore/Complexity/SAT.lean
CEP:WHAT: The Boolean formula layer of the P versus NP campaign (plan.md sections 4 and 7.5): the propositional formula type CmpFormula with its assignment-indexed evaluator, satisfiability and unsatisfiability, the five constructor evaluation laws, the satisfiability bridge (cmpSatIff) with the boundary and preservation theorems and the conjunction commutativity law, the literal type CmpLit with its evaluator and two laws, the clause and CNF abbreviations with the standard clause and CNF evaluators (a clause is a disjunction of literals, a CNF a conjunction of clauses) and the any-iff and all-iff laws, the 3-CNF width predicates of plan.md section 4, and a fully concrete satisfiable 3-CNF witness.
CEP:WHY: plan.md section 4 fixes SAT as the canonical problem target, the language of formula encodings that have a satisfying assignment, and directs the campaign to formalize Boolean syntax, variable assignments, evaluation, satisfiability, CNF, and 3-CNF with unambiguous encodings; plan.md section 7.5 schedules exactly that SAT layer as its own formal step ahead of formula encodings, NP membership, and Cook-Levin. This module is the pure syntax and semantics core of the layer: no machine, verifier, reduction, or Cook-Levin definition appears here by design, so every later SAT-language definition inherits one explicit formula representation and one evaluation semantics from this module.
CEP:CLASS: FV-0
CEP:STATUS: complete
CEP:FAILURE: Every theorem is a full proof; a failing check here is a build failure. All functions are total structural recursions with no failure path.
CEP:ASSUMES: Lean 4 core only (toolchain pinned in lean-toolchain); no Mathlib and no PrnCore import: this module is the pure syntax and semantics core, and the binary word type arrives with the SAT-language encoding layer of a later wave. Variables are natural-number indices (this module's declared representation of plan.md section 7.5's Boolean variables) and assignments are total functions from indices to Bool. The clause and CNF evaluation follow the standard convention, stated here once: a clause is a disjunction and evaluates to true exactly when some literal does (the empty clause evaluates to false), and a CNF is a conjunction and evaluates to true exactly when all of its clauses do.
CEP:COST: compile-time only.
CEP:EVIDENCE: lake env lean PrnCore/Complexity/SAT.lean in CI; zero unproven obligations.
CEP:SECURITY: no untrusted input; pure mathematics.
CEP:FV-CLASS: FV-0
CEP:FV-PROVER: Lean 4 (leanprover/lean4:v4.37.0, pinned)
CEP:FV-SCRIPT: formal/PrnCore/Complexity/SAT.lean
CEP:FV-SORRY-COUNT: 0
CEP:FV-AXIOMS: none; only Lean's own logical foundation through core lemmas; kernel decide on the closed concrete witness is the house-style witness evidence and no proof-bridge constant is used.
CEP:FV-REFINEMENT: none; the Lean development is the artifact itself, with no extracted or hand written executable counterpart to refine.
-/

/- Section 1: formula syntax, evaluation, and the satisfaction predicates (plan.md sections 4 and 7.5). -/

-- CEP:WHAT: The Boolean formula syntax: a variable index, a negation, a binary conjunction, a binary disjunction, or a Boolean constant.
-- CEP:WHY: plan.md section 4 defines SAT over formula encodings and requires the encoding to be unambiguous; the five-constructor inductive syntax is that unambiguous representation, consumed by the evaluator, the satisfaction predicates, and the later SAT-language encoding.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; an inductive type.
-- CEP:ASSUMES: variable indices are natural numbers, this module's declared representation of plan.md section 7.5's Boolean variables; every formula is a finite tree, so structural recursion over it terminates.
-- CEP:COST: constant per node; formula size is the constructor count.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
inductive CmpFormula where
  | var (i : Nat)
  | neg (φ : CmpFormula)
  | and (φ ψ : CmpFormula)
  | or (φ ψ : CmpFormula)
  | const (b : Bool)

-- CEP:WHAT: The formula evaluation function: the truth value of a formula under an assignment, by structural recursion over the formula.
-- CEP:WHY: plan.md section 4's membership condition (an assignment a under which phi(a) is one) and plan.md section 7.5's assignments-and-evaluation requirement both need one evaluator fixed once; each connective clause mirrors its constructor exactly, so evaluation is definitionally the standard Boolean semantics.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a total structural recursion.
-- CEP:ASSUMES: assignments are total functions from variable indices to Bool, so every variable index has a value and no partiality arises.
-- CEP:COST: linear in the formula size.
-- CEP:EVIDENCE: the five constructor evaluation laws below.
-- CEP:SECURITY: no untrusted input.
def cmpEvalFormula (a : Nat → Bool) : CmpFormula → Bool
  | CmpFormula.var i => a i
  | CmpFormula.neg φ => !cmpEvalFormula a φ
  | CmpFormula.and φ ψ => cmpEvalFormula a φ && cmpEvalFormula a ψ
  | CmpFormula.or φ ψ => cmpEvalFormula a φ || cmpEvalFormula a ψ
  | CmpFormula.const b => b

-- CEP:WHAT: Satisfiability: some assignment evaluates the formula to true.
-- CEP:WHY: plan.md section 4 defines SAT as exactly this existential over assignments, so this is the canonical membership predicate of the campaign's target language, stated over the one evaluator so the definition and the semantics cannot drift apart.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: the quantifier ranges over total assignments, matching the plan.md section 4 definition.
-- CEP:COST: constant to state; deciding it is the campaign's subject and is not performed here.
-- CEP:EVIDENCE: theorems cmpSatIff, cmpSatConstTrue, and cmpUnsatConstFalse.
-- CEP:SECURITY: no untrusted input.
def cmpSat (φ : CmpFormula) : Prop := ∃ a : Nat → Bool, cmpEvalFormula a φ = true

-- CEP:WHAT: Unsatisfiability: no assignment evaluates the formula to true.
-- CEP:WHY: plan.md section 7.5 lists satisfiability and unsatisfiability together as the SAT layer's two predicates, and plan.md section 5.3 treats unsatisfiable formulas as first-class objects of proof complexity; defining unsatisfiability as the negation of satisfiability keeps the two sides complementary by construction.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: none beyond cmpSat.
-- CEP:COST: constant to state.
-- CEP:EVIDENCE: theorem cmpUnsatConstFalse.
-- CEP:SECURITY: no untrusted input.
def cmpUnsat (φ : CmpFormula) : Prop := ¬ cmpSat φ

/- Section 2: the constructor evaluation laws (the definitional semantics). -/

-- CEP:WHAT: The variable evaluation law: a variable evaluates to the assignment's value at that index.
-- CEP:WHY: plan.md section 4's evaluation semantics is the standard variable lookup; stating each constructor's definitional equation as a named theorem lets later proofs rewrite through the evaluator without unfolding the recursion, one law per constructor.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; definitional reflexivity.
-- CEP:ASSUMES: cmpEvalFormula as defined above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalFormulaVar (a : Nat → Bool) (i : Nat) : cmpEvalFormula a (CmpFormula.var i) = a i :=
  rfl

-- CEP:WHAT: The negation evaluation law: a negated formula evaluates to the negation of the subformula's value.
-- CEP:WHY: the negation semantics of plan.md section 4 must be the Boolean complement exactly; the named law is stated so the later satisfiability and normal-form proofs of the campaign can consume it without unfolding the recursion (no such consumer exists in this wave).
-- CEP:STATUS: complete
-- CEP:FAILURE: none; definitional reflexivity.
-- CEP:ASSUMES: cmpEvalFormula as defined above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalFormulaNeg (a : Nat → Bool) (φ : CmpFormula) :
    cmpEvalFormula a (CmpFormula.neg φ) = !cmpEvalFormula a φ := rfl

-- CEP:WHAT: The conjunction evaluation law: a conjunction evaluates to the Boolean "and" of the two subformula values.
-- CEP:WHY: the conjunction semantics of plan.md section 4 is the pointwise Boolean "and"; the named law is stated so later clause and CNF manipulations of the campaign can consume it without unfolding the recursion.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; definitional reflexivity.
-- CEP:ASSUMES: cmpEvalFormula as defined above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalFormulaAnd (a : Nat → Bool) (φ ψ : CmpFormula) :
    cmpEvalFormula a (CmpFormula.and φ ψ) = (cmpEvalFormula a φ && cmpEvalFormula a ψ) := rfl

-- CEP:WHAT: The disjunction evaluation law: a disjunction evaluates to the Boolean "or" of the two subformula values.
-- CEP:WHY: the disjunction semantics of plan.md section 4 is the pointwise Boolean "or"; the named law is the one the satisfiability-preservation theorem below consumes.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; definitional reflexivity.
-- CEP:ASSUMES: cmpEvalFormula as defined above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalFormulaOr (a : Nat → Bool) (φ ψ : CmpFormula) :
    cmpEvalFormula a (CmpFormula.or φ ψ) = (cmpEvalFormula a φ || cmpEvalFormula a ψ) := rfl

-- CEP:WHAT: The constant evaluation law: a constant formula evaluates to its own Boolean value, independently of the assignment.
-- CEP:WHY: the constant boundary case of the semantics must ignore the assignment by definition; the constant unsatisfiability theorem below rewrites through the named law, and the constant satisfiability theorem closes definitionally.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; definitional reflexivity.
-- CEP:ASSUMES: cmpEvalFormula as defined above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalFormulaConst (a : Nat → Bool) (b : Bool) : cmpEvalFormula a (CmpFormula.const b) = b :=
  rfl

/- Section 3: the satisfiability laws. -/

-- CEP:WHAT: The definitional bridge: satisfiability is exactly the existence of an evaluating assignment.
-- CEP:WHY: plan.md section 4 states SAT membership as an existential, and the later SAT-language and NP-membership constructions consume the existential form directly; the definitional iff is stated once here so no later proof re-derives it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; definitional.
-- CEP:ASSUMES: cmpSat as defined above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpSatIff (φ : CmpFormula) :
    cmpSat φ ↔ ∃ a : Nat → Bool, cmpEvalFormula a φ = true := Iff.rfl

-- CEP:WHAT: The true constant is satisfiable.
-- CEP:WHY: the satisfiability predicate must witness a satisfiable formula without any hypothesis (the layer's own nonvacuity on closed terms), and the true constant is the minimal such witness.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: kernel evaluation of the closed constant formula is permitted; the witness assignment is arbitrary because the constant ignores it.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpSatConstTrue : cmpSat (CmpFormula.const true) := by
  unfold cmpSat
  exact ⟨fun _ => false, rfl⟩

-- CEP:WHAT: The false constant is unsatisfiable.
-- CEP:WHY: the unsatisfiable boundary case of plan.md section 7.5's two predicates; it checks that cmpUnsat is not vacuous and that a refutation runs through the evaluation law rather than through a weaker reformulation.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpEvalFormulaConst above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpUnsatConstFalse : cmpUnsat (CmpFormula.const false) := by
  unfold cmpUnsat cmpSat
  intro hsat
  obtain ⟨_, ha⟩ := hsat
  rw [cmpEvalFormulaConst] at ha
  cases ha

-- CEP:WHAT: A satisfiable disjunct satisfies the disjunction: satisfiability is preserved by extending a formula with a right disjunct.
-- CEP:WHY: later satisfiability constructions build formulas by disjunction, and the direction they all need is that the witness assignment of the left disjunct also satisfies the whole disjunction; that is exactly the Boolean "or" semantics fixed once here.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpEvalFormulaOr above and Bool.true_or of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpSatOrLeft (φ : CmpFormula) (ψ : CmpFormula) (h : cmpSat φ) :
    cmpSat (CmpFormula.or φ ψ) := by
  unfold cmpSat at h ⊢
  obtain ⟨a, ha⟩ := h
  refine ⟨a, ?_⟩
  rw [cmpEvalFormulaOr, ha]
  exact Bool.true_or _

-- CEP:WHAT: Evaluation of a conjunction is order-independent: "phi and psi" and "psi and phi" evaluate equal under every assignment.
-- CEP:WHY: Boolean "and" commutativity at the evaluator level is the semantic fact later conjunct reorderings of the campaign consume (none exist in this wave), stated for all assignments at once.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: cmpEvalFormulaAnd above and Bool.and_comm of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpSatAndComm (a : Nat → Bool) (φ ψ : CmpFormula) :
    cmpEvalFormula a (CmpFormula.and φ ψ) = cmpEvalFormula a (CmpFormula.and ψ φ) := by
  rw [cmpEvalFormulaAnd, cmpEvalFormulaAnd]
  exact Bool.and_comm (cmpEvalFormula a φ) (cmpEvalFormula a ψ)

/- Section 4: literals, clauses, CNF, and 3-CNF (plan.md sections 4 and 7.5). -/

-- CEP:WHAT: The literal syntax: a positive or a negative occurrence of one variable index.
-- CEP:WHY: plan.md section 7.5 requires CNF and 3-CNF, whose atoms are literals; the two-constructor inductive keeps the sign explicit in the syntax so the unambiguous-encoding requirement of plan.md section 4 extends to the clause level.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; an inductive type.
-- CEP:ASSUMES: the same natural-number variable indices as CmpFormula, so one assignment type serves both the formula and the clause layers.
-- CEP:COST: constant per literal.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
inductive CmpLit where
  | pos (i : Nat)
  | neg (i : Nat)

-- CEP:WHAT: The literal evaluation function: a positive literal reads the assignment's value at the index, a negative literal reads its negation.
-- CEP:WHY: clause evaluation must reduce to assignment lookups on single variables; fixing the literal semantics once keeps the clause and CNF evaluators pure folds over it.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a total structural recursion.
-- CEP:ASSUMES: assignments are total, as in the formula layer.
-- CEP:COST: constant per literal.
-- CEP:EVIDENCE: theorems cmpEvalLitPos and cmpEvalLitNeg.
-- CEP:SECURITY: no untrusted input.
def cmpEvalLit (a : Nat → Bool) : CmpLit → Bool
  | CmpLit.pos i => a i
  | CmpLit.neg i => !(a i)

-- CEP:WHAT: The positive-literal evaluation law: a positive literal evaluates to the assignment's value at the index.
-- CEP:WHY: the definitional equation lets later clause proofs rewrite through the literal evaluator without unfolding the match; one law per constructor, as in the formula layer.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; definitional reflexivity.
-- CEP:ASSUMES: cmpEvalLit as defined above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalLitPos (a : Nat → Bool) (i : Nat) : cmpEvalLit a (CmpLit.pos i) = a i := rfl

-- CEP:WHAT: The negative-literal evaluation law: a negative literal evaluates to the negation of the assignment's value at the index.
-- CEP:WHY: the definitional equation is the sign-carrying counterpart of the positive law; the pair makes both literal cases rewritable without unfolding the evaluator.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; definitional reflexivity.
-- CEP:ASSUMES: cmpEvalLit as defined above.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalLitNeg (a : Nat → Bool) (i : Nat) : cmpEvalLit a (CmpLit.neg i) = !a i := rfl

-- CEP:WHAT: The clause type: a finite list of literals, the CNF's unit of composition.
-- CEP:WHY: plan.md section 7.5 requires CNF and 3-CNF; the clause-as-list form makes the 3-CNF width predicate of plan.md section 4 a list-length check and reuses the core list machinery for evaluation and membership.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a type abbreviation.
-- CEP:ASSUMES: List of Lean 4 core; under the evaluator below the empty clause evaluates to false (the disjunction with no disjuncts, the standard convention).
-- CEP:COST: constant.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
abbrev CmpClause := List CmpLit

-- CEP:WHAT: The CNF type: a finite list of clauses, the conjunctive composition of clauses.
-- CEP:WHY: plan.md section 7.5 requires the conjunctive normal form as a list of clauses; the list-of-lists form is the unambiguous representation that the 3-CNF predicate and the later SAT-language encoding index.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a type abbreviation.
-- CEP:ASSUMES: List of Lean 4 core; under the evaluator below the empty CNF evaluates to true (the conjunction with no conjuncts, the standard convention).
-- CEP:COST: constant.
-- CEP:EVIDENCE: lake build PrnCore in CI.
-- CEP:SECURITY: no untrusted input.
abbrev CmpCnf := List CmpClause

-- CEP:WHAT: The clause evaluation function: the standard clause semantics, true exactly when some literal of the clause is true under the assignment (a disjunction of literals).
-- CEP:WHY: plan.md section 4's CNF and 3-CNF are the standard fragments on which the later SAT membership and Cook-Levin milestones live, so the clause semantics must be the standard disjunction of literals (the empty clause false); the List.any fold over the literal evaluator is that semantics, and stating it as the core fold reuses the core any-iff lemma for the membership-level law below.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a total function.
-- CEP:ASSUMES: List.any of Lean 4 core; the empty clause evaluates to false.
-- CEP:COST: linear in the clause width.
-- CEP:EVIDENCE: theorem cmpEvalClauseAnyIff.
-- CEP:SECURITY: no untrusted input.
def cmpEvalClause (a : Nat → Bool) (c : CmpClause) : Bool := c.any (fun l => cmpEvalLit a l)

-- CEP:WHAT: The CNF evaluation function: true exactly when every clause of the CNF is true under the assignment.
-- CEP:WHY: the campaign layer's CNF evaluation law is the List.all fold over the clause evaluator, composing with the clause level through the same core machinery; the exact body is the one the membership-level law below and the later SAT-language definitions consume.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a total function.
-- CEP:ASSUMES: List.all of Lean 4 core.
-- CEP:COST: linear in the total literal count.
-- CEP:EVIDENCE: theorem cmpEvalCnfAllIff.
-- CEP:SECURITY: no untrusted input.
def cmpEvalCnf (a : Nat → Bool) (F : CmpCnf) : Bool := F.all (fun c => cmpEvalClause a c)

-- CEP:WHAT: The clause any-iff law: a clause evaluates to true exactly when one of its literals evaluates to true.
-- CEP:WHY: plan.md section 4's membership condition must compose across the syntax layers, and the membership-level form of the List.any body is the form the later CNF and SAT-language proofs rewrite into; the core List.any lemma carries the whole proof.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.any_eq_true of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalClauseAnyIff (a : Nat → Bool) (c : CmpClause) :
    cmpEvalClause a c = true ↔ ∃ l ∈ c, cmpEvalLit a l = true := by
  simp only [cmpEvalClause, List.any_eq_true]

-- CEP:WHAT: The CNF all-iff law: a CNF evaluates to true exactly when every one of its clauses evaluates to true.
-- CEP:WHY: the CNF-level counterpart of the clause law, and the form the later SAT-language membership and the concrete 3-CNF witness rewrite into; the same core List.all lemma carries the proof, so both levels rest on one core fact.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: List.all_eq_true of Lean 4 core.
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input.
theorem cmpEvalCnfAllIff (a : Nat → Bool) (F : CmpCnf) :
    cmpEvalCnf a F = true ↔ ∀ c ∈ F, cmpEvalClause a c = true := by
  simp only [cmpEvalCnf, List.all_eq_true]

-- CEP:WHAT: The 3-CNF clause width: three literals, the fixed definitional constant of the campaign's canonical 3-CNF fragment.
-- CEP:WHY: plan.md section 4 fixes 3-CNF as the uniform-width form of CNF; naming the width states the fragment's defining constant once (the Lean analog of the sanctioned constant assignment of standard.md chapter 11.3) so the width predicate below and every later 3SAT definition cite the named constant instead of a magic literal.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; fixed data.
-- CEP:ASSUMES: plan.md section 4's three-literal clause convention.
-- CEP:COST: constant.
-- CEP:EVIDENCE: def cmpIs3CnfClause below.
-- CEP:SECURITY: no untrusted input.
def cmpCnfClauseWidth3 : Nat :=
  3

-- CEP:WHAT: The 3-CNF clause-width predicate: the clause has exactly the declared 3-CNF clause width of literals.
-- CEP:WHY: plan.md section 4 fixes 3-CNF as the bounded-clause-width fragment of CNF; the width predicate is the list-length check, the unambiguous size notion that every later 3SAT definition and reduction inherits.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: the width is the literal count of the clause.
-- CEP:COST: constant to state; linear in the clause width to check.
-- CEP:EVIDENCE: theorem cmpThreeCnfConcreteSat.
-- CEP:SECURITY: no untrusted input.
def cmpIs3CnfClause (c : CmpClause) : Prop := c.length = cmpCnfClauseWidth3

-- CEP:WHAT: The 3-CNF predicate: every clause of the CNF has exactly three literals.
-- CEP:WHY: plan.md section 4's 3-CNF fragment is the uniform-width form; stating the CNF-level predicate as the bounded universal over clauses keeps fragment membership checkable clause by clause and composable across clause lists.
-- CEP:STATUS: complete
-- CEP:FAILURE: none; a predicate.
-- CEP:ASSUMES: cmpIs3CnfClause above.
-- CEP:COST: constant to state; linear in the clause count to check.
-- CEP:EVIDENCE: theorem cmpThreeCnfConcreteSat.
-- CEP:SECURITY: no untrusted input.
def cmpIs3Cnf (F : CmpCnf) : Prop := ∀ c ∈ F, cmpIs3CnfClause c

-- CEP:WHAT: The concrete satisfiable 3-CNF witness: the single-clause CNF over the literals (positive zero, negative one, positive two), satisfied by the assignment setting variables zero and two true and all other variables false.
-- CEP:WHY: the width predicate and both evaluation levels are exercised end to end on closed terms, the house-style evidence pattern; the witness keeps the module nonvacuous before the language-level SAT definitions of the later waves arrive.
-- CEP:STATUS: complete
-- CEP:FAILURE: none.
-- CEP:ASSUMES: kernel decide on the closed CNF evaluation is permitted; the clause is the single three-literal clause over variables zero, one, and two, and the assignment is the concrete witness that satisfies it (variables zero and two true, variable one false).
-- CEP:COST: compile-time only.
-- CEP:EVIDENCE: lake env lean on this module in CI.
-- CEP:SECURITY: no untrusted input; the witness is fully concrete.
theorem cmpThreeCnfConcreteSat :
    ∃ F : CmpCnf, cmpIs3Cnf F ∧ ∃ a : Nat → Bool, cmpEvalCnf a F = true := by
  refine ⟨[[CmpLit.pos 0, CmpLit.neg 1, CmpLit.pos 2]], ?_, fun i => decide (i = 0 ∨ i = 2), ?_⟩
  · unfold cmpIs3Cnf
    intro c hc
    rw [List.mem_singleton.mp hc]
    rfl
  · decide
