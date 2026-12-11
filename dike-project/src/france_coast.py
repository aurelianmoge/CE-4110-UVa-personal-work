"""French coastal system: six sites exposed to sea flooding (Atlantic coast around Xynthia 2010, and Dunkirk on the North Sea),
run through the same uncertainty / risk / equity machinery as the 21 Dutch rings and the Loire vals.
Unlike the Loire, water levels rise (sea-level rise), with one factor shared by all sites as for the Dutch rings.

Calibration per site ([A] = assumption, tested in the variants below):
  income  data/coast_sites.csv (INSEE Filosofi 2019 200 m grid in the 02Moy sea-flood zone of each TRI map)
  alpha   slope of the extreme sea levels, ln(10) / (level T1000 - level T100), SHOM-CETMEF 2012 and Cerema:
          Port-Bloc (Oléron, Rochefort-Marennes-Royan): surge T100 127 cm, T1000 162 cm -> 0.066 /cm
          La Rochelle (Ré, La Rochelle): surge T100 120 cm (Cerema 2018), T1000 167 cm (mid of 156-179) -> 0.049 /cm
          Aiguillon: mean of La Rochelle and Les Sables (T100 100 cm, T1000 152 cm, 0.044) -> 0.046 /cm
          Dunkirk: high-water level T10 4.42 m, T100 4.74 m IGN69 (CETMEF/SHOM 2008, DREAL NPdC) -> 0.072 /cm [A: T10-T100]
  eta     0.67 cm/yr: +60 cm by 2100 from 2010, the sea-level-rise assumption of the French coastal risk plans (PPRL),
          times the shared factor f_eta (0.5-2) of the Dutch analysis
  P0      1/100 for all sites [A]: the reference of the coastal risk plans is the centennial level (+20 cm), and the
          post-Xynthia works aim at Xynthia + 20 cm; many defences are still below
  V0      23 k€ (2011) of damage per housing occupant, transferred from the Loire vals (Plan Loire 1999 damages over
          the INSEE population of the flood zones: Orléans 17, Tours 25, Authion 28 k€), times permanent residents
          plus second-home occupants (seasonal rate of the TRI commune layer) [A]; cross-check: the five Atlantic
          sites sum to about 1.9 bn€, Xynthia caused about 2.5 bn€ (Charente-Maritime and Vendée)
  costs   French cost reference (Cerema/Eau France 2014) as in france_loire.py, dike height 5 m [A], length 3.3 km
          per coastal commune: 225 km of sea defences for the 68 communes of the Charente-Maritime TRIs [A]
  zeta    median of the Dutch coastal rings [A]; residential share of losses 0.25 (Plan Loire, as the Loire vals)
Run from dike-project: ../venv/bin/python src/france_coast.py
Writes results/france_coast/summary.csv, by_site.csv, sweep.csv, variants.csv"""
import csv
import math
import os
import sys
import numpy as np
import eijgenraam_uncertainty as u
import france_loire as fl

m, n_sows = u.m, u.n_sows
coast_rings = [r for r in (15, 16, 22, 23, 24, 35) if m.data[r]["eta"] >= 0.6]
ZETA = float(np.median([m.data[r]["zeta"] for r in coast_rings]))
DAMAGE_PER_OCCUPANT = 0.023                      # M€ (2011)
sites = {  # id: name, alpha (/cm)
    911: ("Île de Ré", 0.049), 912: ("La Rochelle", 0.049), 913: ("Île d'Oléron", 0.066),
    914: ("Rochefort-Marennes-Royan", 0.066), 915: ("Baie de l'Aiguillon", 0.046), 916: ("Dunkerque", 0.072),
}
with open(os.path.join(m.here, "..", "data", "coast_sites.csv")) as f:
    coast = {r["site"]: r for r in csv.DictReader(f)}
national_fr = 24.0

def setup(enforce_standard, seed=911, standard=1/2000, second_homes=True, P0=1/100, alpha_x=1.0, eta=0.67, H0=5.0):
    rng = np.random.default_rng(seed)
    for r, (name, alpha) in sites.items():
        c = coast[name]
        occupants = float(c["population"])*(1 + (float(c["seasonal_per_permanent"]) if second_homes else 0))
        fl.length_m = 3300*int(c["communes"])
        m.data[r] = dict(P0=P0, alpha=alpha*alpha_x, eta=eta, zeta=ZETA, V0=DAMAGE_PER_OCCUPANT*occupants,
                         max_Pf=standard, **fl.fr_costs(H0=H0))
        m.ring_data[r] = dict(name=name)
        m.income[r] = float(c["income_keur"])
        m.shares[r] = (0.25, 0.0, 0.75)
        m.kinds[r] = {"income": "below average" if m.income[r] < national_fr else "above average",
                      "area": "-", "economy": "-", "standard": "none"}
        u.f_P0[r] = np.exp(rng.uniform(math.log(0.5), math.log(2), n_sows))
        u.f_V0[r] = rng.uniform(0.7, 1.3, n_sows)
    m.rings[:] = list(sites); u.rings = m.rings
    m.national_income = national_fr
    m.enforce_standard = enforce_standard

def run(cases, planners=("deterministic", "risk-neutral", "risk-averse")):
    """Plans for each equity case; returns {(case, planner): policy}."""
    out = {}
    for case, e, g in cases:
        w = {r: m.equity_weight(r, e, g) for r in m.rings}
        if "deterministic" in planners: out[(case, "deterministic")] = {r: tuple(m.solve_dp(r, w[r])[:2]) for r in m.rings}
        if "risk-neutral" in planners: out[(case, "risk-neutral")] = {r: u.robust_policy(r, w[r]) for r in m.rings}
        if "risk-averse" in planners: out[(case, "risk-averse")] = u.cvar_policy(w)
    return out

def shift(plans, planner, group="below average"):
    rs = [r for r in m.rings if m.kinds[r]["income"] == group]
    a, b = (sum(u.eval_sows(r, *plans[(c, planner)][r])[0] for r in rs) for c in ("e=0", "gap5"))
    return round(100*(b/a - 1), 1)

EQ = (("e=0", 0.0, 1), ("e=1.2", 1.2, 1), ("gap5", 1.2, 5))
if __name__ == "__main__":
    out = os.path.join(m.here, "..", "results", "france_coast"); os.makedirs(out, exist_ok=True); m.results_dir = out
    write = lambda name, rows: m.write(name, rows)
    summary, by_site = [], []
    for std in (False, True):
        setup(std)
        label = "Dutch-style 1/2000 standard" if std else "no standard"
        plans = run(EQ)
        for (case, planner), pol in plans.items():
            w = {r: m.equity_weight(r, *{c: (e, g) for c, e, g in EQ}[case]) for r in m.rings}
            total, rows = u.summarize(pol, w)
            summary.append(dict(standards=label, case=case, planner=planner, **total))
            for x in rows:                       # reliability = share of futures meeting 1/2000 (max_Pf), enforced or not
                by_site.append(dict(standards=label, case=case, planner=planner, **x))
        for planner in ("risk-neutral", "risk-averse"):
            print(label, planner, "shift below / above:", shift(plans, planner), shift(plans, planner, "above average"), flush=True)
    write("summary.csv", summary); write("by_site.csv", by_site)

    if "--no-sweep" in sys.argv: sys.exit()
    sweep = []
    setup(False); econ = run(EQ[:1], ("risk-neutral",))
    econ_inv = sum(u.eval_sows(r, *econ[("e=0", "risk-neutral")][r])[0] for r in m.rings)
    for T in (None, 250, 500, 1000, 2000, 5000, 10000):
        setup(T is not None, standard=1/T if T else 1/2000)
        plans = run((EQ[0], EQ[2]), ("risk-neutral", "risk-averse"))
        inv = sum(u.eval_sows(r, *plans[("e=0", "risk-neutral")][r])[0] for r in m.rings)
        for planner in ("risk-neutral", "risk-averse"):
            row = dict(country="fr-coast", standard=f"1/{T}" if T else "none", planner=planner,
                       binding_rn_pct=round(100*(inv/econ_inv - 1), 1),
                       **{"equity change below average (%)": shift(plans, planner),
                          "equity change above average (%)": shift(plans, planner, "above average")})
            sweep.append(row); print(row, flush=True)
    write("sweep.csv", sweep)
