# Notes on the results

> **Working notes, not report text.** They were written with AI. The course asks that all the text of the report be your own,
> so use them to check a number or a method, then write the report yourself.

Everything comes from `dike_fairness.ipynb`; sources and quality of the inputs are in `README.md`.
"Protection" = one flood every ... years, on average over the next 100 years. "Losses" = discounted flood damage.

## Summary

| | Question | Short answer |
|---|---|---|
| 1 | Does uncertainty change the plan of one dike? | Yes: raise more, and sooner |
| 2 | Who gets protected when money goes where it is most useful? | Densely populated places, not rich ones |
| 3 | What do fairness rules change? | Income weights: almost nothing. Counting homes instead of value: a lot in the Netherlands |
| 4 | What does a minimum for everyone cost? | Very little in the Dutch areas, a lot on the French coast |
| 5 | Should second homes count? | It decides who is protected: seaside resorts or working ports |
| 6 | Shared fund, or each area for itself? | Sharing is much better, and matters more than the choice of a fairness rule |
| 7 | Is the French flood tax enough? | Yes in 67 areas of 71; not on three islands and in one resort area (Camargue) |
| 8 | Are poorer neighbourhoods more exposed? | In France, yes. In the Netherlands, no clear pattern |

---

## 0. The areas (part a)

![](figures/01_areas.png)

- **What**: 21 Dutch dike rings (3.2 M residents) and 71 French coastal areas (684,000 residents, 510,000 homes).
- **Method**: Dutch data from Eijgenraam et al. (2014). French areas: homes whose ground is below the 100-year sea level, grouped by intercommunality, at least 500 homes.
- **How complete**: France, 684,000 of the 766,000 exposed residents found on the mainland coast (official estimate: 850,000). Netherlands, 3.2 of 11.2 M: **the coast and the largest cities are missing**, so the Dutch results describe river and delta rings, not the country.
- **Income of exposed residents / national mean**: 0.90 in France, 1.01 in the Netherlands.

## 1. One dike, with and without uncertainty (parts b and c)

![](figures/02_one_dike.png)

- **Question**: how much should one dike be raised, and when? Does it matter that the future is unknown?
- **Why it matters**: it is the building block of everything else, and the link with the two papers (Eijgenraam: known future; Garner & Keller: uncertain future).
- **Method**: DP for ring 16. Three planners: known future, average cost over 500 futures, investment + CVaR (worst 5%). All three plans are then tested in the same 500 futures.
- **Result** (next 100 years):

| Planner | First raise | Second raise | Investment | Mean loss | Mean loss, worst 5% |
|---|---|---|---|---|---|
| Known future | 66 cm | year 65 | 1,292 M€ | 539 M€ | 3,036 M€ |
| Expected cost | 70 cm | year 57 | 1,503 M€ | 268 M€ | 1,386 M€ |
| Risk-averse | 78 cm | year 45 | 2,417 M€ | 85 M€ | 380 M€ |

- **Reading**: ignoring uncertainty doubles the mean loss. Risk aversion removes most of the bad futures, but costs about 900 M€ more.
- **How solid**: same costs as the original model (unit test); the optimality condition of the paper is satisfied within 6% on three other rings.
- **Limits**: one ring only. The plan is fixed today: a planner who watches the sea and adapts would do better. The 500 futures are our ranges, not a climate forecast.

## 2. Who gets protected (part d)

![](figures/03_why_protected.png)

- **Question**: if money goes where it avoids the most damage, which areas are left behind? The poor ones?
- **Why it matters**: the usual criticism of cost-benefit analysis is that it protects the rich.
- **Method**: one DP per area, linked by the price of the shared budget. Rank correlation between the protection of each area and its characteristics.
- **Result**:
  - Netherlands: protection follows density (0.79, p < 0.001), not house value (-0.18) nor income (-0.09), both not significant.
  - France: protection follows the number of homes per km of coast (1.00). Poorer areas are **better** protected (-0.45, p < 0.001), because the dense ports (Le Havre, Calais, Dunkerque) are poorer.
  - Least protected: Biesbosch (124 residents), one flood every 325 years; Lannion-Trégor, one every 19 years.
- **How solid**: with random errors in the French inputs, the correlation with income stays between -0.48 and -0.37, and with homes per km between 0.91 and 0.95.
- **Limits**: the French 1.00 is **built into the data** (same damage per home and same cost per km everywhere): it is not a discovery. For the same reason, we cannot see an effect of house value in France. A correlation between whole areas says nothing about the neighbourhoods inside them (see result 8).

## 3. What the fairness rules change (part d)

![](figures/04_who_is_protected.png)

- **Question**: with the same budget, how much does each fairness rule move protection, and what does it cost?
- **Why it matters**: these are the rules discussed in the literature (Kind et al. 2017; Johnson & Geldner 2023; Ciullo et al. 2020).
- **Method**: same budget for all rules (100%, 75% or 50% of what the best plans cost). Income weights and equal homes multiply the losses of each area; the minimum is a constraint in the DP.
- **Result** (budget 100%, compared with cheapest overall):

| Rule | Netherlands | France |
|---|---|---|
| Income weights | losses +1%, residents flooded +0% | losses +2%, residents flooded +1% |
| Every home the same | losses +11%, residents flooded -11% | same as cheapest overall |
| Minimum | 1/1000: losses +4%, residents flooded +1% | 1/100: cannot be paid with this budget |

- **Reading**: the average incomes of the areas are too similar (0.8 to 1.2 times the national mean) for income weights to matter. With a 75% budget the Dutch minimum costs +21% losses, and with 50% it cannot be paid.
- **How solid**: without a budget limit, income weights change the investment of an area by at most 12%, and by at most 22% under all the assumptions tested.
- **Limits**: **differences of 1 or 2% mean nothing**: plans move in steps, so the budgets are not spent exactly equally (up to 0.8% apart). "Every home the same" equals "cheapest overall" in France by construction. The figure shows only the 21 largest French areas.

## 4. The price of a minimum for everyone (part d)

![](figures/05_price_of_a_minimum.png)

- **Question**: what does it cost to guarantee a minimum protection everywhere?
- **Why it matters**: the Netherlands has a legal minimum for everyone; France does not set one national level for its coast.
- **Method**: no budget limit. The minimum goes from 1/100 to 1/30,000; extra total cost (dikes + floods) compared with the best plans.
- **Result**:

| Minimum | Netherlands: cost, residents flooded | France: cost, residents flooded |
|---|---|---|
| 1/100 | +0.0%, -0% | +27.5%, -53% |
| 1/1000 | +0.5%, -6% | +54.5%, -87% |
| 1/10,000 | +13.0%, -67% | +99.6%, -98% |

- **Reading**: the Dutch rings are dense and already close to the minimum. The French coast has many small areas with a long coast, where a dike costs more than the damage it avoids.
- **How solid**: a 1/1000 minimum costs 0.2 to 2.3% in the Netherlands and 32 to 87% in France under all the assumptions tested (figure 11). The contrast between countries holds, the exact French number does not.
- **Limits**: French dike costs are probably too high (dunes and natural coast protect part of the length we count), so this cost is probably too high as well. We assume a probability of 1/100 today everywhere: a 1/100 minimum therefore means "start raising now". Moving homes instead of building dikes is not considered.

## 5. Should second homes count? (part d)

![](figures/06_second_homes.png)

- **Question**: does a second home deserve the same protection as a home lived in all year?
- **Why it matters**: up to three quarters of the exposed homes of some areas are second homes; their owners pay the local taxes, but fewer people live there in winter (Xynthia was in February).
- **Method**: same budget, two ways to count: every home, or only permanent residents.
- **Result** (one flood every ... years):

| Area | Second homes | Every home counts | Only residents count |
|---|---|---|---|
| Île de Ré | 73% | 375 | 165 |
| Calais | 3% | 11,090 | 22,370 |
| Le Havre | 3% | 19,563 | 32,053 |

- **Reading**: the rule moves protection from the resorts to the ports. Neither is "right": it is a political choice, and here it matters much more than income weights.
- **Limits**: second homes are counted from the average of the municipality; they are probably more numerous near the sea, so the real effect may be larger. No data for the Netherlands.

## 6. One shared fund, or each area for itself (part e)

![](figures/07_who_pays.png)

- **Question**: if every home pays the same amount, does it matter whether the money is shared?
- **Why it matters**: in France the flood tax is local; the Dutch finance their main dikes together.
- **Method**: same contribution per home in both cases. Shared: one price for all. For itself: one price per area, limited by its own money. 100% = just enough for the best plans in a shared fund.
- **Result** (contribution of 100%):

| | Netherlands | France |
|---|---|---|
| Losses, each for itself / shared fund | x14.3 | x3.9 |
| Total cost (dikes + floods), each for itself / shared fund | x2.9 | x1.47 |

- **Reading**: some areas have more money than they need and others far too little. Even with four times the contribution, losses stay 16 to 19% higher than with a shared fund.
- **How solid**: the direction never changes. The size does: x2.8 to x37 in the Netherlands, x2.4 to x8.2 in France. With random errors in the French inputs: x3.7 to x5.6.
- **Limits**: losses are over 100 years, but the money pays for 300 years of plans. Areas cannot borrow from each other. A shared fund also means that some areas pay for others: this transfer is not judged here.

## 7. Is the French flood tax enough? (part e)

![](figures/08_french_tax.png)

- **Question**: can each French area pay for its best plan within the legal limit of 40 € per inhabitant a year?
- **Why it matters**: it is the real rule, so the result can be discussed as policy.
- **Method**: tax needed = cost of the best plan spread over the inhabitants of the whole intercommunality (a second home = one inhabitant). With State aid: 40% of the cost.
- **Result**: 4 areas of 71 need more than the limit. One flood every ... years:

| Area | Tax needed | Local tax only | With 40% State aid | Best plan |
|---|---|---|---|---|
| Île de Noirmoutier | 93 € | 107 | 320 | 925 |
| Île de Ré | 77 € | 90 | 261 | 375 |
| Terre de Camargue | 46 € | 1,256 | 3,700 | 3,700 |
| Île d'Oléron | 42 € | 216 | 256 | 256 |

- **Reading**: in these areas a large part of the territory is exposed (0.13 to 0.70 exposed homes per taxpayer, against 0.04 for the median area), so there are few other taxpayers to share the cost. They are not poor (0.94 to 1.12 times the national mean).
- **Limits**: Oléron (42 €) and Camargue (46 €) are too close to the limit to be sure, given the uncertainty on costs. The tax is assumed to pay only for raising sea dikes; in reality it also pays for maintenance and rivers, so more areas could be in difficulty. "Enough" means enough for the best plan, not for a safe one: with the best plan, five areas would still be flooded every 19 to 39 years.

## 8. Are poorer neighbourhoods more exposed? (part f)

![](figures/09_exposure_map.png)
![](figures/10_income_and_exposure.png)

- **Question**: are the people who depend on dikes poorer than the others?
- **Why it matters**: result 2 compares whole areas, which hides poor and rich neighbourhoods. Same question as Lockwood et al. (2024) in New York.
- **Method**: no dike model. 91,563 neighbourhoods: would they be flooded in a 100-year event without dikes (by the sea: ground below the sea level; by a river: European flood map)? Then incomes of exposed and other neighbourhoods, inside each country and inside each municipality, weighted by residents.
- **Result**:
  - Exposed: 64% of residents in the Netherlands, 8% in France. The levels are not comparable, so each country is compared with its own average.
  - France: the poorest fifth is 25% **more** exposed than the average, the richest 24% less. Exposed neighbourhoods have incomes 5.9% lower (95% interval: 2.5 to 9.3%), and 6.0% lower inside the same municipality.
  - Netherlands: poorest fifth +0%, richest +14%. The income gap is +3.3% in the country and -4.7% inside municipalities; neither is significant.
  - Sea only, inside the same municipality: lower incomes in both countries (France -9.7%, Netherlands -10.4%).
- **How solid**: without the 10 most influential municipalities, the French gap is -4.4% and still significant; the French gap for the sea alone falls from -9.7 to -4.1%.
- **Limits**: exposure **without** dikes: who depends on protection, not who is flooded today. Being lower than the sea is a simple rule (no flow of water, no waves). Incomes are defined differently in the two countries. It is a correlation, not a cause.

## 9. Do the results hold? (part g)

![](figures/11_assumptions.png)

- **Question**: which conclusions survive if our assumptions are wrong?
- **Method**: eight changes, one at a time (discount rate, uncertainty of the sea, dike costs, flood probability today). Then 10 random draws with errors that differ between French areas.
- **What holds**: a minimum is cheap in the Dutch areas and expensive in France; income weights change little; sharing the money always reduces the losses.
- **What does not**: the exact size of these effects. The discount rate matters a lot: at 4% in both countries, the Dutch effect of sharing falls from x14.3 to x2.8.
- **Limits**: only one assumption changes at a time. The random errors are independent: an error common to all the French areas (for example costs too high everywhere) is only covered by the first test. Never tested: growth of the losses, height of one future raise, moving homes away.

## Limits common to all the results

1. The losses are money only: no deaths, no stress, no cultural value. French ones are insured losses, Dutch ones are broader: compare shares between countries, never million euros.
2. The French data are simplified: same damage per home, same cost per km, same flood probability today.
3. The plans are fixed today; nobody learns from the sea-level rise.
4. Areas are independent, except for the sea-level rise they share: a breach in one ring does not change the risk of another.
5. "Fair" is measured between areas, with average incomes. Inside an area, everybody has the same protection.
