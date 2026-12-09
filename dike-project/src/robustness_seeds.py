"""Robustness of NSGAII to its random seed (uses the model of eijgenraam_equity.py).

For each seed and each start (random / DP solutions), measures how far NSGAII is from
the DP benchmark:
  - cost gap: best total cost (investment + losses) found, relative to the DP optimum
  - frontier gap: for each DP budget level, the best total loss NSGAII reaches with at most
    that investment, relative to the DP loss; averaged over the budget levels (0 = on the frontier)
Run from dike-project: ../venv/bin/python src/robustness_seeds.py [nfe] [n_seeds] [--no-standard] [--rings ...]
"""
import os
import sys
import time
import numpy as np
import eijgenraam_equity as m

if __name__ == "__main__":
    numbers = [int(a) for a in sys.argv[1:] if a.isdigit()]
    nfe = numbers[0] if numbers else 20000
    n_seeds = numbers[1] if len(numbers) > 1 else 5
    m.results_dir = os.path.join(m.here, "..", "results", f"{len(m.rings)}rings", "standard" if m.enforce_standard else "no_standard")
    os.makedirs(m.results_dir, exist_ok=True)

    # DP benchmark
    fronts = {r: m.frontier(r) for r in m.rings}
    optimum = sum(sum(m.fast_eval(r, *m.solve_dp(r)[:2])[:2]) for r in m.rings)
    total = sum(m.fast_eval(r, *m.solve_dp(r)[:2])[0] for r in m.rings)
    front_dp, seeds = [], []
    for b in np.linspace(0.3, 1.6, 27)*total:
        c = m.allocate(fronts, {r: 1 for r in m.rings}, b)
        if c is None: continue
        front_dp.append((sum(p[2] for p in c.values()), sum(p[3] for p in c.values())))
        seeds.append([(c[r][0], c[r][1]) for r in m.rings])

    rows = []
    for start, sd in (("random", ()), ("DP seeds", seeds)):
        for seed in range(1, n_seeds + 1):
            t0 = time.time()
            ns = m.run_nsga(nfe, seed, sd)
            pts = np.array([[p["TotalInvestment"], sum(p["Loss" + u.capitalize()] for u in m.uses)] for p in ns]).reshape(-1, 2)
            if len(pts):
                cost_gap = pts.sum(axis=1).min()/optimum - 1
                gaps = [pts[pts[:, 0] <= inv*1.001, 1].min()/loss - 1 if (pts[:, 0] <= inv*1.001).any() else np.nan
                        for inv, loss in front_dp]
                covered = np.mean(~np.isnan(gaps))
                frontier_gap = np.nanmean(gaps) if covered > 0 else np.nan
            else:
                cost_gap, frontier_gap, covered = np.nan, np.nan, 0.0
            rows.append(dict(start=start, seed=seed, n_solutions=len(pts), cost_gap_pct=round(100*cost_gap, 2),
                             frontier_gap_pct=round(100*frontier_gap, 1), budget_levels_reached_pct=round(100*covered),
                             seconds=round(time.time() - t0)))
            print(rows[-1], flush=True)
    m.write("7_seed_robustness.csv", rows)
