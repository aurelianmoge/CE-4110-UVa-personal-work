# Coastal dike heightening under sea-level rise: the Netherlands and France

**Start with `ASSUMPTIONS.md`**: what the model does in plain words, every assumption with its source, and which ones change the conclusions.

CE 6250 project. The Eijgenraam et al. (2014) dike-heightening model, extended to several sites, uncertain
futures, equity weights and safety standards, and applied to two coasts exposed to sea-level rise.

## Places (fixed for the whole project)

| System | Sites | Standard today |
|---|---|---|
| `NL` | 6 Dutch rings of the Rhine-Meuse delta whose water levels follow the sea (Eijgenraam data, water-level rise >= 0.6 cm/yr): Lopiker- en Krimpenerwaard, Alblasserwaard, Dordrecht, Biesbosch, Land van Altena, Donge | legal, 1/2000 per year |
| `FR` | 6 French coastal sites: Île de Ré, La Rochelle, Île d'Oléron, Rochefort-Marennes-Royan, Baie de l'Aiguillon, Dunkerque | none (local choice) |
| `NL_ALL` | the 21 Dutch rings (checks only) | 1/2000 or 1/1250 |

The Eijgenraam data has no dune or open-sea rings: the Dutch "coast" here is the tidal delta.

## Methods (fixed for the whole project)

- **Model** (`src/model.py`): Eijgenraam equations per site; 500 futures (sea-level rise factor shared by all
  sites of both countries, dike condition and exposure drawn per site); flood probability capped at 1 when costs
  are evaluated.
- **Planners** (`src/planners.py`): dynamic programming on a 2 cm height grid.
  `deterministic` (median future), `risk_neutral` (expected cost over the futures), `risk_averse` (CVaR 95% of the
  system's losses). Standards and floors are met in 80% of futures (Garner & Keller's reliability rule).
- **Discount rates**: each country's official rate (NL 2.25%, FR 3.2%); `--delta 0.04` reruns any analysis at 4%.
- **Decision rules** (`src/rules.py`): the agency only sees yearly water levels. Dutch practice = legal standard,
  reassessed every 12 years, reinforced for 50 years ahead with a high trend estimate; French practice = keep today's
  flood probability to 2100 under the official +60 cm, never updated; adaptive control = the same updating family
  with tuned levers (direct policy search).

## Questions and scripts

| Script | Question | Output |
|---|---|---|
| `run_equity.py` | Do equity weights move protection toward lower-income sites? What do standards and risk aversion do to that? | `results/equity/` |
| `run_basic_safety.py` | What does a Dutch-style basic-safety floor (individual risk <= 1/100,000 a year) cost, whom does it protect, and how does it relate to income? | `results/basic_safety/` |
| `run_practice.py` | How far is each country's practice from the optimum, and would the other country's rules do better? What if the French local authority counts only a share w of the damages? | `results/practice/` |
| `run_sensitivity.py` | Which assumptions change the conclusions? (one change at a time) | `results/sensitivity/` |
| `figures.py` | All figures, from the CSVs only | `results/figures/` |

Run from `dike-project/src` (each analysis takes about 2 minutes):

```bash
../../venv/bin/python run_equity.py
../../venv/bin/python run_basic_safety.py --systems NL,FR,NL_ALL
../../venv/bin/python run_basic_safety.py --systems FR --fr-cost-factor 7
../../venv/bin/python run_practice.py
../../venv/bin/python run_practice.py --systems FR --fr-cost-factor 7
../../venv/bin/python run_practice.py --delta 0.04
../../venv/bin/python run_basic_safety.py --delta 0.04
../../venv/bin/python run_equity.py --delta 0.04
../../venv/bin/python figures.py
```

Options for every `run_*.py`: `--systems NL,FR,NL_ALL`, `--delta 0.04`, `--fr-cost-factor 7`.
A sensitivity run writes to its own subfolder (e.g. `results/basic_safety/frcost7/`).

Tests (the new code reproduces the original Eijgenraam function in every future):

```bash
cd dike-project && ../venv/bin/python -m unittest discover -s tests -v
```

## Main assumptions ([A] in the code)

- French sites: P0 = 1/100; sea-level rise 0.67 cm/yr (+60 cm by 2100, the coastal risk plans' assumption), times
  the shared factor 0.5-2 (+30 to +120 cm); damages 23 k EUR per housing occupant (residents + second homes);
  costs from the Cerema 2014 levee cost reference, 3.3 km of dike per commune. These costs are probably low for
  sea dikes: x7 makes Île de Ré's optimal plan spend its observed flood-programme budget, so both are shown.
- Housing = 25% of flood losses in both countries; equity weights apply to residents' housing only (second-home
  owners live elsewhere).
- Local French planner: counts a share w = (damages it bears) / (1 - State subsidy) of the damages; the State pays
  about 41% of flood-programme actions, the damages it bears are unknown, so w is swept (0.1, 0.25, 0.5).
  With the flood-tax cap, its investment (present value) is limited to 40 EUR per inhabitant of the communes a year,
  forever, plus the 41% subsidy; an upper bound, since the same tax also funds the care of rivers and wetlands.
- Practice is compared on costs of the next 100 years as well as 300: with the official rates, Dutch damages are
  discounted at only 0.25% a year net of growth, so the far future dominates the 300-year totals.
- Basic safety: no evacuation counted; mortality of 0.1% to 3% if flooded, the same for every site.

## Folders

- `data/`: input data and the scripts that built it (`build_ring_data.py`: CBS incomes and land use per Dutch
  ring; `build_coast_data.py`: INSEE incomes and housing in the French sea-flood zones).
- `original/`: the Rhodium example scripts (reference, not used), and the annotated copy.
- `src/eijgenraam_reference.py`: the original model function and ring data, used for the Dutch parameters and
  the tests.

Earlier exploratory scripts (Loire, NSGA-II, budget caps, adaptive rule, ...) are in git history at commit `8e1b420`.
