# Who gets protected? Sharing a dike budget fairly

CE 6250 project. **When several places share one flood-protection budget, who gets protected, and what does fairness cost?**
Two cases: 21 Dutch dike rings and 6 French coastal areas.

## Files

| File | What it is |
|---|---|
| `dike_fairness.ipynb` | **the project**, from the data to the results, one part per step |
| `dikes.py` | the model: one dike (dynamic programming), then several dikes sharing a budget |
| `data/areas.csv` | one row per area, everything the model needs; built by `data/build_areas.py` |
| `data/neighbourhoods.csv.gz` | every neighbourhood of the Netherlands and mainland France: income, density, share of residents who would be flooded without dikes; built by `data/build_neighbourhoods.py` (needs about 3 GB of downloads, listed in the script) |
| `tests/test_dikes.py` | checks: same costs as the original model, optimality condition of the paper, no cheaper plan nearby, budget and minimum respected |
| `figures/`, `results/` | written by the notebook |
| `original/` | the Rhodium example the project started from, and the annotated copy |
| `archive/` | the previous version of the project (simulated Dutch and French practice, adaptive rule, tax cap). Not used |

```bash
cd dike-project
../venv/bin/python data/build_areas.py                       # only if the data changes
../venv/bin/python -m unittest discover -s tests             # 10 seconds
```
Then open `dike_fairness.ipynb` with the project's `venv` as kernel (about 10 minutes to run).

## What comes from where

| Already done by others | Added in this project |
|---|---|
| Equations and Dutch data: Eijgenraam et al. (2014) | 500 uncertain futures inside the DP, risk-averse plan (CVaR) |
| DP for one dike: Eijgenraam et al. (2014) solve each ring separately | several dikes linked by one budget (Lagrangian relaxation) |
| Income weights: Kind et al. (2017). Counting homes instead of their value: Johnson & Geldner (2023). Comparing fairness principles on the Rhine: Ciullo et al. (2020) | the same principles compared with one budget, in two countries |
| | French coastal data; one shared fund against each area for itself |
| Flood map by ground height ("bathtub"): Lockwood et al. (2024) for New York | the same rule for 92,000 Dutch and French neighbourhoods, compared with income |

## Assumptions

**Solid** = official data, law or published study. **Fair** = real data, used with a simplification. **Weak** = our assumption.

| Input | Value | Source | Quality |
|---|---|---|---|
| Dutch dikes: cost, flood probability, losses, water rise | per ring | Eijgenraam et al. (2014) data | solid |
| Residents, incomes | per area | CBS 2022; INSEE 2019 and official flood maps | solid |
| Discount rates | NL 2.25%, FR 3.2% | official rates | solid; 4% tested |
| Growth of losses | NL 2%, FR 1.6% a year | Eijgenraam et al.; French flood-programme rules | solid |
| Sea-level rise, France | +60 cm by 2100 | rule of the coastal risk plans (2011) | solid |
| Uncertainty of the sea-level rise | x0.5 to x2, same for all areas | our range | fair; x1.5 and x2.5 tested |
| French dike costs | 1.2 M€ per km for a raise | 290 M€ for 240 km, ministry review of Xynthia (2019). Check: La Couarde (Île de Ré) 5.8 M€ for 4 km | fair: we assume the raises were about 50 cm; costs x0.5 and x2 tested |
| French damage per home | 27 to 45 k€, by area | insurance payouts after Xynthia, André et al. (2013), Fig. 3 | fair: values read on a figure; insured losses only (no roads, networks) |
| French homes in the flood zone | residents / 2.1, seasonal population / 5 | INSEE conventions | fair. Check: about 1,750 claims on Île de Ré after Xynthia, 2,190 homes in our flood zone |
| How fast flood probability falls with height, France | 0.046 to 0.072 per cm | SHOM-CETMEF (2012), Cerema | solid (Dunkirk: fair) |
| French flood probability today | 1/100 | dikes rebuilt since 2010 are designed for a Xynthia-like event | weak: the same for all areas |
| Length of French dikes | 3.3 km per commune | 225 km for 68 communes | weak |
| Homes in the Dutch areas | residents / 2.1 | same convention as in France | fair: no second homes (no data) |
| Who pays, both countries | same amount for every home behind the dikes, second homes included | our rule, so that the two countries are compared in the same way | a choice |
| Legal limit of the French flood tax | 40 € per inhabitant of the coastal communes; a second home counts as one inhabitant | tax code art. 1530 bis, local-government code art. L2334-2 | solid for the rule; fair for the number of second homes |
| Income weights | exponent 1.2, on all losses | Kind et al. (2017) | the largest effect these weights can have |
| Minimum protection | average flood probability over the futures, every year | our definition | simple; replaces the 80% rule of Garner & Keller |

| Neighbourhoods exposed to the sea | ground below the 100-year sea level | DeltaDTM ground heights, COAST-RP sea levels | fair: no flow of water, no waves; the heights have an error of about 0.5 m, and moving the sea level by 0.5 m does not change the results |
| Neighbourhoods exposed to a river | 100-year flood | European flood service (Copernicus / JRC) | fair: 90 m map |
| Income of neighbourhoods | CBS 2022; INSEE 2019 | per resident (NL), standard of living (FR) | solid inside a country; not comparable between countries. INSEE estimates the income of very small cells |

The losses of the two countries are not measured the same way (the Dutch ones include more than insured damage), so
compare **shares and patterns** between countries, not million euros.

The Dutch areas are dike rings along the rivers and the tidal delta: the data of the paper's example has no open-sea ring.

Units: Dutch costs in 2009-2011 euros, French damage in 2010 euros, French dike costs in 2010-2019 euros (not corrected).

## References

- André et al. (2013), *Nat. Hazards Earth Syst. Sci.* 13, 2003-2012, doi:10.5194/nhess-13-2003-2013
- Ciullo et al. (2020), *Risk Analysis* 40(9), doi:10.1111/risa.13527
- Eijgenraam et al. (2014), *Interfaces* 44(1), doi:10.1287/inte.2013.0721
- Garner & Keller (2018), *Environmental Modelling & Software* 107, doi:10.1016/j.envsoft.2018.05.006
- Dullaart et al. (2021), COAST-RP, *Communications Earth & Environment* 2, doi:10.1038/s43247-021-00204-9
- Johnson & Geldner (2023), ICASP14, Dublin
- Kind et al. (2017), *WIREs Climate Change* 8, e446, doi:10.1002/wcc.446
- Lockwood et al. (2024), *Environmental Research Letters* 19, 074024, doi:10.1088/1748-9326/ad4ef8
- Pronk et al. (2024), DeltaDTM, *Scientific Data* 11, 273, doi:10.1038/s41597-024-03091-9
- Baugh et al. (2024), river flood hazard maps for Europe v3, JRC, doi:10.2905/1D128B6C-A4EE-4858-9E34-6210707F3C81
- Ministère de la Transition écologique (2019), *Actions menées depuis la tempête Xynthia*,
  https://www.ecologie.gouv.fr/sites/default/files/documents/20190225_Bilan_Xynthia_v8-3.pdf
- Autorité environnementale (2017), opinion on the La Couarde-sur-Mer dike,
  https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/171108_-_digue_de_la_couarde_17_-_delibere_cle7f21e2.pdf
