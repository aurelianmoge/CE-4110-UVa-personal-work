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
| 3 | What do fairness rules change? | Income weights: almost nothing. Counting every home the same: more, in both countries |
| 4 | What if homes counted at their market price? | Protection moves towards richer areas, more in France because prices differ more |
| 5 | What does a minimum for everyone cost? | Very little in the Dutch areas, a lot on the French coast |
| 6 | Should second homes count? | It decides who is protected: seaside resorts or working ports |
| 7 | Who should pay, and where should the money go? | What matters for protection is that the money can move between areas |
| 8 | Is the French flood tax enough? | Yes in 67 areas of 71; not on three islands and in one resort area (Camargue) |
| 9 | Are poorer neighbourhoods more exposed? | In France, yes. In the Netherlands, no clear pattern |

---

## 0. The areas (part a)

![](figures/01_areas.png)

- **What**: 21 Dutch dike rings (3.2 M residents) and 71 French coastal areas (684,000 residents, 510,000 homes).
- **Method**: Dutch data from Eijgenraam et al. (2014). French areas: homes whose ground is below the 100-year sea level, grouped by intercommunality, at least 500 homes.
- **Same value for homes in both countries**: the Dutch official method counts 1,000 €/m² of building and 70,000 € of contents for every home, whatever its price, times a share that grows with the depth of the water. We apply it to the French homes (depth, floor area, house or flat). Result: 31,000 € per flooded French home on average, against a mean insurance payout of 26,600 € after Xynthia.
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
  - France: protection follows the number of homes per km of coast (0.97). Poorer areas are **better** protected (-0.46, p < 0.001) and areas with expensive homes less (-0.28, p = 0.02).
  - This is an effect of **density**, not of income: the dense ports (Calais, Dunkerque, Le Havre) are poorer. Once density is removed, the link between income and protection almost disappears (-0.09).
  - Risk that remains in France: the average resident is flooded once every 2,942 years in the poorer areas (income below 0.9), and every 284 years in the others. With half of the budget: 458 and 63 years.
  - Least protected: Biesbosch (124 residents), one flood every 325 years; Lannion-Trégor, one every 30 years.
- **How solid**: with random errors in the French inputs, the correlation with income stays between -0.47 and -0.34, and with homes per km between 0.87 and 0.93.
- **Limits**: the French 0.97 is partly **built into the data** (same cost per km everywhere): it is not a discovery. This is what the plans **would** do, not who is protected today: we assume 1/100 everywhere in France today. A correlation between whole areas says nothing about the neighbourhoods inside them (see result 9).

## 3. What the fairness rules change (part d)

![](figures/04_who_is_protected.png)

- **Question**: with the same budget, how much does each fairness rule move protection, and what does it cost?
- **Why it matters**: these are the rules discussed in the literature (Kind et al. 2017; Johnson & Geldner 2023; Ciullo et al. 2020).
- **Method**: same budget for all rules (100%, 75% or 50% of what the best plans cost). Income weights and equal homes multiply the losses of each area; the minimum is a constraint in the DP.
- **Result** (budget 100%, compared with cheapest overall):

| Rule | Netherlands | France |
|---|---|---|
| Income weights | losses +1%, residents flooded +0% | losses +2%, residents flooded +0% |
| Every home the same | losses +11%, residents flooded -11% | losses +6%, residents flooded -4% |
| Minimum | 1/1000: losses +4%, residents flooded +1% | 1/100: cannot be paid with this budget |

- **Reading**: the average incomes of the areas are too similar (0.8 to 1.2 times the national mean) for income weights to matter. With a 75% budget the Dutch minimum costs +21% losses, and with 50% it cannot be paid.
- **How solid**: without a budget limit, income weights change the investment of an area by at most 12% in both countries, and by at most 22% under all the assumptions tested.
- **Limits**: **differences of 1 or 2% mean nothing**: plans move in steps, so the budgets are not spent exactly equally (up to 0.8% apart). "Every home the same" ignores the depth of the water: in France it protects less the places where floods are deep (Calais, Dunkerque) and more the Mediterranean resorts. The figure shows only the 21 largest French areas.

## 4. What if homes counted at their market price? (part d)

![](figures/05_house_prices.png)

- **Question**: if losses followed house prices, would protection move towards richer areas?
- **Why it matters**: many cost-benefit studies use market prices (Johnson & Geldner 2023 criticise it). The official methods of both countries do not.
- **Method**: the losses of each area are multiplied by its house price / mean of its country, with the same budget. The countries are not at the same scale: the Dutch rings are neighbours, the French areas cover the whole coast. So we also compare each French area only with the mean of **its own region**.
- **Result**:

| Losses | NL: spread of prices | NL: protection and income | FR: spread of prices | FR: protection and income |
|---|---|---|---|---|
| Same value for all homes | - | -0.09 | - | -0.46 |
| Market prices, compared inside regions | - | - | 0.34 | -0.33 |
| Market prices, compared inside the country | 0.17 | -0.04 | 0.39 | -0.30 |

- **Reading**: the same difference in price has about the same effect on protection in both countries (same slope on the figure). France changes more because its prices differ more. Île de Ré goes from one flood every 539 years to 1,225, Calais from 21,065 to 9,094. Comparing inside regions gives almost the same correlation: expensive and cheap places of the same coast also have different incomes.
- **How solid**: only 1% (Netherlands) and 5% (France) of the budget moves to other areas. The three key numbers of part g change little.
- **Limits**: the Dutch price is the average value of a home, the French one a price per m² (sales of 2022-2025). Prices include the land, which a flood does not destroy. Poorer French areas are still better protected with market prices, only less clearly.

## 5. The price of a minimum for everyone (part d)

![](figures/06_price_of_a_minimum.png)

- **Question**: what does it cost to guarantee a minimum protection everywhere?
- **Why it matters**: the Netherlands has a legal minimum for everyone; France does not set one national level for its coast.
- **Method**: no budget limit. The minimum goes from 1/100 to 1/30,000; extra total cost (dikes + floods) compared with the best plans.
- **Result**:

| Minimum | Netherlands: cost, residents flooded | France: cost, residents flooded |
|---|---|---|
| 1/100 | +0.0%, -0% | +27.1%, -56% |
| 1/1000 | +0.5%, -6% | +54.4%, -89% |
| 1/10,000 | +13.0%, -67% | +99.5%, -98% |

- **Reading**: the Dutch rings are dense and already close to the minimum. The French coast has many small areas with a long coast, where a dike costs more than the damage it avoids.
- **How solid**: a 1/1000 minimum costs 0.2 to 2.3% in the Netherlands and 32 to 87% in France under all the assumptions tested (figure 12). The contrast between countries holds, the exact French number does not.
- **Limits**: French dike costs are probably too high (dunes and natural coast protect part of the length we count), so this cost is probably too high as well. We assume a probability of 1/100 today everywhere: a 1/100 minimum therefore means "start raising now". Moving homes instead of building dikes is not considered.

## 6. Should second homes count? (part d)

![](figures/07_second_homes.png)

- **Question**: does a second home deserve the same protection as a home lived in all year?
- **Why it matters**: up to three quarters of the exposed homes of some areas are second homes; their owners pay the local taxes, but fewer people live there in winter (Xynthia was in February).
- **Method**: same budget, two ways to count: every home, or only permanent residents.
- **Result** (one flood every ... years):

| Area | Second homes | Every home counts | Only residents count |
|---|---|---|---|
| Île de Ré | 73% | 375 | 173 |
| Calais | 3% | 10,889 | 22,372 |
| Le Havre | 3% | 19,204 | 32,964 |

- **Reading**: the rule moves protection from the resorts to the ports. Neither is "right": it is a political choice, and here it matters much more than income weights.
- **Limits**: second homes are counted from the average of the municipality; they are probably more numerous near the sea, so the real effect may be larger. No data for the Netherlands.

## 7. Who should pay, and where should the money go? (part e)

![](figures/08_who_pays.png)

- **Question**: very local tax or national tax? Two things are easy to mix up: **who pays**, and **where the money can be spent**.
- **Why it matters**: the Dutch share most of the cost (each project: 50% State, 40% all the water boards together, 10% the local one; water boards tax all their residents and owners). In France the flood tax is local, with State aid.
- **Method**: (1) the cost of the same best plans is divided between different payers; (2) same total amount of money, either in one fund or kept in each area. The second step is a thought experiment, not the design of a real country.
- **Result 1**, € per home per year for the same plans:

| Who pays | Netherlands | France |
|---|---|---|
| Very local: each area for its own dikes (median, lowest to highest) | 208 (5 to 23,241) | 290 (15 to 2,688) |
| All the homes at risk, one fund | 149 | 169 |
| National: all the homes of the country | 27 | 3 |

- **Result 2**, when the money must stay where it was collected (total = cost of the best plans):

| | Netherlands | France |
|---|---|---|
| Flood losses, each for itself / shared fund | x14.3 | x4.0 |
| Total cost (dikes + floods), each for itself / shared fund | x2.9 | x1.53 |

- **Reading**: the plans depend only on where the money can be spent, so a national tax and a fund paid by the homes at risk protect the same people. They differ in who carries the cost. Very local: cheap in dense cities (Le Havre 15 €), impossible in small areas (Lannion-Trégor 2,688 €; the Dutch maximum is Biesbosch, about 60 homes). National: a few euros per home, but people far from the sea pay, also for second homes.
- **How solid**: sharing is better under every assumption. The size changes: x2.8 to x37 in the Netherlands, x2.6 to x8.7 in France; x3.9 to x5.4 with random errors in the French inputs. Even with four times the money, losses stay 16% (NL) to 38% (FR) higher without sharing.
- **Limits**: flat amounts per home; a tax that follows income or house value would change who carries the cost. Losses are over 100 years, but the money pays for 300 years of plans. Areas cannot borrow. A national fund could also encourage building in flood zones: not modelled.

## 8. Is the French flood tax enough? (part e)

![](figures/09_french_tax.png)

- **Question**: can each French area pay for its best plan within the legal limit of 40 € per inhabitant a year?
- **Why it matters**: it is the real rule, so the result can be discussed as policy.
- **Method**: tax needed = cost of the best plan spread over the inhabitants of the whole intercommunality (a second home = one inhabitant). With State aid: 40% of the cost.
- **Result**: 4 areas of 71 need more than the limit. One flood every ... years:

| Area | Tax needed | Local tax only | With 40% State aid | Best plan |
|---|---|---|---|---|
| Île de Noirmoutier | 97 € | 107 | 320 | 1,226 |
| Île de Ré | 87 € | 90 | 261 | 539 |
| Terre de Camargue | 44 € | 1,256 | 2,581 | 2,581 |
| Île d'Oléron | 41 € | 221 | 238 | 238 |

- **Reading**: in these areas a large part of the territory is exposed (0.13 to 0.70 exposed homes per taxpayer, against 0.04 for the median area), so there are few other taxpayers to share the cost. They are not poor (0.94 to 1.12 times the national mean).
- **Limits**: Oléron (41 €) and Camargue (44 €) are too close to the limit to be sure, given the uncertainty on costs. The tax is assumed to pay only for raising sea dikes; in reality it also pays for maintenance and rivers, so more areas could be in difficulty. "Enough" means enough for the best plan, not for a safe one: with the best plan, five areas would still be flooded every 30 to 51 years.

## 9. Are poorer neighbourhoods more exposed? (part f)

![](figures/10_exposure_map.png)
![](figures/11_income_and_exposure.png)

- **Question**: are the people who depend on dikes poorer than the others?
- **Why it matters**: result 2 compares whole areas, which hides poor and rich neighbourhoods. Same question as Lockwood et al. (2024) in New York.
- **Method**: no dike model. 91,563 neighbourhoods: would they be flooded in a 100-year event without dikes (by the sea: ground below the sea level; by a river: European flood map)? Then incomes of exposed and other neighbourhoods, inside each country and inside each municipality, weighted by residents.
- **Result**:
  - Exposed: 64% of residents in the Netherlands, 8% in France. The levels are not comparable, so each country is compared with its own average.
  - France: the poorest fifth is 25% **more** exposed than the average, the richest 24% less. Exposed neighbourhoods have incomes 5.9% lower (95% interval: 2.5 to 9.3%), and 6.0% lower inside the same municipality.
  - Netherlands: poorest fifth +0%, richest +14%. The income gap is +3.3% in the country and -4.7% inside municipalities; neither is significant.
  - Sea only, inside the same municipality: lower incomes in both countries (France -9.7%, Netherlands -10.4%).
- **How it fits with result 2**: poorer residents are more exposed **without** dikes, and the best plans protect them more because many live in dense places. Both are true. So poorer residents depend more on the plans being paid for and built.
- **How solid**: without the 10 most influential municipalities, the French gap is -4.4% and still significant; the French gap for the sea alone falls from -9.7 to -4.1%.
- **Limits**: exposure **without** dikes: who depends on protection, not who is flooded today. Being lower than the sea is a simple rule (no flow of water, no waves). Incomes are defined differently in the two countries. It is a correlation, not a cause.

## 10. Do the results hold? (part g)

![](figures/12_assumptions.png)

- **Question**: which conclusions survive if our assumptions are wrong?
- **Method**: ten changes, one at a time (discount rate, uncertainty of the sea, house prices, French official damage curves, dike costs, flood probability today). Then 10 random draws with errors that differ between French areas.
- **What holds**: a minimum is cheap in the Dutch areas and expensive in France; income weights change little; sharing the money always reduces the losses.
- **What does not**: the exact size of these effects. The discount rate matters a lot: at 4% in both countries, the Dutch effect of sharing falls from x14.3 to x2.8.
- **Limits**: only one assumption changes at a time. The random errors are independent: an error common to all the French areas (for example costs too high everywhere) is only covered by the first test. Never tested: growth of the losses, height of one future raise, moving homes away.

## Limits common to all the results

1. The losses are money only: no deaths, no stress, no cultural value. Homes are valued in the same way in both countries, but the Dutch losses also include businesses and infrastructure in detail: compare shares between countries, never million euros.
2. The French data are simplified: same cost per km, same flood probability today, half of the exposed homes flooded, one flat in three on the ground floor, and other losses fixed at 20% of those of homes. The Dutch damage curves were read on a graph.
3. The plans are fixed today; nobody learns from the sea-level rise.
4. Areas are independent, except for the sea-level rise they share: a breach in one ring does not change the risk of another.
5. "Fair" is measured between areas, with average incomes. Inside an area, everybody has the same protection.
