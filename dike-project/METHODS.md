# Methods: what we solve, and how

> Working notes written with AI, to check the method. The text of the report must be your own.

## 1. The original model: one dike (Eijgenraam et al. 2014)

The planner chooses the raise $u_t \ge 0$ (cm) of each year. The height built since today is $h_t = h_{t-1} + u_t$, with $h_{-1} = 0$.

| | Equation |
|---|---|
| Cost of a raise | $I(h_{t-1}, u_t) = (c + b\,u_t)\,e^{\lambda (h_{t-1} + u_t)}$ if $u_t > 0$, else 0 |
| Flood probability | $P_t = P_0\, e^{\alpha(\eta t - h_t)}$ |
| Loss in a flood | $V_t = V_0\, e^{\gamma t + \zeta h_t}$ |
| **Total cost** | $\min_u \sum_t e^{-\delta t}\,[\,I(h_{t-1}, u_t) + P_t V_t\,]$ + losses after year 300 |

| Symbol | Meaning | Ring 15 |
|---|---|---|
| $P_0$ | flood probability today | 1/730 |
| $V_0$ | loss if a flood happens today | 11,810 M€ |
| $\alpha$ | how fast the probability falls when the dike is raised (per cm) | 0.0502 |
| $\eta$ | rise of the water | 0.76 cm per year |
| $c, b, \lambda$ | cost of a raise: fixed, per cm, and extra for high dikes | 125.6; 1.127; 0.0098 |
| $\zeta$ | extra loss behind a higher dike (per cm) | 0.0038 |
| $\gamma, \delta$ | growth of the losses, discount rate | 2%, 4% |

**Solved in two ways, with the same result** (notebook, part a):

1. **NSGA-II**, the evolutionary algorithm of the Rhodium script we started from. It tries 10,000 plans of 6 raises.
2. **Dynamic programming**, as in homework 5. Stage = year, state = height, decision = raise. Backwards from year 300:

$$F_t(h) = \min_{u \ge 0}\; e^{-\delta t}\, I(h, u) + L_t(h+u) + F_{t+1}(h+u)$$

where $L_t(h)$ is the discounted expected loss of year $t$ at height $h$. DP finds the best plan for certain, on a grid of 2 cm and whole years.

| | Original | Ours |
|---|---|---|
| Solver | NSGA-II | DP |
| Future | one | 500 |
| Places | one ring at a time | 31 Dutch and 71 French coastal areas |
| Discount rate | 4% | official rates of today: 2.25% (NL), 3.2% (FR) |
| Budget | a cap of 1,000 M€ for one ring | one budget shared by all the areas |
| Fairness | no | weights, or a minimum for everyone |

## 2. What we add

1. **Uncertainty.** 500 futures $s$ for $P_0$, $V_0$ and $\eta$. $L_t(h)$ becomes the average $\frac{1}{500}\sum_s L_{t,s}(h)$. The plan is fixed today (open loop): this is not stochastic DP, because nobody observes the water and adapts.
2. **Risk aversion** (one dike only). We minimize investment + $\text{CVaR}_{5\%}$, the mean loss of the 5% worst futures.
3. **Several areas $i$, one budget $B$.** With $I_i$ and $L_i$ the total discounted investment and losses of area $i$, and $w_i$ its fairness weight:

$$\min \sum_i (I_i + w_i L_i) \quad \text{subject to} \quad \sum_i I_i \le B$$

The Lagrangian is $\sum_i [(1+\mu) I_i + w_i L_i] - \mu B$. For a given price $1+\mu$, **each area is a separate DP**. We raise the price until the budget is respected (bisection). $\mu$ is the shadow price of the budget.

| Fairness rule | In the equations |
|---|---|
| Cheapest overall | $w_i = 1$ |
| Income weights (equity weights) | $w_i = \dfrac{[(1-s_i)\,\omega_i + s_i]\,M_i + D_i}{M_i + D_i}$ with $\omega_i = (\bar y / y_i)^{\varepsilon}$, $\varepsilon = 1.2$ |
| Every home the same | $w_i = \dfrac{\sum_j V_j / \sum_j N_j}{V_i / N_i}$ |
| Minimum for everyone | $w_i = 1$, and average flood probability $\le 1/1000$ every year |

$y_i$: mean income of the residents of area $i$; $\bar y$: national mean; $\varepsilon$: aversion to inequality (0 = no weight). $V_i = M_i + D_i$: material losses, and deaths and distress. $D_i$ is not weighted, because a life already counts the same everywhere. $s_i$: share of second homes, whose owners' income is unknown (weight 1). $N_i$: homes flooded. The income weights $w_i$ go from 0.92 to 1.16 on the Dutch coast and from 0.93 to 1.13 on the French one.

4. **Trade-off curves.** Cost against protection of the worst-off: minimum stricter and stricter (constraint method). Poorer against richer half: weight $w$ from 1/16 to 16 on the losses of the poorer half (weighting method).
5. **What people can pay.** A raise that costs $I$ is paid back over 30 years: $A = I\,\delta / (1 - e^{-30\delta})$ per year. If an area cannot pay more than a limit, the DP only allows raises with $A$ below it.

## 3. Seen in class, or not?

| Method | Where | Status |
|---|---|---|
| Evolutionary algorithm (NSGA-II) | lectures 6 and 18, homework 8 | class |
| Backward DP | lectures 10-11, homework 5 | class |
| Expected cost, CVaR | lecture 12 | class; using CVaR **inside** a DP is an extension |
| Lagrange multiplier, shadow price | lectures 2, 3 and 7 | class |
| Trade-off curves (constraint and weighting methods) | lecture 18 | class |
| **One DP per area, linked by a price (Lagrangian decomposition)** | not in the slides | **advanced**: the best candidate for the bonus points |

**The advanced method in plain words.** One DP for all the areas would need the 71 heights at once as its state: impossible (curse of dimensionality). Instead, we ask each area separately: "if one euro of dike costs you 1.50 €, what do you build?" We change this price until the sum of the answers fits the budget. Everybody faces the same price, so the last euro is as useful everywhere.

**Not used**: stochastic DP and direct policy search. They answer another question: how to adapt while the future unfolds.

## 4. Limits of the methods

- Plans move in steps, so the budget is never spent exactly, and the decomposition can miss a slightly better combination.
- The risk-averse plan comes from an iterative method (solve, find the worst futures, solve again): good, but not proven optimal.

## 5. Where it is in the code

| Step | Code |
|---|---|
| Original model and solver | notebook, part a; `original/eijgenraam_reference.py` |
| Simple DP, written line by line | notebook, part a |
| Equations, fast DP for all the areas | `dikes.py`, sections 1 to 3 |
| CVaR planner | `dikes.py`, section 4 |
| Shared budget, weights, loans | `dikes.py`, section 5 |
| Same results in all versions | notebook, part a; `tests/test_dikes.py` |
