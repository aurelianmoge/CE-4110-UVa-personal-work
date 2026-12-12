"""Coastal dike model: the sites, the 500 futures and the Eijgenraam equations.

Two systems of six sites, both exposed to sea-level rise:
  NL      Dutch dike rings of the Rhine-Meuse delta whose water levels follow the sea: the rings of the Eijgenraam
          et al. (2014) data with a water-level rise of at least 0.6 cm/yr (15, 16, 22, 23, 24, 35). The data has no
          dune or open-sea rings. Legal standard: 1/2000 per year.
  FR      six French coastal sites (Atlantic coast around Xynthia 2010, and Dunkirk). No national standard.
  NL_ALL  the 21 Dutch rings of the data (only for checks).

One site (Eijgenraam et al. 2014); heights h in cm above today's dike, time t in years:
  flood probability    P(t) = P0 exp(alpha (eta t - h(t)))
  loss if flooded      V(t) = V0 exp(g t + zeta h(t))                 g = growth of damages
  cost of a raise u    (c + b u) exp(lam (h + u))                     h = height before the raise
  total cost           discounted investment + discounted expected losses over T = 300 years,
                       plus the years after T at the final flood probability and loss
Units: M EUR (2011), cm, years.

Futures (500, fixed seed): water-level rise eta x f_eta, with f_eta log-uniform in [0.5, 2] and the SAME for all
sites of both countries (one global sea-level signal); P0 x f_P0 (log-uniform in [0.5, 2]) and V0 x f_V0
(uniform in [0.7, 1.3]), independent per site (dike condition, exposure).

Economics, base = each country's official rate (option --delta changes both):
  NL  delta 2.25% (Werkgroep discontovoet 2020, adopted 10 Nov 2020), damages grow 2% a year (Eijgenraam)
  FR  delta 3.2% (discount-rate note for flood-prevention programmes, PAPI, 17 Sept 2025), damages grow 1.6%

Assumptions marked [A]. Sources of the French values: see FR_NOTES below and data/build_coast_data.py.
"""
import csv
import math
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RESULTS = os.path.join(ROOT, "results")
T = 300
N_FUTURES = 500
ECONOMICS = {"NL": dict(delta=0.0225, growth=0.02), "FR": dict(delta=0.032, growth=0.016)}
HOUSING_SHARE = 0.25        # [A] share of flood losses that is housing (Plan Loire 1999: 25%), both countries
NATIONAL_INCOME = {"NL": 30.8, "FR": 24.0}   # k EUR per inhabitant: CBS 85318NED 2022; INSEE Filosofi 2019

NL_COAST = (15, 16, 22, 23, 24, 35)

FR_NOTES = """French coastal sites ([A] = assumption):
  income  data/coast_sites.csv (INSEE Filosofi 2019 200 m grid in the sea-flood zone of each flood map, TRI 02Moy)
  alpha   slope of the extreme sea levels, ln(10) / (level T1000 - level T100), SHOM-CETMEF 2012 and Cerema:
          Port-Bloc (Oleron, Rochefort-Marennes-Royan) 0.066 /cm; La Rochelle (Re, La Rochelle) 0.049 /cm;
          Aiguillon 0.046 /cm (mean of La Rochelle and Les Sables); Dunkirk 0.072 /cm [A: from T10-T100 levels]
  eta     0.67 cm/yr: +60 cm by 2100 from 2010, the assumption of the coastal risk plans (PPRL)
  P0      1/100 for all sites [A]: the risk plans refer to the centennial level; many defences are still below
  V0      23 k EUR of damage per housing occupant [A] (Plan Loire 1999 damages per inhabitant of the flood zones),
          times residents plus second-home occupants; the five Atlantic sites sum to about 1.9 bn EUR
          (Xynthia: about 2.5 bn EUR)
  costs   French cost reference (Cerema / Eau France 2014, levee rebuilt in earth and rock, March 2011 prices):
          cost per metre exp(a + g H) fitted on 800 / 1500 / 2500 EUR/m at 3.25 / 6.5 / 9 m; dike height 5 m [A];
          3.3 km of sea dike per coastal commune [A] (225 km for the 68 communes of the Charente-Maritime flood
          maps); fixed cost of a raise = 10% of rebuilding [A]. Option --fr-cost-factor k multiplies c and b
          (k ~ 7 makes the optimal plan of Ile de Re spend its observed PAPI budget, 65 M EUR in 20 years).
  zeta    median of the Dutch coastal rings [A]"""
FR_SITES = {  # id: name, alpha (/cm)
    911: ("Île de Ré", 0.049), 912: ("La Rochelle", 0.049), 913: ("Île d'Oléron", 0.066),
    914: ("Rochefort-Marennes-Royan", 0.066), 915: ("Baie de l'Aiguillon", 0.046), 916: ("Dunkerque", 0.072),
}


class Site:
    """One protected area. Parameters as in Eijgenraam, plus who lives there."""
    def __init__(self, id, name, country, **p):
        self.id, self.name, self.country = id, name, country
        self.__dict__.update(p)
        e = ECONOMICS[country]
        self.delta, self.growth = e["delta"], e["growth"]
        rng = np.random.default_rng([2026, id])            # the site's own futures, whatever the system
        self.P0s = self.P0*np.exp(rng.uniform(math.log(0.5), math.log(2), N_FUTURES))
        self.V0s = self.V0*rng.uniform(0.7, 1.3, N_FUTURES)
        self.etas = self.eta*F_ETA

    def __repr__(self):
        return f"Site({self.id}, {self.name})"


F_ETA = np.exp(np.random.default_rng(2026).uniform(math.log(0.5), math.log(2), N_FUTURES))


def _read(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def dutch_sites(rings):
    from eijgenraam_reference import data
    info = {int(r["ring"]): r for r in _read("ring_data.csv")}
    out = []
    for r in rings:
        d, i = data[r], info[r]
        out.append(Site(r, i["name"], "NL", c=d["c"], b=d["b"], lam=d["lam"], alpha=d["alpha"], eta=d["eta"],
                        zeta=d["zeta"], V0=d["V0"], P0=d["P0"], legal=d["max_Pf"],
                        residents=float(i["population"]), second_homes=0.0, payers=float(i["population"]),
                        income_ratio=float(i["income_keur"])/NATIONAL_INCOME["NL"], res_share=HOUSING_SHARE))
    return out


def french_costs(communes, factor=1.0, H0=5.0, share=0.10):
    """c (M EUR), b (M EUR/cm), lam (1/cm) of raising the sea dikes of a site (Cerema 2014 cost reference)."""
    classes = np.array([[3.25, 800], [6.5, 1500], [9.0, 2500]])         # height (m), median EUR per metre
    g, a = np.polyfit(classes[:, 0], np.log(classes[:, 1]), 1)
    L, C = 3300*communes, math.exp(a + g*H0)
    return dict(c=factor*share*L*C/1e6, b=factor*L*g*C/100/1e6, lam=g/100)


def french_sites(cost_factor=1.0):
    from eijgenraam_reference import data
    zeta = float(np.median([data[r]["zeta"] for r in NL_COAST]))
    info = {r["site"]: r for r in _read("coast_sites.csv")}
    out = []
    for sid, (name, alpha) in FR_SITES.items():
        i = info[name]
        residents, seasonal = float(i["population"]), float(i["seasonal_per_permanent"])
        out.append(Site(sid, name, "FR", alpha=alpha, eta=0.67, zeta=zeta, P0=1/100, legal=None,
                        V0=0.023*residents*(1 + seasonal), residents=residents, second_homes=seasonal,
                        payers=float(i["communes_population"]), income_ratio=float(i["income_ratio"]),
                        # equity weights apply to the residents' housing only: second-home owners live elsewhere
                        # and their income is unknown (weight 1)
                        res_share=HOUSING_SHARE/(1 + seasonal),
                        **french_costs(int(i["communes"]), cost_factor)))
    return out


def system(name, cost_factor=1.0):
    if name == "NL": return dutch_sites(NL_COAST)
    if name == "FR": return french_sites(cost_factor)
    if name == "NL_ALL":
        from eijgenraam_reference import data
        return dutch_sites(sorted(data))
    raise ValueError(name)


def set_delta(delta):
    """Sensitivity: the same discount rate for both countries (sites created afterwards use it)."""
    for e in ECONOMICS.values(): e["delta"] = delta


##==============================================================================
## A plan = list of (year, raise in cm), years in 0..T-1, sorted
##------------------------------------------------------------------------------
def heights(plan, years=T):
    """Height in force during each year 0..years-1 (a raise in year t protects from year t on)."""
    h = np.zeros(years)
    for t, u in plan:
        if t < years: h[t:] += u
    return h


def investment(site, plan):
    out, h = 0.0, 0.0
    for t, u in plan:
        if t >= T or u <= 0: continue
        h += u
        out += (site.c + site.b*u)*math.exp(site.lam*h)*math.exp(-site.delta*t)
    return out


def _paths(plan, n, years=T):
    """Heights in force per future and year (n x years), from a plan (same in every future) or from an array of
    heights per year, (T,) or (n, T), e.g. simulated by a decision rule."""
    h = heights(plan, years) if isinstance(plan, list) else np.asarray(plan, dtype=float)[..., :years]
    return np.broadcast_to(np.atleast_2d(h), (n, years))


def _futures(site, idx):
    idx = slice(None) if idx is None else idx
    return site.P0s[idx], site.etas[idx], site.V0s[idx]


def flood_probability(site, plan, years=T, cap=True, idx=None):
    """Yearly flood probability at the end of each year (its highest value in the year), futures x years.
    idx: the futures to use (None: all)."""
    P0s, etas, _ = _futures(site, idx)
    t = np.arange(years) + 1
    P = P0s[:, None]*np.exp(site.alpha*(etas[:, None]*t[None, :] - _paths(plan, len(P0s), years)))
    return np.minimum(P, 1.0) if cap else P


def _integral(rate, t):                                                      # int_t^{t+1} exp(rate s) ds
    rate = rate[:, None] if np.ndim(rate) else rate
    small = np.abs(rate) < 1e-12
    safe = np.where(small, 1.0, rate)
    return np.where(small, np.exp(rate*t), (np.exp(safe*(t + 1)) - np.exp(safe*t))/safe)


def investment_paths(site, plan, n=1, years=T):
    """Discounted investment in each future (n futures) from heights per year, over the first `years` years."""
    H = _paths(plan, n)
    u = np.diff(np.concatenate([np.zeros((n, 1)), H], axis=1), axis=1)
    t = np.arange(T)[None, :]
    cost = np.where(u > 1e-9, (site.c + site.b*u)*np.exp(site.lam*H)*np.exp(-site.delta*t), 0.0)
    return cost[:, :years].sum(axis=1)


def losses(site, plan, cap=True, idx=None, years=None):
    """Discounted expected losses in each future (exact yearly integrals; with cap, P(t) <= 1:
    at most one flood a year, approximated per year by the smaller of the two integrals).
    plan: a plan, or heights per year (T,) or per future and year (n, T). idx: the futures to use.
    years: only the first `years` years (no tail)."""
    P0s, etas, V0s = _futures(site, idx)
    h = _paths(plan, len(P0s))
    t = np.arange(T)[None, :]
    g, d, a, z = site.growth, site.delta, site.alpha, site.zeta
    loss = (P0s*V0s)[:, None]*np.exp((z - a)*h)*_integral(a*etas + g - d, t)
    if cap:
        loss = np.minimum(loss, V0s[:, None]*np.exp(z*h)*_integral(np.array(g - d), t))
    if years is not None:
        return loss[:, :years].sum(axis=1)                                   # the first `years` years only
    hT = h[:, -1]
    PT = P0s*np.exp(a*(etas*T - hT))
    if cap: PT = np.minimum(PT, 1.0)
    return loss.sum(axis=1) + PT*V0s*np.exp(g*T + z*hT)*math.exp(-d*T)/d


def return_period(site, plan, years=100, idx=None):
    """1 / mean yearly flood probability over the next `years` years and the futures."""
    return 1/flood_probability(site, plan, years, idx=idx).mean()


def deaths_per_century(site, plan, idx=None, mortality=0.01):
    """Expected deaths over the next 100 years: residents x mortality if flooded [A: 1%] x expected floods."""
    return site.residents*mortality*flood_probability(site, plan, 100, idx=idx).sum(axis=1).mean()


def reliability(site, plan, standard):
    """Share of futures in which the yearly flood probability stays below `standard` in every year."""
    return float(np.mean(flood_probability(site, plan, cap=False).max(axis=1) <= standard*(1 + 1e-9)))


def equity_weight(site, epsilon, gap=1.0):
    """Weight on the site's losses: residents' housing losses x (national income / local income)^(epsilon gap)."""
    w = (1/site.income_ratio)**(epsilon*gap)
    return site.res_share*w + (1 - site.res_share)


def cvar(x, level=0.95):
    worst = np.sort(x)[-max(1, int(round((1 - level)*len(x)))):]
    return worst.mean()


def write(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    print("wrote", os.path.relpath(path, ROOT), flush=True)


def options(argv, default_systems=("NL", "FR")):
    """Shared command-line options of the run_*.py scripts:
      --systems NL,FR       which systems (NL, FR, NL_ALL)
      --delta 0.04          sensitivity: one discount rate for both countries
      --fr-cost-factor 7    sensitivity: French dike costs x k
    Results of a sensitivity run go to a subfolder named after it."""
    def get(name, default):
        return argv[argv.index(name) + 1] if name in argv else default
    systems = get("--systems", ",".join(default_systems)).split(",")
    delta, k = get("--delta", None), float(get("--fr-cost-factor", 1.0))
    tag = []
    if delta is not None:
        set_delta(float(delta)); tag.append(f"delta{float(delta):g}")
    if k != 1.0: tag.append(f"frcost{k:g}")
    return systems, k, "_".join(tag)
