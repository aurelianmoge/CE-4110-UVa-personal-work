"""Collect the uncertainty benchmarks (DP plans) by ring and by kind of ring.
Run from dike-project after eijgenraam_uncertainty.py: ../venv/bin/python src/summarize_uncertainty.py
Writes results/21rings/uncertainty_benchmarks_by_ring.csv and ..._by_kind.csv"""
import csv, os
from collections import defaultdict
here = os.path.dirname(os.path.abspath(__file__))
base = os.path.join(here, "..", "results", "21rings")
by_ring, by_kind = [], defaultdict(float)
for folder, std in (("uncertainty", "with standards"), ("uncertainty_no_standard", "without standards")):
    for tag in ("e0", "e1.2", "e1.2_gapx5"):
        for r in csv.DictReader(open(os.path.join(base, folder, f"by_ring_{tag}.csv"))):
            if "DP benchmark" not in r["policy"]: continue
            planner = "risk-neutral" if r["policy"].startswith("risk-neutral") else "risk-averse"
            by_ring.append(dict(standards=std, planner=planner, case=r["case"], ring=r["ring"], name=r["name"],
                                investment=r["investment"], expected_loss=r["expected_loss"], cvar95_loss=r["cvar95_loss"], reliability=r["reliability"]))
            for dim in ("income", "area", "economy", "standard"):
                by_kind[(std, planner, dim, r[dim], r["case"])] += float(r["investment"])
cases = ["e=0", "e=1.2", "e=1.2, gap x5"]
with open(os.path.join(base, "uncertainty_benchmarks_by_ring.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, by_ring[0].keys()); w.writeheader(); w.writerows(by_ring)
rows = []
for (std, planner, dim, group) in sorted({k[:4] for k in by_kind}):
    v = [by_kind[(std, planner, dim, group, c)] for c in cases]
    rows.append(dict(standards=std, planner=planner, dimension=dim, group=group,
                     **{f"investment {c}": round(x, 1) for c, x in zip(cases, v)},
                     **{f"change {c} (%)": round(100*(x/v[0] - 1), 1) for c, x in zip(cases[1:], v[1:])}))
with open(os.path.join(base, "uncertainty_benchmarks_by_kind.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
