# Derivation: logistic regression (draft)

**Owner:** A · **Checked by:** C · **Status:** draft 1, 2026-12-10 · Report §5 Methods (LO3; the decision tree
derivation is C's)

The model derived here is the one C trains (`src/outage/models/`, PR #4): scikit-learn `LogisticRegression`
with an L2 penalty (default), solver L-BFGS, features median-imputed and standardised on the training split,
and two hyperparameters tuned on validation: the inverse penalty strength $C$ and `class_weight`
(`None` or `balanced`).

## Notation

For site-day $i = 1, \dots, n$: feature vector $\mathbf{x}_i \in \mathbb{R}^d$ (the 31 past-only features at
06:00), label $y_i \in \{0, 1\}$ (1 = a new site outage of at least 60 min in the next 24 h).
Parameters: weights $\mathbf{w} \in \mathbb{R}^d$ and intercept $b$. $\mathbf{X}$ is the $n \times d$ feature matrix.

## 1. Model

We want a probability $p_i = P(y_i = 1 \mid \mathbf{x}_i)$ in $(0, 1)$. A linear score
$z_i = \mathbf{w}^\top \mathbf{x}_i + b$ can take any real value, so we model the **log-odds** as linear:

$$\log \frac{p_i}{1 - p_i} = \mathbf{w}^\top \mathbf{x}_i + b = z_i .$$

Solving for $p_i$:

$$\frac{p_i}{1-p_i} = e^{z_i} \;\Rightarrow\; p_i = \frac{e^{z_i}}{1 + e^{z_i}} = \frac{1}{1 + e^{-z_i}} = \sigma(z_i),$$

the logistic (sigmoid) function.

**Interpretation.** Raising feature $j$ by one unit multiplies the odds of an outage by $e^{w_j}$. Features
are standardised, so $e^{w_j}$ is the odds ratio for a one-standard-deviation increase. This is how the
coefficient table (`report/tables/models/logreg_coefficients_v1.csv`) is read.

## 2. Likelihood

Given $\mathbf{x}_i$, each label is a Bernoulli trial with success probability $p_i$:
$P(y_i \mid \mathbf{x}_i) = p_i^{\,y_i} (1-p_i)^{1-y_i}$ (this equals $p_i$ when $y_i = 1$ and $1-p_i$ when
$y_i = 0$). Assuming site-days are independent given their features, the likelihood is

$$L(\mathbf{w}, b) = \prod_{i=1}^{n} p_i^{\,y_i} (1-p_i)^{1-y_i}.$$

## 3. Loss: negative log-likelihood (cross-entropy)

Maximising $L$ is the same as minimising $-\log L$, which turns the product into a sum:

$$\ell(\mathbf{w}, b) = -\sum_{i=1}^{n} \Big[\, y_i \log p_i + (1-y_i)\log(1-p_i) \,\Big].$$

## 4. Gradient

**Derivative of the sigmoid:**

$$\sigma'(z) = \frac{e^{-z}}{(1+e^{-z})^2} = \frac{1}{1+e^{-z}} \cdot \frac{e^{-z}}{1+e^{-z}} = \sigma(z)\,\big(1-\sigma(z)\big).$$

**One term of the loss.** Write $\ell_i = -[\,y_i \log p_i + (1-y_i)\log(1-p_i)\,]$ with $p_i = \sigma(z_i)$. By the
chain rule:

$$\frac{\partial \ell_i}{\partial z_i}
= -\left[\frac{y_i}{p_i} - \frac{1-y_i}{1-p_i}\right] p_i(1-p_i)
= -\big[\,y_i(1-p_i) - (1-y_i)p_i\,\big]
= p_i - y_i .$$

Since $\partial z_i / \partial \mathbf{w} = \mathbf{x}_i$ and $\partial z_i / \partial b = 1$:

$$\nabla_{\mathbf{w}} \ell = \sum_{i=1}^{n} (p_i - y_i)\,\mathbf{x}_i = \mathbf{X}^\top(\mathbf{p} - \mathbf{y}),
\qquad \frac{\partial \ell}{\partial b} = \sum_{i=1}^{n} (p_i - y_i).$$

Each site-day pushes the weights by **(prediction error) × (its features)**. Setting the gradient to zero
gives equations that are nonlinear in $\mathbf{w}$ (through $p_i$), so there is **no closed-form solution**,
unlike linear regression. The weights are found iteratively, e.g. gradient descent
$\mathbf{w} \leftarrow \mathbf{w} - \eta\, \mathbf{X}^\top(\mathbf{p}-\mathbf{y})$, or Newton's method below.

## 5. Convexity: why there is one best solution

Differentiate the gradient again, using $\partial p_i / \partial z_i = p_i(1-p_i)$:

$$\mathbf{H} = \nabla^2_{\mathbf{w}} \ell = \sum_{i=1}^{n} p_i(1-p_i)\,\mathbf{x}_i \mathbf{x}_i^\top = \mathbf{X}^\top \mathbf{S}\,\mathbf{X},
\qquad \mathbf{S} = \operatorname{diag}\big(p_i(1-p_i)\big).$$

For any vector $\mathbf{v}$: $\mathbf{v}^\top \mathbf{H} \mathbf{v} = \sum_i p_i(1-p_i)\,(\mathbf{x}_i^\top \mathbf{v})^2 \ge 0$,
because every $p_i(1-p_i) > 0$. $\mathbf{H}$ is positive semi-definite, so **$\ell$ is convex**: every local
minimum is the global minimum, and the solver cannot get stuck. Newton's method uses $\mathbf{H}$ directly,
$\mathbf{w} \leftarrow \mathbf{w} - \mathbf{H}^{-1}\nabla\ell$ (iteratively reweighted least squares); L-BFGS, the
solver C uses, approximates $\mathbf{H}^{-1}$ from recent gradients.

## 6. Regularisation (hyperparameter $C$)

If one class can be perfectly separated along some direction, $\ell$ keeps decreasing as $\|\mathbf{w}\| \to \infty$
and the weights blow up. With 31 correlated features and data that shift over time, large weights also
overfit. scikit-learn's L2-penalised objective is

$$J(\mathbf{w}, b) = \frac{1}{2}\|\mathbf{w}\|^2 + C \sum_{i=1}^{n} \ell_i
\;\;\equiv\;\; \ell(\mathbf{w}, b) + \frac{1}{2C}\|\mathbf{w}\|^2 ,$$

(the intercept is not penalised with L-BFGS). Small $C$ means a strong penalty and a simpler model. The
gradient gains a term $\mathbf{w}/C$ and the Hessian gains $\mathbf{I}/C$, which makes it **strictly** positive
definite: the minimum is now unique.

**Probabilistic reading (MAP).** Put an independent Gaussian prior on each weight,
$w_j \sim \mathcal{N}(0, \tau^2)$. Then
$-\log P(\mathbf{w} \mid \text{data}) = \ell(\mathbf{w}, b) + \frac{1}{2\tau^2}\|\mathbf{w}\|^2 + \text{const}$,
so the penalised fit is the **most probable model given the data and a prior belief that each effect is small**,
with $\tau^2 = C$. Standardising features first matters: the same penalty then applies to every feature on a
comparable scale. C's grid runs from $C = 10^{-4}$ to $1$.

## 7. Class weights (`class_weight = "balanced"`)

About 8.5 % of site-days are positive (features v2). Unweighted, the loss is dominated by negatives. A weighted loss
multiplies each term by a class weight:

$$\ell_{\text{w}} = -\sum_{i} \omega_{y_i}\Big[\,y_i \log p_i + (1-y_i)\log(1-p_i)\,\Big],
\qquad \omega_1 = \frac{n}{2 n_1},\;\; \omega_0 = \frac{n}{2 n_0},$$

where $n_1, n_0$ count positives and negatives in training. With positive share $\pi = n_1/n$, the ratio is

$$\frac{\omega_1}{\omega_0} = \frac{n_0}{n_1} = \frac{1-\pi}{\pi} = \frac{146{,}862}{14{,}951} \approx 9.8
\quad\text{(train split 2019-2021, features v2: } \pi = 9.2\,\%\text{)}.$$

The gradient becomes $\mathbf{X}^\top \boldsymbol{\Omega}(\mathbf{p}-\mathbf{y})$ with
$\boldsymbol{\Omega} = \operatorname{diag}(\omega_{y_i})$: each missed outage pulls about 10 times harder.

**Effect on the probabilities.** Weighting positives by $\omega_1/\omega_0$ is equivalent to seeing each
positive that many more times, which shifts the fitted log-odds up by about $\log(\omega_1/\omega_0)$ (exactly
so for the intercept-only model). The scores then **rank** sites as before but are **no longer calibrated**
probabilities; this is why the team reports calibration error (ECE) alongside PR-AUC and recall@10.

## 8. Link to the decision and the cost matrix

With calibrated probabilities, alerting site $i$ is worth it when the expected cost of not alerting exceeds
the expected cost of alerting:

$$p_i \, c_{FN} > (1-p_i)\, c_{FP}
\;\;\Longleftrightarrow\;\;
p_i > \frac{c_{FP}}{c_{FP} + c_{FN}} = \frac{1}{1 + 10} \approx 0.09 .$$

Two consequences for this project:

1. **Under the alert budget, only the ranking matters.** The planner takes the 10 highest scores each day,
   and $\sigma$ is monotonic, so ranking by $p_i$ is the same as ranking by $z_i = \mathbf{w}^\top \mathbf{x}_i + b$.
   Class weighting, which shifts all log-odds by the same constant, leaves this ranking almost unchanged;
   its effect on the ranking comes only through the different weights $\mathbf{w}$ it learns.
2. **The balanced weight ratio (~10) is close to the cost ratio (10:1).** Weighting positives by
   $c_{FN}/c_{FP}$ moves the model's 0.5 cut-off to the cost-optimal threshold above. "Balanced" weighting
   is therefore close to fitting the model **for our cost matrix**, but only if the probabilities are then
   used with the 0.5 cut-off, not as calibrated risks.

## Defence checklist (what A must be able to reproduce without notes)

- Why the log-odds, not the probability, is linear; how $\sigma$ follows.
- Likelihood → cross-entropy; the three-line derivation of $\partial \ell / \partial z = p - y$.
- Why there is no closed form, and why convexity guarantees one minimum.
- What $C$ does, and the MAP/Gaussian-prior reading.
- What class weighting does to the loss, the probabilities and the ranking.
- The threshold $c_{FP}/(c_{FP}+c_{FN})$ and why the budget makes the ranking, not the threshold, decisive.

## Open items

- [ ] C: check every step against the implementation (penalty, solver, intercept, class-weight formula).
- [x] Class balance refreshed from features v2 (8.5 % overall, 9.2 % train; ratio 9.8).
- [ ] Cite one textbook source for the derivation: ISLR (James et al., §4.3) or HOMLP (Géron, ch. 4).
