"""Does a shared climate factor explain why risk aversion strengthens the equity shift in the Netherlands
but weakens it on the Loire? Each variant keeps the same distribution per ring; only what is shared changes.

  --country fr: Loire vals (france_vals.py)
      A  base: flood probability factor independent per val, no water-level rise
      B  one flood probability factor shared by all vals (common climate signal on flood frequency)
      C  rising flood levels (eta = Dutch river median) with the factor shared by all vals, as for the Dutch rings
  --country nl: 21 Dutch rings
      A  base: water-level rise factor shared by all rings
      B  water-level rise factor independent per ring
For each: DP benchmarks (risk-neutral, risk-averse CVaR 95%) for e=0 and e=1.2 gap x5, with and without standard;
equity shift = change in investment of the below/above-average income groups.
Run from dike-project: ../venv/bin/python src/test_common_climate.py --country fr   (then --country nl)
Writes results/common_climate_<country>.csv"""
import math
import os
import sys
import numpy as np

country = sys.argv[sys.argv.index("--country") + 1] if "--country" in sys.argv else "fr"
if country == "fr":
    import france_vals as fv
    u = fv.u
else:
    import eijgenraam_uncertainty as u
m, n_sows = u.m, u.n_sows

# per-ring water-level-rise factor: eval_sows and solve_dp_expected read the global f_eta of u at call time
f_eta_ring = {}
_eval, _dp = u.eval_sows, u.solve_dp_expected
def eval_sows(ring, Xs, Ts):
    u.f_eta = f_eta_ring.get(ring, shared_eta); return _eval(ring, Xs, Ts)
def solve_dp_expected(ring, w=1.0, stress=None, q=None):
    u.f_eta = f_eta_ring.get(ring, shared_eta); return _dp(ring, w, stress, q)
u.eval_sows, u.solve_dp_expected = eval_sows, solve_dp_expected
shared_eta = u.f_eta.copy()
loguniform = lambda rng: np.exp(rng.uniform(math.log(0.5), math.log(2), n_sows))

def variant(name, std):
    """Set the state of the world draws (and eta for the Loire) for one variant."""
    f_eta_ring.clear()
    if country == "fr":
        fv.setup(std)
        if name == "B":
            common = loguniform(np.random.default_rng(77))
            for r in m.rings: u.f_P0[r] = common
        if name == "C":
            eta = float(np.median([m.data[r]["eta"] for r in (38, 41, 42, 43, 44, 45, 47, 48, 49, 50, 51, 52, 53)]))
            for r in m.rings: m.data[r]["eta"] = eta
    else:
        m.enforce_standard = std
        if name == "B":
            rng = np.random.default_rng(78)
            for r in m.rings: f_eta_ring[r] = loguniform(rng)

if __name__ == "__main__":
    labels = {"fr": {"A": "independent flood frequency (base)", "B": "shared flood frequency", "C": "rising flood levels, shared"},
              "nl": {"A": "shared water-level rise (base)", "B": "independent water-level rise per ring"}}[country]
    cases = (("e=0", 0.0, 1), ("e=1.2, gap x5", 1.2, 5))
    rows = []
    for v, label in labels.items():
        for std in (False, True):
            variant(v, std)
            groups = {g: [r for r in m.rings if m.kinds[r]["income"] == g] for g in ("below average", "above average")}
            inv, tot = {}, {}
            for case, e, g in cases:
                w = {r: m.equity_weight(r, e, g) for r in m.rings}
                det = {r: tuple(m.solve_dp(r, w[r])[:2]) for r in m.rings}
                plans = {"deterministic": det, "risk-neutral": {r: u.robust_policy(r, w[r]) for r in m.rings}, "risk-averse": u.cvar_policy(w)}
                for planner, pol in plans.items():
                    t, per = u.summarize(pol, w)
                    tot[(case, planner)] = t
                    for x in per: inv[(case, planner, x["ring"])] = x["investment"]
            for planner in ("risk-neutral", "risk-averse"):
                row = dict(country=country, variant=label, standards="with standard" if std else "no standard", planner=planner)
                for gr, rs in groups.items():
                    a, b = (sum(inv[(c, planner, r)] for r in rs) for c in ("e=0", "e=1.2, gap x5"))
                    row[f"equity change {gr} (%)"] = round(100*(b/a - 1), 1)
                t0, td = tot[("e=0", planner)], tot[("e=0", "deterministic")]
                row.update(investment_e0=t0["investment"], total_cost_e0=t0["total_cost"], cvar95_e0=t0["cvar95_weighted_loss"],
                           cost_of_ignoring_uncertainty_pct=round(100*(td["total_cost"]/tot[("e=0", "risk-neutral")]["total_cost"] - 1), 1))
                rows.append(row); print(row, flush=True)
    m.results_dir = os.path.join(m.here, "..", "results")
    m.write(f"common_climate_{country}.csv", rows)
