```{=latex}
\appendices
\section{Derivation of Logistic Regression}
\label{app:logreg}
```

We derive the logistic regression used in Section\ \ref{sec:methods}: an L2-penalised model fitted by L-BFGS on standardised
features, with the penalty $C$ and the class weighting chosen on validation data.

*Model.* For site-day $i$ with features $\mathbf{x}_i \in \mathbb{R}^{d}$ and label $y_i \in \{0,1\}$, a
linear score $z_i = \mathbf{w}^\top\mathbf{x}_i + b$ is unbounded, so we model the log-odds as linear,
$\log\frac{p_i}{1-p_i} = z_i$, which gives

\begin{equation}
p_i = P(y_i = 1 \mid \mathbf{x}_i) = \frac{1}{1 + e^{-z_i}} = \sigma(z_i).
\label{eq:sigmoid}
\end{equation}

Raising feature $j$ by one standard deviation multiplies the odds of an outage by $e^{w_j}$.

*Likelihood and loss.* Treating each label as a Bernoulli trial, independent given the features, the negative
log-likelihood is the cross-entropy

\begin{equation}
\ell(\mathbf{w}, b) = -\sum_{i=1}^{n}\left[y_i \log p_i + (1-y_i)\log(1-p_i)\right].
\label{eq:ce}
\end{equation}

*Gradient.* Since $\sigma'(z) = \sigma(z)\,(1-\sigma(z))$, one term of (\ref{eq:ce}) has derivative

\begin{equation}
\frac{\partial \ell_i}{\partial z_i}
= -\left[\frac{y_i}{p_i} - \frac{1-y_i}{1-p_i}\right]p_i(1-p_i) = p_i - y_i,
\label{eq:dz}
\end{equation}

so $\nabla_{\mathbf{w}}\ell = \mathbf{X}^\top(\mathbf{p}-\mathbf{y})$ and
$\partial\ell/\partial b = \sum_i (p_i - y_i)$. The equations $\nabla\ell = 0$ are nonlinear in $\mathbf{w}$, so
there is no closed form, and the weights are found iteratively.

*Convexity.* Differentiating again gives the Hessian

\begin{equation}
\mathbf{H} = \mathbf{X}^\top\mathbf{S}\,\mathbf{X}, \qquad \mathbf{S} = \operatorname{diag}\big(p_i(1-p_i)\big).
\label{eq:hessian}
\end{equation}

For any $\mathbf{v}$, $\mathbf{v}^\top\mathbf{H}\mathbf{v} = \sum_i p_i(1-p_i)(\mathbf{x}_i^\top\mathbf{v})^2 \ge 0$,
so $\ell$ is convex and every local minimum is global. Newton's method uses $\mathbf{H}$ directly; L-BFGS
approximates $\mathbf{H}^{-1}$ from recent gradients.

*Regularisation.* With correlated features and data that shift over time, large weights overfit, and under
separation they diverge. The penalised objective

\begin{equation}
J(\mathbf{w}, b) = \ell(\mathbf{w}, b) + \frac{1}{2C}\lVert\mathbf{w}\rVert^2
\label{eq:l2}
\end{equation}

adds $\mathbf{I}/C$ to $\mathbf{H}$, making it strictly positive definite and the minimum unique (the intercept
is not penalised). It is the maximum a posteriori estimate under a Gaussian prior
$w_j \sim \mathcal{N}(0, C)$: the most probable model given the data and a prior that each effect is small.

*Class weights.* With a positive share $\pi$, balanced weighting multiplies each term of (\ref{eq:ce}) by
$\omega_{y_i}$, with $\omega_1/\omega_0 = (1-\pi)/\pi$. On our training years this is
$146{,}862 / 14{,}951 \approx 9.8$: each outage day counts about ten times as much as a normal day. This shifts
the fitted log-odds up by about $\log(\omega_1/\omega_0)$, so the scores still rank sites but are no longer
calibrated probabilities. Validation selected the unweighted model, whose test calibration error is 0.009.

*Link to the decision.* With calibrated probabilities, alerting a site pays off when
$p_i\,c_{FN} > (1-p_i)\,c_{FP}$, that is, when $p_i > c_{FP}/(c_{FP}+c_{FN}) = 1/11$. The balanced weight ratio
($\approx 9.8$) is close to our cost ratio (10:1), so balanced weighting approximately fits the model to the cost
matrix of Table \ref{tab:cost}. Under a fixed budget, however, only the ranking matters: $\sigma$ is monotonic,
so ranking by $p_i$ equals ranking by $z_i$.
