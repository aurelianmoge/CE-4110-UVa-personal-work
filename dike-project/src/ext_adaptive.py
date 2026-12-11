"""Extensions 4 and 5: an adaptive rule (direct policy search, as Garner & Keller 2018) with an implementation delay.
Observations: each year the highest water level of the year, Z_t = mu_0 + eta t + G/alpha, G a standard Gumbel draw.
This is the water level the Eijgenraam formula implies: P(Z_t > h) ~ P0 exp(alpha (eta t - h)), with mu_0 = ln(P0)/alpha
(heights relative to today's dike). 30 years of past observations are available at the start.
Rule (3 levers): every year, fit a straight line to the last 30 observed maxima (trend eta_hat, level mu_hat);
project the level to t + delay + horizon H; the height needed there for a yearly flood probability P_target is
h_req = mu_hat(t + delay + H) - ln(P_target)/alpha. If the planned height is below h_req, raise to h_req + buffer.
The raise takes effect `delay` years later (and is paid then); no new decision while a raise is under way.
Levers: log10 P_target in [-5, -1.5], buffer in [0, 200] cm, H in [0, 100] yr; optimized by differential evolution on
the expected total cost over 250 training futures; all numbers reported on the 250 other futures.
Fixed plans for comparison (decided today; with a delay, raises due before year `delay` are done in year `delay`): the deterministic plan for the median
future, and the risk-neutral fixed plan (DP over the 250 training futures).
Evaluation (all plans the same way): yearly steps, flood probability capped at 1, losses with the zeta effect and the
tail after T as in check_probability_cap.py; e=0, no standard.
Systems: Dutch ring 16 (the ring of the proposal, coast), a Dutch river ring, French coast (Rochefort-Marennes-Royan),
Loire (Orléans: no sea-level rise, only the uncertain P0 to learn).
Run from dike-project: ../venv/bin/python src/ext_adaptive.py   Writes results/extensions/adaptive.csv"""
import math
import numpy as np
from scipy.optimize import differential_evolution
from ext_common import u, m, heights_by_year, write
import france_coast as fc
import france_vals as fv

T, N_OBS, PAST, EULER = u.T, 30, 30, 0.5772
train, test = np.arange(0, 250), np.arange(250, 500)
DELAYS = (0, 5, 10, 20, 30)

class Ring:
    def __init__(self, r, sows):
        d = m.data[r]; self.r, self.d = r, d
        self.P0, self.eta, self.V0 = d["P0"]*u.f_P0[r][sows], d["eta"]*u.f_eta[sows], d["V0"]*u.f_V0[r][sows]
        self.S, a = len(sows), d["alpha"]
        G = np.random.default_rng(1000 + r).gumbel(size=(500, PAST + T))[sows]
        t = np.arange(-PAST, T)
        self.Z = np.log(self.P0)[:, None]/a + self.eta[:, None]*t[None, :] + G/a
        self.cZ = np.concatenate([np.zeros((self.S, 1)), np.cumsum(self.Z, axis=1)], axis=1)
        self.ctZ = np.concatenate([np.zeros((self.S, 1)), np.cumsum(self.Z*t[None, :], axis=1)], axis=1)

    def cost(self, h, inv):
        """h: heights in force (S x T); inv: investment (S). Returns total cost per future."""
        d, g, tm = self.d, m.gamma - m.rho, np.arange(T) + 0.5
        P = np.minimum(self.P0[:, None]*np.exp(d["alpha"]*(self.eta[:, None]*tm[None, :] - h)), 1.0)
        V = self.V0[:, None]*np.exp(g*tm[None, :] + d["zeta"]*h)
        loss = (P*V*np.exp(-u.delta*tm)[None, :]).sum(axis=1)
        hT = h[:, -1]
        PT = np.minimum(self.P0*np.exp(d["alpha"]*(self.eta*T - hT)), 1.0)
        return inv + loss + PT*self.V0*np.exp(g*T + d["zeta"]*hT)*math.exp(-u.delta*T)/u.delta

    def fixed(self, Xs, Ts, delay=0):
        """A plan decided today: raises scheduled before year `delay` cannot be finished earlier, so they are
        done together in year `delay`; later raises keep their dates (planned ahead)."""
        path = heights_by_year(Xs, Ts, T)
        path[:delay] = 0.0
        d, inv, prev = self.d, 0.0, 0.0
        for t in range(T):
            x = path[t] - prev
            if x > 1e-9:
                inv += (d["c"] + d["b"]*x)*math.exp(d["lam"]*path[t])*math.exp(-u.delta*t)
            prev = path[t]
        return self.cost(np.tile(path, (self.S, 1)), np.full(self.S, inv))

    def adaptive(self, levers, delay):
        logP, buffer, H = levers
        d, a, S = self.d, self.d["alpha"], self.S
        h_now, h_plan, inv = np.zeros(S), np.zeros(S), np.zeros(S)
        ready = np.full(S, -1)                                    # year the raise under way takes effect
        h = np.empty((S, T)); n = N_OBS
        x = np.arange(n); sx, sxx = x.sum(), (x*x).sum()
        for t in range(T):
            i = t + PAST                                          # index of year t in Z: the window is i-n .. i-1
            sy = self.cZ[:, i] - self.cZ[:, i - n]
            sty = self.ctZ[:, i] - self.ctZ[:, i - n] - (t - n)*sy   # sum of x*y with x = 0..n-1
            slope = (n*sty - sx*sy)/(n*sxx - sx*sx)
            level = (sy - slope*sx)/n + slope*n - EULER/a          # location of the yearly maximum at year t
            need = level + np.maximum(slope, 0.0)*(delay + H) - logP*math.log(10)/a
            free = ready < t
            go = free & (h_plan < need)
            if go.any():
                x_raise = need[go] + buffer - h_plan[go]
                te = t + delay
                if te < T:
                    inv[go] += (d["c"] + d["b"]*x_raise)*np.exp(d["lam"]*(h_plan[go] + x_raise))*math.exp(-u.delta*te)
                h_plan[go] += x_raise; ready[go] = te
            arrived = ready == t
            h_now[arrived] = h_plan[arrived]
            h[:, t] = h_now
        return self.cost(h, inv)

def cvar(x, level=0.95):
    k = max(1, int(round((1 - level)*len(x)))); return np.sort(x)[-k:].mean()

def study(system, r):
    tr, te = Ring(r, train), Ring(r, test)
    q = np.zeros(u.n_sows); q[train] = 1/len(train)
    det = tuple(m.solve_dp(r, 1.0)[:2]); rn = u.solve_dp_expected(r, 1.0, q=q)[:2]
    rows = []
    for delay in DELAYS:
        fixed = {"fixed, median future": te.fixed(*det, delay), "fixed, risk-neutral": te.fixed(*rn, delay)}
        best = differential_evolution(lambda v: tr.adaptive(v, delay).mean(), [(-5, -1.5), (0, 200), (0, 100)],
                                      seed=7, maxiter=40, popsize=10, tol=1e-6, polish=False)
        out = dict(fixed, **{"adaptive": te.adaptive(best.x, delay)})
        for name, c in out.items():
            rows.append(dict(system=system, ring=r, name=m.ring_data[r]["name"], eta_cm_per_yr=m.data[r]["eta"],
                             delay_years=delay, plan=name, expected_cost_MEUR=round(c.mean(), 1), cvar95_cost_MEUR=round(cvar(c), 1),
                             gain_vs_fixed_rn_pct=round(100*(1 - c.mean()/fixed["fixed, risk-neutral"].mean()), 1),
                             P_target=f"1/{round(10**-best.x[0])}" if name == "adaptive" else "",
                             buffer_cm=round(best.x[1]) if name == "adaptive" else "",
                             horizon_years=round(best.x[2]) if name == "adaptive" else ""))
            print(rows[-1], flush=True)
    return rows

if __name__ == "__main__":
    m.enforce_standard = False
    river = min((r for r in m.rings if m.data[r]["eta"] < 0.4), key=lambda r: abs(m.data[r]["eta"] - 0.3))
    rows = study("Dutch coast", 16) + study("Dutch rivers", river)
    fc.setup(False); rows += study("French coast", 914)
    fv.setup(False); rows += study("Loire", 901)
    write("adaptive.csv", rows)
