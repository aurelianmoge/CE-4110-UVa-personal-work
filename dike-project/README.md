# Who gets protected? Sharing a dike budget fairly

CE 6250 project. **When several places share one flood-protection budget, who gets protected, and what does fairness cost?**

We start from an existing model of one dike (Eijgenraam et al. 2014), reproduce it, and extend it to 31 Dutch and 71 French coastal
areas that compete for the same money.

## Read in this order

1. `dike_fairness.ipynb`: **the project**, from the original model to the results, in the order of the report
2. `notes/guide.pdf`: the ideas, the equations, their link with the class, and how to read each figure (study notes written with AI)
3. `appendix.ipynb`: checks of the data, and extra results

## Files

| File | What it is |
|---|---|
| `dikes.py` | the model: equations, one area, best plan (dynamic programming), risk aversion, shared budget, fairness rules |
| `plots.py` | the figures, one function per figure, in the order of the notebooks |
| `parallel.py` | only saves time: solves several areas at once and remembers the results |
| `figures/` | 01 to 12: main notebook. A01 to A14: appendix |
| `data/` | the data; sources and quality of every input in `data/README.md` |
| `original/` | the code the project started from (example of the Rhodium library), with my notes |
| `tests/` | checks: same costs as the original model, no cheaper plan nearby, budget and minimum respected |

## Run it

Open a notebook with the project's `venv` as kernel. The results are already saved in it. A first run takes one to two hours, the next
ones about a minute, because finished calculations are kept in `.solved.pkl`. Tests (15 seconds):

```bash
../venv/bin/python -m unittest discover -s tests
```

## What comes from where

| Already done by others | Added in this project |
|---|---|
| Equations, data of 21 rings, and dynamic programming for simple dikes: Eijgenraam et al. (2014). Python code with another solver (NSGA-II): Rhodium example | our own dynamic programming code, checked against the example; 500 uncertain futures; risk-averse plan (CVaR) |
| Data of the Dutch coast: Deltares (2011) | data of the French coast, built with the same method |
| Lagrangian relaxation: Fisher (1981) | one budget shared by many dikes, with one DP per dike |
| Income weights: Kind et al. (2017). Counting homes: Johnson & Geldner (2023). Fairness principles on the Rhine: Ciullo et al. (2020) | these principles compared with the same budget, in two countries; what the two payment systems change |

References: `data/README.md`.
