"""Stylized French case: the Val d'Orléans (Loire levees) as one more "ring", compared with the 21 Dutch rings.
Uses the same model, SOWs and methods as eijgenraam_uncertainty.py (no equity weights: one ring only).

Calibration (see FR_SOURCES; flagged values are assumptions, tested in the sensitivity block):
  P0    1/170 per year: Loire danger study, failure probability "not negligible" beyond the ~170-year flood
  alpha fitted on the Orléans gauge: 4.60 m ~ 70-year, 5.60 m ~ 170-year, 5.75 m ~ 200-year flood
  V0    1000 M€: damages of an uncontrolled flood during a 100-year flood (older danger study) [price year unclear]
  c, b, lam: from the French cost reference (Cerema / Eau France, "Coût des protections contre les inondations
        fluviales", July 2014, p. 69; prices of March 2011): rebuilding a levee with earth and rock costs
        600<800<1000 €/m for heights 1.5-5 m, 1000<1500<2000 €/m for 5-8 m, 2000<2500<3000 €/m for 8-10 m.
        Fit cost per metre C(H) = exp(a + g*H) on the class midpoints. A raise of u cm on L metres of levee:
        b = L*C'(H0) per cm, lam = g per cm, c = fixed part = share*L*C(H0)
        L = 42 km of Val d'Orléans levees; H0 = 6.5 m [ASSUMPTION, tested 4 and 8 m];
        share = 10% [ASSUMPTION: site installation 2-8% (p. 93) plus studies; tested: every raise = full rebuild]
  eta   0 cm/yr: no clear trend expected in Loire flood levels (Explore2 "uncertain"); Dutch river median tested
  zeta  median of the Dutch river rings 38-53 [ASSUMPTION]
  max_Pf: France has no national standard; a Dutch-style 1/1250 standard is tested as a policy option
Run from dike-project: ../venv/bin/python src/france_loire.py   (--plot-only: redraw the figure from comparison.csv)
Writes results/france/comparison.csv, sensitivity.csv and fig_france_vs_nl.png"""
import math
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import eijgenraam_uncertainty as u

m, data, n_sows = u.m, u.data, u.n_sows
FR = 900                                          # id of the French ring
river = [38, 41, 42, 43, 44, 45, 47, 48, 49, 50, 51, 52, 53]
gauge = np.array([[460, 70], [560, 170], [575, 200]])          # cm at Orléans gauge, return period (yr)
alpha_fr = np.polyfit(gauge[:, 0], np.log(gauge[:, 1]), 1)[0]  # ln(return period) linear in height
cost_classes = np.array([[3.25, 800], [6.5, 1500], [9.0, 2500]])  # height (m), median €/m (class midpoints)
g_fit, a_fit = np.polyfit(cost_classes[:, 0], np.log(cost_classes[:, 1]), 1)
length_m = 42_000

def fr_costs(H0=6.5, share=0.10):
    """c (M€), b (M€/cm), lam (1/cm) for the Val d'Orléans levees of height H0 (m)."""
    C = math.exp(a_fit + g_fit*H0)                # €/m of levee
    return dict(c=share*length_m*C/1e6, b=length_m*g_fit*C/100/1e6, lam=g_fit/100)

fr = dict(P0=1/170, alpha=float(alpha_fr), V0=1000.0, max_Pf=1/1250, eta=0.0,
          zeta=float(np.median([data[r]["zeta"] for r in river])), **fr_costs())
rng = np.random.default_rng(900)                  # own draws for the French ring; eta factor shared (common climate)
u.f_P0[FR] = np.exp(rng.uniform(math.log(0.5), math.log(2), n_sows))
u.f_V0[FR] = rng.uniform(0.7, 1.3, n_sows)

def cvar_single(ring):
    """Risk-averse plan for one ring: minimize investment + CVaR 95% of its losses (same iteration as cvar_policy)."""
    n_worst = max(1, int(round((1 - u.cvar_level)*n_sows)))
    q, best, seen = None, (np.inf, None), set()
    for _ in range(30):
        policy = u.robust_policy(ring, 1.0, q)
        inv, loss, _ = u.eval_sows(ring, *policy)
        if inv + u.cvar(loss) < best[0]: best = (inv + u.cvar(loss), policy)
        worst = tuple(sorted(np.argsort(loss)[-n_worst:]))
        if worst in seen: break
        seen.add(worst); q = np.zeros(n_sows); q[list(worst)] = 1/n_worst
    return best[1]

def describe(ring, label):
    """Plans for one ring, without and with a standard; costs evaluated over the SOWs."""
    d, row = data[ring], dict(ring=label, alpha=round(data[ring]["alpha"], 4), P0=f"1/{1/data[ring]['P0']:,.0f}",
                              V0=round(data[ring]["V0"], 1), standard=f"1/{1/data[ring]['max_Pf']:,.0f}")
    for std in (False, True):
        m.enforce_standard = std
        tag = "std" if std else "nostd"
        det = m.solve_dp(ring)[:2]
        rn, ra = u.robust_policy(ring), cvar_single(ring)
        res = {}
        for name, pol in (("det", det), ("rn", rn), ("ra", ra)):
            inv, loss, pf = u.eval_sows(ring, *pol)
            res[name] = (inv, loss.mean(), u.cvar(loss))
        Xs, Ts = rn
        h2100 = sum(x for x, t in zip(Xs, np.cumsum(Ts)) if t <= 76)          # height added by 2100 (start 2024)
        row.update({f"{tag} investment": round(res["rn"][0], 1), f"{tag} expected loss": round(res["rn"][1], 1),
                    f"{tag} first raise (cm)": round(Xs[0]) if Xs else 0, f"{tag} first year": Ts[0] if Ts else None,
                    f"{tag} raised by 2100 (cm)": round(h2100),
                    f"{tag} investment / V0 (%)": round(100*res["rn"][0]/d["V0"], 2),
                    f"{tag} cost of ignoring uncertainty (%)": round(100*((res["det"][0] + res["det"][1])/(res["rn"][0] + res["rn"][1]) - 1), 1),
                    f"{tag} risk aversion: extra investment (%)": round(100*(res["ra"][0]/res["rn"][0] - 1), 1) if res["rn"][0] else None,
                    f"{tag} risk aversion: CVaR cut (%)": round(100*(1 - res["ra"][2]/res["rn"][2]), 1)})
    m.enforce_standard = True
    return row

def main():
    out_dir = os.path.join(m.here, "..", "results", "france"); os.makedirs(out_dir, exist_ok=True)
    m.results_dir = out_dir
    print("French ring:", {k: round(v, 5) for k, v in fr.items()}, flush=True)
    data[FR] = dict(fr)
    rows = [describe(FR, "Val d'Orléans (FR)")] + [describe(r, f"{r} {m.ring_data[r]['name']}") for r in m.rings]
    m.write("comparison.csv", rows)
    for r in rows[:1]: print(r)

    # sensitivity of the French result to the assumptions
    sens = []
    dutch = lambda keys: {k: float(np.median([data[r][k] for r in river])) for k in keys}
    for label, change in (("base", {}), ("levee height 4 m", fr_costs(H0=4.0)), ("levee height 8 m", fr_costs(H0=8.0)),
                          ("every raise = full rebuild", fr_costs(share=1.0)), ("Dutch river costs (previous run)", dutch(("c", "b", "lam"))),
                          ("rising flood levels (Dutch river eta)", dutch(("eta",))), ("V0 x2", dict(V0=fr["V0"]*2)),
                          ("P0 = 1/70", dict(P0=1/70)), ("Dutch river alpha", dutch(("alpha",)))):
        data[FR] = dict(fr, **change)
        sens.append(dict(case=label, **{k: v for k, v in describe(FR, "Val d'Orléans (FR)").items() if k != "ring"}))
        print(sens[-1]["case"], sens[-1]["nostd investment"], flush=True)
    data[FR] = dict(fr)
    m.write("sensitivity.csv", sens)

    # figure: France vs the Dutch rings
    plot(rows)

def plot(rows):
    """One panel per metric: each Dutch ring a dot, the Loire ring a diamond."""
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    metrics = (("nostd investment / V0 (%)", "No standard:\ninvestment / loss if flooded (%)", "linear"),
               ("std investment / V0 (%)", "With a standard (Loire: Dutch-style 1/1250):\ninvestment / loss if flooded (%, log)", "log"),
               ("nostd cost of ignoring uncertainty (%)", "No standard:\ncost of ignoring uncertainty (%)", "linear"),
               ("nostd risk aversion: CVaR cut (%)", "No standard, risk aversion:\ncut in worst-5% losses (%)", "linear"))
    fig, axs = plt.subplots(1, 4, figsize=(14, 4.2))
    jitter = np.random.default_rng(0).uniform(-0.15, 0.15, len(rows) - 1)
    for ax, (key, title, scale) in zip(axs, metrics):
        nl = [float(r[key]) for r in rows[1:]]
        ax.scatter(jitter, nl, s=28, color="#257de0", label="Dutch rings", zorder=2)
        ax.scatter([0], [float(rows[0][key])], s=90, marker="D", color="#f47230", label="Val d'Orléans (FR, stylized)", zorder=3)
        ax.set_xticks([]); ax.set_xlim(-0.6, 0.6); ax.set_yscale(scale); ax.set_title(title, fontsize=9.5)
        ax.grid(axis="y", color="#e5e5e5", lw=0.6, zorder=0)
    axs[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig.suptitle("Stylized Loire ring vs the 21 Dutch rings (500 states of the world)", fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(m.here, "..", "results", "france", "fig_france_vs_nl.png"), dpi=200)

if __name__ == "__main__":
    if "--plot-only" in sys.argv:
        import csv
        plot(list(csv.DictReader(open(os.path.join(m.here, "..", "results", "france", "comparison.csv")))))
    else:
        main()
