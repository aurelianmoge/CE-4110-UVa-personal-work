"""Builds areas.csv: one row per protected area, with everything the model needs.

homes = residents / 2.1 people per home [A] in both countries, plus second homes in France (no data for Dutch ones).

NETHERLANDS (21 dike rings)
  cost, flood probability, water-level rise, losses   Eijgenraam et al. (2014) data, via original/eijgenraam_reference.py
  residents, income                                   ring_data.csv (CBS 2022, built by build_ring_data.py)

FRANCE (6 coastal areas)
  residents, income, seasonal population   coast_sites.csv (INSEE 2019, official flood maps; build_coast_data.py)
  homes in the flood zone   main homes = residents / 2.1 people per home [A]
                            second homes = seasonal population / 5 (INSEE counts 5 beds per second home)
  payers                    population that sets the legal limit of the flood tax: inhabitants of the coastal communes
                            + 1 per second home (French tax code, art. 1530 bis and local-government code, L2334-2)
  damage per flooded home   mean insurance payout after storm Xynthia (2010), by town: Andre et al. (2013), NHESS 13,
                            Fig. 3 (values read on the figure). An area's mean = sum of payouts / number of claims.
                            Dunkirk was not hit: mean of all claims (26.6 kEUR, Table 1)
  other losses              all insured losses / losses of homes = 126.6 / 105.3 = 1.20 (Table 1)
  dike costs                290 MEUR (304 - 13.8 of non-structural actions) for 240 km of sea dikes reinforced in
                            Charente-Maritime and Vendee: ministry review of Xynthia, February 2019. We assume this
                            paid for raises of 50 cm [A]. How cost grows with height: Cerema / Eau France (2014)
  length of dikes           3.3 km per coastal commune [A] (225 km for 68 communes)
  flood probability today   1/100 [A]: the dikes rebuilt since 2010 are designed for a Xynthia-like, centennial event
  alpha                     slope of extreme sea levels, SHOM-CETMEF (2012) and Cerema
  water-level rise          0.67 cm/yr = +60 cm by 2100, the official assumption of the coastal risk plans
[A] = our assumption, no direct source.

Run from dike-project: ../venv/bin/python data/build_areas.py"""
import os, sys
import numpy as np
import pandas as pd

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "original"))
from eijgenraam_reference import data as rings

rows = []

######################## Netherlands ########################
info = pd.read_csv(os.path.join(here, "ring_data.csv")).set_index("ring")
for r, p in rings.items():
  i = info.loc[r]
  rows.append(dict(country="NL", id=r, name=i["name"], c=p["c"], b=p["b"], lam=p["lam"], alpha=p["alpha"],
                   eta=p["eta"], zeta=p["zeta"], V0=p["V0"], P0=p["P0"], legal_standard=p["max_Pf"],
                   residents=i["population"], homes=i["population"]/2.1, payers=i["population"],
                   income_ratio=i["income_keur"]/30.8, second_home_share=0.0, density=i["density_per_km2"],
                   house_value=i["woz_keur"]))

######################## France ########################
# Xynthia insurance payouts per town: (total payouts in MEUR, mean payout per claim in kEUR)
payouts = {
  "Île de Ré": [(6.8, 46), (5.1, 45), (4.2, 76), (1.8, 20), (1.7, 51)],   # La Couarde, La Flotte, Les Portes, Ars, Loix
  "La Rochelle": [(7.7, 61), (4.05, 44), (2.9, 48), (2.3, 14), (1.2, 8), (1.1, 26)],
                                             # Yves, Aytre, Angoulins, Chatelaillon, La Rochelle, Nieul
  "Île d'Oléron": [(2.5, 43)],                                            # Saint-Georges
  "Rochefort-Marennes-Royan": [(3.9, 32), (1.9, 27)],                     # Fouras, Port-des-Barques
  "Baie de l'Aiguillon": [(21.7, 44), (9.7, 28), (6.0, 64), (1.35, 13)],  # La Faute, L'Aiguillon, Charron, La Tranche
  "Dunkerque": [(105.3, 26.6)],                                           # no data: all claims
}
alpha = {"Île de Ré": 0.049, "La Rochelle": 0.049, "Île d'Oléron": 0.066, "Rochefort-Marennes-Royan": 0.066,
         "Baie de l'Aiguillon": 0.046, "Dunkerque": 0.072}

# cost per metre of a dike of height H: exp(a + g H), fitted on 800 / 1500 / 2500 EUR/m at 3.25 / 6.5 / 9 m (Cerema)
g, a = np.polyfit([3.25, 6.5, 9.0], np.log([800, 1500, 2500]), 1)
new_dike = np.exp(a + g*5.0)                    # EUR per metre for a 5 m dike
fixed, per_cm, lam = 0.10*new_dike, g*new_dike/100, g/100
observed = 290e6/240e3                          # EUR per metre actually spent
scale = observed/((fixed + per_cm*50)*np.exp(lam*50))
print(f"French cost: {observed:.0f} EUR/m observed for 50 cm, {scale:.1f} times the Cerema river-dike reference")

coast = pd.read_csv(os.path.join(here, "coast_sites.csv"))
for k, i in coast.iterrows():
  total, mean = np.array(payouts[i["site"]]).T
  damage_per_home = total.sum()/np.sum(total/mean)                        # kEUR
  main = i["population"]/2.1
  second = i["population"]*i["seasonal_per_permanent"]/5
  length = 3300*i["communes"]
  rows.append(dict(country="FR", id=911 + k, name=i["site"], c=scale*fixed*length/1e6, b=scale*per_cm*length/1e6,
                   lam=lam, alpha=alpha[i["site"]], eta=0.67, zeta=np.median([p["zeta"] for p in rings.values()]),
                   V0=(main + second)*damage_per_home*1.20/1000, P0=1/100, legal_standard=np.nan,
                   residents=i["population"], homes=main + second,
                   payers=i["communes_population"]*(1 + i["seasonal_per_permanent"]/5), income_ratio=i["income_ratio"],
                   second_home_share=second/(main + second)))
  print(f"{i['site']:26s} {main:6.0f} main homes, {second:5.0f} second homes, {damage_per_home:4.0f} kEUR per home")

table = pd.DataFrame(rows).round(6)
table.to_csv(os.path.join(here, "areas.csv"), index=False)
print(table[["name", "c", "b", "V0", "P0", "residents", "income_ratio", "second_home_share"]].to_string())
