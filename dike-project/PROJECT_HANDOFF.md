# Project handoff for Claude Code

Prepared 2026-12-01. This note captures the current model-exploration work and the next research steps.

## Project goal and current direction

The project is exploring an equity-weighted extension of the Dutch Eijgenraam dike-heightening model. The current leading idea is to disaggregate flood losses within a protected area by neighborhood, then give losses in lower-income neighborhoods more weight. The exact equity metric and inequality-aversion parameter are not yet finalized.

Climate uncertainty and adaptive decision policies are interesting possible extensions, but are undecided. Keep the first experiment focused on equity and data feasibility rather than implementing the full Garner–Keller method.

## Current files and preservation notes

- [`src/eijgenraam_mordm.py`](./src/eijgenraam_mordm.py) is the user's annotated source. It has local modifications (31 insertions and 4 deletions versus Git HEAD at the time of this handoff). Preserve these; do not overwrite or reset it.
- [`src/eijgenraam_mordm_working.py`](./src/eijgenraam_mordm_working.py) is the testable working copy. It retains the model equations and ring parameter data, but omits the expensive top-level optimization workflow. It adds `evaluate_ring()` and `evaluate_rings()`.
- [`src/test_eijgenraam_mordm_working.py`](./src/test_eijgenraam_mordm_working.py) contains two focused tests.
- [`original/eijgenraam_mordm.py`](./original/eijgenraam_mordm.py) is a reference copy; do not modify it as part of the experiment.

The worktree also has unrelated existing changes and untracked files, including `.DS_Store`, cache databases, and image folders. Do not clean or revert them unless explicitly asked.

## Verified model behavior

The focused tests pass:

```bash
./venv/bin/python -m unittest discover -s dike-project/src -p 'test_eijgenraam_mordm_working.py' -v
```

The captured fixed-policy ring-15 result for `evaluate_ring(15, [5, 4], [0, 50], T=100)` is:

```text
(157.10685084558918, 4830.969556395032, 4988.076407240621,
 0.6584853616729589, 0.010528800278552205, 0.03957551978435073)
```

`evaluate_rings()` evaluates supplied per-ring policies and sums investment, losses, and total cost. It is an accounting helper, not a joint optimizer. Failure metrics remain per ring; failure probabilities should not simply be summed.

The model has ring-specific parameters but no geometry, neighborhood crosswalk, or neighborhood-level loss data.

## What “dike ring” means here

A dike ring is a historically defined protected area, not a concentric or circular structure. A historical Dutch list identifies:

- Ring 15 as the Lopiker- and Krimpenerwaard.
- Ring 16 as the Alblasserwaard and Vijfheerenlanden.

The numbered-ring system was superseded by newer safety standards from 2017. Treat these names as a useful identification of the historical units, not as a substitute for obtaining the matching boundary polygon. Current dike-trajectory boundaries may not match the older dike-ring areas one-to-one.

Garner and Keller's paper explicitly says its base model is used in the Netherlands, and its parameter table is consistent with **ring 16** in Eijgenraam et al. It is therefore useful methodological context, but its paper is not the source of the ring-15 geography. It models one homogeneous ring and does not disaggregate impacts by neighborhood.

Sources:

- Garner and Keller, *Using Direct Policy Search to Identify Robust Strategies in Adapting to Uncertain Sea Level Rise and Storm Surge*: [arXiv preprint](https://arxiv.org/abs/1708.01240), [published article](https://doi.org/10.1016/j.envsoft.2018.05.006). The full text was checked: the base model is Dutch and the parameter values are for ring 16.
- Eijgenraam et al. (2014), [DOI: 10.1287/inte.2013.0721](https://doi.org/10.1287/inte.2013.0721).
- [Historical dike-ring list](https://nl.wikipedia.org/wiki/Dijkring). This supports the historical ring names and numbering; it is not an authoritative GIS boundary download.

## Suggested next steps

1. **Find a historical ring-boundary polygon** for ring 15, ideally from Rijkswaterstaat or the Dutch flood-risk/VNK2 data, and confirm its vintage and identifier. Do not assume a modern dike-trajectory layer is equivalent.
2. **Check the geographic crosswalk** by overlaying that polygon with CBS neighborhood (`buurt`) boundaries for a compatible year. Identify neighborhoods that straddle the ring boundary and decide how to allocate them (prefer population/building-weighted overlap over a simple centroid rule).
3. **Check data availability before changing the model.** Find neighborhood-level income and population, plus a defensible estimate of each neighborhood's share of flood exposure or damage. Income alone cannot tell where the model's losses occur.
4. **Build a small ring-15 accounting example.** Split the ring's baseline loss across neighborhoods using documented shares that sum to the ring total. Add an equity-weighted loss calculation and verify that `epsilon = 0` exactly reproduces the unweighted result.
5. **Only then optimize and compare** a few inequality-aversion values. A ring-wide dike policy changes protection for the whole ring; neighborhood weighting can affect the overall heightening schedule, but cannot independently select a dike height for each neighborhood.
6. **Expand to other rings only after the data check.** The current multi-ring helper does not optimize rings jointly or enforce shared budget constraints.

A possible starting specification is a weight proportional to `(reference_income / neighborhood_income) ** epsilon`, normalized so that `epsilon = 0` gives unit weights. Treat this as a candidate, not a settled method. Be explicit that distributing aggregate ring losses among neighborhoods requires additional data or a clearly stated approximation.
