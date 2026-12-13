# Methods: what we solve, and how

> Working notes written with AI, to check the method. The text of the report must be your own.

## 1. One dike (Eijgenraam et al. 2014, unchanged)

The planner chooses the raise $u_t \ge 0$ (cm) of each year. The height built since today is $h_t = h_{t-1} + u_t$, with $h_{-1} = 0$.

| | Equation |
|---|---|
| Cost of a raise | $I(h_{t-1}, u_t) = (c + b\,u_t)\,e^{\lambda (h_{t-1} + u_t)}$ if $u_t > 0$, else 0 |
| Flood probability | $P_t = P_0\, e^{\alpha(\eta t - h_t)}$ |
| Loss in a flood | $V_t = V_0\, e^{\gamma t + \zeta h_t}$ |
| **Total cost** | $\min_u \sum_t e^{-\delta t}\,[\,I(h_{t-1}, u_t) + P_t V_t\,]$ + losses after year 300 |

**Solved with dynamic programming.** Stage = year, state = height, decision = raise. Backwards from year 300:

$$F_t(h) = \min_{u \ge 0}\; e^{-\delta t}\, I(h, u) + L_t(h+u) + F_{t+1}(h+u)$$

where $L_t(h)$ is the discounted expected loss of year $t$ at height $h$.

## 2. What we add

1. **Uncertainty.** 500 futures $s$ for $P_0$, $V_0$ and $\eta$. $L_t(h)$ becomes the average $\frac{1}{500}\sum_s L_{t,s}(h)$. The plan is fixed today (open loop): this is not stochastic DP, because nobody observes the sea and adapts.
2. **Risk aversion.** We minimize investment + CVaR, the mean loss of the 5% worst futures.
3. **Several areas $i$, one budget $B$.** With $I_i$ and $L_i$ the total discounted investment and losses of area $i$, and $w_i$ its fairness weight:

$$\min \sum_i (I_i + w_i L_i) \quad \text{subject to} \quad \sum_i I_i \le B$$

The Lagrangian is $\sum_i [(1+\mu) I_i + w_i L_i] - \mu B$. For a given price $\mu$, **each area is a separate DP**. We raise $\mu$ (the shadow price of the budget) until the budget is respected.

| Fairness rule | In the equations |
|---|---|
| Cheapest overall | $w_i = 1$ |
| Income weights | material losses $\times\,(\bar y / y_i)^{1.2}$ |
| Every home the same | $w_i$ such that the loss per flooded home is equal everywhere |
| Minimum for everyone | average flood probability $\le 1/1000$ every year |

## 3. Seen in class, or not?

| Method | Where | Status |
|---|---|---|
| Backward DP | lectures 10-11, homework 5 | class |
| Expected cost, CVaR | lecture 12 | class; using CVaR **inside** a DP is an extension |
| Lagrange multiplier, shadow price | lectures 2, 3 and 7 | class |
| Trade-off curves (constraint and weighting methods) | lecture 18 | class |
| **Splitting one large problem into one DP per area with a price (Lagrangian decomposition)** | not in the slides | **advanced**: the best candidate for the bonus points |

Why not one DP for all areas? With 71 areas the state would be 71 heights: the curse of dimensionality.

## 4. Limits of the methods

- Plans move in steps, so the budget is never spent exactly, and the decomposition can miss a slightly better combination.
- The risk-averse plan comes from an iterative method (solve, find the worst futures, solve again): good, but not proven optimal.
- The Rhodium example that the project started from uses an evolutionary algorithm (NSGA-II). We keep its equations and replace the solver by DP. `tests/test_dikes.py` checks that both give the same cost for the same plan.
