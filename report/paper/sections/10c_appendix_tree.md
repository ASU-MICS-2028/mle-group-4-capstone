<!-- DRAFT for C to check: condensed from Appendix C1 of report/draft/C_methods_results.md; worked-example
numbers re-checked against report/tables/models/gini_worked_example_v2.csv on 11 Dec 2026. -->

```{=latex}
\section{Decision Trees and the Gini Criterion}
\label{app:tree}
```

A decision tree splits the training data with questions of the form "is feature $j$ greater than $t$?",
choosing at each step the question that leaves the two groups as pure as possible
[@breiman1984classification]. The random forest of Section\ \ref{sec:methods} averages 400 such trees.

*Gini impurity.* For a node of $n$ site-days of which a share $p$ had an outage,

\begin{equation}
G(p) = 1 - p^2 - (1-p)^2 = 2p(1-p).
\label{eq:gini}
\end{equation}

$G$ is the probability that two site-days drawn at random from the node, with replacement, have different
labels. It is 0 for a pure node and largest, 0.5, at $p = 0.5$. Our training split has $n = 161{,}813$ and
$14{,}951$ outages, so $p = 0.0924$ and $G = 0.1677$.

*Splitting rule.* A question $(j,t)$ divides a node into a "yes" child $L$ and a "no" child $R$ with sizes
$n_L, n_R$ and outage shares $p_L, p_R$. The impurity after the split, and the gain, are

\begin{equation}
G_{\text{split}} = \frac{n_L}{n}\,G(p_L) + \frac{n_R}{n}\,G(p_R), \qquad \Delta G = G(p) - G_{\text{split}},
\label{eq:gain}
\end{equation}

and the tree picks the $(j,t)$ with the largest $\Delta G$. Only midpoints between consecutive distinct sorted
values of a feature need checking, since any threshold between two neighbours gives the same partition.

*Splitting never increases impurity.* Let $w_L = n_L/n$ and $w_R = n_R/n$. The parent's share is the weighted
mean of the children's, $p = w_L p_L + w_R p_R$. Since $G''(p) = -4 < 0$, $G$ is strictly concave, so by Jensen's
inequality

\begin{equation}
G(w_L p_L + w_R p_R) \ge w_L\,G(p_L) + w_R\,G(p_R),
\end{equation}

that is, $\Delta G \ge 0$, with equality only if $p_L = p_R$, a split that separates nothing. An unrestricted
tree therefore keeps finding splits with positive gain until every leaf is pure and the training data are
memorised. This is why tree size is limited (depth 6 and at least 20 site-days per leaf, Table\ \ref{tab:tuning}).

*Leaf prediction.* A leaf $\ell$ predicts its training outage share, $\hat p_\ell = \frac{1}{n_\ell}\sum_{i \in \ell} y_i$,
the maximum-likelihood estimate of a Bernoulli probability. Trees therefore output probabilities, and averaging
them across the forest keeps that interpretation.

*Worked example.* Table\ \ref{tab:gini} evaluates three candidate first questions on the training split. For the
best, $(69{,}900/161{,}813)(0.22842) + (91{,}913/161{,}813)(0.11746) = 0.09867 + 0.06672 = 0.16539$, so
$\Delta G = 0.16772 - 0.16539 = 0.00233$. Of the three, the tree would first ask whether a site had more than an
hour of outages in the past week: sites that did had an outage rate of 13.2\%, against 6.3\% for the rest.

\begin{table}[t]
\centering
\caption{Gini Gain of Three Candidate First Splits (Training, $G = 0.16772$)}
\label{tab:gini}
\begin{tabular}{p{0.34\columnwidth}rrr}
\hline
\textbf{Question} & \textbf{$p$ yes} & \textbf{$p$ no} & \textbf{$\Delta G$} \\
\hline
Outage minutes, past week $> 60$ & 0.132 & 0.063 & 0.00233 \\
Hours since last long outage $> 48$ & 0.078 & 0.168 & 0.00216 \\
Long outage in past 24 h & 0.177 & 0.084 & 0.00133 \\
\hline
\end{tabular}
\end{table}

LightGBM also grows trees greedily, but scores a split by the reduction in log-loss, using its first and second
derivatives, rather than by Gini; the recursive procedure and the leaf-size limits are the same.
