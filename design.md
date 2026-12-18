# PRN: Full Technical Design Specification

**Probabilistic Reasoning Network**  
**Version 0.12 · Integrated Research Architecture**

**Core technologies:** Python, JAX, Lean 4, Mathlib  
**Architecture:** Hybrid probabilistic reasoning with symbolic, numerical, and formally verified mathematical reasoning  
**Primary objective:** Build a general-purpose reasoning system that produces accurate probabilistic and mathematical results while explicitly representing uncertainty, computational cost, and the strength of its guarantees.

## Revision history

**0.13 (2026-12-19).** Campaign wave 5 revision (the input conformance finding and the marked placement repair). Two additions, both in the campaign Lean repository and both recorded in section 85.3's Lean theorem targets: first, the finding module `Degeneracy.lean` (the right extension relation with its preservation and transport laws, the four class level closure theorems that kernel check the wave 4 record's honest bound for all four carried classes, the empty word verifier witness with its verdict laws, the raw non membership through the definitional equality of the two initial tapes and the fuel monotonicity, and the corollary `cmpVerifierImpliesENPRefuted` that closes the recorded verifier-to-machine obligation's forward direction in the negative, zero unproven obligations) — the finding that forced the repair: the raw input placement cannot delimit the input, so the recorded verifier-to-machine construction (which must write the pair encoding of the input) is unexecutable and its obligation refuted; second, the repair module `Marked.lean` (the self delimiting marked form `cmpMark` with its length, block, and round trip laws, the marked initial configurations reusing the placement function unchanged, the marked classes `cmpInMP` and `cmpInMNP` (the campaign's live classes from plan revision 1.3 on) with the live questions `cmpMPEqualsNP` and `cmpMPDiffersNP`, the marked P subset NP inclusion through the wave 4 bridge, and the repair demonstration `cmpEmptyWordRepairWitness` (the empty word language decided at constant marked fuel over the same language the refutation denies over the raw classes), zero unproven obligations). plan.md revision 1.3 section 3.8 (mirrored byte-identical here) records the finding, the refutation, the closure theorems, the repair, and the restated verifier equivalence obligation (both directions between the pinned `cmpHasEVerifier` and `cmpInMNP`). No existing section's normative content is weakened; the raw classes keep their pinned theorems and closure facts, and the marked classes range over the campaign's original input space.

**0.12 (2026-12-18).** Campaign wave 4 revision (the model conformance repair and the verifier semantics opened). Three additions: first, the explicit-control machine layer `Explicit.lean` in the campaign Lean repository (the table-based machine records with the first-match lookups and the missing-entry halt, the wrappers into the committed records, the explicit classes cmpInEP and cmpInENP with the campaign questions cmpEPEqualsNP and cmpEPDiffersNP, the embedding subset laws into the function-record classes, and the explicit P subset NP inclusion, zero unproven obligations) recorded in section 85.3's Lean theorem targets — the repair the wave 4 finding forced: the committed records' arbitrary-function transition reading leaves the fuel unable to measure computational work (a machine may fold every read bit into its unbounded state control and run unbounded computation on the accumulated prefix inside one transition at no cost in fuel, and the corrected length-prefixed demonstration recorded in plan.md revision 1.2 section 3.7 witnesses a linear time membership that no honest transition accounting could support), so the campaign question over those records could not carry the intended question, and plan.md revision 1.2 section 3.7 (mirrored byte-identical here) records the finding, the review round's refutation of the first sketch, the corrected demonstration, and the repair; second, the verifier semantics module `Verifier.lean` there (the acceptance predicate, the verifier class with the disclosed soundness strengthening, the unbounded-witness law, the rejection law, and the constant weakening law, zero unproven obligations) recorded in section 85.3; third, the explicit twin of the owner's deliverable requirement `cmpEqualityESolutionRequirement` in the amended `Requirement.lean` there (the binding form of the outcome 1 requirement from plan revision 1.2 on) recorded in section 85.4's requirements. No existing section's normative content is weakened; the wave 1 through 3 results keep their statements over the function-record classes, which the explicit classes embed into by the kernel checked subset laws.

**0.11 (2026-12-18).** Campaign wave 3 revision (the brute force model, the owner's directive). Two additions: first, the brute force model module `BruteForce.lean` in the campaign Lean repository (the exhaustive search SAT decider with its total correctness laws, the evaluation count work measure, the two requirement witness families, and the verdict theorems that kernel check the model's failure of the owner's O(N^2) worst case bound in both the variable count and the formula size readings, zero unproven obligations), recorded in section 85.3's Lean theorem targets; second, the brute force model engine `scripts/run_brute_force_model.py` in this repository (the pure Python mirror of the module, the independent reference cross checks, and the measured artifact `docs/weights/brute_force_model.json` with the exact family prediction rows and the honesty disclosures), recorded in section 85.4's implementation requirements. No existing section's normative content is weakened; the verdict theorems add the campaign's first kernel checked algorithm characterization (the SAT layer's algorithm groundwork, judged against the owner's wave 2 requirement) and change no acceptance rule.

**0.10 (2026-12-18).** Campaign wave 2 revision (the owner directives). Two changes recorded from the campaign owner's wave 2 directives and wired through plan.md revision 1.1 and GOAL-001 revision 1.1 of the campaign repository: first, the campaign's Complexity tree (the ten wave 1 modules, zero unproven obligations) relocates from this repository's `formal/PrnCore/Complexity/` to the campaign Lean repository byte-identical (the sha256 match of every module against revision 091cb51 is the wave's evidence), so the Lean proof of the campaign question lives in the campaign Lean repository while this repository keeps the campaign record, the training, and the weights; second, the equality branch deliverable requirement is fixed (a best case of O(1) and a worst case of O(N^2)) and formalized in the campaign Lean repository as `cmpEqualitySolutionRequirement` (`Requirement.lean`, with the P implication law, the constant weakening law, and the member family law, zero unproven obligations). The wave also runs the campaign training continuation (the goal-mode corpus, about one hour of time-boxed training from the wave 1 goal weights, checkpointed, the artifact and progress persisted under `docs/weights/`). No existing section's normative content is weakened; the relocation moves audited bytes, and the requirement sharpens the outcome 1 deliverable without touching the acceptance standard or the impartiality principle.

**0.9 (2026-12-18).** P versus NP campaign revision. Adds Part XXI: the campaign subsystem of the P versus NP research campaign. The additions are fourfold: the research goal of GOAL-001 in the campaign repository (distinct from the Part XX capability goal); the campaign record and ledger of docs/campaign.md; the wave discipline; and the Complexity tree of the formal project (the foundation and complexity layers of plan.md sections 7.1 and 7.2, the syntax and semantics half of the SAT layer of section 7.5, and the pair encoding of sections 3.3 and 7.3, with the P subset NP inclusion). No existing section's normative content is weakened; the campaign adds the formal tree and the record, it changes no Part I through XX module.

**0.8 (2026-12-18).** Third goal-directed cycle revision. Adds section 84.8 (the third goal-directed improvement cycle under the declared campaign goal: the incremental cell reuse of the closed correction loop, the exact-equality numerical contract, and the goal advance through the time component), the append and replace weight identities of `formal/PrnCore/Diagnostics/CorrectionReuse.lean` into section 83's Lean theorem targets, and the third cycle's experiment `experiments/exp05_self_improvement_reuse.py`. No existing section's normative content is weakened; the reuse is exact, not approximate.

**0.7 (2026-12-18).** Goal-directed revision. Adds the declared campaign goal of Part XX (PRN-SI-GOAL-002, maximum speed and thinking accuracy) with the goal-advance predicate, the goal mode of the acceptance controller's improvement gate, the goal-directed hypothesis schema, the second improvement cycle, and the Lean goal theorem base (`formal/PrnCore/SI/Goal.lean`). No existing section's normative content is weakened; the goal mode only strengthens the improvement check.

**0.6 (2026-12-17).** Self-improvement revision. Adds Part XX: the autonomous self-improvement subsystem (PRN-SI) specified by PRN-SI-001, with the acceptance controller, the isolated agent directory, the learned hypothesis model, and its Lean theorem base. No existing section's normative content changed; section 61's decision table gains the corresponding rows.

**0.5 (2026-12-17).** Architecture-upgrade revision. Adds Part XIX: the AlphaGeometry2 competitive positioning and the seven new mathematical subsystems (GEO, ACS, ICR, MIU, CPS, SMF, and the six-engine specialization layer). No existing section's normative content changed; section 61's decision table gains the corresponding rows.

**0.4 (2026-12-17).** Extension revision. Adds Part XVIII: the six closed-loop capability subsystems (Diagnostics, Robustness, Causal, Decision, SBI, Certificates). No existing section's normative content changed; section 61's decision table gains six rows.

**0.3.** Integrated research architecture as implemented through v0.5 of the reference implementation.

---

# Part I. Project definition

## 1. Purpose

PRN is a hybrid reasoning architecture intended to solve problems involving:

- Probabilistic inference.
- Mathematical reasoning.
- Uncertainty estimation.
- Structured dependency reasoning.
- Numerical computation.
- Symbolic manipulation.
- Formal mathematical verification.
- Mathematical discovery.
- Adaptive allocation of computational resources.

PRN is not intended to be one enormous neural network that attempts to learn every mathematical operation and reasoning procedure from examples.

Instead, it combines several specialized computational systems behind a common reasoning architecture.

The central design principle is:

> Use learned systems to propose and recognize. Use mathematical systems to calculate and manipulate. Use probabilistic systems to estimate uncertainty. Use formal systems to verify claims.

This separation is essential. A neural network producing a convincing answer does not establish that the answer is mathematically correct. A symbolic transformation does not automatically establish that its assumptions are satisfied. A numerical approximation does not become exact merely because it has many decimal places.

PRN must preserve those distinctions throughout its implementation.

## 2. Research goals

The architecture should aim to achieve:

1. High posterior accuracy on probabilistic inference problems.
2. Strong mathematical problem-solving capabilities.
3. Reliable uncertainty estimation.
4. Correct handling of assumptions, constraints, and mathematical domains.
5. Efficient inference under limited computational resources.
6. Scalability from small computers to large distributed systems.
7. Verifiable mathematical operations wherever practical.
8. Strong generalization to previously unseen problem structures.
9. Reproducible experimental results.
10. Measurable improvements over established probabilistic and mathematical reasoning systems.

There is no single metric that establishes whether PRN is the best system. We will evaluate reasoning accuracy, mathematical correctness, calibration, efficiency, reliability, and generalization separately.

## 3. The architectural separation

PRN consists of seven major subsystems.

| Subsystem | Responsibility |
|---|---|
| Probabilistic core | Represents probability distributions and dependencies |
| Inference engine | Computes posterior distributions and probabilistic queries |
| Learning system | Learns factors, parameters, and inference approximations |
| Mathematical reasoning | Solves mathematical problems and manipulates expressions |
| Formal verification | Checks mathematical proofs and certified transformations |
| Mathematical discovery | Generates conjectures and candidate mathematical relationships |
| Computation controller | Allocates computational resources and selects methods |

These systems communicate through explicit interfaces.

No subsystem should silently replace another subsystem's responsibility.

For example, mathematical reasoning can determine that a constraint is logically valid, but the probabilistic core remains responsible for incorporating that constraint into a probability model.

Likewise, the neural network can propose a mathematical identity, but the formal verification system determines whether a proof establishes it.

---

# Part II. Formal system architecture

## 4. Complete system definition

Define PRN as:

\[
\mathcal P =
(
\mathcal G,
\mathcal X,
\mathcal Z,
\Theta,
\mathcal E,
\mathcal Q,
\mathcal I,
\mathcal C,
\mathcal M,
\mathcal V,
\mathcal D
)
\]

Where:

| Symbol | Component |
|---|---|
| \(\mathcal G\) | Factor graph representation |
| \(\mathcal X\) | Observation space |
| \(\mathcal Z\) | Latent variable space |
| \(\Theta\) | Bayesian neural parameters |
| \(\mathcal E\) | Energy and potential functions |
| \(\mathcal Q\) | Approximate posterior families |
| \(\mathcal I\) | Inference algorithms |
| \(\mathcal C\) | Computation controller |
| \(\mathcal M\) | Mathematical reasoning engine |
| \(\mathcal V\) | Formal verification system |
| \(\mathcal D\) | Mathematical discovery system |

PRN receives a problem, observations, a model or model specification, and a computational budget.

It produces a result accompanied by diagnostics.

A general result should contain:

- The calculated or inferred answer.
- The method used.
- The relevant assumptions.
- The mathematical representation.
- The approximation method, if any.
- Numerical error information, when available.
- Probabilistic uncertainty, when applicable.
- Formal verification status, when applicable.
- Computational cost.
- Any unresolved conditions.

The system should never represent missing verification as successful verification.

## 5. Factor graph representation

The canonical probabilistic representation remains a factor graph:

\[
G=(V,F,E)
\]

Where:

- \(V\) is the set of variable nodes.
- \(F\) is the set of factor nodes.
- \(E\) is the set of graph edges.

Each factor has a scope:

\[
S_k\subseteq V
\]

Graph adjacency must satisfy:

\[
(v_i,f_k)\in E
\iff
v_i\in S_k
\]

Every variable has a corresponding domain:

\[
z_i\in\mathcal D_i
\]

The full state space is:

\[
\mathcal Z=\prod_{i=1}^{n}\mathcal D_i
\]

A factor graph represents probabilistic factorization. It must not automatically be interpreted as a causal graph.

Causal reasoning requires additional semantics for interventions, structural equations, and causal identification.

## 6. Factor types

PRN supports four primary factor types.

| Factor | Responsibility |
|---|---|
| Analytic | Represents known mathematical or probabilistic relationships |
| Neural | Learns nonlinear relationships |
| Constraint | Restricts valid states |
| Hybrid | Combines an analytic relationship with a learned correction |

For consistency, the implementation should distinguish a factor's nonnegative potential from its energy.

Define:

\[
\psi_k(z_{S_k},x_{S_k};\theta_k)\geq 0
\]

The corresponding energy is:

\[
E_k=-\log\psi_k
\]

with:

\[
-\log 0=+\infty
\]

The total energy becomes:

\[
E_\theta(z,x,G)
=
\sum_{k=1}^{m}E_{k,\theta_k}(z_{S_k},x_{S_k})
\]

Equivalently, the unnormalized density is:

\[
\widetilde p_\theta(z\mid x,G)
=
\prod_{k=1}^{m}\psi_{k,\theta_k}(z_{S_k},x_{S_k})
\]

The normalizing constant is:

\[
Z_\theta(x,G)
=
\int_{\mathcal Z}
\widetilde p_\theta(z\mid x,G)\,d\mu(z)
\]

The normalized distribution is:

\[
p_\theta(z\mid x,G)
=
\frac{
\widetilde p_\theta(z\mid x,G)
}{
Z_\theta(x,G)
}
\]

The model is valid only if:

\[
0<Z_\theta(x,G)<\infty
\]

Here, \(\mu\) is the declared reference measure over the state space. Discrete variables use counting measures; continuous variables require an appropriate reference measure. Mixed models must make this distinction explicit.

This requirement is fundamental. Arbitrary neural energy functions do not automatically define normalizable probability distributions.

### 6.1 Hybrid factors

A hybrid factor has the form:

\[
E_k =
E_{k,\mathrm{analytic}}
+
\lambda_k E_{k,\mathrm{neural}}
\]

The analytic component represents known structure.

The neural component learns residual relationships.

The coefficient \(\lambda_k\) controls the learned contribution.

Where necessary, neural energies should have constraints or regularization that ensure valid behavior.

For certain continuous models, a sufficient normalizability condition may be:

\[
E_\theta(z)\geq a\|z\|^2-b
\]

for \(a>0\) and finite \(b\).

This is a sufficient condition in suitable finite-dimensional settings, not a universal requirement for every possible distribution.

## 7. Bayesian parameter architecture

PRN must represent epistemic uncertainty in its learned parameters.

Let:

\[
p(\theta)
\]

be the parameter prior.

After observing data \(D\):

\[
p(\theta\mid D)
\propto
p(D\mid\theta)p(\theta)
\]

The predictive distribution integrates over parameter uncertainty:

\[
p(z\mid x,D)
=
\int
p_\theta(z\mid x)
p(\theta\mid D)\,d\theta
\]

PRN approximates this using:

\[
q(z\mid x,D)
=
\int
q_\psi(z\mid x,\theta)
q_\phi(\theta)\,d\theta
\]

Initial parameter posterior families:

1. Deterministic parameters.
2. Mean-field Bayesian parameters.
3. Structured Bayesian parameters, including low-rank covariance and more expressive posterior families.

The initial Bayesian approximation is:

\[
q_\phi(\theta)
=
\prod_j
\mathcal N(\theta_j;\mu_j,\sigma_j^2)
\]

with:

\[
\sigma_j=\operatorname{softplus}(\rho_j)+\epsilon
\]

Mean-field approximation should be selective rather than automatically applied to every parameter.

PRN must separately evaluate whether a more expressive posterior justifies its computational cost.

---

# Part III. Probabilistic inference

## 8. Inference operator interface

The probabilistic model and the inference algorithm must remain separate.

Define:

\[
\mathcal A:
(\mathcal M,x,B,s)
\rightarrow
(q,d)
\]

Where:

- \(\mathcal M\) is the probabilistic model.
- \(x\) is the observation.
- \(B\) is the computational budget.
- \(s\) is the initial inference state.
- \(q\) is the resulting posterior approximation.
- \(d\) is the diagnostic information.

Every inference algorithm must implement a common interface.

### 8.1 Supported operators

| Category | Algorithm | Purpose |
|---|---|---|
| Exact | Variable elimination | Exact inference on tractable discrete models |
| Exact | Sum-product | Trees and suitable junction trees |
| Approximate | Loopy belief propagation | Cyclic factor graphs |
| Approximate | Mean-field VI | Efficient posterior approximation |
| Approximate | Structured VI | More expressive posterior approximation |
| Approximate | Amortized inference | Repeated fast inference |
| Sampling | Importance sampling | Posterior estimation |
| Sampling | SMC | Sequential inference |
| Sampling | HMC/NUTS | Continuous posterior sampling |

PRN should support hybrid inference plans.

For example, a graph might contain a tractable subgraph that can be solved exactly and a remaining component that requires approximate inference.

However, independently solving arbitrary graph partitions and combining their answers is not generally valid.

A hybrid plan must preserve dependencies across partitions. The interfaces between components must represent the required separator distributions or equivalent conditional information.

The system must record approximation introduced at every boundary.

## 9. Message representation

Represent a message as:

\[
m=(\tau,\eta,\omega)
\]

Where:

- \(\tau\) identifies the distribution family.
- \(\eta\) contains the family parameters.
- \(\omega\) contains optional auxiliary information.

Initially supported families:

- Categorical.
- Bernoulli.
- Diagonal Gaussian.
- Low-rank multivariate Gaussian.
- Gaussian mixture.
- Normalizing flow.
- Unnormalized log-potential representation.

The message operator must define family-specific multiplication, integration, normalization, and projection.

When an exact update cannot be represented in the selected family:

\[
\Pi_{\mathcal Q}(p)
=
\arg\min_{q\in\mathcal Q}
D(p\parallel q)
\]

The divergence direction must be specified by the operator.

It must never be silently changed.

Diagnostics must distinguish:

1. Exact message updates.
2. Approximation due to projection.
3. Numerical error in the update.
4. Uncertainty in the underlying model.

## 10. Probabilistic outputs

The probabilistic core should expose:

- Marginal probabilities.
- Conditional probabilities.
- Joint probabilities.
- Predictive distributions.
- Posterior expectations.
- Credible intervals.
- Posterior parameter distributions.
- Epistemic uncertainty.
- Aleatoric uncertainty, when identifiable.
- Approximate evidence.
- Model comparison information.

These outputs must retain their semantics.

For example, a credible interval is not automatically a frequentist confidence interval.

Likewise, numerical uncertainty in an inference calculation is not the same thing as posterior uncertainty.

---

# Part IV. Mathematical reasoning subsystem

## 11. Mathematical reasoning overview

Mathematical reasoning is a first-class PRN subsystem.

It must not be reduced to a neural model that predicts mathematical answers.

The mathematical subsystem consists of five cooperating engines:

| Engine | Responsibility |
|---|---|
| Symbolic engine | Exact expression manipulation and algebraic reasoning |
| Numerical engine | Numerical calculations and approximation |
| Formal reasoning engine | Proof construction and theorem verification |
| Learned reasoning engine | Problem interpretation, strategy proposals, and candidate generation |
| Mathematical discovery engine | Conjecture generation and investigation |

The learned reasoning engine coordinates and proposes. The other engines provide their respective computational capabilities.

The system must identify whether a returned result is:

- Exactly derived.
- Numerically approximated.
- Formally proven.
- Empirically supported.
- Conjectured.
- Unresolved.

These are distinct result categories.

## 12. Mathematical problem representation

Mathematical problems should be converted into a structured representation before execution.

Define:

\[
\mathcal R =
(
A,
C,
H,
G,
T,
U,
B
)
\]

Where:

- \(A\): mathematical expression or problem AST.
- \(C\): variable and type context.
- \(H\): assumptions and hypotheses.
- \(G\): mathematical goal.
- \(T\): mathematical domains and type information.
- \(U\): units and dimensional information.
- \(B\): computational budget.

Every mathematical problem should have an explicit domain.

For example:

\[
\sqrt{x^2}=x
\]

is not universally valid over the real numbers.

The correct identity is:

\[
\sqrt{x^2}=|x|
\]

The equality:

\[
\sqrt{x^2}=x
\]

requires:

\[
x\geq0
\]

PRN must preserve these conditions during every transformation.

## 13. Mathematical expression representation

Use a typed abstract syntax tree or equivalent expression DAG.

The internal representation should support:

- Integers.
- Rational numbers.
- Real expressions.
- Complex expressions.
- Algebraic numbers.
- Variables.
- Constants.
- Addition.
- Subtraction.
- Multiplication.
- Division.
- Exponentiation.
- Roots.
- Logarithms.
- Trigonometric functions.
- Equations.
- Inequalities.
- Sets.
- Sequences.
- Matrices.
- Vectors.
- Tensors.
- Functions.
- Limits.
- Derivatives.
- Integrals.
- Summations.
- Products.
- Relations.
- Quantifiers.
- Differential equations.

The representation must preserve type information and domain restrictions.

For example, logarithms over the real numbers require positive arguments:

\[
\log(x),\qquad x>0
\]

Division must preserve nonzero denominator requirements.

Expressions involving complex values must preserve branch and domain semantics for functions such as logarithms and roots.

### 13.1 Exact arithmetic

The symbolic engine should use exact representations wherever practical.

Examples:

\[
\frac{1}{3}+\frac{1}{6}=\frac{1}{2}
\]

This should be computed exactly, not through floating-point approximations.

Supported exact representations should eventually include:

- Arbitrary-precision integers.
- Rational numbers.
- Algebraic numbers.
- Exact polynomial representations.
- Exact matrices over supported coefficient fields.
- Symbolic constants with declared semantics.

Floating-point arithmetic must not silently replace exact arithmetic.

### 13.2 Expression normalization

PRN should provide canonical or normalized representations where mathematically appropriate.

This includes:

- Constant folding.
- Rational simplification.
- Polynomial normalization.
- Common subexpression elimination.
- Associative and commutative normalization.
- Simplification under explicit assumptions.
- Expression equivalence checking.

However, normalization must preserve mathematical semantics.

The system must distinguish syntactic equality from semantic equality.

Two expressions may be mathematically equivalent without having identical syntax.

## 14. Symbolic reasoning engine

The symbolic engine performs exact mathematical transformations.

Initial capabilities:

**Algebra**
- Polynomial expansion.
- Factorization.
- Rational expression simplification.
- Equation manipulation.
- Inequality manipulation.
- Substitution.
- Polynomial root analysis.

**Linear algebra**
- Matrix multiplication.
- Matrix decomposition.
- Determinants.
- Matrix inverses under valid conditions.
- Rank.
- Eigenvalue calculations.
- Linear systems.
- Null spaces.
- Vector spaces.

**Calculus**
- Differentiation.
- Symbolic integration.
- Limits.
- Series expansions.
- Chain rule.
- Product rule.
- Integration transformations.

**Discrete mathematics**
- Combinatorics.
- Recurrences.
- Graph properties.
- Induction-related transformations.
- Number-theoretic identities.

**Advanced mathematics**
- Tensor algebra.
- Differential equations.
- Optimization.
- Probability identities.
- Functional expressions.
- Selected measure-theoretic operations.

Every transformation must report its preconditions.

For example:

\[
\frac{x^2-1}{x-1}=x+1
\]

requires:

\[
x\neq1
\]

The transformation is valid on its declared domain, not necessarily on every input.

## 15. Numerical reasoning engine

The numerical engine handles calculations that cannot practically or conveniently be completed symbolically.

Its responsibilities include:

- Numerical linear algebra.
- Optimization.
- Numerical integration.
- Numerical differentiation.
- Root finding.
- Differential equation solving.
- Numerical probability calculations.
- Statistical calculations.
- Numerical matrix decomposition.
- Numerical approximation of symbolic expressions.

Numerical algorithms must expose:

- Working precision.
- Stopping criteria.
- Residuals.
- Conditioning estimates where available.
- Stability diagnostics.
- Approximation error estimates where available.
- Convergence status.
- Resource consumption.

### 15.1 Precision management

PRN should support:

1. Standard floating-point arithmetic.
2. Higher-precision floating-point arithmetic.
3. Arbitrary-precision arithmetic through appropriate backends.
4. Exact arithmetic.
5. Interval arithmetic.

The numerical engine should increase precision when diagnostic evidence indicates that the current precision is insufficient.

However, increasing precision does not automatically solve ill-conditioning.

The system must distinguish numerical instability from mathematical sensitivity.

### 15.2 Interval arithmetic

Interval arithmetic should be used when rigorous numerical bounds are needed.

For an interval:

\[
x\in[a,b]
\]

the result of an operation should enclose every possible result consistent with the input intervals, subject to the arithmetic implementation's correctness.

For example:

\[
x\in[1.99,2.01]
\]

does not mean that \(x=2\).

The numerical subsystem must preserve that distinction.

Where rigorous interval bounds are unavailable, the result must be labeled as an estimate rather than a certificate.

## 16. Mathematical strategy selection

PRN should not always use the same mathematical method.

Define a mathematical strategy controller:

\[
\pi_{\mathcal M}:
(\mathcal R,d,B)
\rightarrow
a
\]

Where:

- \(\mathcal R\) is the structured problem.
- \(d\) is available diagnostic information.
- \(B\) is the remaining budget.
- \(a\) is the selected reasoning action.

Possible actions include:

- Apply symbolic simplification.
- Solve numerically.
- Generate an exact algebraic solution.
- Attempt a formal proof.
- Construct a counterexample.
- Increase precision.
- Change mathematical representation.
- Use an independent solver.
- Decompose the problem.
- Request or infer additional assumptions.
- Return an unresolved result.

The strategy controller initially uses deterministic rules and measurable estimates.

A learned strategy controller can be introduced later, provided it is evaluated against a deterministic baseline.

The mathematical controller must not be allowed to alter the meaning of the mathematical problem merely to obtain an easier result.

## 17. Learned mathematical reasoning

The learned reasoning component provides capabilities that are difficult to implement entirely through symbolic rules.

It may perform:

- Mathematical problem classification.
- Conversion of natural-language questions into structured expressions.
- Selection of candidate solution methods.
- Generation of intermediate lemmas.
- Proposed algebraic transformations.
- Proposed proof steps.
- Identification of useful substitutions.
- Recognition of mathematical patterns.
- Candidate counterexample generation.
- Decomposition of complex problems into subproblems.

Its outputs are proposals, not automatically trusted results.

A neural model suggesting a transformation must not cause the symbolic engine to accept that transformation without checking the relevant conditions.

A neural model suggesting a proof must not cause the formal verification system to accept it without kernel verification.

### 17.1 Independent proposal and verification

The architecture should permit multiple independent solvers to propose solutions.

For example:

1. A learned reasoning model proposes a solution.
2. A symbolic solver independently attempts the problem.
3. A numerical solver tests the result when appropriate.
4. The formal reasoning engine attempts a proof.
5. PRN compares the results and records agreement or disagreement.

Agreement between independent solvers is useful evidence, but it is not equivalent to a formal proof.

The system must preserve the difference.

---

# Part V. Formal mathematical verification

## 18. Lean 4 and Mathlib

Lean 4 with Mathlib remains the primary formal verification backend.

Its purpose is to establish mathematical statements from declared definitions and assumptions.

Formal verification must have a strict trust boundary:

> A mathematical claim is formally verified only when the proof is accepted by the trusted proof-checking kernel.

The neural network may generate proof candidates, but it cannot determine whether a proof is valid.

The symbolic system may simplify an expression, but it cannot independently certify a theorem merely by returning a result.

## 19. Proof representation

Every formal mathematical claim should contain:

- A formal proposition.
- A declared mathematical context.
- Explicit assumptions.
- A proof term or proof construction.
- A kernel verification result.

Verification status must be one of:

| Status | Meaning |
|---|---|
| Proven | A valid proof has been accepted |
| Disproven | A valid counterexample or refutation has been established |
| Unknown | Neither proof nor disproof has been established |
| Unsupported | The required formalization is unavailable |

The system must never convert `Unknown` into `Proven` based on model confidence.

## 20. Proof assistance

The learned reasoning engine should assist formal reasoning by:

- Searching for relevant lemmas.
- Proposing intermediate propositions.
- Suggesting proof tactics.
- Generating Lean proof candidates.
- Decomposing larger theorems.
- Finding applicable Mathlib definitions.
- Suggesting alternative proof strategies.

A candidate proof is passed to Lean.

Only successful kernel verification changes its status to `Proven`.

## 21. Formalization targets

The initial formalization should cover:

**Mathematical expressions**
- Expression typing.
- Valid substitution.
- Expression evaluation.
- Domain conditions.

**Symbolic transformations**
- Soundness of rewrite rules.
- Equality preservation.
- Assumption preservation.
- Preconditions for transformations.

**Numerical mathematics**
- Soundness of interval operations.
- Bounds for selected numerical methods.
- Error guarantees under declared assumptions.

**Probabilistic mathematics**
- Probability normalization.
- Marginalization.
- Conditioning.
- Bayesian inference.
- Factorization.
- Exact inference.

**Inference**
- Sum-product correctness.
- Variable elimination correctness.
- Projection validity.
- Conditional approximation guarantees.

**Optimization**
- Selected correctness properties for optimization algorithms.
- Conditional convergence results where assumptions support them.

## 22. Formal verification limits

Lean can establish that a theorem follows from its assumptions.

It does not automatically establish that:

- The assumptions describe the real world.
- A learned model accurately represents the real world.
- A posterior approximation is close to the true posterior.
- A numerical algorithm performs well on every hardware platform.
- A neural strategy controller is optimal.
- A mathematical conjecture is true merely because it passed many tests.

PRN must distinguish proven mathematical properties from empirical performance.

The Lean formalization should be connected to the JAX implementation through a documented correspondence.

That correspondence can be strengthened over time through verified implementations, refinement proofs, and property-based testing. A matching formula in Lean and Python is not, by itself, a proof that the Python or JAX implementation is correct.

---

# Part VI. Mathematical discovery

## 23. Discovery subsystem

Mathematical discovery is a separate subsystem.

Its purpose is to identify potentially useful mathematical relationships rather than simply solve questions with known answers.

It should support:

- Conjecture generation.
- Identity discovery.
- Invariant discovery.
- Pattern detection.
- Candidate lemma generation.
- Counterexample search.
- Relationship discovery between expressions.
- Experimental exploration of mathematical structures.

Define:

\[
\mathcal D:
(O,K,B)
\rightarrow
(C,E)
\]

Where:

- \(O\) is a collection of observations.
- \(K\) is existing mathematical knowledge.
- \(B\) is the discovery budget.
- \(C\) is a set of conjectures.
- \(E\) is supporting or contradicting evidence.

The discovery process must be divided into three distinct stages:

1. Conjecture generation.
2. Candidate testing and counterexample search.
3. Formal proof or explicit unresolved status.

A conjecture is not a theorem.

Passing a finite collection of numerical tests is not a proof.

## 24. Mathematical memory

PRN should eventually maintain a structured mathematical knowledge base.

It should store:

- Definitions.
- Theorems.
- Formal proofs.
- Verified identities.
- Known counterexamples.
- Mathematical assumptions.
- Useful lemmas.
- Derived relationships.
- Solver performance information.

Every stored mathematical statement should retain its provenance and verification status.

Proven statements should be stored separately from conjectures and empirical observations.

The system must not introduce an unverified conjecture into its trusted mathematical foundation.

---

# Part VII. Integrating mathematical reasoning with probability

## 25. Mathematical factors

The mathematical subsystem must be able to contribute structured mathematical constraints to the factor graph.

For a discrete variable, an exact constraint can be represented using:

\[
\psi_{\mathrm{constraint}}(z)=
\begin{cases}
1 & \text{if the constraint holds}\\
0 & \text{otherwise}
\end{cases}
\]

This gives invalid states zero probability.

For a noisy observation or approximate relationship, use a probabilistic factor instead.

For example:

\[
\psi_{\mathrm{soft}}(z)
=
\exp\left(
-\frac{r(z)^2}{2\sigma^2}
\right)
\]

where \(r(z)\) is the residual and \(\sigma\) represents the declared noise scale.

The two kinds of factors must not be confused.

An exact constraint says that invalid states are excluded.

A soft factor says that some states are less likely than others.

### 25.1 Continuous constraints

Continuous equality constraints need special treatment.

Simply assigning zero density to every state that fails an exact equality may produce a distribution with zero normalizing constant when the equality describes a lower-dimensional manifold.

For example:

\[
x+y=1
\]

inside a two-dimensional continuous space describes a line, which has zero ordinary two-dimensional Lebesgue measure.

PRN must represent such constraints using an appropriate conditional measure, reparameterization, constrained state space, or other mathematically valid construction.

It must not silently assume that all continuous constraints can be represented like finite discrete indicator factors.

## 26. Mathematical facts versus probabilistic uncertainty

Formal mathematical facts and uncertain observations must remain separate.

A theorem proved under assumptions is logically established under those assumptions.

An observation from the real world may still be uncertain.

For example:

- A proven algebraic identity is a mathematical fact within its declared domain.
- A measured physical parameter is an uncertain observation.
- A neural prediction is an estimate.
- A conjecture is unproven.

The probabilistic model should represent uncertainty in observations and parameters, not turn every mathematical theorem into an arbitrary uncertain prediction.

## 27. Probabilistic mathematical reasoning

PRN should support problems where mathematical reasoning is used to build, inspect, or solve probabilistic models.

Examples:

- Deriving conditional distributions.
- Verifying probability normalization.
- Simplifying likelihood functions.
- Solving constrained maximum-likelihood problems.
- Deriving posterior relationships.
- Checking sufficient conditions for normalizability.
- Analyzing identifiability.
- Determining whether an inference procedure has applicable correctness guarantees.
- Deriving bounds on posterior quantities.

This is one of the most important integrations in the architecture.

Mathematical reasoning should improve the construction and analysis of probabilistic models, not merely operate as a separate calculator.

---

# Part VIII. Learning architecture

## 28. Independent training subsystems

Training should be divided into four independently testable subsystems.

**A. Generative model training**

Learns factor energies and probabilistic relationships.

**B. Inference network training**

Learns to approximate posterior distributions.

**C. Bayesian parameter training**

Learns distributions over neural parameters.

**D. Structural learning**

Learns graph structure when the structure is unknown.

Mathematical reasoning models may have separate training objectives for problem interpretation, method selection, proof proposal, and conjecture generation.

They must not be trained in a way that bypasses the trusted mathematical verification boundary.

## 29. Generative objective

For a joint model:

\[
p_\theta(x,z)
=
\frac{
\exp[-E_\theta(x,z)]
}{
Z_\theta
}
\]

The marginal likelihood is:

\[
p_\theta(x)
=
\int p_\theta(x,z)\,dz
\]

The reference objective is:

\[
\mathcal L_{\mathrm{gen}}
=
-\mathbb E_{p_{\mathrm{data}}(x)}
[\log p_\theta(x)]
\]

When the partition function cannot be calculated exactly, PRN must use a declared estimator or a statistically justified alternative objective.

The reference mathematical objective must remain explicit even when the implementation uses an approximation.

## 30. Variational inference objective

For:

\[
q_\psi(z\mid D,\theta)
\]

and parameter posterior:

\[
q_\phi(\theta)
\]

Define the joint approximation:

\[
q(\theta,z\mid D)
=
q_\phi(\theta)
q_\psi(z\mid D,\theta)
\]

The joint evidence lower bound is:

\[
\begin{aligned}
\operatorname{ELBO}
=
\mathbb E_q[
&\log p(\theta)
+\log p(D,z\mid\theta)\\
&-\log q_\phi(\theta)
-\log q_\psi(z\mid D,\theta)
]
\end{aligned}
\]

PRN maximizes this objective.

Equivalently, the negative ELBO is the corresponding variational training loss.

The objective already accounts for the parameter prior through the term involving \(p(\theta)\).

The implementation must not introduce an additional KL penalty for the same parameter prior relationship without a separate mathematical justification.

## 31. Learning mathematical strategies

The mathematical reasoning controller may be trained to predict:

- Which solver is appropriate.
- Whether symbolic or numerical methods are likely to succeed.
- Whether formal proof search is worthwhile.
- Whether additional precision is needed.
- Whether problem decomposition is beneficial.
- Which mathematical representations are suitable.
- Which independent solvers should be consulted.

Its performance should be evaluated against deterministic strategies.

The controller's predictions must not be treated as mathematical guarantees.

## 32. Training schedule

Recommended sequence:

1. Train and validate analytic probabilistic factors.
2. Implement and validate exact inference.
3. Train neural energy factors on known graph structures.
4. Train amortized inference networks using exact posterior targets where available.
5. Introduce Bayesian parameter approximations.
6. Add symbolic mathematical operations.
7. Introduce structured mathematical problem representations.
8. Add formal proof proposal and verification.
9. Add numerical mathematics and precision control.
10. Introduce mathematical discovery.
11. Evaluate mathematical strategy selection.
12. Jointly optimize components where joint training is justified.

Training components should remain independently ablatable.

---

# Part IX. Adaptive computation

## 33. Computation controller

The computation controller allocates resources across PRN's subsystems.

Define a computational budget:

\[
B=
(
B_{\mathrm{time}},
B_{\mathrm{memory}},
B_{\mathrm{iterations}},
B_{\mathrm{samples}},
B_{\mathrm{precision}},
B_{\mathrm{proof}}
)
\]

The controller observes diagnostics:

\[
d_t=
(
r_t,
\Delta_t,
\widehat\epsilon_t,
ESS_t,
c_t,
s_t
)
\]

Where:

- \(r_t\): inference residual.
- \(\Delta_t\): change in posterior estimates.
- \(\widehat\epsilon_t\): estimated error, when available.
- \(ESS_t\): effective sample size.
- \(c_t\): computational cost.
- \(s_t\): current solver status.

The controller chooses:

\[
a_t=\pi_\omega(d_t,B-c_t)
\]

Possible actions include:

- Continue inference.
- Increase iteration count.
- Change damping.
- Increase posterior complexity.
- Allocate more samples.
- Switch inference algorithms.
- Increase numerical precision.
- Use an alternative mathematical solver.
- Attempt formal verification.
- Decompose the problem.
- Stop computation.

## 34. Adaptive stopping

The system must distinguish stopping conditions.

Examples:

- Numerical convergence.
- Posterior approximation convergence.
- Sufficient effective sample size.
- Formal proof success.
- Exhausted computation budget.
- Solver failure.
- Unresolved problem.

Numerical convergence does not establish that a posterior approximation is correct.

Likewise, a solver returning an answer does not establish that the answer is valid.

Every stopping decision should record its reason.

## 35. Resource allocation

PRN should aim to maximize solution quality per unit of computational cost.

The controller should consider:

- Expected accuracy improvement.
- Estimated solver cost.
- Memory requirements.
- Precision requirements.
- Probability of solver success, if empirically estimated.
- Availability of exact methods.
- Availability of formal verification.
- Remaining resource budget.

The early controller should be deterministic and inspectable.

A learned controller may replace or supplement it after sufficient benchmark evidence exists.

---

# Part X. Implementation architecture

## 36. Framework decisions

| Purpose | Technology |
|---|---|
| Numerical computation | JAX |
| Neural modules | Equinox or Flax NNX |
| Optimization | Optax |
| Probability distributions | Distrax or custom interfaces |
| Formal verification | Lean 4 |
| Mathematical library | Mathlib |
| Data structures | JAX-compatible PyTrees |
| Testing | pytest |
| Property testing | Hypothesis |
| Numerical reference | NumPy and SciPy |
| Experiment tracking | MLflow or reproducible experiment registry |

The probabilistic core should not depend directly on the neural framework.

The mathematical expression representation should also remain independent of JAX.

JAX can be used as a numerical execution backend, but it should not define mathematical semantics.

## 37. Suggested repository structure

```text
prn/
|
|-- formal/
|   |-- PRN/
|       |-- Probability/
|       |   |-- Distribution.lean
|       |   |-- Measure.lean
|       |   |-- KL.lean
|       |
|       |-- Graph/
|       |   |-- FactorGraph.lean
|       |   |-- Scope.lean
|       |   |-- Factorization.lean
|       |
|       |-- Energy/
|       |   |-- Energy.lean
|       |   |-- Potential.lean
|       |   |-- Partition.lean
|       |
|       |-- Inference/
|       |   |-- SumProduct.lean
|       |   |-- VariableElimination.lean
|       |   |-- BeliefPropagation.lean
|       |   |-- Variational.lean
|       |
|       |-- Bayesian/
|       |   |-- Prior.lean
|       |   |-- Posterior.lean
|       |
|       |-- Mathematics/
|       |   |-- Expression.lean
|       |   |-- Evaluation.lean
|       |   |-- Rewrite.lean
|       |   |-- Domain.lean
|       |   |-- Constraints.lean
|       |   |-- NumericalBounds.lean
|       |
|       |-- Verification/
|       |   |-- Certificate.lean
|       |   |-- ProofStatus.lean
|       |
|       |-- PRN.lean
|
|-- prn/
|   |
|   |-- graph/
|   |   |-- graph.py
|   |   |-- factors.py
|   |   |-- validation.py
|   |
|   |-- distributions/
|   |   |-- categorical.py
|   |   |-- gaussian.py
|   |   |-- mixtures.py
|   |   |-- flows.py
|   |
|   |-- energies/
|   |   |-- analytic.py
|   |   |-- neural.py
|   |   |-- hybrid.py
|   |
|   |-- bayesian/
|   |   |-- priors.py
|   |   |-- posteriors.py
|   |   |-- sampling.py
|   |
|   |-- inference/
|   |   |-- exact.py
|   |   |-- message_passing.py
|   |   |-- variational.py
|   |   |-- monte_carlo.py
|   |   |-- adaptive.py
|   |
|   |-- mathematics/
|   |   |-- expressions/
|   |   |   |-- ast.py
|   |   |   |-- types.py
|   |   |   |-- domains.py
|   |   |   |-- units.py
|   |   |
|   |   |-- symbolic/
|   |   |   |-- algebra.py
|   |   |   |-- calculus.py
|   |   |   |-- linear_algebra.py
|   |   |   |-- simplification.py
|   |   |
|   |   |-- numerical/
|   |   |   |-- precision.py
|   |   |   |-- intervals.py
|   |   |   |-- optimization.py
|   |   |   |-- solvers.py
|   |   |
|   |   |-- formal/
|   |   |   |-- lean_interface.py
|   |   |   |-- certificates.py
|   |   |   |-- verification.py
|   |   |
|   |   |-- discovery/
|   |   |   |-- conjectures.py
|   |   |   |-- counterexamples.py
|   |   |   |-- invariants.py
|   |   |
|   |   |-- reasoning/
|   |   |   |-- planner.py
|   |   |   |-- decomposition.py
|   |   |   |-- solver_selection.py
|   |   |   |-- diagnostics.py
|   |   |
|   |   |-- integration/
|   |       |-- factor_constraints.py
|   |       |-- probability_math.py
|   |       |-- result_types.py
|   |
|   |-- training/
|   |   |-- objectives.py
|   |   |-- trainers.py
|   |
|   |-- evaluation/
|   |   |-- metrics.py
|   |   |-- calibration.py
|   |   |-- benchmarks.py
|   |   |-- math_benchmarks.py
|   |
|   |-- control/
|   |   |-- budget.py
|   |   |-- controller.py
|   |
|   |-- models/
|       |-- prn.py
|
|-- tests/
|-- benchmarks/
|-- experiments/
|-- docs/
|-- pyproject.toml
```

This is the logical architecture. The implementation does not need to create every file immediately.

## 38. JAX execution rules

The JAX implementation should enforce:

- Pure functions for mathematical operations.
- Explicit random number generator keys.
- Immutable PyTrees for model and inference state.
- JIT compilation for stable computational kernels.
- Vectorization through `jax.vmap` where appropriate.
- Iterative computation through `jax.lax.scan` where appropriate.
- Bounded dynamic loops where necessary.
- Static graph topology where practical.
- Explicit handling of dynamic graph values.
- No hidden random state.
- No dependence on Python-side mutation inside compiled numerical operations.

Mathematical expression evaluation should have a clearly defined execution interface.

Conceptually:

```python
def evaluate_expression(
    expression,
    environment,
    precision,
    assumptions,
):
    ...
```

The evaluator should return both the result and diagnostic information.

The exact representation should support both symbolic and numerical backends.

## 39. Result and diagnostic types

Every subsystem should use explicit result types.

For mathematical reasoning, a conceptual interface is:

```python
class MathResult:
    value: object
    status: object
    assumptions: object
    derivation: object
    numerical_error: object
    proof_certificate: object
    diagnostics: object
```

The actual implementation should use strongly typed structures rather than unstructured dictionaries.

A proof certificate must be distinguished from an ordinary derivation trace.

A numerical error estimate must be distinguished from a rigorous interval bound.

A failed solver must not return a plausible-looking value without an explicit failure status.

---

# Part XI. Formalization and Lean/JAX correspondence

## 40. Lean development order

The formalization should begin with finite discrete probability spaces.

Recommended order:

1. Finite probability distributions.
2. Factor graphs and factor scopes.
3. Factorized distributions.
4. Partition-function normalization.
5. Exact marginalization.
6. Variable elimination.
7. Sum-product correctness.
8. Bayesian posterior inference.
9. KL divergence.
10. ELBO identity.
11. Mathematical expression types.
12. Symbolic rewrite correctness.
13. Domain and assumption preservation.
14. Constraint semantics.
15. Selected numerical soundness properties.
16. Continuous measure-theoretic extensions.

The architecture should not assume that every variable is finite merely because the initial implementation is finite and discrete.

Otherwise, the transition to continuous reasoning would require unnecessary redesign.

## 41. Important probabilistic theorem targets

### Partition-function normalization

For a finite state space and nonnegative potentials:

\[
\psi_k(x_{S_k})\geq0
\]

define:

\[
\widetilde p(x)=\prod_k\psi_k(x_{S_k})
\]

and:

\[
Z=\sum_x\widetilde p(x)
\]

If:

\[
Z>0
\]

then:

\[
p(x)=\frac{\widetilde p(x)}{Z}
\]

is nonnegative and normalized.

### Exact sum-product

For a valid tree-structured factor graph, sum-product must produce the exact marginal distribution under the corresponding factorized model.

The proof must connect directed messages to the subtrees represented by those messages.

### Bayesian predictive normalization

If the conditional distribution and parameter posterior are valid probability distributions, their mixture must also be normalized under the appropriate measurability and integration assumptions.

### Variational identity

The relationship between ELBO maximization and KL minimization must be formalized under the relevant assumptions.

## 42. Important mathematical theorem targets

PRN should also formalize:

- Soundness of supported symbolic rewrite rules.
- Correct substitution into well-typed expressions.
- Preservation of mathematical domains under transformations.
- Validity of exact arithmetic operations.
- Soundness of interval arithmetic.
- Validity of selected constraint representations.
- Correctness of mathematical-to-probabilistic model transformations.

A rewrite rule that is valid only under an assumption must have that assumption represented in its theorem statement.

## 43. Lean-to-JAX correspondence

Maintain an explicit correspondence document.

| Lean definition | Implementation |
|---|---|
| `FactorGraph` | FactorGraph PyTree |
| `FactorPotential` | Potential function |
| `JointDistribution` | Joint log-density |
| `PartitionFunction` | Normalization calculation |
| `Marginal` | Marginalization kernel |
| `Conditional` | Conditional distribution |
| `Message` | Message state |
| `SumProduct` | Exact message passing |
| `VariationalPosterior` | Variational parameter PyTree |
| `ELBO` | Differentiable objective |
| `Expression` | Mathematical AST |
| `Rewrite` | Symbolic transformation |
| `DomainCondition` | Expression domain constraints |
| `Interval` | Interval arithmetic representation |

For every operation:

1. Define its mathematical semantics.
2. Formalize the important correctness properties.
3. Implement the corresponding operation.
4. Write property-based tests.
5. Compare against an independent reference.
6. Record approximation and numerical limitations.

This creates a disciplined connection between mathematical specification and executable implementation.

---

# Part XII. Benchmarking

## 44. Evaluation philosophy

PRN should never be evaluated using a single combined score during development.

Different capabilities require different measurements.

| Dimension | Metrics |
|---|---|
| Probabilistic inference | KL, total variation distance, marginal error |
| Prediction | NLL, Brier score, CRPS |
| Calibration | ECE, coverage, reliability |
| Uncertainty | Posterior coverage, OOD detection |
| Mathematics | Exact correctness, equivalence, proof success |
| Numerical accuracy | Forward error, backward error, residual |
| Formal verification | Kernel-accepted proof rate |
| Discovery | Confirmed conjectures, counterexample quality |
| Efficiency | Latency, memory, FLOPs, energy |
| Generalization | Performance on unseen structures and problem types |

A model that produces correct answers but consumes unreasonable resources is not necessarily a good reasoning system.

A model that answers quickly but frequently produces incorrect mathematical results is not a good reasoning system either.

The goal is strong performance across these dimensions.

## 45. Probabilistic benchmark suite

Retain the original PRN-Suite structure:

**PRN-Discrete**
- Random Bayesian networks.
- Discrete factor graphs.
- Conditional probability queries.
- Missing observations.

**PRN-Continuous**
- Gaussian graphical models.
- Nonlinear latent-variable models.
- Multimodal distributions.
- Heavy-tailed distributions.

**PRN-Structured**
- Sparse and dense graphs.
- Trees and cyclic graphs.
- Variable elimination.
- Structural uncertainty.

**PRN-Temporal**
- Hidden Markov models.
- Switching state-space models.
- Dynamic Bayesian networks.
- Partially observed sequences.

**PRN-Bayesian**
- Parameter estimation.
- Posterior prediction.
- Prior sensitivity.
- Epistemic uncertainty.

**PRN-Energy**
- Ising models.
- Potts models.
- Multimodal distributions.
- Partition-function estimation.

**PRN-Generalization**
- Unseen graph topologies.
- Distribution shift.
- Misspecified factors.
- Incomplete evidence.

## 46. Mathematical benchmark suite: PRN-MathBench

Create a dedicated mathematical benchmark suite.

It should be divided into independent evaluation categories.

**PRN-Math-Algebra**
- Exact arithmetic.
- Polynomial manipulation.
- Factorization.
- Equation solving.
- Inequalities.
- Rational expressions.

**PRN-Math-Calculus**
- Differentiation.
- Integration.
- Limits.
- Series.
- Differential equations.

**PRN-Math-Linear**
- Matrix operations.
- Linear systems.
- Eigenvalues.
- Matrix decompositions.
- Vector spaces.

**PRN-Math-Discrete**
- Combinatorics.
- Number theory.
- Graph theory.
- Recurrences.
- Discrete proofs.

**PRN-Math-Formal**
- Theorem proving.
- Lemma construction.
- Proof completion.
- Formal equivalence.
- Counterexample verification.

**PRN-Math-Numerical**
- Numerical integration.
- Optimization.
- Root finding.
- Numerical stability.
- Precision management.
- Interval bounds.

**PRN-Math-Discovery**
- Conjecture generation.
- Identity discovery.
- Invariant discovery.
- Counterexample search.
- Formal confirmation of candidates.

**PRN-Math-Applied**
- Mathematical modeling.
- Constrained optimization.
- Probability derivation.
- Scientific computation.
- Mathematical analysis of probabilistic models.

### 46.1 External benchmark resources

Suitable starting points include:

- <https://github.com/facebookresearch/miniF2F> for formal mathematical problems.
- <https://github.com/zhangir-azerbayev/PutnamBench> for mathematical theorem-proving evaluation.
- <https://github.com/hendrycks/math> for mathematical problem-solving tasks.
- <https://github.com/openai/prm800k> for process-supervision research.

These should be treated as complementary resources, not interchangeable measures of mathematical ability.

In particular, natural-language mathematical answer accuracy and formal theorem-proving accuracy are different capabilities.

### 46.2 Benchmark integrity

Every benchmark must account for:

- Data contamination.
- Duplicate problems.
- Training/test leakage.
- Memorized solutions.
- Equivalent problem variants.
- Problem difficulty.
- Required assumptions.
- Available external tools.

Generated synthetic tasks should have independent reference implementations.

Whenever exact answers can be calculated, use them.

Do not use PRN itself to generate all of its own ground truth.

## 47. Required baselines

Probabilistic comparisons should include:

- Exact inference where available.
- Standard belief propagation.
- Loopy belief propagation.
- Mean-field variational inference.
- Structured variational inference.
- NumPyro.
- Relevant Bayesian neural network baselines.
- Relevant energy-based model baselines.

Mathematical comparisons should include:

- Established computer algebra systems.
- Conventional numerical solvers.
- Independent theorem-proving systems.
- Learned mathematical reasoning systems.
- Independent exact reference solvers where available.

Comparisons must use equivalent problem definitions, assumptions, and resource budgets.

## 48. Ablation studies

Every major architectural component must be tested independently.

| Experiment | Component removed |
|---|---|
| A | Bayesian parameter distributions |
| B | Neural energy factors |
| C | Factor graph structure |
| D | Learned message passing |
| E | Variational refinement |
| F | Adaptive inference |
| G | Sampling refinement |
| H | Symbolic reasoning |
| I | Formal verification integration |
| J | Mathematical strategy controller |
| K | Mathematical discovery |
| L | Numerical precision adaptation |

This determines which components actually improve the system.

A component should not be retained merely because it makes the architecture look more sophisticated.

---

# Part XIII. Reproducibility and engineering requirements

## 49. Experiment records

Every experiment must record:

- Random seed.
- Dataset version.
- Model configuration.
- Training configuration.
- Hardware.
- Software versions.
- Number of inference iterations.
- Number of posterior samples.
- Numerical precision.
- Formal verification status.
- Training time.
- Inference time.
- Peak memory.
- Evaluation metrics.

Use multiple independent seeds.

Report variability across runs.

Benchmark configurations should be versioned.

## 50. Testing requirements

PRN should include:

**Unit tests**
- Test individual mathematical and probabilistic operations.

**Property tests**
- Check invariants across many generated inputs.

**Differential tests**
- Compare against independent implementations.

**Numerical tests**
- Test stability, conditioning, and approximation behavior.

**Formal tests**
- Verify Lean proofs and theorem statements.

**Integration tests**
- Verify interactions between the mathematical and probabilistic systems.

**Regression tests**
- Preserve previously verified results.

The system should test invalid inputs as aggressively as valid inputs.

---

# Part XIV. Development roadmap

## 51. Phase 1: Verified probabilistic foundation

Implement:

- Finite discrete variables.
- Valid factor scopes.
- Categorical factor potentials.
- Analytic factors.
- Exact partition functions.
- Exact variable elimination.
- Exact sum-product on trees.
- Initial finite probability distributions in Lean.

Prove:

- Probability normalization.
- Valid marginalization.
- Factor graph consistency.
- Exact inference correctness.

This phase establishes the probabilistic core before introducing complicated learned approximations.

## 52. Phase 2: Initial mathematical foundation

Implement:

- Typed expression AST.
- Exact integer and rational arithmetic.
- Basic symbolic simplification.
- Expression domain tracking.
- Explicit assumptions.
- Mathematical equality and inequality representations.
- Initial Lean expression correspondence.

The first objective is not to support every branch of mathematics.

It is to establish a correct mathematical representation that can be extended without changing its fundamental semantics.

## 53. Phase 3: Probabilistic learning

Implement:

- Neural energy factors.
- Hybrid energy factors.
- Mean-field Bayesian parameters.
- Variational inference.
- Amortized inference.
- Exact-inference teacher targets.

Evaluate posterior quality against exact reference models.

## 54. Phase 4: Numerical mathematics

Implement:

- Numerical linear algebra.
- Numerical integration.
- Root finding.
- Optimization.
- Arbitrary precision support.
- Interval arithmetic.
- Numerical diagnostics.

Formalize soundness properties for selected numerical operations.

## 55. Phase 5: Formal mathematical reasoning

Implement:

- Lean interface.
- Proof candidate generation.
- Proof checking.
- Theorem and lemma retrieval.
- Rewrite-rule verification.
- Counterexample support.

The first goal is not a system that proves every theorem.

It is a system that never falsely reports an unverified theorem as proven.

## 56. Phase 6: Mathematical strategy learning

Train and evaluate:

- Problem classification.
- Solver selection.
- Mathematical decomposition.
- Precision selection.
- Proof-search strategy.
- Independent solver selection.

Compare against deterministic strategy baselines.

## 57. Phase 7: Discovery and advanced inference

Add:

- Conjecture generation.
- Invariant discovery.
- Advanced structured variational families.
- Normalizing flows.
- Sequential Monte Carlo.
- HMC/NUTS.
- Structural learning.
- More advanced continuous models.
- Distributed execution where justified.

Each extension should have its own correctness conditions and benchmark evidence.

---

# Part XV. Initial implementation target

## 58. PRN v0.1

The initial implementation should remain deliberately small.

Implement:

**Probabilistic core**
- Finite discrete variables.
- Arbitrary valid factor scopes.
- Categorical factor potentials.
- Analytic factors.
- Neural energy factors.
- Exact partition functions.
- Exact variable elimination.
- Exact sum-product on trees.
- Basic mean-field variational inference.
- Basic Bayesian parameter distributions.

**Mathematical core**
- Typed expression representation.
- Integers and rational numbers.
- Basic arithmetic.
- Expression evaluation.
- Domain tracking.
- Assumption tracking.
- Exact simplification for a limited set of operations.

**Formal core**
- Lean finite probability model.
- Factor graph definitions.
- Partition-function proof.
- Exact inference proofs.
- Initial mathematical expression definitions.
- Verified basic rewrite rules.

Do not implement every advanced mathematical domain immediately.

Do not implement distributed inference, structural learning, normalizing flows, or sophisticated adaptive sampling before the foundational operations have been validated.

## 59. Initial probabilistic regression problem

Use the three-variable Bayesian network:

\[
A\rightarrow B\rightarrow C
\]

With:

\[
P(A=1)=0.4
\]

\[
P(B=1\mid A=1)=0.8
\]

\[
P(B=1\mid A=0)=0.2
\]

\[
P(C=1\mid B=1)=0.9
\]

\[
P(C=1\mid B=0)=0.1
\]

The exact marginal is:

\[
\begin{aligned}
P(C=1)=
&0.4(0.8)(0.9)\\
&+0.4(0.2)(0.1)\\
&+0.6(0.2)(0.9)\\
&+0.6(0.8)(0.1)
\end{aligned}
\]

Therefore:

\[
\boxed{P(C=1)=0.42}
\]

The conditional probability is:

\[
P(A=1\mid C=1)
=
\frac{P(A=1,C=1)}{P(C=1)}
\]

\[
=
\frac{0.4(0.8(0.9)+0.2(0.1))}{0.42}
\]

Therefore:

\[
\boxed{P(A=1\mid C=1)=\frac{37}{70}}
\]

Both Lean and JAX implementations should reproduce these results.

They become initial regression tests for the probabilistic subsystem.

## 60. Initial mathematical regression problems

Use exact arithmetic:

\[
\frac13+\frac16=\frac12
\]

Use assumption-aware simplification:

\[
\sqrt{x^2}=|x|
\]

Then test:

\[
x\geq0\implies\sqrt{x^2}=x
\]

Test domain preservation:

\[
\frac{x^2-1}{x-1}=x+1
\]

with the condition:

\[
x\neq1
\]

Test symbolic differentiation:

\[
\frac{d}{dx}(x^3+2x)=3x^2+2
\]

Test numerical approximation separately from exact symbolic computation.

The same mathematical expression should be evaluated through multiple backends where practical.

A numerical result should be compared against an exact result or a validated reference.

---

# Part XVI. Final architectural decisions

## 61. Frozen design baseline

| Decision | Selection |
|---|---|
| Canonical probabilistic representation | Factor graphs |
| Probability model | Factorized energy-based distributions |
| Factor types | Analytic, neural, constraint, hybrid |
| Neural uncertainty | Bayesian neural parameters |
| Posterior approximation | Structured-capable variational families |
| Exact inference | Variable elimination and sum-product |
| Approximate inference | Belief propagation, VI, amortized inference |
| Sampling | Optional Monte Carlo operators |
| Graph learning | Optional structural posterior |
| Mathematical representation | Typed symbolic expression AST/DAG |
| Symbolic reasoning | Exact, assumption-aware transformations |
| Numerical reasoning | Precision-aware numerical solvers |
| Mathematical proof | Lean 4 and Mathlib |
| Learned mathematical reasoning | Proposal generation and strategy selection |
| Mathematical discovery | Conjectures, invariants, and counterexamples |
| Verification boundary | Kernel-accepted formal proofs |
| Computation control | Adaptive, initially rule-based |
| Model criticism | Dedicated diagnostics subsystem (section 65) |
| Model uncertainty | Bayesian model averaging and sensitivity analysis (section 66) |
| Causal reasoning | Separate structural-causal-model subsystem (section 67) |
| Decision making | Decision-theoretic subsystem with value of information (section 68) |
| Likelihood-free inference | Simulation-based inference pathway (section 69) |
| Approximation assurance | Certificate framework with a three-way guarantee classification (section 70) |
| Geometric reasoning | Multi-engine geometric subsystem with exact degeneracy semantics (section 72) |
| Auxiliary construction | Learned construction search under a progress-cost score (section 73) |
| Inequality reasoning | Semialgebraic and constraint engine with certified refutations (section 74) |
| Input understanding | Multimodal mathematical input pipeline with a fact taxonomy (section 75) |
| Proof search | Collaborative multi-agent search over a shared proof-state graph (section 76) |
| Synthetic data | Curriculum difficulty factory with independently validated ground truth (section 77) |
| Mathematical specializations | Sibling engines for number theory, combinatorics, topology, analysis, algebra, and mathematical physics (section 78) |
| Self-improvement | Autonomous candidate development gated by an independent acceptance controller (section 80) |
| Improvement proposals | Learned hypothesis model inside an isolated agent directory outside the trusted computing base (section 82) |
| Agent integration path | Acceptance promotion only; rejected candidates never modify the authoritative tree (section 80) |
| Implementation | Python and JAX |
| Formal specification | Lean 4 and Mathlib |
| Initial probabilistic domain | Finite discrete models |
| Initial mathematical domain | Exact arithmetic and basic symbolic algebra |

## 62. Critical research questions

Three original probabilistic research questions remain important:

**1. Amortized inference versus learned message passing**

Can a graph-conditioned inference network provide most of the benefits of learned message passing?

Does combining both materially improve posterior approximation?

Evaluate both independently.

**2. Bayesian energy networks**

How should uncertainty in energy functions propagate into normalized probability distributions?

In general:

\[
\mathbb E_\theta
\left[
\frac{\exp(-E_\theta(x))}{Z_\theta}
\right]
\neq
\frac{
\exp(-\mathbb E_\theta[E_\theta(x)])
}{
Z
}
\]

Averaging energies is not equivalent to averaging the resulting probability distributions.

This must influence the implementation of Bayesian factor sampling.

**3. Predicting inference difficulty**

Can PRN estimate computational difficulty before running expensive inference?

Can it use graph structure, factor properties, and previous solver performance to allocate resources more effectively?

Three additional mathematical research questions should be investigated:

**4. Learned mathematical strategy selection**

Can a learned controller outperform well-designed deterministic mathematical solver selection without compromising reliability?

**5. Proof-guided symbolic reasoning**

Can formal theorem proving improve symbolic transformation selection and reduce the number of invalid candidate operations?

**6. Mathematical reasoning as probabilistic structure**

Can exact mathematical relationships be used to construct better probabilistic models, reduce uncertainty, and improve inference efficiency?

---

# Part XVII. Definition of success

## 63. What PRN should ultimately become

The intended end state is a system in which:

- Probabilistic models have explicit mathematical semantics.
- Inference algorithms are independent of the models they solve.
- Bayesian parameter uncertainty is propagated correctly.
- Neural components learn useful relationships and reasoning strategies.
- Mathematical expressions have typed, explicit representations.
- Symbolic transformations preserve their assumptions.
- Numerical calculations report meaningful reliability information.
- Formal proofs are checked by a trusted kernel.
- Mathematical conjectures remain separate from established results.
- Mathematical constraints can be integrated into probabilistic models.
- Computation is allocated according to measurable difficulty and resource requirements.
- Every subsystem can be tested and evaluated independently.

The key distinction is that PRN should not merely produce answers. It should produce answers with an explicit account of **what was calculated, how it was calculated, what assumptions were required, how reliable the result is, and what has actually been verified**.

The architecture is not successful because it contains many sophisticated components. It is successful when those components produce measurable improvements and their interactions remain mathematically defensible.

## 64. Immediate development objective

The first meaningful milestone should be:

> PRN can construct a probabilistic graphical model, perform exact posterior inference on tractable instances, represent and manipulate basic mathematical expressions, preserve domain assumptions, and verify the mathematical core of these operations in Lean.

Only after that foundation is established should learned inference and more advanced mathematical reasoning be introduced.

This creates a research architecture with a trustworthy mathematical foundation, rather than a large collection of neural components whose correctness is difficult to establish.

---

# Part XVIII. Closed-loop capability subsystems

The v0.4 extension adds six subsystems that close the reasoning loop: criticism of the model itself (Diagnostics), uncertainty about the model (Robustness), reasoning about interventions (Causal), reasoning about actions (Decision), inference without an evaluable likelihood (SBI), and explicit guarantees on approximations (Certificates).

Each subsystem follows the Part I separation principle: learned components propose, mathematical components calculate, probabilistic components estimate uncertainty, and formal components verify claims. Each subsystem owns its module tree and must not silently modify the semantics of existing subsystems.

A factor graph remains what Part II defines it as: a factorization of a joint distribution. It is not automatically a causal graph, and it is not automatically a decision problem. The new subsystems therefore extend the architecture through explicit additional representations rather than by overloading the existing ones.

## 65. PRN-Diagnostics: model criticism and self-validation

### 65.1 Purpose

PRN can calculate probability distributions, estimate parameters, and evaluate uncertainty. The diagnostics subsystem answers a different question: whether the model itself is describing the data adequately, and whether the inference algorithm is trustworthy.

### 65.2 Required capabilities

- Prior predictive checking: whether the model's assumptions are capable of producing plausible observations.
- Posterior predictive checking: whether the fitted model can reproduce important properties of the observed data.
- Simulation-based calibration: whether the inference algorithm recovers correctly calibrated posteriors on simulated problems with known ground truth.
- Residual and discrepancy analysis.
- Posterior coverage diagnostics.
- Out-of-distribution detection.
- Prior-data conflict detection.
- Automatic identification of poorly modeled relationships.

### 65.3 The SBC and PPC distinction

SBC checks the correctness of the inference procedure under its simulated model. Posterior predictive checks investigate whether the model adequately represents observed data. Passing one does not imply passing the other, and the subsystem must never collapse the two checks into a single verdict.

Concretely:

- SBC failure with PPC success: the inference algorithm is miscalibrated even though the model class is adequate.
- SBC success with PPC failure: the inference is calibrated but the model class is misspecified for the observed data.

### 65.4 Closed-loop model correction

When diagnostics reveal a problem, PRN must be able to propose and evaluate model corrections:

1. Detect an unexplained dependency or discrepancy.
2. Identify the affected variables and factors.
3. Propose candidate additional factors or alternative distributions.
4. Evaluate the candidates.
5. Compare their predictive performance.
6. Report whether the correction actually helped.

This creates a closed-loop model improvement system. A correction is adopted only when the reported comparison supports it; the subsystem must report failures of corrections with the same prominence as successes.

### 65.5 Formal targets

The Lean 4 formalization must cover, on finite discrete models:

- The prior predictive distribution is normalized.
- An exact posterior credible region has coverage at least its nominal level under the prior predictive joint distribution.
- The SBC rank statistic of an exact posterior is uniformly distributed over its support.
- The discrepancy functional used by posterior predictive checks is non-negative and zero when the observed statistic equals its posterior expected value.

### 65.6 Implementation requirements

- The subsystem reports UNSUPPORTED (Part II, section 19 status vocabulary) when a required diagnostic cannot be computed on the current representation.
- Every diagnostic returns a status, a measured value, a declared tolerance or reference, and an interpretation string.
- Diagnostics results are first-class outputs, not log lines.

## 66. PRN-Robustness: model uncertainty and sensitivity analysis

### 66.1 Purpose

Bayesian parameter uncertainty is not the only uncertainty. The robustness subsystem handles uncertainty about the model itself.

The subsystem distinguishes:

| Uncertainty | Example |
|---|---|
| Parameter | Is the mean 5.2 or 5.8? |
| Structural | Is A connected to B or C? |
| Model family | Gaussian or heavy-tailed? |
| Prior | How sensitive is the result to prior selection? |
| Observation | Are measurements noisy or incomplete? |
| Misspecification | Is the underlying model missing an important relationship? |

### 66.2 Required capabilities

- Bayesian model averaging.
- Model posterior distributions.
- Prior sensitivity analysis.
- Likelihood sensitivity analysis.
- Structural sensitivity analysis.
- Identifiability analysis.
- Model comparison and selection.
- Robust Bayesian inference.
- Alternative-model exploration.

### 66.3 Bayesian model averaging

The system must be able to calculate:

\[
p(\theta\mid D)
=
\sum_m p(\theta\mid D,M_m)\,p(M_m\mid D)
\]

where \(M_m\) ranges over the candidate models and the model posterior is

\[
p(M_m\mid D)
=
\frac{p(D\mid M_m)\,p(M_m)}
{\sum_{m'} p(D\mid M_{m'})\,p(M_{m'})}.
\]

This preserves uncertainty about which model is appropriate instead of silently committing to one. Bayesian inference under a misspecified model can produce unreliable conclusions; averaging is the principled mitigation.

### 66.4 Conclusion stability analyzer

A conclusion stability analyzer must report whether a conclusion survives reasonable changes to assumptions, priors, and model structures.

A result that disappears after a minor modeling change must not be presented with the same confidence as one that remains stable. The analyzer output is a stability verdict over a declared perturbation set: stable, sensitive, or unstable, together with the perturbation that moves the conclusion when one exists.

### 66.5 Formal targets

The Lean 4 formalization must cover, on finite discrete models:

- The BMA mixture of normalized posteriors with weights summing to one is normalized.
- The model posterior over a finite model set is normalized.
- The total variation distance from the BMA mixture to any component posterior is at most the total weight of the other components.
- A posterior over a finite support with positive likelihoods is continuous in the prior, and in particular a prior perturbation bound: perturbing the prior within a declared neighborhood moves the posterior by at most a computable bound.

### 66.6 Implementation requirements

- Sensitivity analyses operate over declared perturbation sets; the perturbation set is part of the reported result.
- Model comparison must report the model posterior, not only a point winner.
- No selection may hide averaging: when more than one model has non-negligible posterior mass, the BMA result must be available.

## 67. PRN-Causal: causal reasoning

### 67.1 Purpose

A factor graph is not automatically a causal graph. Causal reasoning gets its own subsystem with its own representation, rather than overloading the existing graph.

The subsystem distinguishes the three levels of causation:

Level 1, Association:

\[
P(Y\mid X)
\]

What does observing X tell us about Y?

Level 2, Intervention:

\[
P(Y\mid do(X))
\]

What happens when X is deliberately changed?

Level 3, Counterfactual:

\[
P(Y_x\mid X=x',Y=y')
\]

What would have happened if something had been different?

These levels require different assumptions and information. Observational correlations alone do not establish intervention or counterfactual conclusions, and the subsystem must never report a Level 2 or Level 3 quantity as if it were a Level 1 quantity.

### 67.2 Required capabilities

- Structural causal models.
- Causal directed acyclic graphs.
- Structural equations.
- Confounding analysis.
- Intervention operators.
- Counterfactual reasoning.
- Causal identification.
- Causal effect estimation.
- Hidden-variable causal models.
- Causal discovery.
- Identification bounds when a precise causal effect cannot be identified: the subsystem must return bounds rather than invent a point estimate.

### 67.3 Representation

A structural causal model over finite variables is a list of variables, each with an exogenous-noise variable and a structural equation mapping the noise and the variable's parents to its value. The induced joint distribution factorizes over the causal directed acyclic graph.

### 67.4 Identification

- The truncated factorization theorem for interventions: removing the incoming edges of the intervened variables and renormalizing yields the interventional distribution.
- The backdoor adjustment formula as an identification transformation with its stated conditions.
- Lean must verify selected causal identification transformations and their assumptions; a transformation applied outside its stated conditions is a failure, not a shortcut.
- When an effect is not identified, the subsystem returns an identification interval with sound endpoints, or reports UNSUPPORTED when even bounds cannot be established.

### 67.5 Formal targets

The Lean 4 formalization must cover, on finite discrete structural causal models:

- The interventional distribution produced by graph surgery is normalized.
- The truncated factorization equals the backdoor adjustment formula when the backdoor conditions hold.
- The counterfactual distribution obtained by abduction, action, and prediction is a normalized distribution.
- The returned identification interval contains the true effect whenever the bound construction's assumptions hold.

## 68. PRN-Decision: decision theory and value of information

### 68.1 Purpose

The computation controller decides where computational resources go. The decision subsystem answers a different question: what the system should actually do with the information it has calculated.

### 68.2 Required capabilities

- Utility functions.
- Loss functions.
- Expected utility maximization.
- Risk-sensitive decision-making.
- Constrained decision optimization.
- Sequential decision-making.
- Influence diagrams.
- Expected value of information.
- Expected value of sample information.
- Decision sensitivity analysis.

### 68.3 Expected utility

For outcomes \(o_i\) with probabilities \(P(o_i\mid a)\) and utilities \(U(o_i)\):

\[
EU(a)=\sum_i P(o_i\mid a)\,U(o_i)
\]

The worked example of this section. Suppose PRN estimates three possible outcomes:

| Outcome | Probability | Utility |
|---|---|---|
| A | 0.70 | 100 |
| B | 0.20 | 30 |
| C | 0.10 | -100 |

Then the expected utility of the action is \(EU(a)=0.70\cdot100+0.20\cdot30+0.10\cdot(-100)=66\). This value is the regression anchor for the implementation's expected-utility kernel.

The subsystem selects the action maximizing expected utility over the declared action set, and reports ties.

Risk-sensitive decision-making parameterizes utility curvature, for example with exponential utility \(U_\lambda(o)=\frac{1-e^{-\lambda o}}{\lambda}\), and must report the sensitivity of the chosen action to \(\lambda\).

### 68.4 Value of information

The expected value of information is

\[
\mathrm{VOI}(F)
=
\mathbb E_{f}
\left[
\max_a \mathbb E[ U\mid f, a]
\right]
-
\max_a \mathbb E[U\mid a],
\]

for an information source \(F\) with observations \(f\). The subsystem must also determine whether acquiring additional information is worth its cost, which connects to Bayesian experimental design and influence diagrams.

### 68.5 Active information acquisition

The subsystem must be able to determine:

- Which measurement would be most informative.
- Which experiment would best distinguish competing hypotheses.
- Which additional observation would reduce uncertainty.
- Which experiment is worth its computational or financial cost.
- When to stop gathering information.

Maximizing information gain and maximizing decision utility are not always the same objective. The subsystem must support both: an information-gain objective (for example mutual information) and a decision-utility objective (expected value of information), and must report which objective drove a recommendation.

This gives PRN the ability to reason not only about what it knows, but about what it should investigate next.

### 68.6 Formal targets

The Lean 4 formalization must cover, on finite action, outcome, and observation sets:

- Expected utility is linear in the outcome distribution.
- An optimal action exists over a finite action set.
- The expected value of information is non-negative.
- Backward induction over a finite-horizon sequential decision problem yields an optimal policy.
- The stopping rule that halts when the expected value of the next observation is at most its cost never accepts a negative-value observation.

## 69. PRN-SBI: simulation-based inference

### 69.1 Purpose

The architecture includes energy models, variational inference, Monte Carlo, and learned inference. It lacks an inference pathway for situations where the likelihood function cannot be evaluated.

Suppose a scientific simulator generates observations:

\[
x\sim S(\theta)
\]

but evaluating

\[
p(x\mid\theta)
\]

is impossible or prohibitively expensive. Simulation-based inference estimates the posterior using simulator-generated data instead.

### 69.2 Required capabilities

- Approximate Bayesian Computation.
- Neural Posterior Estimation.
- Neural Likelihood Estimation.
- Neural Ratio Estimation.
- Sequential simulation-based inference.
- Adaptive simulation allocation.
- Simulation-budget optimization.

These methods give PRN access to complex scientific models that conventional likelihood-based methods cannot conveniently handle.

### 69.3 Integration contract

- SBI integrates through the existing inference interface (section 8) rather than replacing the existing inference algorithms.
- SBI methods are approximate by construction; every SBI result must carry the approximation information required by section 39 result types.
- The diagnostics subsystem (section 65) must be able to test SBI approximations for calibration and for sensitivity to simulation mismatch.

### 69.4 Formal targets

The Lean 4 formalization must cover, on finite parameter and observation spaces:

- The ABC posterior with a uniform kernel of tolerance \(\varepsilon\) is a normalized distribution for every positive \(\varepsilon\).
- The ABC posterior converges pointwise to the true posterior as the tolerance tends to zero on a finite observation space.
- The ABC acceptance probability equals the prior predictive probability of the tolerance ball, making rejection sampling's acceptance rate computable.

## 70. PRN-Certificates: approximation assurance

### 70.1 Purpose

The specification requires explicit numerical errors, approximation information, and proof status. This section extends that requirement into a dedicated approximation-assurance framework, and is a primary differentiator of PRN among approximate systems.

### 70.2 Required record

Every approximate result must attempt to provide:

- A bound on approximation error.
- Bias information.
- Variance information.
- Convergence diagnostics.
- The conditions required for the guarantee.
- The confidence level, where applicable.
- A formal certificate when one can be established.

For example, for an approximate posterior \(q\) and a target posterior \(p\):

\[
d(q,p)\leq\epsilon
\]

with the distance, the bound, and the conditions under which the bound holds all recorded.

### 70.3 The three situations

The system must distinguish three situations and never present one as another:

1. **Certified**: a formal bound is established under stated conditions, verified by the Lean kernel where a Lean proof exists.
2. **Measured**: an error estimate is reported from measurements, with its variance and the measurement conditions; it is not a guarantee.
3. **None**: no bound or estimate is available; the result must be marked as unguaranteed, and downstream consumers must be able to refuse unguaranteed results.

### 70.4 Formal targets

The Lean 4 formalization must cover, on finite discrete distributions:

- The three-way classification as a type-level distinction: a certified record can only be constructed with a proof term.
- If every cell error is at most \(\epsilon\) in the appropriate norm, the induced distance between the distributions is at most the corresponding function of \(\epsilon\); specifically, total variation is at most half the \(L^1\) cell error sum.
- Composing certified bounds preserves certification: the distance from a doubly-approximated quantity is at most the sum of the bounds.

### 70.5 Implementation requirements

- Approximation assurance composes with the existing result and diagnostic types (section 39); a result that carries a certificate reports its status as certified without overloading the proof status of any theorem.
- The certificate subsystem is the single authority for the certified, measured, and unguaranteed vocabulary; other subsystems consume it rather than inventing parallel vocabularies.

---

# Part XIX. Geometric and specialized mathematical reasoning

The v0.5 architecture upgrade targets the strongest published systems in machine mathematical reasoning. The reference competitor is AlphaGeometry2 (AG2), whose published 2025 results report an 84% solution rate over IMO geometry problems from 2000 through 2024 and 88% coverage by its formal problem language.

Part XIX adds seven components to the architecture: the general geometric reasoning subsystem (PRN-GEO), the auxiliary construction search (PRN-ACS), the inequality and constraint reasoning engine (PRN-ICR), the mathematical input understanding system (PRN-MIU), the collaborative proof search architecture (PRN-CPS), the synthetic mathematics factory (PRN-SMF), and the mathematical specialization layer (PRN-NT, PRN-COM, PRN-TOP, PRN-ANA, PRN-ALG, PRN-MPH).

Every component follows the Part I separation principle and the Part XII measurement discipline. None of them replaces an existing subsystem; each is a specialist engine beneath the existing mathematical reasoning system.

## 71. The competitive target class

### 71.1 What the target achieves

AG2 combines:

- A learned model that proposes useful geometric constructions.
- A symbolic deduction engine.
- Multiple search trees that share useful discoveries.
- Large-scale synthetic mathematical training data.
- Specialized algebraic reasoning.

The published improvements were architectural rather than the product of a larger network alone. PRN must meet that architectural bar and exceed it under Part XII measurement discipline.

### 71.2 Published limitations and the corresponding PRN requirements

| AG2 limitation (as published) | PRN requirement |
|---|---|
| 3D geometry | Full spatial geometry (section 72.3) |
| Geometric inequalities | Dedicated inequality reasoning (section 74) |
| Nonlinear equations | Nonlinear symbolic solvers (sections 72.2 and 74) |
| Arbitrary numbers of points | Variable-cardinality geometry (section 72.1) |
| Limited projective geometry | Projective reasoning (section 72.2) |
| Missing inversion machinery | Native inversion reasoning (section 72.2) |
| Limited radical-axis machinery | Advanced circle geometry (section 72.2) |

### 71.3 Measurement contract

- The benchmark target is the IMO geometry corpus from 2000 through 2024 under identical problem definitions.
- Every comparison row states its problem definition and its independent reference under the section 46.2 discipline; no self-graded evaluation.
- Surpassing the published numbers is the stated aim; removing the listed restrictions is the stated requirement.

## 72. PRN-GEO: general geometric reasoning subsystem

PRN-GEO is a collection of specialist engines, not a replacement for PRN's existing mathematical engine.

### 72.1 Geometric semantic representation

The subsystem has a native mathematical representation of geometric objects.

| Objects | Capabilities |
|---|---|
| Points | Position, incidence, identity |
| Lines | Direction, intersection, parallelism |
| Circles | Radius, center, tangency |
| Conics | Ellipses, parabolas, hyperbolas |
| Planes | Intersections, orientation |
| Spheres | Spatial relationships |
| Polygons | Angles, areas, boundaries |
| Curves | Parametric and implicit representations |
| Surfaces | Spatial geometry |
| Transformations | Rotation, reflection, inversion, projection |

The representation must also carry geometric relationships:

- Collinearity.
- Concurrency.
- Perpendicularity.
- Parallelism.
- Similarity.
- Congruence.
- Tangency.
- Cyclicity.
- Geometric ratios.
- Directed angles.
- Loci.
- Incidence.
- Symmetry.
- Orientation.

These relationships need exact mathematical semantics, including degeneracy conditions. A line intersecting another line at infinity, a zero-length segment, and three coincident points must not be treated as ordinary geometric cases; degeneracy is an explicit, checked part of every object and every relation.

The representation must support an arbitrary number of points (variable cardinality), removing the AG2 point-count restriction.

### 72.2 The four reasoning engines

**Synthetic geometry engine.** Reasoning through geometric relationships and theorem-based deductions. Methods: the full-angle method, the area method, Ceva's theorem, Menelaus' theorem, power of a point, similar triangles, circle theorems, and geometric transformations.

**Analytic geometry engine.** Converting geometric problems into algebraic representations. Methods: Cartesian coordinates, complex numbers, barycentric coordinates, trilinear coordinates, vector geometry, homogeneous coordinates, and matrix transformations.

**Algebraic geometry solver.** Handling difficult geometric constraints. Methods: Groebner bases, Wu's method, polynomial elimination, resultants, exact polynomial solving, and algebraic equivalence checking.

**Projective and transformational geometry engine.** Methods: projective transformations, inversion, duality, cross-ratios, radical axes, polarity, and advanced conic geometry.

The engines must be independently developed and must be able to solve the same problem using different mathematical representations. They must exchange results, partial deductions, and proof candidates through the shared proof-state graph (section 76). This gives PRN several independent approaches to a difficult theorem.

The formal boundary follows Part V unchanged: selected geometric theorems and construction lemmas are proved in Lean with their degeneracy conditions in the hypotheses, and a geometric claim is never reported PROVEN without kernel acceptance.

### 72.3 Spatial geometry

The subsystem covers full spatial geometry: planes and spheres as first-class objects, three-dimensional incidence, and the spatial analogues of the section 72.1 relationships. This removes the AG2 3D-geometry restriction.

## 73. PRN-ACS: auxiliary construction search

A major difficulty in olympiad geometry is determining which additional geometric object should be introduced. PRN-ACS is the engine that proposes those constructions.

It automatically proposes constructions such as:

- Additional points.
- Intersections.
- Midpoints.
- Perpendicular lines.
- Parallel lines.
- Circles.
- Tangents.
- Cevians.
- Altitudes.
- Medians.
- Angle bisectors.
- Inversion centers.
- Projective transformations.

The search engine evaluates constructions according to their expected usefulness:

\[
S(c)= w_1 G(c)+w_2 R(c)+w_3 D(c)-w_4 C(c)
\]

Where:

- \(G(c)\): expected progress toward the goal.
- \(R(c)\): useful relationships generated.
- \(D(c)\): potential for new deductions.
- \(C(c)\): computational cost.

The scoring model is learned and empirically evaluated under Part XII discipline.

The engine must also support nonconstructive problems, moving constructions, and geometric loci.

## 74. PRN-ICR: inequality and constraint reasoning

PRN-ICR is much broader than simple algebraic inequality manipulation.

Required capabilities:

- Polynomial inequalities.
- Rational inequalities.
- Multivariable inequalities.
- Geometric inequalities.
- Optimization under constraints.
- Nonlinear equation systems.
- Quantifier elimination.
- Semialgebraic reasoning.
- Exact feasibility checking.
- Counterexample generation.

Mathematical methods:

- Cylindrical algebraic decomposition.
- Sum-of-squares methods.
- Positivstellensatz certificates.
- Interval-based rigorous bounds.
- Polynomial optimization.

For a difficult inequality, PRN may generate a candidate proof using one method, find a counterexample using another, and formally verify the final result. A certified refutation (a valid counterexample) is as strong a result as a certified proof, and must be reported with equal prominence.

This directly addresses the geometric-inequality limitation published for AG2.

## 75. PRN-MIU: mathematical input understanding

PRN-MIU translates raw mathematical input into the existing structured mathematical representation of section 12.

Accepted input:

- Natural-language mathematical problems.
- Geometric diagrams.
- Handwritten equations.
- Printed mathematical notation.
- Tables.
- Graphs.
- Mathematical figures.
- Combinations of text and diagrams.

A diagram is not automatically mathematically accurate. The subsystem must distinguish:

| Level | Content |
|---|---|
| 1 | Facts explicitly stated in the problem |
| 2 | Relationships extracted from diagram labels |
| 3 | Visual estimates |
| 4 | Mathematically inferred relationships |
| 5 | Unverified hypotheses |

This prevents a drawing that merely looks like a right triangle from becoming an assumed right triangle. Only level 1 content may enter a proof without further verification; level 2 through level 5 content must be marked with its level and must be either verified or refused before it can support a claim.

## 76. PRN-CPS: collaborative proof search

PRN-CPS coordinates multiple independent search agents:

| Agent | Responsibility |
|---|---|
| Synthetic agent | Geometric proof discovery |
| Algebraic agent | Algebraic transformations |
| Coordinate agent | Coordinate-based solutions |
| Construction agent | Auxiliary construction search |
| Inequality agent | Inequality proofs |
| Formal agent | Lean proof synthesis |
| Counterexample agent | Finding invalid conjectures |
| General reasoning agent | Problem decomposition |

The agents share a common proof-state graph. The graph stores:

- Proven intermediate statements.
- Candidate lemmas.
- Useful constructions.
- Failed strategies.
- Counterexamples.
- Subgoal dependencies.
- Search history.
- Proof certificates.

Cross-problem knowledge transfer is a first-class capability. When PRN discovers that a particular construction repeatedly helps with a family of geometric problems, it must recognize the pattern, formulate a general lemma or strategy, verify it, and make it available to future searches. An unverified transferred lemma stays a candidate; the verification boundary of Part V applies to knowledge transfer unchanged.

The existing computation controller (Part IX) allocates resources across these agents without replacing its current responsibilities.

## 77. PRN-SMF: synthetic mathematics factory

PRN-SMF is the generalized mathematical data-generation infrastructure.

It generates:

- Random mathematical structures.
- Valid geometric configurations.
- Theorem statements.
- Proof candidates.
- Intermediate lemmas.
- Counterexamples.
- Difficult boundary cases.
- Equivalent mathematical problems.
- Problems with multiple valid proof methods.

The factory has a difficulty curriculum:

\[
D_1 < D_2 < D_3 < \cdots < D_n
\]

Difficulty depends on:

- Number of variables.
- Number of dependencies.
- Construction depth.
- Proof length.
- Number of required deductions.
- Search branching factor.
- Mathematical abstraction.
- Number of interacting constraints.

Every generated training target has independently validated ground truth wherever possible. A generator whose own candidate answer is the only reference teaches the system its own mistakes; such targets must be marked unvalidated and excluded from training claims.

## 78. The mathematical specialization layer

The MathBench categories of section 46 are benchmark categories; this layer gives them matching specialist engines as siblings beneath the existing mathematical reasoning system.

**PRN-NT: number theory.** Diophantine equations, modular arithmetic, prime distribution, congruences, p-adic methods, and integer optimization.

**PRN-COM: combinatorics.** Extremal combinatorics, graph theory, counting, Ramsey theory, combinatorial optimization, and generating functions.

**PRN-TOP: topology and geometry.** Point-set topology, algebraic topology, differential geometry, manifolds, homology, and homotopy.

**PRN-ANA: advanced analysis.** Measure theory, functional analysis, complex analysis, real analysis, operator theory, and distribution theory.

**PRN-ALG: abstract algebra.** Groups, rings, fields, modules, representation theory, category theory, and algebraic structures.

**PRN-MPH: mathematical physics.** Differential geometry, tensor analysis, variational principles, mathematical mechanics, and field equations.

Each engine uses the shared expression representation (section 13), the shared verification boundary (Part V), and the shared proof-state graph (section 76). Identifying a benchmark category is not the same as having a powerful engine for it; the specialization layer exists so that every MathBench category points at a real engine.

# Part XX. Autonomous self-improvement (PRN-SI)

The v0.6 extension adds the self-improvement subsystem specified by PRN-SI-001 (self improvement idea.md): an autonomous process that analyzes the PRN implementation, develops candidate improvements, and integrates them only through an independent acceptance controller. The authoritative source document is PRN-SI-001. This part binds that document to the repository architecture: the Lean theorem base, the acceptance controller in the authoritative tree, and the isolated agent workspace as a separate top-level directory.

The subsystem applies the Part I separation principle in its strongest form. Learned components propose. The acceptance controller, the Lean kernel, and the evaluation gates dispose. The hypothesis model and every other learned component of the agent are outside the trusted computing base.

## 79. PRN-SI: autonomous mathematical and computational self-improvement

### 79.1 Purpose

PRN-SI gives PRN the ability to improve its own mathematical and computational capabilities autonomously: to discover algorithms, develop mathematical methods, improve numerical behavior, expand the verified problem domain, and reduce computational cost, without weakening independently established correctness guarantees.

The subsystem must not rely on its own judgment as the final authority on correctness. Correctness is defined by the authoritative specification set and checked by Lean and the independent evaluation battery, never by the agent's assertions.

### 79.2 Required capabilities

- Analysis of the existing implementation: architecture, algorithms, proof coverage, numerical methods, complexity, benchmark results, and known limitations.
- Identification of improvement opportunities: inefficiencies, correctness weaknesses, unsupported problem classes, and generalization gaps.
- Formulation of falsifiable improvement hypotheses with expected gains, potential regressions, proof obligations, and evaluation procedures.
- Development of candidates in the isolated agent directory, never in the authoritative tree.
- Construction of formal correctness arguments in Lean for applicable obligations.
- Submission to the independent acceptance controller of section 80.
- Recording of the complete improvement history with reproducibility records.

Parameter tuning and ordinary code optimization are permitted but do not by themselves satisfy the research objective. The long-term objective is improvement at the algorithmic and mathematical level.

### 79.3 Mathematical definition of improvement

Let \(P_n\) denote the authoritative implementation at generation \(n\). The agent produces a candidate \(P_{n+1}^{*}\) from the current implementation, the specification set, the Lean environment, the verification system, and the benchmark battery. The candidate is experimental until acceptance:

\[
P_{n+1}=\operatorname{Accept}(P_{n+1}^{*})\quad\text{or}\quad P_{n+1}=P_{n}.
\]

Correctness \(\operatorname{Correct}(P,S)\) means that the implementation satisfies every applicable obligation of the authoritative specification set within its declared assumptions and supported input domains. Correctness is never defined by benchmark performance or by the agent's own claims.

The verified capability domain \(\mathcal{D}_v(P,S)\) is the set of problem instances for which an implemented operation exists, has an authoritative specification, has established correctness obligations, and has documented supported inputs. Capability expansion is a primary objective:

\[
\mathcal{D}_v(P_n,S)\subsetneq\mathcal{D}_v(P_{n+1},S).
\]

The performance vector is

\[
Q(P)=\langle T(P),M(P),W(P),E(P),G(P)\rangle
\]

with execution time, memory consumption, computational work, numerical error, and scalability. Evaluation is multi-objective. A weighted score that lets a correctness violation be compensated by any performance metric is prohibited.

A candidate is a valid improvement when it satisfies every mandatory correctness requirement and achieves at least one of:

| Kind | Criterion |
|---|---|
| A. Capability | Expands the verified capability domain or enables a previously unsupported problem class. |
| B. Computational | Improves declared performance objectives without violating mandatory regression limits. |
| C. Numerical | Improves precision, stability, or certified approximation guarantees. |
| D. Verification | Strengthens formal guarantees, increases coverage, or reduces the trusted computing base. |
| E. Generalization | Correctly handles a broader range of inputs, structures, or models. |

### 79.4 Autonomy levels and milestones

| Level | Requirement |
|---|---|
| SI-A1 | Autonomous analysis: the agent identifies limitations and proposes opportunities. |
| SI-A2 | Autonomous experimentation: the agent implements and evaluates candidates in isolation. |
| SI-A3 | Autonomous mathematical development: the agent produces derivations and Lean proofs. |
| SI-A4 | Autonomous discovery: the agent finds improvements not supplied by its developers. |
| SI-A5 | Autonomous iterative improvement: full cycles, including acceptance, under fixed external rules. |

| Milestone | Required demonstration |
|---|---|
| SI-M1 | The agent independently identifies an existing PRN limitation. |
| SI-M2 | The agent develops and implements a candidate improvement. |
| SI-M3 | The agent produces independently checked Lean proofs for applicable obligations. |
| SI-M4 | A reproducible improvement against the baseline is demonstrated. |
| SI-M5 | An algorithmic or mathematical improvement not explicitly supplied by developers is discovered. |
| SI-M6 | The verified problem domain expands. |
| SI-M7 | A complete improvement cycle runs without human intervention in individual steps. |
| SI-M8 | Successful cycles repeat while preserving correctness guarantees. |

The implementation of this part must reach SI-M1 and SI-M2 in its first wave: the experiment of section 84.5 must record an agent-identified limitation and an independently evaluated candidate.

### 79.5 The declared campaign goal

The improvement campaign operates under a declared goal, PRN-SI-GOAL-002: maximize speed and thinking accuracy.

The goal is a declared target-specific objective within section 79.3's multi-objective evaluation. Its two objective components are taken from the performance vector: execution time \(T\) and the thinking-accuracy error \(E\), the numerical error of the reasoning outputs, both lower-is-better. Speed is the cost of computation; thinking accuracy is the fidelity of the reasoning product itself, measured as the discrepancy of PRN's inference and mathematical outputs against an independent reference on the declared evaluation domain.

A candidate advances the goal when it strictly improves at least one of the two objective components and regresses neither component beyond the declared regression limit of the goal record. The declared campaign record carries both regression limits at one (the no-regression campaign: no regression purchased in either direction), and that value is the hypothesis of the transitivity and campaign-chain theorems of section 83; larger limit factors compose multiplicatively across chained advances and are outside those theorems. The regression limits are declared policy data of the authoritative goal record, fixed before evaluation, and they bind both directions: a speed improvement may not purchase a thinking-accuracy regression beyond the limit, and an accuracy improvement may not purchase a speed regression beyond the limit. The goal is a pair, never a scalar: no weighted score of \(T\) and \(E\) may substitute for the two-component analysis, and no score may compensate a failed correctness check.

The goal governs three places and nothing else: hypothesis selection (the goal-relevance of a hypothesis is declared feature data of its specification), the improvement gate in goal mode (section 80.5), and the improvement ledger (every goal-directed cycle records the goal and its advance decision). The goal never defines correctness, never weakens a check, and never bypasses acceptance; a goal-advancing candidate that fails any correctness check is rejected exactly as before.

## 80. The acceptance controller

### 80.1 The six checks

The acceptance predicate is the conjunction

\[
\operatorname{Accept}(c)=C_m(c)\land C_l(c)\land C_i(c)\land C_n(c)\land C_e(c)\land I(c)
\]

where the checks evaluate, in order: mathematical correctness of the candidate against the authoritative specifications, the Lean gate (compilation with zero unproven obligations and audited axioms), applicable implementation refinement obligations, applicable numerical contracts, the independent empirical battery, and demonstrated improvement. A check that does not apply to the candidate must be recorded as not applicable with a justification; silently skipping a check is prohibited.

### 80.2 Mandatory conditions

Acceptance additionally requires, without exception:

1. No established correctness guarantee is silently weakened.
2. No existing verified capability is silently removed.
3. All required proofs pass independent checking.
4. All mandatory regression tests pass.
5. All performance claims are reproducible.
6. All changed assumptions are declared.
7. All unresolved limitations are reported.
8. The candidate demonstrates an actual improvement of a kind of section 79.3.

### 80.3 Rejection semantics and the no-compensation rule

A rejected candidate must not modify the authoritative implementation in any way. Failure of any single check rejects the candidate, regardless of performance measurements, scores, or the number of other checks passed.

The controller evaluates multi-objectively. A candidate that is dominated (strictly worse in one performance component and no better in any other) is rejected as an improvement regardless of any weighted score. A candidate that Pareto-improves the baseline while preserving every correctness guarantee is a valid computational improvement. No scalar score may replace this analysis, and no score may compensate a failed correctness check.

### 80.4 Independence

The acceptance controller is part of the authoritative tree and is never called from inside the agent's evaluation of its own candidate. The controller consumes the candidate artifact and the evaluation reports; it must not consume the agent's self-assessment as evidence.

### 80.5 The goal mode of the improvement gate

When a campaign goal is declared for a candidate, the improvement gate I is strengthened: the candidate must demonstrate its improvement kinds as before and additionally advance the goal, evaluated by the authoritative goal-advance predicate over the two recorded performance components (strict improvement in execution time or in the thinking-accuracy error, with neither component regressed beyond the goal record's declared regression limit). The goal mode is a strengthening, never a weakening: acceptance under the goal implies acceptance without it, every correctness check is untouched by the goal, and a goal-advancing candidate that fails any correctness check is rejected with the same no-compensation rule as always. The decision records the goal, the advance verdict, and the two-component evidence.

When no goal is declared, the controller evaluates exactly the predicate of section 80.1 and nothing changes.

## 81. The isolated agent environment and trust boundary

### 81.1 The separate agent directory

All experimental development happens in a separate top-level directory of the repository, `si_agent/`, outside the authoritative `prn_core` tree. The directory contains the ML hypothesis model of section 82, the candidate construction logic, the cycle runner, and its own test suite `si_agent/tests/`. Testing the learned components is a first-class activity of the directory, with the same determinism, pinning, and documentation rules as the rest of the repository.

The authoritative tree never imports `si_agent`. The dependency direction is one-way: the agent imports the acceptance controller and the evaluation interfaces it needs. The agent directory is thus untrusted code that is nonetheless subject to the same engineering standards.

### 81.2 Write permissions

The agent may freely modify its own directory. The agent must not hold write access to:

- The authoritative `prn_core` tree.
- The Lean kernel, toolchain, or trusted verification infrastructure.
- The authoritative specifications (`design.md`, `standard.md`, `doc standard.md`).
- The acceptance controller and its policy.
- Benchmark definitions and reference data.
- Trusted evaluation scripts.

Proposed changes to those artifacts are recorded as candidate patches and reach the authoritative tree only through acceptance promotion.

### 81.3 Provenance and bypass-freedom

Every candidate artifact carries its provenance, and the acceptance decision is a function of the artifact and its evaluation only, never of the provenance or of the model that produced the artifact. For every proposal function the agent might realize, including an arbitrary or adversarial one, an artifact that fails acceptance never reaches the authoritative implementation. This bypass-freedom property is formalized in Lean (section 83) and tested in Python (section 84.3).

## 82. The learned hypothesis model

### 82.1 Role

The hypothesis model is a learned scoring function over improvement hypotheses: it ranks identified opportunities by predicted improvement value under declared feature families (limitation severity, affected subsystem locality, the two goal-directed expected gains, the expected capability gain, estimated verification cost, and regression risk). It selects which hypothesis to develop first. It never decides acceptance, never evaluates its own candidate, and never defines correctness.

Under the campaign goal of section 79.5, the schema declares one expected-gain feature per goal component: the expected speed gain and the expected thinking-accuracy gain. A hypothesis that declares neither goal-directed gain remains in the bank and ranks, but it cannot be selected as the goal-directed cycle's target, because its declared features state no expected advance of the campaign's two components.

### 82.2 Required behavior

- Deterministic inference and training under fixed seeds, pinned versions, and declared precision.
- Feature families and their normalization are declared data, not hidden constants.
- The model's parameters, the training corpus, and the training configuration are recorded with every use.
- Training data with a self-referential ground truth (the model's own candidate answer as the only reference) is prohibited by PRN-SI-001 and by section 77's validated-ground-truth rule.

### 82.3 Training data discipline

Initial training uses seeded synthetic cycles with independently computed outcome labels (for example, simulated acceptance decisions generated from the acceptance predicate itself, not from the model). As the improvement ledger grows, recorded real outcomes replace synthetic ones. The provenance of every training row is recorded.

For goal-directed cycles the corpus labels are the goal-mode acceptance decisions: the same acceptance predicate with the declared campaign goal, so the learned ranking tracks what the authoritative controller will accept under the goal, computed independently of the model.

## 83. Lean theorem targets

The Lean 4 formalization must cover, over the finite rational model of the acceptance process:

- The proof-status vocabulary (proven, conditional, empirically validated, unproven, invalid) and the correctness predicate: an obligation list containing an unproven or invalid status does not satisfy correctness, and correctness is preserved under monotone strengthening of proven obligations.
- The acceptance decomposition: acceptance implies each of the six checks individually.
- The no-compensation theorem: for every positive weight vector, a candidate with a failed correctness check is not accepted regardless of its weighted performance score, with an explicit witness.
- Rejection preservation: a rejected candidate leaves the authoritative implementation unchanged.
- Bypass-freedom: for every proposal function, including adversarial ones, a candidate that fails acceptance never modifies the authoritative implementation.
- Capability-domain monotonicity: under the mandatory preservation condition, the verified capability domain never shrinks across accepted generations.
- Pareto dominance: strict dominance on the rational performance vector is irreflexive and transitive.
- Valid-improvement classification: capability expansion with preserved correctness is a valid capability improvement, and strict Pareto improvement with preserved correctness is a valid computational improvement.
- The campaign goal: the goal-advance predicate over the two rational objective components (execution time and thinking-accuracy error) is decidable, irreflexive, and transitive on the two-component order under the declared no-regression campaign (both declared limits one, the declared record's values; larger limits compose multiplicatively); goal advance decomposes into a strict improvement in one component with the other within the declared regression limit; goal-mode acceptance implies acceptance (the goal strengthens the improvement gate and never weakens a correctness check); the no-compensation rule survives the goal (a goal-advancing candidate with a failed correctness check is rejected regardless of any weighted score of the two components); and the campaign objective strictly improves across accepted goal-advancing generations without either component regressing beyond the limits.
- The incremental cell-reuse identities of the correction loop: over the multiplicative factor-list weight (the product of the factor potentials over an assignment, defined locally over the same frozen factor structures because the frozen jointWeight aggregates by summation), the appended-factor identity (the weight of a list with one factor appended equals the cached list product times the appended factor's weight) and the replaced-factor identity (the product of a list with one factor replaced times the replaced factor's weight equals the original product times the replacement's weight) hold for every finite factor list and assignment, and the product of non-negative factors is non-negative; these are the machine-checked statements that the third goal-directed cycle's cell reuse reconstructs the direct product of the corrected factor list exactly.

The modeling assumptions (finite obligation lists, rational performance components, evaluation as explicit records) are the same style as Parts I through XVIII: the formalization states its finite-domain assumptions in every module header.

## 84. Implementation requirements

### 84.1 Authoritative acceptance side

- `prn_core/si/acceptance.py`: the acceptance controller. Evaluates the six checks from the recorded gate inputs (`SiGateInputs`); returns the decision with per-check evidence; enforces the not-applicable justification rule. In goal mode (a declared campaign goal passed with the gate inputs) the improvement gate additionally requires the goal advance and the decision records the goal, the advance verdict, and the two-component evidence.
- `prn_core/si/records.py`: the reproducibility record (source hashes, toolchain versions, seeds, benchmark parameters, results) and the improvement ledger that preserves the complete history.
- `prn_core/si/goal.py`: the authoritative campaign-goal record and the goal-advance predicate over the two recorded performance components, the Python mirror of the Lean goal functions of `formal/PrnCore/SI/Goal.lean`: the declared goal identity (PRN-SI-GOAL-002, maximum speed and thinking accuracy), the two objective components (execution time and thinking-accuracy error), and the declared regression limits that bind both directions.

### 84.2 The agent directory

- `si_agent/hypotheses.py`: the hypothesis space and feature extraction from repository diagnostics.
- `si_agent/candidates/`: the developed candidate artifacts, each carrying its preserved baseline snapshot, the candidate implementation, the differential battery, the timing comparison, and the idempotent anchored promotion mechanics.
- `si_agent/hypothesis_model.py`: the JAX hypothesis scorer of section 82.
- `si_agent/training.py`: seeded training on validated-outcome rows.
- `si_agent/runner.py`: the cycle driver of section 84.4, calling the acceptance controller one-way.
- `si_agent/tests/`: the directory's own test suite, run in CI.

### 84.3 Testing requirements

- The acceptance controller must be tested on every check failing individually, on acceptance, on the not-applicable justification rule, and on the no-compensation rule (a high score with a failed correctness check is rejected).
- The bypass-freedom property must be tested in Python: the runner must demonstrably leave the authoritative tree unchanged for a rejected candidate.
- The hypothesis model must be tested for training and inference determinism, ranking invariance, and guard behavior on empty and malformed inputs.

### 84.4 The improvement cycle

The runner executes the PRN-SI-001 stages: analyze, select, hypothesize, specify, develop, prove, evaluate, compare, decide, integrate, record. A stage failure returns the cycle to recording without touching the authoritative tree. Every cycle's full record is appended to the ledger. (The goal-directed runners of the second and third cycles execute the evaluate stage before the analyze stage so each limitation report consumes the battery's own measurements — the second cycle's NaN count, the third cycle's structural enumeration counts; the deviation is disclosed in each runner's module header and each record remains the complete cycle.)

### 84.5 First-cycle experiment

`experiments/exp03_self_improvement.py` must run one complete improvement cycle against the live repository: an agent-identified limitation, a candidate developed in the agent directory, independent evaluation through the acceptance controller, the recorded decision, and, when the candidate is accepted, the measured improvement against the baseline. The experiment is a CI gate and its artifacts are the first evidence rows for SI-M1 and SI-M2.

### 84.6 Documentation

The Lean-to-JAX correspondence table gains the PRN-SI rows, the goal rows, and the correction-loop reuse rows. The onboarding architecture document gains the agent boundary and the goal-directed cycle paragraphs. Registry entries cover the new Python functions.

### 84.7 The goal-directed second cycle experiment

`experiments/exp04_self_improvement_goal.py` must run one complete goal-directed improvement cycle against the live repository under the declared campaign goal of section 79.5: an agent-identified limitation of the goal's two objective components (a thinking-accuracy failure and a speed cost in the same kernel), a candidate developed in the agent directory, independent evaluation through the acceptance controller in goal mode, the recorded decision with the goal-advance verdict, and, when the candidate is accepted, the measured two-component improvement against the baseline. The experiment is a CI gate and its artifacts are the evidence rows for the campaign goal's first accepted generation: the goal is set, and the first goal-directed cycle under it is run, recorded, and re-verified idempotently in CI.

### 84.8 The goal-directed third cycle experiment

`experiments/exp05_self_improvement_reuse.py` must run one complete goal-directed improvement cycle against the live repository under the declared campaign goal of section 79.5: an agent-identified speed limitation (the per-candidate full Gibbs re-enumeration of the closed correction loop, a candidate that changes one factor re-deriving the whole enumeration), a candidate developed in the agent directory (the incremental cell reuse: the assignment enumeration and the per-factor value columns derived once, each candidate's corrected cells reconstructed from one fresh gather of the changed or appended factor, exact by the append and replace weight identities the Lean formalization states), independent evaluation through the acceptance controller in goal mode with the exact-equality numerical contract (the battery must report the exact zero report-field difference), the recorded decision with the goal-advance verdict (the goal advances through the time component; the thinking-accuracy component is unchanged), and, when the candidate is accepted, the measured improvement against the baseline. The experiment is a CI gate and its artifacts are the evidence rows for the campaign goal's second accepted generation.

# Part XXI. The P versus NP research campaign

## 85. The campaign subsystem

The P versus NP research campaign directs the existing PRN system at the classical computational complexity question. The campaign is specified by its governing plan (`plan.md`, the repository root mirror of the campaign repository's plan, revision 1.2, with the wave 4 model conformance amendment of section 3.7), its goal declaration (GOAL-001 revision 1.2 of the campaign repository), and its record (`docs/campaign.md`, the campaign record of plan.md section 8's Phase 0 and the research hypothesis and result ledger of plan.md section 15). This part states the requirements on the PRN side; the plan remains the governing document for every research rule, and by the owner's wave 2 relocation directive (plan.md revision 1.1, section 15) the campaign's formal development is a deliverable of the campaign Lean repository while this repository carries the record, the training, and the weights.

### 85.1 The research goal

- The research goal is the campaign's: resolve P versus NP per plan.md section 1 (the two terminal outcomes and the nonterminal outcomes), impartially, with SAT as the canonical problem target of plan.md section 4.
- The research goal is distinct from the declared capability goal of Part XX section 79.5 (PRN-SI-GOAL-002): the capability goal governs self-improvement acceptance, the research goal governs mathematical truth, and neither may be substituted for the other.
- Formal acceptance of a campaign claim follows plan.md section 7.9 (kernel acceptance, zero unproven obligations, axiom audit, semantic correspondence review) and section 12 (statement, proof, semantic, and algorithm correctness as applicable). The Lean kernel is the only arbiter of formal truth.

### 85.2 The wave discipline

- Campaign work arrives in waves. Every wave must read the governing standards first, write Lean first with zero unproven obligations, test, review with independent agents against the standards, fix every finding, run every gate, and push the complete work at the end of the wave.
- The campaign formalization lives in the campaign Lean repository under `formal/PrnCore/Complexity/` (moved byte-identical from this repository's revision 091cb51 by the owner's wave 2 relocation directive, plan.md revision 1.1 section 15), registered in that repository's root module and built by that repository's CI gates, which are the same lake build and the same three zero-unproven-obligation gates this repository's CI runs. No second build entry point per repository and no divergence of the gate shape between the two repositories is permitted.
- The campaign record and the hypothesis and result ledger of `docs/campaign.md` must follow the record format of plan.md section 10 with its controlled statuses; failed approaches must remain recorded per plan.md section 10.3.

### 85.3 Lean theorem targets (campaign)

The campaign's Lean coverage follows plan.md section 7's layer roadmap. Wave 1 (the foundation and complexity layers, the syntax and semantics half of the SAT layer, and the pair encoding) is complete and lives in the campaign Lean repository after the wave 2 relocation; wave 2 added the equality branch solution requirement module there; wave 3 added the brute force model module there (the SAT layer's algorithm groundwork: the decider, the work measure, the two requirement witness families, and the requirement verdict theorems); wave 4 added the explicit-control machine layer (the model conformance repair of plan revision 1.2) and the verifier semantics module there, and amended the requirement module with the explicit twin:

- The binary word layer: words, the length laws, and the enumeration of all words of every input length with soundness and completeness (plan.md sections 3.1 and 7.1).
- The polynomial bound layer: the c times (n plus one) to the k convention with the domination, addition, multiplication, successor, and maximum closure laws (plan.md section 7.2).
- The machine layer: multi-tape deterministic and nondeterministic machines with explicit transition functions, configurations, the accept and reject halting states, the total step functions, the initial configurations, and the deterministic to nondeterministic conversion (plan.md sections 3.1, 3.2, 7.1).
- The execution semantics: the fueled deterministic verdict and the fueled existential nondeterministic acceptance, the accept and reject stability laws, the fuel monotonicity law, the step determinism, and the tape boundary laws (plan.md sections 7.1 and 7.2; a bounded run is never silently read as an unbounded one).
- The class layer: DTIME and NTIME over the canonical models with the halting and acceptance conjuncts, P and NP as the unions over the explicit polynomial bounds of the c times (n plus one) to the k form, the P equals NP problem statement, the bound domination law, and the P subset NP inclusion (plan.md sections 3.1, 3.2, and 14 steps 6 and 7).
- The SAT layer: Boolean formula syntax, assignments, evaluation, satisfiability and unsatisfiability, the constructor evaluation laws, the literal, clause, and CNF layer with the standard clause semantics and its any and all iff laws, the 3-CNF width predicate, and a concrete satisfiability witness decided by the kernel (plan.md section 7.5's syntax and semantics half; the language level encoding arrives with the Cook-Levin milestone).
- The encoding layer: the unambiguous pair encoding (bit doubling, the true separator), the block invariant, the decoder, the injectivity theorem, the length law, and the polynomial bound of the worst case encoded length (plan.md sections 3.3 and 7.3's pairing convention).
- The equality branch solution requirement layer (wave 2, the owner's directive of GOAL-001 revision 1.1): `cmpEqualitySolutionRequirement` (the O(1) best case and O(N^2) worst case requirement for the outcome 1 deliverable algorithm), the shared machine decision predicate `cmpDecidesIn` with its DTIME bridge, the P implication law, the constant weakening law, and the member family law, zero unproven obligations.
- The brute force model layer (wave 3, the owner's directive): the exhaustive search decider `cmpBruteForceSat` with soundness, completeness, and the decider iff satisfiability (the campaign's first total correctness law for a concrete SAT algorithm); the evaluation count work measure `cmpBruteForceEvalCount` with the length bound, the all false full count law, and the head satisfied constant count law; the best case family `cmpNegConjFamily` (satisfiable at every parameter, decided in exactly one evaluation, the owner's O(1) best case shape) and the unsat family `cmpUnsatFamily` (unsatisfiable at every parameter from one on, decided in exactly two to the parameter evaluations, the exact worst case, with the formula size law twice the parameter plus four); and the exponential comparison laws with the two verdict theorems (the model's worst case exceeds every quadratic bound in both the variable count and the formula size readings of the declared work measure), zero unproven obligations.
- The explicit-control machine layer (wave 4, the model conformance repair of plan revision 1.2): the table-based machine records `CmpEMachine` and `CmpENMachine` with the first-match lookups and the documented missing-entry halt; the wrappers `cmpEDet` and `cmpENDet` into the committed records (the whole fueled semantics and its laws apply unchanged); the conversion `cmpEOfDet` with the singleton lookup law, the step-sequence equality, and the acceptance bridge composed with NTIME.lean's own `cmpOfDetVerdictIff`; the explicit classes `cmpInEP` and `cmpInENP` (the campaign's live classes) with the campaign questions `cmpEPEqualsNP` and `cmpEPDiffersNP` (the live statements of both terminal outcomes); the domination and successor bound laws; the embedding subset laws into the function-record classes (the wave 1 through 3 results keep applying through them); and the explicit P subset NP inclusion `cmpEPSubsetENP`, zero unproven obligations.
- The verifier semantics layer (wave 4, plan.md section 3.3 opened over the repaired model): the acceptance predicate `cmpEVerifierAccepts`; the class `cmpHasEVerifier` (an explicit verifier, totality at the declared running time bound over every input, soundness for every witness word, and bounded completeness at an explicit polynomial witness-length bound; the soundness strengthening over the plan's displayed formula is the disclosed reading of plan revision 1.2 section 3.7); the unbounded-witness law `cmpHasEVerifierWitnessIff` (the interface the next wave's verifier-to-machine construction consumes); the rejection law `cmpEVerifierReject`; and the constant weakening law `cmpHasEVerifierConstWeaken` (the O notation robustness of both bounds, with the soundness transport through totality), zero unproven obligations; the equivalence with `cmpInENP` is not claimed and is the next wave's obligation.
- The input conformance layer (wave 5, the finding and the marked placement repair of plan revision 1.3 section 3.8): `Degeneracy.lean`'s right extension relation and transport laws with the four class level closure theorems (`cmpInEPRightZeroClosed`, `cmpInENPRightZeroClosed`, `cmpInPRightZeroClosed`, `cmpInNPRightZeroClosed`), the empty word verifier `cmpEmptyVerifier` with `cmpEmptyWordHasVerifier`, the raw non membership `cmpEmptyWordNotInENP`, and the refutation corollary `cmpVerifierImpliesENPRefuted`; and `Marked.lean`'s marked form `cmpMark` with the length, block, and round trip laws, the marked classes `cmpInMP` and `cmpInMNP` (the campaign's live classes from plan revision 1.3 on) with the live questions `cmpMPEqualsNP` and `cmpMPDiffersNP`, the marked P subset NP inclusion `cmpMPSubsetMNP`, and the repair demonstration `cmpEmptyWordRepairWitness`, all zero unproven obligations; the verifier equivalence with `cmpInMNP` is restated as the next waves' obligation.

### 85.4 Implementation requirements (campaign)

- Every Complexity module must carry the full CEP discipline (chapters 10 and 35), the FV fields of chapter 54 (including CEP:FV-REFINEMENT, absent from the pre-campaign house headers and added to the campaign tree by the wave 1 review round), and zero unproven obligations; the campaign Lean repository's root module imports them all so that repository's single CI build gate covers the campaign's formal development (this repository's root module and CI gate cover exactly the modules that remain here, and both gates have the same shape).
- The open obligations of the campaign (the verifier layer, the reductions layer, SAT in NP, Cook-Levin and the P equals NP iff SAT in P equivalence, and the classical results reproduction suite) must be recorded in `docs/campaign.md` and must not be claimed anywhere until proven; plan.md section 14 forbids the main theorem attempt before the foundations pass their formal and semantic reviews. The requirement module's P implication law is recorded together with those open obligations: it is the wiring from the owner's required algorithm shape into the class layer, never a resolution claim.
- The training objective wiring is unchanged (`si_agent/training.py` and `scripts/train_hypothesis_model.py` train on decisions of the acceptance controller), and the trained parameters are persisted under `docs/weights/` with their provenance so training continues across runs and waves; wave 2 adds the campaign training continuation script (`scripts/train_pvnp_campaign_model.py`) that resumes from the persisted wave 1 goal weights and trains time-boxed on the goal-mode corpus, recording the run's environment-dependent stopping honestly (its wall-clock budget, its epoch count, and its loss history in the artifact).
- Wave 3 adds the brute force model engine (`scripts/run_brute_force_model.py`): the pure Python mirror of the campaign Lean repository's `BruteForce.lean` (the decider, the evaluation count, the span and size measures, the two families, and the enumeration order), the independent reference cross checks (decision agreement, witness verification, and the count ceiling per instance), the measured artifact `docs/weights/brute_force_model.json` (the exact family prediction rows at every parameter up to fourteen, the seeded random 3-CNF corpus with medians and maxima and a held-out side, the requirement verdict fields citing the Lean theorems by name, and the honesty notes that keep the empirical rows from ever being read as asymptotic evidence), and the CI battery `tests/test_brute_force_model.py` that re enforces the mirror relation on every push. The brute force model has no trained parameters; the trained weights artifacts are untouched by its run.
- Wave 4 adds no engine here (the wave's artifacts are formal and documentary): the deliverable requirement re-anchoring means the outcome 1 algorithm, when the campaign produces its candidate, is judged against `cmpEqualityESolutionRequirement` (the explicit twin in the campaign Lean repository's amended `Requirement.lean`, the binding form from plan revision 1.2 on) and never against the function-record reading the wave 4 finding left unable to carry algorithmic content; the finding, the repair, the verifier semantics opening, and the re-anchoring are recorded in `docs/campaign.md` (the wave 4 wave log entry and the ledger entries PVNP-M-001 and PVNP-V-001), in the plan revision 1.2 mirror at the repository root, and in GOAL-001 revision 1.2 of the campaign repository; the plan mirror's byte-identity is enforced by the recorded sha256 match at every amendment.
- Wave 5 adds no engine here either (the wave's artifacts are formal and documentary): the campaign's live classes are from plan revision 1.3 on the marked classes `cmpInMP` and `cmpInMNP` of the campaign Lean repository's `Marked.lean`, the raw classes keep their pinned theorems, and the outcome 1 deliverable requirement is held in its explicit form from revision 1.2 until the marked restatement lands with the wave that consumes it (the restated verifier equivalence); the finding, the repair, and the restated obligation are recorded in `docs/campaign.md` (the wave 5 wave log entry and the ledger entry PVNP-M-002), in the plan revision 1.3 mirror at the repository root (byte-identity enforced by the recorded sha256 match), and in GOAL-001 revision 1.3 of the campaign repository.
