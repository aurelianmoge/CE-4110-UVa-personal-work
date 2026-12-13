"""Builds areas.csv: one row per protected area, with everything the model needs.

homes = residents / 2.1 people per home [A] in both countries, plus second homes in France (no data for Dutch ones).

NETHERLANDS (21 dike rings)
  cost, flood probability, water-level rise, losses   Eijgenraam et al. (2014) data, via original/eijgenraam_reference.py
  residents, income                                   dutch_areas.csv (CBS 2022, built by build_dutch_areas.py)

FRANCE (every low-lying area of the mainland coast with at least 500 exposed homes)
  residents, homes, second homes, income, length to protect, payers    french_areas.csv (build_french_areas.py)
  homes flooded             half of the exposed homes [A]. The exposed zone is what lies below the 100-year sea level; a
                            real flood fills part of it. In the official flood maps of the Xynthia coast: 25% (Ile de Re)
                            to 97% (Rochefort), 54% together
  damage per flooded home   Dutch official method (SSM2017) applied to French homes: depth, floor area, house or flat, see
                            build_french_areas.py. So homes are valued in the same way in both countries: one value per m2,
                            whatever the market price. Check: 26.6 kEUR, mean insurance payout after storm Xynthia (Andre
                            et al. 2013, NHESS 13, Table 1). V0_french: the same with the French official method (CEPRI 2014)
  other losses              all insured losses / losses of homes = 126.6 / 105.3 = 1.20 (Table 1)
  dike costs                290 MEUR (304 - 13.8 of non-structural actions) for 240 km of sea dikes reinforced in
                            Charente-Maritime and Vendee: ministry review of Xynthia, February 2019. We assume this
                            paid for raises of 50 cm [A]. How cost grows with height: Cerema / Eau France (2014)
  flood probability today   1/100 [A]: the dikes rebuilt since 2010 are designed for a Xynthia-like, centennial event
  alpha                     0.06 per cm: middle of 0.046 to 0.072 found on five sites (SHOM-CETMEF 2012, Cerema)
  water-level rise          0.67 cm/yr = +60 cm by 2100, the official assumption of the coastal risk plans
  payers                    population that sets the legal limit of the flood tax: inhabitants of the intercommunality
                            + 1 per second home (French tax code, art. 1530 bis and local-government code, L2334-2)
HOUSE PRICES (only for the test where losses follow the market): average value of a home (CBS 2022) in the Netherlands, median
price per m2 (sales of 2022-2025) in France. house_value: average value of a home in both countries (k EUR).
[A] = our assumption, no direct source.

Run from dike-project: ../venv/bin/python data/build/build_areas.py"""
import os, sys
import numpy as np
import pandas as pd

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "original"))
from eijgenraam_reference import data as rings

rows = []

######################## Netherlands ########################
info = pd.read_csv(os.path.join(here, "dutch_areas.csv")).set_index("ring")
for r, p in rings.items():
  i = info.loc[r]
  rows.append(dict(country="NL", id=r, name=i["name"], c=p["c"], b=p["b"], lam=p["lam"], alpha=p["alpha"],
                   eta=p["eta"], zeta=p["zeta"], V0=p["V0"], P0=p["P0"], legal_standard=p["max_Pf"],
                   residents=i["population"], homes=i["population"]/2.1, payers=i["population"],
                   income_ratio=i["income_keur"]/30.8, second_home_share=0.0, density=i["density_per_km2"],
                   house_value=i["woz_keur"], price=i["woz_keur"], region="Netherlands", V0_french=p["V0"]))

######################## France ########################
# cost per metre of a dike of height H: exp(a + g H), fitted on 800 / 1500 / 2500 EUR/m at 3.25 / 6.5 / 9 m (Cerema)
g, a = np.polyfit([3.25, 6.5, 9.0], np.log([800, 1500, 2500]), 1)
new_dike = np.exp(a + g*5.0)                    # EUR per metre for a 5 m dike
fixed, per_cm, lam = 0.10*new_dike, g*new_dike/100, g/100
observed = 290e6/240e3                          # EUR per metre actually spent
scale = observed/((fixed + per_cm*50)*np.exp(lam*50))
print(f"French cost: {observed:.0f} EUR/m observed for 50 cm, {scale:.1f} times the Cerema river-dike reference")

coast = pd.read_csv(os.path.join(here, "french_areas.csv"))
zeta = np.median([p["zeta"] for p in rings.values()])
for k, i in coast.iterrows():
  length = 1000*i["km_of_coast"]
  rows.append(dict(country="FR", id=1000 + k, name=i["name"], c=scale*fixed*length/1e6, b=scale*per_cm*length/1e6, lam=lam,
                   alpha=0.06, eta=0.67, zeta=zeta, V0=0.5*i["homes"]*i["loss_dutch"]*1.20/1000, P0=1/100, legal_standard=np.nan,
                   residents=i["residents"], homes=i["homes"], payers=i["payers"], income_ratio=i["income_ratio"],
                   second_home_share=i["second"]/i["homes"], density=i["residents"]/i["km2"], km=i["km_of_coast"],
                   house_value=i["price_m2"]*i["floor"]/1000, price=i["price_m2"], region=i["region"],
                   V0_french=0.5*i["homes"]*i["loss_french"]*1.20/1000, lon=i["lon"], lat=i["lat"]))

table = pd.DataFrame(rows).round(6)
table.to_csv(os.path.join(here, "..", "areas.csv"), index=False)
print(table.groupby("country")[["residents", "homes", "V0"]].sum().round())
assert table["name"].is_unique
