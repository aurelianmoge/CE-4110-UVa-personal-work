"""Whose losses get the equity weight on the French coast? On the islands most flooded housing is second homes, owned by
non-residents whose income is unknown (likely above the local mean). Base (france_coast.py): all housing losses (25%)
get the weight of the local residents' income. Variant: only the permanent residents' part, 25% / (1 + seasonal rate),
gets it; second homes get weight 1 (national mean income).
Run from dike-project: ../venv/bin/python src/france_coast_second_homes.py   Writes results/france_coast/second_homes.csv"""
import os
import france_coast as fc
u, m = fc.u, fc.m
rows = []
for variant in ("all housing weighted by resident income (base)", "second homes weighted as national mean"):
    for std in (False, True):
        fc.setup(std)
        if variant.startswith("second"):
            for r, (name, _) in fc.sites.items():
                s = float(fc.coast[name]["seasonal_per_permanent"]); m.shares[r] = (0.25/(1 + s), 0.0, 1 - 0.25/(1 + s))
        plans = fc.run((fc.EQ[0], fc.EQ[2]), ("risk-neutral", "risk-averse"))
        row = dict(variant=variant, standards="1/2000 standard" if std else "no standard")
        for p in ("risk-neutral", "risk-averse"):
            row[f"shift below average {p} (%)"] = fc.shift(plans, p)
            row[f"shift above average {p} (%)"] = fc.shift(plans, p, "above average")
        for r in m.rings:                          # per site, risk-neutral
            a, b = (u.eval_sows(r, *plans[(c, "risk-neutral")][r])[0] for c in ("e=0", "gap5"))
            row[f"risk-neutral change {fc.sites[r][0]} (%)"] = round(100*(b/a - 1), 1)
        rows.append(row); print(row, flush=True)
m.results_dir = os.path.join(m.here, "..", "results", "france_coast"); m.write("second_homes.csv", rows)
