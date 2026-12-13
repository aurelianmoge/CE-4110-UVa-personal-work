# Who gets protected? Sharing a dike budget fairly

CE 6250 project. **When several places share one flood-protection budget, who gets protected, and what does fairness cost?**
Two coasts, compared with the same method: 31 sections of the Dutch coast, and the 71 low-lying areas of the French coast with at
least 500 exposed homes. The 21 rings of Eijgenraam et al. (2014), mostly on rivers, are used for one dike and as a check.

## Files

| File | What it is |
|---|---|
| `dike_fairness.ipynb` | **the project**: the original model first, then one addition per part |
| `METHODS.md` | the equations, the solution methods, and which ones come from the class |
| `RESULTS.md`, `RESULTS.pdf` | what each figure shows, and what to be careful about (same content) |
| `dikes.py` | the model, in five steps: equations, one area, best plan (dynamic programming), risk aversion, several areas and one budget |
| `parallel.py` | only saves time: solves several areas at once and remembers the results |
| `plots.py` | the figures, one function per figure |
| `figures/` | the 26 figures, written by the notebook: the letter is the part, the header says if it is data, an assumption, a choice, a result or a check |
| `tests/test_dikes.py` | checks: same costs as the original model, optimality condition of the paper, no cheaper plan nearby, budget, minimum and payment limit respected |
| `data/areas.csv` | one row per area, everything the model needs |
| `data/neighbourhoods.csv.gz` | every neighbourhood of the Netherlands and mainland France: income and exposure to floods (part f) |
| `data/depth_curves.csv` | damage and deaths against the depth of the water |
| `data/dutch_rings.csv`, `data/french_coastline.csv` | outlines, only to draw the maps |
| `data/build/` | the scripts that built these files from public data, and their small input tables. Not needed to run the notebook |
| `original/` | the Rhodium example the project started from, with my notes, and `eijgenraam_reference.py`, the part of it that can be imported |

To run it, open `dike_fairness.ipynb` with the project's `venv` as kernel. The results are already saved in it. It takes about two hours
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
| Equations, and data of 21 rings: Eijgenraam et al. (2014). Losses, flood probabilities and dike costs of the Dutch coast: Deltares (2011) | 500 uncertain futures inside the DP, risk-averse plan (CVaR) |
| DP for one dike: Eijgenraam et al. (2014) solve each ring separately | several dikes linked by one budget (Lagrangian relaxation) |
| Income weights: Kind et al. (2017). Counting homes instead of their value: Johnson & Geldner (2023). Comparing fairness principles on the Rhine: Ciullo et al. (2020) | the same principles compared with one budget, in two countries |
| | French coastal data, built with the method of the Dutch study; trade-off curves between cost and protection of the worst-off, and between a poorer and a richer community; limit on what a home can pay |
| Flood map by ground height ("bathtub"): Lockwood et al. (2024) for New York | the same rule for 92,000 Dutch and French neighbourhoods, compared with income |

## Assumptions

**Solid** = official data, law or published study. **Fair** = real data, used with a simplification. **Weak** = our assumption.

**The same in both countries**

| Input | Value | Source | Quality |
|---|---|---|---|
| Direct damage to homes | 1,000 €/m² + 70 k€ of contents, times a share that grows with depth; never the market price | official Dutch method: Deltares (2011), SSM2017 | fair. For France: depth from IGN ground heights, floor area from the INSEE grid, curves read on a graph, one flat in three on the ground floor (our assumption). Check: 31 k€ per flooded home, 26.6 k€ paid on average after Xynthia |
| Other material losses | x1.6 (what damage models forget, and risk aversion); in France also x1.20 for other insured losses | Deltares (2011); André et al. (2013), Table 1 | fair |
| Distress and evacuation | 12,000 € per resident flooded | Deltares (2011) | solid for the Netherlands; applied to France |
| Deaths | 6.7 M€ per death, injuries included | Deltares (2011) | same. The French official value is lower, about 3 M€; "not counted" is tested |
| Number of deaths, France | depends on depth; 15% of residents evacuated | SSM2017; Deltares (2011) | fair. Check: 0.24% of the flooded residents (median area), against 0.27% on the Dutch coast |
| Sea-level rise | +60 cm by 2100 | rule of the French coastal risk plans (2011) | solid; the Dutch study used about +85 cm |
| Uncertainty of the sea-level rise | x0.5 to x2, the same draws for all areas | our range | fair; x1.5 and x2.5 tested |
| How the cost grows with height | same curve | Cerema / Eau France (2014) | fair |
| Loans | every raise is paid back over 30 years; an area that cannot afford its best plan raises its dike again when the loan is paid back | our rule | a choice |
| Income weights | exponent 1.2, on material losses only (a life already counts the same everywhere) | Kind et al. (2017) | a choice |
| Minimum protection | average flood probability over the futures, every year | our definition | simple; replaces the 80% rule of Garner & Keller |

**Different, because the countries differ**

| Input | Netherlands | France | Quality |
|---|---|---|---|
| Discount rate | 2.25% | 3.2% | official rates; 4% tested |
| Growth of losses | 2% | 1.6% a year | Eijgenraam et al.; French flood-programme rules |
| Flood probability today | 1/2,000 to 1/10,000 per section, after the works in progress (Deltares 2011, Table 3.2) | 1/100 everywhere: dikes rebuilt since 2010 are designed for a Xynthia-like event | Netherlands solid; France **weak**: the same for all areas. x0.5 and x2 tested |
| Cost of dikes | cost of dividing the probability by 10, per section (Table 4.3) | 1.2 M€ per km for 50 cm: 290 M€ for 240 km after Xynthia (ministry, 2019). Check: La Couarde, 5.8 M€ for 4 km | Netherlands solid; France fair: the same per km everywhere. x0.5 and x2 tested |
| Raise that divides the probability by 10 | 30 to 250 cm per section, read on a map (Figure 4.3) | 38 cm: middle of five sites (SHOM-CETMEF 2012, Cerema) | fair. The French value covers the water level, not the waves, so it is probably too favourable |
| Residents flooded in one event | per section (Table 4.2) | half of the exposed residents. Official maps of the Xynthia coast: 25% to 97%, 54% together | Netherlands solid; France **weak**: losses x1/2 to x2 tested |
| Residents and incomes | dike ring, CBS 2022; sections of one ring share them | INSEE 2019 | solid |
| Second homes | no data | second homes / main homes of the municipality, INSEE 2021 | fair |
| Length to protect | included in the costs | coast within 500 m of exposed homes, 2,700 km | France fair to weak: dunes and natural coast protect part of it, so French costs are probably too high |
| Prices of homes (only for one test) | average value, CBS 2022 | median €/m² of 164,000 sales near exposed homes, DVF 2022-2025 | fair: not the same definition |
| Legal limit of the flood tax | (same limit applied, for comparison) | 40 € per inhabitant; a second home counts as one (tax code art. 1530 bis, local-government code art. L2334-2) | solid for the rule |

**Part f**: a neighbourhood is exposed to the sea if its ground is below the 100-year sea level (Netherlands: DeltaDTM heights, COAST-RP
sea levels; France: IGN, Cerema-Shom), and to a river if it is in the 100-year flood of the European flood service (90 m map). No flow of
water, no waves. Incomes: CBS 2022 per resident, INSEE 2019 standard of living; compared only inside a country.

**What the areas represent.** France: all the low-lying areas of the mainland coast with at least 500 exposed homes (684,000 residents);
of the 766,000 exposed residents that we find, 72,000 are left out because the water comes through a river (Bordeaux, Rouen, Nantes) and
about 10,000 because their area is too small. Corsica is not included (about 3,000 residents below 2 m). Netherlands: all the sections on
the sea and at the mouths of the rivers; not the lakes (Flevoland, West-Friesland) nor the rivers.

Units: euros of about 2010 in both countries (Dutch costs and losses 2009; French losses 2010-2011; French dike costs 2010-2019, not corrected).

## References

- André et al. (2013), *Nat. Hazards Earth Syst. Sci.* 13, 2003-2012, doi:10.5194/nhess-13-2003-2013
- CEPRI (2014), *Évaluation des dommages liés aux inondations sur les logements*,
  https://economie.eaufrance.fr/sites/default/files/2020-10/doc186-cepri-rapport-logement-mars-2014.pdf
- Ciullo et al. (2020), *Risk Analysis* 40(9), doi:10.1111/risa.13527
- Eijgenraam et al. (2014), *Interfaces* 44(1), doi:10.1287/inte.2013.0721
- Garner & Keller (2018), *Environmental Modelling & Software* 107, doi:10.1016/j.envsoft.2018.05.006
- Deltares (2011), *Maatschappelijke kosten-batenanalyse Waterveiligheid 21e eeuw* (WV21), report 1204144-006-ZWS-0012,
  https://open.rijkswaterstaat.nl/@248244/maatschappelijke-kosten-batenanalyse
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
