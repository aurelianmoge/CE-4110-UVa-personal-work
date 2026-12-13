# Notes on the results

> **Working notes, not report text.** They were written with AI. The course asks that all the text of the report be your own,
> so use them to check a number or a method, then write the report yourself.

**The question.** When several places share one flood-protection budget, who gets protected, and what does fairness cost?

**What we did.**

1. Reproduce the original model for one dike, with its own solver, then solve it exactly (dynamic programming).
2. Add an uncertain future: 500 possible futures instead of one.
3. Describe 31 Dutch and 71 French coastal areas with the same method.
4. Link the areas with one budget, and share it with several rules: cheapest overall, or fairer rules.
5. Look at who can pay, at who lives in the places that depend on dikes, and check whether the results hold.

**What we find.**

| Question | Short answer | Figures |
|---|---|---|
| Do we reproduce the original model? | Yes: nearly the same plan, total cost within 0.3% | a1, a2 |
| Does uncertainty matter for one dike? | Yes: raise a little more, and sooner | b2 |
| Are dikes worth it? | Yes: the cheapest plans avoid at least 94% of the losses | d1 |
| Who gets protected first? | Dense places, not rich ones | d3 |
| What do fairness rules change? | Income weights: almost nothing. Counting every home the same: more | d4, d5, d6 |
| What does it cost to protect the worst-off? | A 1/1000 minimum: +0.6% on the Dutch coast, +25% on the French one | d7 |
| Who should pay? | Local money alone is not enough for some areas; sharing the cost solves most of it | e1, e2 |
| Are poorer neighbourhoods more exposed? | In France, yes. In the Netherlands, no clear pattern | f2 |
| Why do the countries differ? | Not because of the discount rates. Partly because France starts from a weaker protection | g1 |

**Words.** "Protection" = one flood every ... years, on average over the next 100 years. "Losses" = flood damage, deaths and distress, discounted.
"Cheapest overall" = the plans with the lowest total of dikes + floods. Equations: `METHODS.md`. Sources of the inputs: `README.md`.

## Part a: the original model, one dike

### a1. The basic trade-off: pay now, or pay for floods later

![](figures/a1_tradeoff.png)

- Dike ring 15, known future, discount rate 4%, as in the original script. The best first raise is 56 cm, and the total cost 545 M€.
- The curve is flat near the best point: 10 cm more or less changes little.
- Waiting one year costs almost the same (white point, 547 M€).

### a2. Our method finds the same result as the original one

![](figures/a2_reproduction.png)

| Method | First raise | Second raise | Total cost |
|---|---|---|---|
| Original solver (NSGA-II), limit 1/2000 | 59 cm | 51 cm in year 52 | 547.6 M€ |
| Our DP, limit 1/2000 | 56 cm | 50 cm in year 47 | 546.2 M€ |
| Our DP, no limit | 56 cm | 54 cm in year 51 | 545.0 M€ |

- Left: the saw-tooth of the paper. The water rises, the flood probability too, until the next raise.
- Right: cost against safety. The DP line is below the NSGA-II points: the original solver is close to the best plans, and the DP reaches them.
- **Careful**: NSGA-II starts from random plans, so another run gives slightly different numbers. The DP always gives the same.

## Part b: one dike, uncertain future

### b1. The water rises between half and twice as fast as expected

![](figures/b1_futures.png)

- Ring 15: 0.76 cm per year in the central future, or 57 cm between today and 2100. The dike strength and the losses are uncertain too.
- On the two coasts (parts c to g), the central value is 0.67 cm per year, or 50 cm by 2100.
- **Careful**: these are our ranges, not a climate forecast.

### b2. An uncertain future: raise more, and sooner

![](figures/b2_three_planners.png)

- Three planners, tested in the same 500 futures, over the next 100 years:

| Planner | First raise | Second raise | Investment | Mean loss | Mean loss, worst 5% |
|---|---|---|---|---|---|
| Known future | 56 cm | year 51 | 398 M€ | 206 M€ | 922 M€ |
| Expected cost | 58 cm | year 46 | 465 M€ | 133 M€ | 505 M€ |
| Risk-averse | 70 cm | year 37 | 627 M€ | 51 M€ | 167 M€ |

- Over 100 years, the first two planners cost almost the same on average (604 and 598 M€). The difference is in the bad futures.
- **Careful**: the plan is fixed today. A planner who watches the water and adapts would do better.

## Part c: the data of the two coasts

### c1. Two coasts, 102 areas

![](figures/c1_areas.png)

- **Dutch coast**: 31 sections of dike rings, 7.4 M residents, of whom 1.0 M would be under water in one flood.
- **French coast**: 71 areas, 684,000 residents in low-lying places; we assume that one flood reaches half of them.
- **Income of the residents / national mean**: 1.02 on the Dutch coast, 0.90 on the French one.
- **Careful**: the two groups are coasts, not whole countries. The Dutch rivers and lakes are not included.

### c2. What differs between the two coasts

![](figures/c2_inputs.png)

- The Dutch coast starts 20 to 100 times safer. The cost of dikes per home and the loss per resident are closer.
- **Careful**: in France, the flood probability today (1/100) and the effect of a raise (38 cm) are the same everywhere, because there are no local data. These are the weakest inputs of the project.

### c3. What we count as a loss: the same things in both countries

![](figures/c3_value_of_a_flood.png)

- We use the official Dutch method for both coasts: damage to buildings, deaths, distress. 44% of the losses are not material, in both countries.
- Every home has the same value per m², rich or poor. One flood costs 131,000 € per flooded resident on the Dutch coast, and 78,000 € on the French one.
- **Careful**: a death counts for 6.7 M€ in both countries. The French official value is about half of it (test in g2: deaths not counted).

### c4. Our model ranks the Dutch areas like the official study, but protects them more

![](figures/c4_official_optimum.png)

- The official study computed the best flood probability of the same areas with other software. The ranking is nearly the same (correlation 0.92).
- **Careful**: our plans are stricter, 2.4 times in the median area (from 0.8 to 6.5). So trust the **comparisons** between areas and rules more than the exact levels.

## Part d: several dikes, one budget

### d1. The cheapest plans avoid almost all the losses

![](figures/d1_what_plans_achieve.png)

| Next 100 years | Dutch coast | French coast |
|---|---|---|
| Residents flooded, dikes never raised | 214,000 | 7.3 M |
| Residents flooded, cheapest plans | 12,000 | 22,000 |
| Losses, dikes never raised | 25.3 billion € | 176.5 billion € |
| Losses, cheapest plans | 1.5 billion € | 1.1 billion € |
| Price of the plans (300 years, discounted) | 2.7 billion € | 3.7 billion € |

- **Careful**: the French bars "never raised" are extreme. We assume 1/100 today and an effect of 38 cm, so with the rising sea the same places are flooded again and again (a resident flooded three times counts three times). In reality people would move or protect themselves. Read them as "doing nothing is not an option", not as a forecast.

### d2. A plan is a staircase

![](figures/d2_four_areas.png)

- Each raise has a fixed cost, so it is better to raise a lot, rarely. Between two raises, protection goes down.
- The two large places (Zuid-Holland-Kust, Dunkerque) are much better protected than the two small ones (Ameland, Île de Ré).
- The French areas raise now, the Dutch ones later: they start from a much better protection.

### d3. Money goes to dense places, not to rich ones

![](figures/d3_why_protected.png)

- Protection follows the number of homes protected per euro of dike (correlation 0.85 and 0.95).
- House value: no link on the Dutch coast, a negative one on the French coast (-0.33).
- Income: French poorer areas are better protected (-0.50). On the Dutch coast the link goes the other way (+0.32) but is not significant.
- **Careful**: this first link is partly expected, because the model looks for the most useful euro. The interesting result is that income goes in opposite directions in the two countries.
- The dense French ports (Calais, Dunkerque, Le Havre) are poorer, and the dense Dutch west is richer. At equal density, the link with income drops from 0.32 to -0.08 (Netherlands) and from -0.50 to -0.25 (France).

### d4. Income weights move money towards poorer areas, but only a little

![](figures/d4_income_weights.png)

- With real incomes, areas poorer than the national mean get 3.3% more investment on the Dutch coast and 0.8% more on the French one.
- If the income gaps were three times larger, they would get 13.5% and 4.3% more. So the weights work; it is the incomes of the areas that are too similar.
- **Careful**: the right panel is imagined. There is no budget limit here.

### d5. The rules change some areas, rarely the order

![](figures/d5_who_is_protected.png)

- Grey and blue marks overlap: income weights change almost nothing. "Every home the same" moves more areas.
- The Dutch minimum helps the four least protected areas, the Wadden islands.

### d6. What each rule costs, with the same budget

![](figures/d6_rules_and_budget.png)

- **Income weights**: losses +1% or less.
- **Every home the same**: losses +10 to +14% on the Dutch coast with 8 to 6% fewer residents flooded; losses +5 to +7% in France, with no gain in residents.
- **Minimum 1/1000**: cheap on the Dutch coast with a full budget (+3%), expensive with half of it (+36%). In France, even the full budget cannot pay for it.
- **Careful**: differences of 1 or 2% mean nothing, because plans move in steps.

### d7. Protecting the worst-off: cheap on the Dutch coast, expensive on the French one

![](figures/d7_efficiency_and_fairness.png)

- Left: each line shows how much protection of the least protected area we can buy. No budget limit here.

| Rule | Dutch coast: extra cost | Dutch: residents flooded | French coast: extra cost | French: residents flooded |
|---|---|---|---|---|
| Minimum 1/1000 | +0.6% | -4% | +24.9% | -77% |
| Minimum 1/10,000 | +42.4% | -68% | +56.9% | -96% |
| Nobody worse than today | +26.9% | -53% | +9.1% | -32% |

- Right: per resident who is no longer flooded, a 1/1000 minimum costs about the same on both coasts: 64,000 € and 71,000 €. **So France pays more because it has more to do, not because each flooding avoided is more expensive**: with the cheapest plans, 31 French areas are below 1/1000, and no Dutch area is.

### d8. The cheapest plans let some areas become less safe than today

![](figures/d8_safer_than_today.png)

- 19 of the 31 Dutch areas, with 35% of the residents; 4 of the 71 French areas, with 1%. With half of the budget: 30 and 31 areas.
- Reason: the Dutch coast is already very safe, and for some areas staying at that level costs more than the losses it avoids.
- **Politically**, this is hard to accept. The rule "nobody worse than today" (d7) avoids it, for +27% and +9% of the total cost.

### d9. What one community gains, the other loses

![](figures/d9_two_communities.png)

- Each half of the residents has its own objective, with the same budget. The black point is the cheapest overall.
- Counting the losses of the poorer half twice costs about 3% more losses in both countries. Further on the curve, each gain is smaller and more expensive.
- **Careful**: on the Dutch coast, the richer half is a single area, Zuid-Holland-Kust (3.1 of the 7.4 M residents), so the Dutch curve says less.

### d10. Market prices would help expensive places

![](figures/d10_house_prices.png)

- If losses followed house prices, Île de Ré would go from one flood every 1,382 years to 2,275, and Calais from 69,951 to 45,962.
- The effect is larger in France because prices differ more there. Poorer French areas stay better protected, but less clearly (-0.50 becomes -0.39).
- Only 3% of the budget moves.

### d11. Counting second homes changes who is protected

![](figures/d11_second_homes.png)

- If only permanent residents count, the money goes from the seaside resorts (Île de Ré, Narbonne) to the ports (Le Havre, Calais, Dunkerque).
- This is a political choice, not a technical one. **Careful**: France only, there are no Dutch data.

## Part e: who can pay?

### e1. If every area pays for itself, many French areas cannot follow

![](figures/e1_who_can_pay.png)

- Each area borrows over 30 years, and raises its dike again when the loan is paid back. Only the homes at risk pay.
- With at most 200 € per home and per year, 65% of the Dutch areas can pay for their best plan, and 23% of the French ones. Losses are 1.2 times and 16 times those of the best plans.
- **Careful**: the gap comes mostly from the starting point. France starts at 1/100 in our model and must invest now (see g1).

### e2. Sharing the cost solves most of the problem

![](figures/e2_real_systems.png)

- We apply both real systems to both coasts, with the French legal limit of 40 € per inhabitant for the local part.

| Who pays | Dutch areas above 40 € | Losses | French areas above 40 € | Losses |
|---|---|---|---|---|
| All local | 19 of 31 | x2.3 | 13 of 71 | x2.4 |
| French rule: 60% local | 13 of 31 | x1.4 | 5 of 71 | x1.2 |
| Dutch rule: 10% local | 3 of 31 | x1.0 | 0 of 71 | x1.0 |

- The five French areas are places with many second homes and average or high incomes: Noirmoutier, Île de Ré, Pays Bigouden Sud, Oléron, Auray-Quiberon.
- **Careful**: we share the cost of all the raises in the same proportion as the programme that followed the Xynthia storm.

## Part f: who lives behind the dikes?

### f1. 64% of Dutch residents depend on protection, 8% of French residents

![](figures/f1_exposure_map.png)

- Every neighbourhood of both countries, 100-year flood, as if there were no dikes.
- **Careful**: this is not who is flooded today. For the sea, the method only compares the height of the ground with the water level.

### f2. In France, poorer neighbourhoods are more exposed

![](figures/f2_income_and_exposure.png)

- The poorest fifth of the French residents is 25% more exposed than average, the richest fifth 24% less. Inside the same municipality, exposed neighbourhoods are 6% poorer (between 4 and 8%).
- In the Netherlands there is no clear pattern: the sign changes with the method.
- **Link with part d**: in France, exposure is unequal, but a cheapest-overall plan does not make it worse between areas.

## Part g: do the results hold?

### g1. Why the two countries differ

![](figures/g1_same_conditions.png)

- We remove the differences one after the other. The discount rates do not explain the gap.
- **Who can pay**: with the same flood probability today and the same effect of a raise, the two coasts are close (x2.9 and x1.6). So the French difficulty in e1 comes from the starting point.
- **Cost of a minimum**: France stays more expensive, even more so (93% against 9%). This comes from the places. On the Dutch coast, three large areas hold 60% of the possible losses, so the small areas weigh little in the total. In France, the losses are spread over more places, and many of them protect few homes per euro of dike.

### g2. One assumption at a time

![](figures/g2_assumptions.png)

- In all the tests a 1/1000 minimum costs more on the French coast (12 to 45%) than on the Dutch one (0.2 to 2.3%), and income weights never change an investment by more than 13%.
- The losses when every area pays for itself are the least certain number in France: between x10 and x48.

### g3. Random errors in every area

![](figures/g3_random_errors.png)

- Black line: our inputs. Points: 10 sets of random errors, up to x2 on costs, losses and flood probabilities.
- The links with density and with income keep their sign in all the draws.

## What to remember about the limits

- **Solid**: the order of the areas, the small effect of income weights, the difference between the two coasts for a minimum.
- **Fragile**: exact protection levels (c4), French losses when every area pays for itself (g2), anything that depends on the 1/100 of the French coast.
- **Not in the model**: learning over time, failures of one dike that flood two areas, other solutions than dikes (moving homes, raising houses, warnings), people moving in or out, construction lasting several years.
