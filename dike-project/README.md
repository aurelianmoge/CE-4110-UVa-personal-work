# Who gets protected? Sharing a dike budget fairly

Final project of CE 6250 (Environmental Systems Modeling and Management, UVA, Fall 2026).

**Question.** When several places share one flood-protection budget, who gets protected, and what does fairness cost?

**Approach.** The dike-heightening model of Eijgenraam et al. (2014), solved by dynamic programming over 500 uncertain futures,
for 31 Dutch and 71 French coastal areas that share one budget (Lagrangian relaxation). On top of the cheapest plans, we compare
income weights, a minimum level of protection, counting every home the same, and one objective per community, then the French
and Dutch rules to fund the dikes.

**Main findings.**
- Denser areas get more protection. Poorer residents are more at risk on the Dutch coast, less on the French one.
- Income weights move little money (+3.5% and +1.0% of investment in poorer areas).
- A 1/1000 minimum costs +0.6% on the Dutch coast and +24.3% on the French one.
- With local funding only, 14 French areas exceed the legal limit of 40 € per inhabitant; 5 with the French rule, none with the Dutch rule.

## Files

| File | Content |
|---|---|
| `dike_fairness.ipynb` | the project, in the order of the report |
| `appendix.ipynb` | data checks and robustness tests |
| `dikes.py` | the model: equations, one area, DP, CVaR, shared budget, fairness rules |
| `plots.py` | one function per figure |
| `parallel.py` | solves areas in parallel and caches the results (`.solved.pkl`) |
| `data/` | inputs, with the source and quality of each in `data/README.md`; `data/build/` rebuilds them from public data |
| `original/` | the starting code (Rhodium example), annotated |
| `tests/` | same costs as the original model, optimality, budget and minimum respected |

## Run

```bash
python -m venv venv
venv/bin/pip install numpy pandas scipy matplotlib jupyter git+https://github.com/Project-Platypus/Rhodium.git
venv/bin/python -m unittest discover -s tests       # about 10 s
```

The notebooks are saved with their outputs. A full run takes one to two hours on 4 cores, then about a minute, since results are
cached until `dikes.py` or `data/areas.csv` change.

## Existing work and additions

| Existing | Added here |
|---|---|
| Model, data of 21 dike rings, DP for one dike (Eijgenraam et al. 2014); NSGA-II code (Rhodium) | own DP code, checked against the example; 500 futures; CVaR |
| Dutch coast data (Deltares 2011) | French coast data, built with the same method |
| Lagrangian relaxation (Fisher 1981) | one budget shared by many dikes, one DP per dike |
| Income weights (Kind et al. 2017), counting homes (Johnson and Geldner 2023) | these rules compared with the same budget, in two countries, with two funding rules |

References are listed in `data/README.md`.

## Use of AI

I used Claude AI (Anthropic) for this study. First, I used it as an integrated tool in my Visual Studio Code session, to help me
code, implement the model I designed, and plot some results. Some parts were fully written by it, although reviewed by myself
then. Second, I used it to find additional bibliographical references and data sources. The research question, the ideas and
interpretations, and the text of the report are all my own, except the figure captions and tables, and language
corrections.
