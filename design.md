# **PRN: Full Technical Design Specification**

Probabilistic Reasoning Network · Version 0.2 · Research architecture

Python + JAX

Lean-first formalization

Hybrid probabilistic architecture

I would treat this as a proper research and engineering project, not just an experimental neural network.

There are three deliverables:

1. **A mathematical specification** that defines exactly what PRN is.
2. **A Lean formalization** that establishes the correctness of the mathematical core.
3. **A JAX implementation** that implements the specification and can be evaluated against established probabilistic reasoning benchmarks.

One important distinction: Lean can establish that our inference equations and transformations satisfy their stated properties. It cannot automatically establish that a neural approximation is accurate, that an implementation is bug-free, or that the architecture is statistically effective. Those require separate verification and empirical testing.

I also want to make one architectural improvement to our previous proposal.

**PRN should distinguish the probabilistic model from the inference algorithm.**

The model defines the probability distribution. The inference engine approximates answers about that distribution. The learning system trains both the model and its inference machinery.

That separation is essential for meaningful evaluation.

# **Part I. Formal architecture**

## **1. System definition**

Define PRN as:

\\[ \mathcal{P}= (\mathcal{G},\mathcal{X},\mathcal{Z}, \Theta,\mathcal{E},\mathcal{Q}, \mathcal{I},\mathcal{C}) \\]

Where:

| Symbol            | Component                    |
| ----------------- | ---------------------------- |
| \\(\mathcal{G}\\) | Factor graph representation  |
| \\(\mathcal{X}\\) | Observation space            |
| \\(\mathcal{Z}\\) | Latent variable space        |
| \\(\Theta\\)      | Bayesian neural parameters   |
| \\(\mathcal{E}\\) | Energy functions             |
| \\(\mathcal{Q}\\) | Variational posterior family |
| \\(\mathcal{I}\\) | Inference algorithms         |
| \\(\mathcal{C}\\) | Computation controller       |

The system accepts observations:

\\[ x\in\mathcal{X} \\]

And produces an approximate posterior:

\\[ q\_\phi(z,\theta,G\mid x) \\]

From this posterior, it can calculate:

- Marginal probabilities.
- Conditional probabilities.
- Predictive distributions.
- Posterior expectations.
- Credible intervals.
- Uncertainty decompositions.
- Approximate evidence.
- Model comparisons.

The architecture should support discrete, continuous, and mixed variable domains.

## **2. Factor graph specification**

Define a factor graph as:

\\[ G=(V,F,E) \\]

Where:

\\[ V=\\{v_1,\ldots,v_n\\} \\]

\\[ F=\\{f_1,\ldots,f_m\\} \\]

\\[ E\subseteq V\times F \\]

Every factor has an associated scope:

\\[ S_k\subseteq V \\]

The graph must satisfy:

\\[ (v_i,f_k)\in E \iff v_i\in S_k \\]

Each variable has a domain:

\\[ X_i\in\mathcal{D}\_i \\]

The complete state space is:

\\[ \mathcal{D}= \prod\_{i=1}^{n}\mathcal{D}\_i \\]

The factor graph represents a factorization, not necessarily a causal graph. We must preserve that distinction throughout the specification.

### **Factor types**

I propose four supported factor types.

| Type       | Purpose                                      |
| ---------- | -------------------------------------------- |
| Analytic   | Known mathematical probability relationships |
| Neural     | Learned nonlinear energy functions           |
| Constraint | Validity constraints and domain restrictions |
| Hybrid     | Analytic energy plus learned residual        |

Each factor exposes:

\\[ f_k:\mathcal{D}\_{S_k}\times\Theta_k\rightarrow\mathbb{R}\cup\\{+\infty\\} \\]

This is an energy function.

The full energy is:

\\[ E\_\theta(z,x,G) = \sum\_{k=1}^{m}E\_{k,\theta_k}(z\_{S_k},x\_{S_k}) \\]

The associated conditional distribution is:

\\[ p\_\theta(z\mid x,G) = \frac{ \exp[-E\_\theta(z,x,G)] }{ Z\_\theta(x,G) } \\]

Where:

\\[ Z\_\theta(x,G) = \int\_{\mathcal{Z}} \exp[-E\_\theta(z,x,G)]\\,dz \\]

The model is valid only when:

\\[ 0\<Z\_\theta(x,G)<\infty \\]

This condition deserves special attention in Lean and in implementation. Arbitrary neural energy functions do not automatically produce normalizable distributions.

For constrained variables, invalid states receive infinite energy, equivalently zero probability.

## **3. Hybrid energy functions**

For a hybrid factor:

\\[ E_k= E\_{k,\mathrm{analytic}} + \lambda_k E\_{k,\mathrm{neural}} \\]

Here \\(\lambda_k\\) controls the learned correction.

The analytic component may represent known physical or mathematical relationships.

The neural component learns the residual structure.

We should constrain or regularize the neural component where necessary to prevent pathological energy behavior.

For example, a continuous model might use a coercive energy function:

\\[ E\_\theta(z) \geq a\\|z\\|^2-b \\]

for suitable \\(a>0\\) and finite \\(b\\).

This is one sufficient route toward integrability in finite-dimensional Euclidean spaces, not a universal requirement for every distribution.

## **4. Bayesian parameter architecture**

The parameter system should represent epistemic uncertainty.

Let:

\\[ p(\theta) \\]

be the prior and:

\\[ q\_\phi(\theta) \\]

the learned approximate posterior.

Our predictive distribution integrates parameter uncertainty:

\\[ p(z\mid x,D) = \int p\_\theta(z\mid x) p(\theta\mid D)d\theta \\]

We approximate it with:

\\[ q(z\mid x,D) = \int q\_\psi(z\mid x,\theta) q\_\phi(\theta)d\theta \\]

For implementation, the first posterior approximation will be a mean-field Gaussian:

\\[ q\_\phi(\theta) = \prod_j \mathcal{N}(\theta_j;\mu_j,\sigma_j^2) \\]

With:

\\[ \sigma_j=\operatorname{softplus}(\rho_j)+\epsilon \\]

We should support three parameter modes:

1. Deterministic.
2. Mean-field Bayesian.
3. Structured Bayesian, using low-rank covariance or more expressive posterior families.

The default should be mean-field Bayesian for selected parameter groups, not necessarily every parameter.

This is a computational compromise, and we will measure what it costs in posterior quality.

# **Part II. Inference algorithms**

## **5. Inference operator interface**

We should avoid coupling PRN to one inference algorithm.

Define an inference operator:

\\[ \mathcal{A}: (\mathcal{M},x,b,s) \rightarrow (q,d) \\]

Where:

- \\(\mathcal{M}\\): probabilistic model.
- \\(x\\): observations.
- \\(b\\): computational budget.
- \\(s\\): initial inference state.
- \\(q\\): resulting approximate posterior.
- \\(d\\): diagnostics.

Every inference algorithm must implement a common interface.

I propose the following operators:

| Operator    | Algorithm                | Intended use                      |
| ----------- | ------------------------ | --------------------------------- |
| Exact       | Variable elimination     | Small discrete models             |
| Exact       | Sum-product              | Trees and suitable junction trees |
| Approximate | Loopy belief propagation | Sparse cyclic graphs              |
| Approximate | Structured VI            | General latent-variable inference |
| Approximate | Amortized inference      | Fast repeated inference           |
| Sampling    | Importance sampling      | Posterior estimation              |
| Sampling    | SMC                      | Sequential problems               |
| Sampling    | HMC/NUTS                 | Differentiable continuous models  |

An important addition: PRN should support *hybrid inference plans*.

For example:

\\[ G=G_1\cup G_2\cup G_3 \\]

We might perform exact inference on \\(G_1\\), variational inference on \\(G_2\\), and sampling on \\(G_3\\), provided the interfaces preserve the required dependencies and uncertainty.

This is preferable to forcing the entire graph through the same approximation.

## **6. Message representation**

This deserves a concrete specification.

Represent each message using a tagged distribution family:

\\[ m= (\tau,\eta,\omega) \\]

Where:

- \\(\tau\\): distribution family identifier.
- \\(\eta\\): distribution parameters.
- \\(\omega\\): optional auxiliary representation.

Initial supported families:

1. Categorical.
2. Bernoulli.
3. Diagonal Gaussian.
4. Multivariate Gaussian with low-rank covariance.
5. Gaussian mixture.
6. Normalizing flow.
7. Log-potential representation for unnormalized messages.

For example, a categorical message is:

\\[ m(x_i)= \operatorname{softmax}(\eta)\_i \\]

A Gaussian message is:

\\[ m(x_i)= \mathcal{N}(x_i;\mu,\Sigma) \\]

The message operator should support family-specific multiplication, integration, normalization, and projection.

For operations that cannot be represented exactly within a family, we introduce an explicit projection:

\\[ \Pi\_{\mathcal{Q}}(p) = \arg\min\_{q\in\mathcal{Q}} D(p\parallel q) \\]

The divergence direction is part of the operator specification. It must not be silently changed.

This gives us a clean distinction between mathematical message updates and approximation introduced by the message representation.

# **Part III. Learning system**

## **7. Training architecture**

I would divide training into four independently testable subsystems.

**A. Generative model training**

Learns factor energies and probabilistic relationships.

**B. Inference network training**

Learns to approximate posterior distributions.

**C. Bayesian posterior training**

Learns distributions over neural parameters.

**D. Structural learning**

Learns probabilistic graph structures when they are not provided.

These subsystems should not necessarily be trained simultaneously from the beginning.

I recommend staged training followed by joint fine-tuning.

## **7.1 Generative objective**

For a model with observations \\(x\\) and latent variables \\(z\\):

\\[ p\_\theta(x,z) = \frac{\exp[-E\_\theta(x,z)]}{Z\_\theta} \\]

The marginal likelihood is:

\\[ p\_\theta(x) = \int p\_\theta(x,z)\\,dz \\]

We minimize:

\\[ \mathcal{L}\_{\mathrm{gen}} = -\mathbb{E}\_{p\_{\mathrm{data}}(x)} [\log p\_\theta(x)] \\]

When the partition function cannot be computed exactly, use a declared estimator or an alternative statistically justified training objective.

We should retain the exact likelihood objective as the reference definition even when the implementation uses approximations.

## **7.2 Inference objective**

For the variational posterior:

\\[ q\_\phi(z\mid x,\theta) \\]

Define:

\\[ \mathcal{L}\_{\mathrm{VI}} = \mathbb{E}\_{q\_\phi} [ \log q\_\phi(z\mid x,\theta) - \log p\_\theta(x,z) ] + \log p\_\theta(x) \\]

This is the KL divergence:

\\[ D\_{\mathrm{KL}} (q\_\phi(z\mid x,\theta) \parallel p\_\theta(z\mid x)) \\]

The evidence term is constant with respect to \\(\phi\\).

Thus, minimizing the first two terms trains the inference network.

Equivalently, maximize the ELBO:

\\[ \operatorname{ELBO} = \mathbb{E}\_{q\_\phi} [ \log p\_\theta(x,z) - \log q\_\phi(z\mid x,\theta) ] \\]

## **7.3 Bayesian objective**

For the parameter posterior:

\\[ q\_\phi(\theta) \\]

We optimize:

\\[ \mathcal{L}\_{\mathrm{Bayes}} = D\_{\mathrm{KL}} (q\_\phi(\theta)\parallel p(\theta)) - \mathbb{E}\_{q\_\phi(\theta)} [ \log p\_\theta(D) ] \\]

When latent variables are present, we use a consistent joint ELBO:

\\[ \boxed{ \operatorname{ELBO} = \mathbb{E}\_{q\_\phi(\theta)q\_\phi(z\mid D,\theta)} [ \log p(D,z\mid\theta) ] - D\_{\mathrm{KL}}(q\_\phi(\theta)\parallel p(\theta)) - \mathbb{E}\_{q\_\phi(\theta)} [ D\_{\mathrm{KL}}( q\_\phi(z\mid D,\theta) \parallel p(z\mid\theta)) ] } \\]

The objective is to maximize this bound.

## **7.4 Combined training**

The initial training strategy should use:

\\[ \mathcal{L} = -\operatorname{ELBO} + \lambda_s\mathcal{L}\_{\mathrm{structure}} + \lambda_r\mathcal{L}\_{\mathrm{regularization}} \\]

The ELBO already accounts for model fitting and Bayesian parameter regularization.

We should not add another independent KL penalty for the same parameters.

Structural learning is optional when the graph is supplied.

The regularization term may contain energy smoothness, architectural constraints, or other explicitly justified penalties.

### **Training schedule**

1. Train analytic factors and validate exact inference.
2. Train neural factors with known graph structure.
3. Train amortized inference networks using generated posterior targets.
4. Introduce Bayesian parameter distributions.
5. Introduce structural learning.
6. Jointly optimize the trainable components.
7. Evaluate on unseen graph structures and data-generating processes.

A key idea here is to generate synthetic probabilistic models with known answers.

We can use exact inference as a teacher for the learned inference system on tractable examples.

This gives us direct supervision of posterior approximations rather than relying exclusively on indirect training signals.

# **Part IV. Adaptive computation**

## **8. Computation controller**

The controller should be a separate module.

Define a budget:

\\[ B= (B\_{\mathrm{time}}, B\_{\mathrm{memory}}, B\_{\mathrm{iterations}}, B\_{\mathrm{samples}}) \\]

The controller observes diagnostics:

\\[ d_t= (r_t,\Delta_t,\widehat{\epsilon}\_t, ESS_t,c_t) \\]

Where:

- \\(r_t\\): message residual.
- \\(\Delta_t\\): posterior change.
- \\(\widehat{\epsilon}\_t\\): estimated approximation error, when available.
- \\(ESS_t\\): effective sample size, when sampling.
- \\(c_t\\): computational cost so far.

The controller chooses an action:

\\[ a_t=\pi\_\omega(d_t,B-c_t) \\]

Possible actions:

- Continue message passing.
- Change damping.
- Increase distributional approximation complexity.
- Allocate more samples.
- Switch inference operators.
- Stop.

I would initially implement a deterministic rule-based controller.

A learned controller introduces another source of uncertainty and makes debugging harder. We can train one later against a verified baseline.

**Stopping policy:** stop when the computational budget is exhausted or a validated stopping criterion is satisfied. Never equate numerical convergence with posterior correctness.

# **Part V. JAX implementation specification**

## **9. Framework decisions**

The implementation should be designed around JAX's functional programming model.

Recommended stack:

| Purpose                     | Technology                                          |
| --------------------------- | --------------------------------------------------- |
| Numerical computation       | JAX                                                 |
| Neural modules              | Flax NNX or Equinox                                 |
| Optimization                | Optax                                               |
| Probabilistic distributions | Distrax or custom distribution interfaces           |
| Data structures             | JAX-compatible PyTrees                              |
| Testing                     | pytest                                              |
| Property testing            | Hypothesis                                          |
| Numerical reference         | NumPy and SciPy                                     |
| Experiment tracking         | MLflow or a simple reproducible experiment registry |

I'd lean toward Equinox if you want the architecture to remain lightweight and functional. Flax NNX is also a reasonable choice.

Do not make the probabilistic core depend on either neural framework.

## **9.1 Suggested repository layout**

```

prn/
|
|-- formal/
|   |-- PRN/
|   |   |-- Probability/
|   |   |   |-- Distribution.lean
|   |   |   |-- Measure.lean
|   |   |   |-- KL.lean
|   |   |
|   |   |-- Graph/
|   |   |   |-- FactorGraph.lean
|   |   |   |-- Scope.lean
|   |   |   |-- Factorization.lean
|   |   |
|   |   |-- Energy/
|   |   |   |-- Energy.lean
|   |   |   |-- Partition.lean
|   |   |
|   |   |-- Inference/
|   |   |   |-- SumProduct.lean
|   |   |   |-- BeliefPropagation.lean
|   |   |   |-- Variational.lean
|   |   |
|   |   |-- Bayesian/
|   |   |   |-- Prior.lean
|   |   |   |-- Posterior.lean
|   |   |
|   |   |-- PRN.lean
|   |
|   |-- lakefile.toml
|
|-- prn/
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
|   |-- training/
|   |   |-- objectives.py
|   |   |-- trainers.py
|   |
|   |-- evaluation/
|   |   |-- metrics.py
|   |   |-- calibration.py
|   |   |-- benchmarks.py
|   |
|   |-- models/
|   |   |-- prn.py
|   |
|-- tests/
|-- benchmarks/
|-- experiments/
|-- docs/
|-- pyproject.toml

```

## **9.2 JAX execution rules**

I would enforce these implementation rules:

- Pure functions for mathematical operations.
- Immutable PyTrees for model and inference state.
- Explicit PRNG keys for all random operations.
- `jax.jit` for stable computational kernels.
- `jax.vmap` for independent factor and sample computations.
- `jax.lax.scan` for iterative inference.
- Avoid Python-side control flow dependent on traced array values.
- Static graph structure where possible.
- Dynamic graph values represented using fixed-shape arrays and masks where appropriate.

For example, a message-passing iteration should have a signature resembling:

```
def inference_step(params, graph, state, key):    messages = compute_messages(        params, graph, state    )    updated = update_beliefs(        params, graph, state, messages    )    diagnostics = compute_diagnostics(        graph, state, updated    )    return updated, diagnostics
```

And repeated execution can use `lax.scan`.

For adaptive iteration, we can use a bounded loop with `lax.while_loop`, or a fixed maximum iteration count with an active-state mask.

One caveat: JAX's compilation behavior makes truly dynamic graph shapes expensive. We should distinguish static graph topology from dynamic observations and factor values.

## **9.3 Core JAX data structures**

I would start with these conceptual structures:

```
from typing import NamedTupleimport jaximport jax.numpy as jnpclass FactorGraph(NamedTuple):    variable_count: int    factor_count: int    edge_variables: jax.Array    edge_factors: jax.Array    factor_offsets: jax.Array    variable_domains: jax.Arrayclass DistributionState(NamedTuple):    family: jax.Array    parameters: jax.Array    valid: jax.Arrayclass InferenceState(NamedTuple):    beliefs: DistributionState    messages: DistributionState    iteration: jax.Array    residual: jax.Array    converged: jax.Arrayclass InferenceBudget(NamedTuple):    max_iterations: int    max_samples: int    tolerance: float
```

This is a starting representation, not the final storage format. In particular, heterogeneous distribution parameter shapes may require separate PyTrees or family-specific state types instead of one padded parameter array.

# **Part VI. Lean formalization**

## **10. Formalization strategy**

I would make Lean the mathematical specification of PRN, not an attempt to translate the entire JAX implementation into theorem-prover code.

The formalization should establish the correctness of the underlying probabilistic operations.

I strongly recommend using Mathlib and beginning with finite discrete probability spaces.

Why?

Because finite discrete probability gives us:

- Exact normalization.
- Exact marginalization.
- Exact conditional probabilities.
- Exact factor multiplication.
- Exact sum-product inference.
- Exact posterior calculations.
- Concrete proofs without immediately fighting measure-theoretic abstractions.

After that, we extend the framework to continuous probability measures.

### **10.1 Formal mathematical types**

Start with:

```
universe u v

abbrev Variable := Nat

structure FactorGraph where
  variables : Finset Variable
  factors : Finset Nat
  scope : Nat → Finset Variable
  valid_scope :
    ∀ f ∈ factors, scope f ⊆ variables
```

This is a conceptual starting point. We will eventually want factor identifiers and variable identifiers to be distinct types rather than both using `Nat`.

Define a finite state space:

```
def StateSpace
    (V : Finset Variable)
    (Domain : Variable → Type) :=
  ∀ v, v ∈ V → Domain v
```

The exact representation can change as the formalization develops.

### **10.2 Probability distributions**

For finite domains, define a distribution as a normalized probability mass function.

Conceptually:

```
structure FiniteDistribution (α : Type) where
  mass : α → ℝ
  nonnegative :
    ∀ x, 0 ≤ mass x
  normalized :
    ∑ x, mass x = 1
```

This needs a finite-domain assumption and appropriate decidability and summability instances in the actual Lean implementation.

Alternatively, use Mathlib's existing probability measure abstractions rather than recreating them.

My preference:

- Use Mathlib's probability measure infrastructure for general probability.
- Define convenient finite distribution wrappers for our discrete algorithms.
- Prove that the wrappers correspond to the underlying probability measures.

We should not create a second probability theory unnecessarily.

## **11. Theorem requirements**

Here is what I would formally require.

## **PRN formal verification targets**

**Level 1: Graph correctness**

Required

- Every factor has a valid scope.
- Every edge connects an existing variable and factor.
- Factor scopes agree with graph adjacency.

  **Level 2: Distribution correctness**

  Required
- Nonnegative probability mass.
- Normalization.
- Valid marginalization.
- Valid conditioning when evidence has positive probability.

  **Level 3: Energy correctness**

  Required
- Nonnegative factor potentials.
- Valid partition functions.
- Energy-to-probability equivalence.
- Normalization of the resulting Gibbs distribution.

  **Level 4: Inference correctness**

  Required
- Sum-product correctness on trees.
- Variable elimination correctness.
- Message normalization invariance under positive scaling.
- Correctness of exact marginal calculations.

  **Level 5: Bayesian correctness**

  Required
- Prior and posterior validity.
- Bayes' rule.
- Posterior predictive normalization.
- Variational KL nonnegativity.

  **Level 6: Approximation correctness**

  Conditional guarantees
- KL nonnegativity.
- Validity of projected distributions.
- Error bounds when their assumptions are satisfied.
- Correctness of stopping conditions relative to stated criteria.

### **11.1 Important Lean theorem: sum-product**

For a tree-structured factor graph, sum-product should return exact marginal distributions.

The theorem should have a shape similar to:

\\[ \operatorname{BP}(G,\psi,i) = \operatorname{Marginal} (P_G,i) \\]

Where:

- \\(G\\) is a valid tree factor graph.
- \\(\psi\\) is its collection of nonnegative factors.
- \\(P_G\\) is the normalized joint distribution.
- \\(i\\) is the target variable.

The proof will require a careful definition of message passing and its relationship to the subtrees represented by directed messages.

### **11.2 Important Lean theorem: partition function**

Given a finite state space and nonnegative potentials:

\\[ \psi_k(x\_{S_k})\geq0 \\]

Define:

\\[ \widetilde p(x)=\prod_k\psi_k(x\_{S_k}) \\]

And:

\\[ Z=\sum_x\widetilde p(x) \\]

If:

\\[ Z>0 \\]

Then:

\\[ p(x)=\frac{\widetilde p(x)}{Z} \\]

satisfies:

\\[ p(x)\geq0 \\]

and:

\\[ \sum_xp(x)=1 \\]

This should be one of the first nontrivial PRN proofs.

### **11.3 Important Lean theorem: Bayesian predictive distribution**

Suppose:

\\[ p(y\mid x,\theta) \\]

is a valid conditional distribution and:

\\[ p(\theta\mid D) \\]

is a valid posterior.

Then:

\\[ p(y\mid x,D) = \int p(y\mid x,\theta) p(\theta\mid D)d\theta \\]

is normalized under the usual measurability and integration assumptions.

This is fundamental to our Bayesian parameter subsystem.

### **11.4 What we should not claim to prove**

Lean cannot establish that:

- A learned neural factor matches the real world.
- A variational posterior is close to the true posterior without additional assumptions.
- A trained model is well calibrated on unseen data.
- A learned inference controller always chooses the optimal computation budget.

Those are empirical or conditional mathematical claims.

We should formalize the guarantees we actually have, not manufacture the appearance of mathematical certainty.

# **Part VII. Benchmark suite**

## **12. Named probabilistic reasoning benchmarks**

I looked at established benchmark resources and would build PRN's evaluation around several families rather than one enormous mixed score.

These are particularly relevant.

### **A. Exact Bayesian network inference**

[statistics - Bayesian Network: Calculate probability of a parent node given child node - Mathematics Stack Exchange](https://images.openai.com/static-rsc-4/7aPNtVkdTPULyDOJmiN6gnLSwIOdgFDMRNlePDTXuu7p6Amqqo8iTSsSt3dKm--vC-7R74zPgK1gXVqKlNPiP0o-hctO6ggCne_Cu0TqqPQ1i5374cSyDUvS8N6tSRf-eN8u-C3aPIsaMpRL3XUs41HLDsCkRFbkZa__HABRdUo?purpose=inline)

**1. BNqMark-20**

High priority

Exact discrete Bayesian-network inference

[Research paper](https://proceedings.mlr.press/v343/rodriguez26a.html?utm_source=chatgpt.com)[Dataset](https://huggingface.co/datasets/ferjorosa/bnqmark-20/blob/main/README.md?utm_source=chatgpt.com)

BNqMark-20 contains 78 binary Bayesian networks and 434 conditional-probability queries, with exact ground truth. It was developed for evaluating language models, but its underlying networks and queries are useful for testing PRN's numerical inference independently of language.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://proceedings.mlr.press\&sz=32)

Proceedings of Machine Learning Research+1



**2. bnlearn Bayesian Network Repository**

Reference graphical models

[Bayesian Network Repository](https://www.bnlearn.com/bnrepository/?utm_source=chatgpt.com)

This is particularly useful for testing variable elimination, exact marginalization, conditional inference, and scaling across graph structures.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://www.bnlearn.com\&sz=32)

Bayesian Network Repository



I would add procedurally generated Bayesian networks with varying:

- Number of variables.
- Maximum node degree.
- Graph density.
- Conditional probability table sizes.
- Evidence density.
- Query complexity.

This lets us measure inference complexity independently of dataset semantics.

### **B. Probabilistic programming and posterior inference**

**3. PPL Bench**

[PPL Benchmark repository](https://github.com/mclprobability/PPLBenchmark?utm_source=chatgpt.com)

PPL Bench evaluates probabilistic programming implementations across statistical models, inference methods, accuracy, and scalability. It currently includes Pyro and NumPyro support.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

mclprobability/PPLBenchmark · GitHub+1



This is particularly relevant because PRN is intended to be an inference system, not merely a predictive neural network.

We should compare posterior quality and computational performance against established probabilistic programming implementations.

### **C. Causal inference**

**4. CausalBench+**

[CausalBench+](https://causalbench.org/home/benchmarks?tab=datasets\&utm_source=chatgpt.com)

A large benchmarking platform for causal learning with datasets, models, and evaluation metrics.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://causalbench.org\&sz=32)

causalbench.org+1



**5. CSuite**

[CSuite repository](https://github.com/microsoft/csuite?utm_source=chatgpt.com)

CSuite provides synthetic causal datasets with known causal graphs and observational and interventional data. This makes it particularly useful for separating causal structure recovery from causal effect estimation.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub+1



**6. CausalReasoningBenchmark**

[CausalReasoningBenchmark paper](https://arxiv.org/abs/2602.20571?utm_source=chatgpt.com)

This benchmark evaluates causal identification and estimation separately, using structured research questions and real-world datasets. It is a useful complement to purely synthetic causal models.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://arxiv.org\&sz=32)

arXiv



Note that causal benchmarks test more than ordinary posterior inference. PRN will need explicit intervention semantics before claiming causal reasoning capability.

### **D. Bayesian uncertainty and calibration**

**7. UCI Regression Benchmark**

Use established UCI regression datasets with known train/test splits.

Suggested datasets:

- Boston Housing, for historical comparison only.
- Concrete Compressive Strength.
- Energy Efficiency.
- Yacht Hydrodynamics.
- Protein Structure.
- Naval Propulsion.
- Kin8nm.

Evaluate predictive log likelihood, CRPS, interval coverage, and uncertainty under distribution shift.

**8. MNIST and Fashion-MNIST**

Use these for classification uncertainty and distribution-shift experiments.

**9. CIFAR-10 and CIFAR-100**

Use these to test uncertainty estimation at higher input complexity.

The benchmark should include shifted or out-of-distribution test conditions rather than just standard test accuracy.

Bayesian neural network evaluation commonly includes regression, calibration, and OOD detection, so these tasks are complementary rather than interchangeable.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://elib.dlr.de\&sz=32)

Elib DLR+1



## **13. Additional benchmarks we should construct ourselves**

Existing benchmarks won't fully test the architecture we are designing.

I would create a dedicated synthetic benchmark suite called **PRN-Suite**.

# **PRN-Suite**

Proposed original evaluation suite

**PRN-Discrete**

Exact discrete probabilistic inference.

- Random Bayesian networks.
- Discrete factor graphs.
- Conditional probability queries.
- Missing observations.

**PRN-Continuous**

Continuous posterior inference.

- Gaussian graphical models.
- Nonlinear latent-variable models.
- Multimodal distributions.
- Heavy-tailed distributions.

**PRN-Structured**

Structural dependency reasoning.

- Sparse and dense graphs.
- Trees and cyclic graphs.
- Variable elimination.
- Structural uncertainty.

**PRN-Temporal**

Sequential inference.

- Hidden Markov models.
- Switching state-space models.
- Dynamic Bayesian networks.
- Partially observed sequences.

**PRN-Bayesian**

Parameter uncertainty.

- Parameter estimation.
- Posterior prediction.
- Prior sensitivity.
- Epistemic uncertainty.

**PRN-Energy**

Energy-based inference.

- Ising models.
- Potts models.
- Multimodal distributions.
- Partition-function estimation.

**PRN-Generalization**

Robustness and generalization.

- Unseen graph topologies.
- Distribution shift.
- Misspecified factors.
- Incomplete evidence.

Every synthetic benchmark should have an independent reference generator.

For tractable cases, the reference generator should calculate exact distributions. For larger cases, use independently validated reference algorithms with convergence diagnostics.

Do not use PRN itself to generate its own ground truth. That would be an impressively efficient way to benchmark its own mistakes.

# **Part VIII. Evaluation protocol**

## **14. How we determine whether PRN is actually good**

I would establish five separate evaluation dimensions.

| Dimension          | Primary metrics                   |
| ------------------ | --------------------------------- |
| Inference accuracy | KL, TV distance, marginal error   |
| Predictive quality | NLL, Brier, CRPS                  |
| Calibration        | ECE, coverage, reliability        |
| Uncertainty        | Posterior coverage, OOD detection |
| Efficiency         | Latency, memory, FLOPs, energy    |

We should never collapse these into one score during development.

A model could be excellent at marginal inference and terrible at posterior sampling. That distinction matters.

### **Required comparisons**

For each benchmark, compare PRN against:

- Exact inference, when available.
- Standard belief propagation.
- Loopy belief propagation.
- Mean-field variational inference.
- Structured variational inference.
- NumPyro.
- Relevant Bayesian neural network baselines.
- Relevant energy-based model baselines.

### **Ablation experiments**

Every major architectural component needs an ablation:

| Experiment | Component removed                |
| ---------- | -------------------------------- |
| A          | Bayesian parameter distributions |
| B          | Neural energy factors            |
| C          | Factor graph structure           |
| D          | Learned message passing          |
| E          | Variational refinement           |
| F          | Adaptive inference               |
| G          | Sampling refinement              |

This is how we determine whether each architectural decision is justified.

### **Reproducibility requirements**

Every experiment should record:

- Random seed.
- Dataset version.
- Model configuration.
- Training configuration.
- Hardware.
- Software versions.
- Number of inference iterations.
- Number of posterior samples.
- Training time.
- Inference time.
- Peak memory.
- Evaluation metrics.

Use multiple independent seeds and report uncertainty across runs.

# **Part IX. Implementation and formalization order**

## **15. What to formalize in Lean first**

I would use the following exact order.

## **Lean development milestones**

1. **Finite probability distributions**

   Define valid probability mass functions.

   Prove nonnegativity, normalization, and marginalization.
2. **Factor graphs**

   Define variables, factors, scopes, adjacency, and graph validity.

   Prove graph consistency.
3. **Factorized distributions**

   Define products of nonnegative factor potentials.

   Prove partition-function normalization.
4. **Exact inference**

   Formalize variable elimination and sum-product.

   Prove correctness on finite models.
5. **Bayesian inference**

   Define priors, likelihoods, posteriors, and posterior predictive distributions.

   Prove Bayes' rule and normalization.
6. **Variational inference**

   Formalize KL divergence, its nonnegativity, and the ELBO identity.

   Prove the relationship between ELBO maximization and KL minimization.
7. **Approximate inference**

   Formalize projection operators and conditional error guarantees.

   Avoid asserting general convergence without assumptions.
8. **Energy-based distributions**

   Formalize energy functions, partition functions, and normalizability conditions.

   Extend to continuous measure spaces.

One recommendation: use finite spaces to establish the architecture's correctness first, but don't design the interfaces so they assume every variable is finite.

Otherwise, extending the system to continuous inference later will require a rather unpleasant redesign.

## **16. Lean-to-JAX correspondence**

I would maintain an explicit correspondence document.

| Lean definition        | JAX implementation           |
| ---------------------- | ---------------------------- |
| `FactorGraph`          | `FactorGraph` PyTree         |
| `FactorPotential`      | Energy/potential function    |
| `JointDistribution`    | Joint log-density            |
| `PartitionFunction`    | Normalization calculation    |
| `Marginal`             | Marginalization kernel       |
| `Conditional`          | Conditional distribution     |
| `Message`              | Message state                |
| `SumProduct`           | Exact message passing        |
| `VariationalPosterior` | Variational parameter PyTree |
| `ELBO`                 | Differentiable objective     |

For each operation:

1. Define its mathematical specification in Lean.
2. Implement the corresponding JAX operation.
3. Write numerical property tests.
4. Compare against an independent reference implementation.
5. Record any approximation introduced by the implementation.

This will not automatically prove that JAX executes the Lean specification, but it establishes a much stronger development discipline.

# **Part X. The actual first implementation**

## **17. PRN v0.1 scope**

I would deliberately keep the first implementation small.

First implementation target

Implement only:

- Finite discrete variables.
- Arbitrary valid factor scopes.
- Categorical factor potentials.
- Analytic factors.
- Neural energy factors.
- Exact partition functions.
- Exact variable elimination.
- Exact sum-product on trees.
- Mean-field variational inference.
- Basic Bayesian neural parameter distributions.
- A reference evaluation suite.

Do not implement normalizing flows, adaptive sampling, structural learning, or distributed execution yet.

They are later extensions.

### **Initial test problem**

Start with a three-variable Bayesian network:

\\[ A\rightarrow B\rightarrow C \\]

Let:

\\[ P(A=1)=0.4 \\]

\\[ P(B=1\mid A=1)=0.8 \\]

\\[ P(B=1\mid A=0)=0.2 \\]

\\[ P(C=1\mid B=1)=0.9 \\]

\\[ P(C=1\mid B=0)=0.1 \\]

The exact answer is:

\\[ P(C=1) = 0.4(0.8)(0.9) + 0.4(0.2)(0.1) + 0.6(0.2)(0.9) + 0.6(0.8)(0.1) \\]

\\[ \boxed{P(C=1)=0.42} \\]

This tiny example should be implemented in Lean and JAX.

Both implementations should agree with the exact answer.

Then test conditional inference:

\\[ P(A=1\mid C=1) = \frac{P(A=1,C=1)}{P(C=1)} \\]

\\[ = \frac{0.4(0.8(0.9)+0.2(0.1))}{0.42} \\]

\\[ \boxed{P(A=1\mid C=1)=\frac{37}{70}} \\]

These become initial regression tests.

# **18. Final architectural decisions**

Here is the specification I would freeze as the initial design baseline.

| Decision                        | Selection                             |
| ------------------------------- | ------------------------------------- |
| Canonical representation        | Factor graphs                         |
| Distribution model              | Factorized energy-based distributions |
| Neural parameter uncertainty    | Bayesian neural networks              |
| Factor implementation           | Analytic, neural, hybrid              |
| Initial posterior approximation | Structured-capable variational family |
| Initial inference               | Exact inference + sum-product         |
| Approximate inference           | Learned message passing + VI          |
| Sampling                        | Optional Monte Carlo operators        |
| Structure learning              | Optional posterior over graphs        |
| Computation control             | Adaptive, initially rule-based        |
| Implementation                  | Python + JAX                          |
| Formal specification            | Lean 4 + Mathlib                      |
| Initial domain                  | Finite discrete probabilistic models  |

## **19. Three things I would investigate before expanding the architecture**

These are particularly important research directions.

**1. Amortized inference versus learned message passing**

Do we actually need both?

Perhaps a graph-conditioned inference network can provide most of the benefit of message passing. Alternatively, combining them may substantially improve posterior approximation.

We should benchmark both independently.

**2. Bayesian energy networks**

How should uncertainty in energy functions propagate into normalized probability distributions?

In particular:

\\[ \mathbb{E}\_{\theta} \left[ \frac{\exp(-E\_\theta(x))}{Z\_\theta} \right] \neq \frac{ \exp(-\mathbb{E}\_{\theta}[E\_\theta(x)]) }{ Z } \\]

In general, averaging energies is not equivalent to averaging the resulting distributions.

This distinction should influence the implementation of Bayesian factor sampling.

**3. Learning when inference is necessary**

Can we predict the computational difficulty of a graph and allocate inference resources before running expensive operations?

That could be a substantial efficiency improvement.

## **20. The immediate development plan**

# **PRN development checklist**

Recommended initial milestones

**Progress**

## **0/15**

Create Lean 4 + Mathlib project

Formalize finite probability distributions

Formalize factor graphs and factor scopes

Prove energy normalization for finite spaces

Prove exact marginalization

Prove sum-product correctness on trees

Formalize Bayesian posterior prediction

Formalize KL divergence and ELBO

Implement equivalent finite probability operations in JAX

Implement exact variable elimination

Implement exact sum-product

Validate Lean/JAX regression examples

Run BNqMark-20 and bnlearn network tests

Implement neural energy factors

Introduce variational inference

**My final recommendation:** Formalize the finite discrete probabilistic core first. Make Lean prove the graph, energy, normalization, Bayesian, and exact inference mathematics. Then implement those exact operations in JAX before introducing learned approximations.

The first meaningful research milestone should be:

> PRN can construct a probabilistic graphical model, calculate exact posterior marginals on tractable instances, and produce identical results to an independently verified reference implementation.

Only after that should we start replacing exact inference with learned inference.

That gives us a defensible foundation for the much more ambitious goal: a general-purpose probabilistic reasoning architecture that delivers unusually strong posterior accuracy per unit of computation.

And importantly, we will have a way to tell whether it actually works.
