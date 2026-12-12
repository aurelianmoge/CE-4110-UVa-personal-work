# What the model does, what it assumes, and what actually matters

## 1. The project in plain words

Two coasts face rising seas: six Dutch areas protected by dikes in the Rhine-Meuse delta, and six French coastal
areas (around La Rochelle, and Dunkirk). For each area the model answers one question: **how high should the dike
be, and when should it be raised?** Raising it costs money; not raising it means floods, whose cost grows as the sea
rises. The model (Eijgenraam et al. 2014) puts both in euros of today.

The sea-level rise is not known. So the model uses **500 possible futures**: in some the sea rises half as fast as
the official assumption, in others twice as fast (and today's dikes are a bit better or worse, and the damages a bit
higher or lower, than estimated). Every plan is tested on the same futures.

Three questions:

1. **Equity** (`run_equity.py`): if losses of poorer people count more, does protection move toward them?
   *How:* the losses of each area's residents are multiplied by a weight that grows when their income is lower,
   and the best plan is computed again.
2. **Basic safety** (`run_basic_safety.py`): what if nobody may face more than a 1-in-100,000 yearly chance of
   dying in a flood (the Dutch rule since 2017)? What does it cost, and who gains?
   *How:* this chance is turned into a maximum flood probability per area, which the plan must respect.
3. **Practice against the optimum** (`run_practice.py`): how far is what each country actually does from the
   best plan, and would the other country's way do better?
   *How:* each country's rule is simulated year by year (see the terms below) and its cost and deaths are
   compared with those of the best plan, on the same futures.

## 2. Terms

| Term | Meaning |
|---|---|
| **optimum** (risk-neutral) | the plan with the lowest average cost over the futures (building + flood damages), decided today |
| **risk-averse** (CVaR 95%) | a plan that gives extra weight to the 5% worst futures |
| **planning for the median** | the best plan if one assumes the middle future is certain (what Eijgenraam did) |
| **return period** | 1 / yearly flood probability: "1/1000" = a flood once in 1000 years on average |
| **standard / floor** | a maximum yearly flood probability the dike must respect |
| **met in 80% of futures** | a plan respects a standard if it does so in at least 400 of the 500 futures (rule from Garner & Keller 2018) |
| **Dutch practice** | every 12 years, look at the water levels observed so far, estimate how fast the sea rises (a bit pessimistically), and raise the dike enough to respect 1/2000 for the next 50 years |
| **French practice** | raise the dike now so that today's protection (about 1/100) holds until 2100 if the sea rises by the official +60 cm; never look at what actually happens |
| **adaptive rule** | the same kind of rule as Dutch practice, but with its settings chosen by the computer to be as cheap as possible |
| **local planner, w** | a French local authority that pays only part of the dike (the State subsidises 41%) and bears only part of the damages (insurance pays most). It behaves like the optimum, but with the damages counted at a weight w below 1 |
| **flood-tax cap** | the local flood tax is limited to 40 EUR per inhabitant a year; this limits what the local authority can spend |
| **cost of the next 100 years** | building and damage costs before 2125 only. Used because with the official discount rates the far future (centuries 2-3) weighs almost as much as the next decades, and dominates the totals |

## 3. Every choice: its source, and whether it matters

Evidence: **strong** = official data, law or peer-reviewed study; **medium** = official source, but transferred
from elsewhere or simplified by me; **weak** = my assumption, no direct source.
"Matters" = does changing it change a conclusion (tested in `run_sensitivity.py` unless said otherwise)?

### Same in both countries

| Choice | Value | Evidence | Matters? |
|---|---|---|---|
| Model equations | Eijgenraam et al. 2014 | strong (used to set the Dutch standards) | it is the frame |
| Spread of sea-level rise across futures | official rise x 0.5 to 2 (France: +30 to +120 cm by 2100) | medium: close to the IPCC and KNMI'23 likely ranges for 2100 | **yes, a lot**: the gap of French practice goes from +235% (narrow spread) to +1490% (wide); whether learning pays (adaptive rule) depends on it |
| One sea-level factor for both coasts | same factor in a given future | medium (one global signal dominates) | not tested; makes the two coasts comparable |
| Discount rate | each country's official rate (NL 2.25%, FR 3.2%) | strong (official) | **moderately**: at 4%, gaps shrink in the Netherlands (French practice +50% -> +21%) but no conclusion reverses |
| Growth of damages | NL 2%, FR 1.6% a year | strong (official) | not tested separately |
| Housing = 25% of flood losses | both countries | weak (Plan Loire 1999) | only for equity: with the Dutch residential land share (~72%) instead, shifts were up to ~12%, still small |
| Mortality if flooded | 1%, no evacuation | weak | **no** for comparisons: it multiplies all death counts by the same factor. Yes for the basic-safety floor, so the floor is swept (0.1% to 3%) |
| 80% of futures for a standard | Garner & Keller convention | weak (modelling convention, not a law) | only for standards and floors; not tested |
| Agencies learn only from water levels | yearly maximum levels, 30 years observed before today | medium (simplification of real monitoring) | not tested; the same for every rule |

### Netherlands

| Choice | Value | Evidence | Matters? |
|---|---|---|---|
| Ring parameters (cost, flood probability, damages) | Eijgenraam 2014 data | strong | — |
| Choice of the 6 "coastal" rings | rings with water-level rise >= 0.6 cm/yr | medium: the data has no dune or sea-front rings, so these are delta rings | limits what "Dutch coast" means |
| Standard 1/2000 | old ring standard (before 2017) | medium: the 2017 law sets standards per dike section, from 1/300 to 1/1,000,000 | not tested |
| Incomes | CBS 2022 | strong | — |
| Dutch practice: every 12 years | national safety assessment cycle | strong | not tested; probably small |
| Dutch practice: 50 years ahead | design life of dike reinforcements | medium | **yes**: 30 years -> +48%, 100 years -> +274% (base +70%). The conclusion "costs more than the optimum, saves lives" holds except at 30 years, where deaths equal the optimum's |
| Dutch practice: pessimistic trend (+1 standard error) | stands for "plan with a high scenario" | weak | small (+65% without it, +70% with it) |

### France

| Choice | Value | Evidence | Matters? |
|---|---|---|---|
| Who lives in the flood zones, incomes, second homes | INSEE grid, official flood maps | strong | — |
| How fast flood probability falls per cm (alpha) | SHOM/Cerema extreme sea levels | strong (Dunkirk: medium) | not tested |
| Official sea-level rise | +60 cm by 2100 (coastal risk plans) | strong (it is the rule) | — |
| **Today's flood probability** | 1/100 everywhere | weak | **yes for the size** of the French gap (+173% at 1/200, +678% at 1/50), **not for its direction** |
| **Damages if flooded** | 23 k EUR per occupant (from the Loire) | weak (order of magnitude checked against Xynthia) | **same as above** (x0.5: +173%, x2: +678%) |
| **Dike costs** | Cerema river-levee costs, 3.3 km per commune | weak (river levees, not sea dikes) | **yes for the size**: costs x3 -> +114%, x7 -> +42%; also decides whether the flood-tax cap binds |
| French practice = keep today's level to 2100 with +60 cm, never updated | coastal risk-plan doctrine | medium: the doctrine sets flood maps for land use; dikes are designed site by site | the alternatives tested (about 1 m; updating) all reduce the gap but leave it positive |
| State subsidy 41%, tax cap 40 EUR | official averages and law | strong | the cap binds only with high costs (x7), on the islands and Aiguillon |
| Share of damages the local authority feels (w) | unknown | none | swept: it is the result (w >= 0.5: close to the optimum; w <= 0.25: close to French practice) |

## 4. What is robust, and what is not

| Conclusion | Robust? |
|---|---|
| French practice protects far less than the optimum, at a higher total cost | **Direction robust** in all 13 tests (+42% to +1490%; deaths always at least 3 times higher). **Size not known**: it depends on French costs, damages, today's protection and the sea-level spread |
| Dutch practice costs more than the optimum but saves lives | **Robust** in direction (+21% to +274%); the size depends on how far ahead the Dutch plan (50 years in base) |
| Applied in France, Dutch practice would save most deaths for +21% to +68% | robust in direction |
| The adaptive rule beats the best fixed plan | **Not robust**: true when sea-level rise is very uncertain (wide spread: -25%), false when it is not (narrow: +6% in NL). The value of learning grows with uncertainty |
| Planning for the median costs little over 100 years, a lot over 300 | robust (official rates and 4%) |
| Equity weights move little money (< 5-12%) | robust, but the exact size depends on the housing share |
| A basic-safety floor lifts the areas that cost-benefit protects least, which are not the poorest | robust in the Dutch data (6 and 21 rings); in France it depends on costs |
| The flood-tax cap can explain low protection on the islands | **only if French dike costs are high** (x7): weak |

**In short:** the Dutch side rests on an official dataset; the French side rests on my calibration from public
sources, with three weak inputs (today's protection, damages, costs). None of them reverses a conclusion, but each
changes the sizes by a factor of 2 to 8. Report directions and ranges, not single numbers, for France.
