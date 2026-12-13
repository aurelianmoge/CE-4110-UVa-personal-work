# Who gets protected? Sharing a dike budget fairly

CE 6250 project. **When several places share one flood-protection budget, who gets protected, and what does fairness cost?**
Two cases: 21 Dutch dike rings, and the 71 low-lying areas of the French coast with at least 500 exposed homes.

## Files

| File | What it is |
|---|---|
| `dike_fairness.ipynb` | **the project**, from the data to the results, one part per step |
| `RESULTS.md` | notes on each result: question, method, figure, how solid it is, limits |
| `RESULTS.pdf` | the same notes as a PDF |
| `dikes.py` | the model: one dike (dynamic programming), then several dikes sharing a budget |
| `plots.py` | the figures, one function per figure |
| `figures/` | the 12 figures, numbered in the order of the notebook, which writes them |
| `tests/test_dikes.py` | checks: same costs as the original model, optimality condition of the paper, no cheaper plan nearby, budget and minimum respected |
| `data/areas.csv` | one row per area, everything the model needs |
| `data/neighbourhoods.csv.gz` | every neighbourhood of the Netherlands and mainland France: income and exposure to floods (part f) |
| `data/dutch_rings.csv`, `data/french_coastline.csv` | outlines, only to draw the maps |
| `data/build/` | the scripts that built these files from public data, and their small input tables. Not needed to run the notebook |
| `original/` | the Rhodium example the project started from, my annotated copy, and `eijgenraam_reference.py`, the part of it that can be imported |

To run it, open `dike_fairness.ipynb` with the project's `venv` as kernel. The results are already saved in it. It takes about 45 minutes
the first time, and less than a minute afterwards because finished calculations are kept in `.solved.pkl`. To run the tests (15 seconds):

```bash
cd dike-project
../venv/bin/python -m unittest discover -s tests
```

To rebuild the data, in this order (each script lists the files it needs; about 3 GB in all):
`build_dutch_areas.py`, `build_french_areas.py`, `build_neighbourhoods.py`, `build_areas.py`.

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
| Residents, incomes | per area | CBS 2022; INSEE 2019 | solid |
| Discount rates | NL 2.25%, FR 3.2% | official rates | solid; 4% tested |
| Growth of losses | NL 2%, FR 1.6% a year | Eijgenraam et al.; French flood-programme rules | solid |
| Sea-level rise, France | +60 cm by 2100 | rule of the coastal risk plans (2011) | solid |
| Uncertainty of the sea-level rise | x0.5 to x2, same for all areas | our range | fair; x1.5 and x2.5 tested |
| French dike costs | 1.2 M€ per km for a raise | 290 M€ for 240 km, ministry review of Xynthia (2019). Check: La Couarde (Île de Ré) 5.8 M€ for 4 km | fair: we assume the raises were about 50 cm; costs x0.5 and x2 tested |
| French damage per flooded home | 31 k€ on average, from 9 to 56 k€ depending on the area; x1.20 for other losses | Dutch official method (SSM2017): 1,000 €/m² + 70 k€ of contents, times a share that grows with depth. Depth: IGN ground heights; floor area, houses and flats: INSEE grid. The x1.20: insured losses after Xynthia, André et al. (2013) | fair: same method in both countries. Check: 26.6 k€, mean payout after Xynthia. French official curves (CEPRI 2014) tested. Curves read on a graph; one flat in three on the ground floor is our assumption |
| House prices (only for the test where losses follow them) | value / mean of the country or region | CBS 2022 (average value of a home); DVF 2022-2025 (164,000 French sales near exposed homes, median €/m²) | fair: not the same definition in the two countries |
| French homes exposed | homes whose ground is below the 100-year sea level | INSEE 200 m grid, IGN ground heights, Cerema-Shom sea levels (read on their maps, +/- 0.25 m); 2 m in the Mediterranean, the level of the official flood plans | fair. Check: 0.77 M residents, 0.85 M in the official estimate (Cerema 2019) |
| French homes flooded in one event | half of the exposed homes | official flood maps of the Xynthia coast: 25% to 97%, 54% together | weak; losses x1/2 to x2 tested |
| Second homes in France | second homes / main homes of the municipality | INSEE 2021 | fair: they are probably more numerous near the sea |
| How fast flood probability falls with height, France | 0.06 per cm | middle of five sites, 0.046 to 0.072 (SHOM-CETMEF 2012, Cerema) | fair; x0.75 to x1.33 tested |
| French flood probability today | 1/100 | dikes rebuilt since 2010 are designed for a Xynthia-like event | weak: the same for all areas; x0.5 and x2 tested |
| Length to protect in France | coast within 500 m of exposed homes, 2,700 km in all | OpenStreetMap coastline | fair to weak. Check: 374 km in Charente-Maritime and Vendée, where 240 km were reinforced; all the sea dikes of France are about 1,350 km. Dunes and natural coast protect part of it, so French dike costs are probably too high. x1/2 to x2 tested |
| Homes in the Dutch areas | residents / 2.1 | same convention as in France | fair: no second homes (no data) |
| Payment in the shared fund / each-for-itself test | same amount for every home behind the dikes, second homes included | our rule, so that the two countries are compared in the same way; not the design of a real country | a thought experiment |
| Legal limit of the French flood tax | 40 € per inhabitant of the intercommunality; a second home counts as one inhabitant | tax code art. 1530 bis, local-government code art. L2334-2 | solid for the rule; fair for the number of second homes |
| Income weights | exponent 1.2, on all losses | Kind et al. (2017) | the largest effect these weights can have |
| Minimum protection | average flood probability over the futures, every year | our definition | simple; replaces the 80% rule of Garner & Keller |
| Neighbourhoods exposed to the sea | ground below the 100-year sea level | Netherlands: DeltaDTM ground heights, COAST-RP sea levels. France: same data as the French areas | fair: no flow of water, no waves; the Dutch heights have an error of about 0.5 m, and moving the sea level by 0.5 m does not change the results |
| Neighbourhoods exposed to a river | 100-year flood | European flood service (Copernicus / JRC) | fair: 90 m map |
| Income of neighbourhoods | CBS 2022; INSEE 2019 | per resident (NL), standard of living (FR) | solid inside a country; not comparable between countries. INSEE estimates the income of very small cells |

Homes are valued with the same method in both countries, but the Dutch losses also include businesses and infrastructure in detail, so
compare **shares and patterns** between countries, not million euros.

**What the areas represent.** The 71 French areas are all the low-lying areas of the mainland coast with at least 500 exposed homes
(684,000 residents); of the 766,000 exposed residents we find on the mainland coast, 72,000 are left out because the water comes through a river (Bordeaux, Rouen,
Nantes) and about 10,000 because their area is too small. Corsica is not included (about 3,000 residents below 2 m). The 21 Dutch rings are the river and
delta rings of the paper's data, 3.2 M of the 11.2 M exposed residents: the coast and the largest cities are missing.
A French minimum of 1/100 mostly means "raise everything now", because we assume that the probability today is already 1/100.
In the French data every kilometre of dike has the same cost, so the protection of an area depends mostly on its number of homes per km of coast.

Units: Dutch costs in 2009-2011 euros, French damage in 2010 euros, French dike costs in 2010-2019 euros (not corrected).

## References

- André et al. (2013), *Nat. Hazards Earth Syst. Sci.* 13, 2003-2012, doi:10.5194/nhess-13-2003-2013
- CEPRI (2014), *Évaluation des dommages liés aux inondations sur les logements*,
  https://economie.eaufrance.fr/sites/default/files/2020-10/doc186-cepri-rapport-logement-mars-2014.pdf
- Ciullo et al. (2020), *Risk Analysis* 40(9), doi:10.1111/risa.13527
- Eijgenraam et al. (2014), *Interfaces* 44(1), doi:10.1287/inte.2013.0721
- Garner & Keller (2018), *Environmental Modelling & Software* 107, doi:10.1016/j.envsoft.2018.05.006
- Dullaart et al. (2021), COAST-RP, *Communications Earth & Environment* 2, doi:10.1038/s43247-021-00204-9
- Johnson & Geldner (2023), ICASP14, Dublin
- Kind et al. (2017), *WIREs Climate Change* 8, e446, doi:10.1002/wcc.446
- Lockwood et al. (2024), *Environmental Research Letters* 19, 074024, doi:10.1088/1748-9326/ad4ef8
- Pronk et al. (2024), DeltaDTM, *Scientific Data* 11, 273, doi:10.1038/s41597-024-03091-9
- Slager and Wagenaar (2017), *Standaardmethode 2017 Schade en slachtoffers als gevolg van overstromingen* (SSM2017), Deltares,
  https://iplo.nl/publish/pages/132789/standaardmethode-2017-schade-en-slachtoffers-als-gevolg-van-overstromingen-definitief.pdf
- DVF, French property sales with their location, https://files.data.gouv.fr/geo-dvf/latest/csv/
- Funding of the Dutch dikes, https://iplo.nl/thema/water/nieuws-water/2025/rijk-investeert-extra-dijkversterkingen/
- Cerema and Shom (2022), *Estimation des valeurs extrêmes de niveaux d'eau, littoral métropolitain*; maps in
  https://dscr.sciencesconf.org/data/NivExt.pdf
- Baugh et al. (2024), river flood hazard maps for Europe v3, JRC, doi:10.2905/1D128B6C-A4EE-4858-9E34-6210707F3C81
- Ministère de la Transition écologique (2019), *Actions menées depuis la tempête Xynthia*,
  https://www.ecologie.gouv.fr/sites/default/files/documents/20190225_Bilan_Xynthia_v8-3.pdf
- Autorité environnementale (2017), opinion on the La Couarde-sur-Mer dike,
  https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/171108_-_digue_de_la_couarde_17_-_delibere_cle7f21e2.pdf
