"""Builds areas.csv: one row per protected area, with everything the model needs.

Two groups of areas, built with the SAME method, plus the rings of the paper:
  NL     31 sections of dike rings on the Dutch coast (North Sea, Wadden Sea, Zeeland, mouths of the rivers)
  FR     71 low-lying areas of the French mainland coast: all those with at least 500 exposed homes
  paper  the 21 rings of Eijgenraam et al. (2014), mostly on rivers, with their own data. Used for one dike
         and as a check

WHAT IS THE SAME IN BOTH COUNTRIES (method of the Dutch cost-benefit study, Deltares 2011, "WV21")
  loss in a flood      material = 1.6 x direct damage (what the damage models forget, and risk aversion, section 4.4 and 4.6)
                       people   = 12 000 EUR per resident flooded + 6.7 MEUR per death, injuries included (section 4.5)
  who is flooded       residents flooded in one event, not all those who live below the water level
  homes                residents / 2.1 people per home [A], plus second homes in France (no data for the Netherlands)
  rise of the sea      local: IPCC AR6 relative sea level (with the movement of the land), scenario SSP2-4.5, median,
                       mean speed from 2020 to 2100, at the nearest tide gauge (within 50 km), else the nearest point
                       of the IPCC grid (Fox-Kemper et al. 2021; Garner et al. 2021, Zenodo 6382554).
                       eta_high: the same with high emissions (SSP5-8.5), only for a test
  cost of a raise      (c + b u) exp(lam (h + u)), same shape in both countries, taken from the costs of new dikes of
                       Cerema / Eau France (2014); only the level of the costs differs
  zeta                 median of the 21 rings of the paper
  prices               those of about 2010 (Dutch study: 2009), in both countries

NETHERLANDS (dutch_sections.csv, copied from Deltares 2011)
  flood probability today      Table 3.2, first reference: after the works in progress
  damage, flooded, deaths      Tables 4.1 and 4.2 (fewer than 5 deaths: 2)
  level of the costs           Table 4.3: cost of dividing the flood probability by 10
  decimation height            Figure 4.3 (map: middle of the classes): raise that divides the flood probability by 10
  residents, income            dutch_areas.csv (CBS 2022). Sections of one ring protect the same people: we share the residents
                               in proportion to the residents flooded, and they have the same income and house value
FRANCE (french_areas.csv)
  residents, homes, second homes, income, length to protect, payers    see build_french_areas.py
  flooded                      half of the exposed homes and residents [A]. In the official flood maps of the Xynthia coast:
                               25% (Ile de Re) to 97% (Rochefort), 54% together
  direct damage                homes: Dutch official method (SSM2017), by depth, floor area, house or flat; x 1.20 for the
                               other insured losses (126.6 / 105.3 for Xynthia, Andre et al. 2013, NHESS 13, Table 1).
                               Check: 31 kEUR per flooded home; 26.6 kEUR were paid on average after Xynthia
  material_french              the same with the French official damage curves (CEPRI 2014)
  deaths                       Dutch official method (SSM2017), by depth; 15% of the residents evacuated, as on the Dutch coast.
                               Check: 0.24% of the flooded residents (median), 0.27% in the Dutch sections
  flood probability today      from the official flood maps (TRI, see build_french_areas.py), where they cover at least a
                               quarter of the exposed residents: chosen so that the expected number of residents flooded
                               each year is the same as in the maps. A zone of the maps floods from the probability of its
                               event: frequent 1/30 (10 to 30 years), medium 1/100 (100 years or more), rare 1/1000.
                               Elsewhere: 1/100 [A], the dikes rebuilt since 2010 are designed for a centennial event
  level of the costs           290 MEUR (304 - 13.8 of non-structural actions) for 240 km of sea dikes reinforced in
                               Charente-Maritime and Vendee: ministry review of Xynthia, February 2019. We assume this
                               paid for raises of 50 cm [A]
  alpha                        0.06 per cm: middle of 0.046 to 0.072 found on five sites (SHOM-CETMEF 2012, Cerema)
  payers                       population that sets the legal limit of the flood tax: inhabitants of the intercommunality
                               + 1 per second home (French tax code, art. 1530 bis and local-government code, L2334-2)
PRICES OF HOMES (only for the test where losses follow the market): average value of a home (CBS 2022) in the Netherlands, median
price per m2 (sales of 2022-2025) in France. house_value: average value of a home in both countries (k EUR).
[A] = our assumption, no direct source.

Files needed in the cache folder:
  ipcc/total_ssp245.nc, ipcc/total_ssp585.nc   total_SCENARIO_medium_confidence_values.nc of ar6-regional-confidence.zip,
                        Zenodo record 6382554 (read with h5py; the archive is 9 GB, but each file can be read alone, 73 MB)
Run from dike-project: ../venv/bin/python data/build/build_areas.py CACHE_FOLDER"""
import os, sys
import h5py
import numpy as np
import pandas as pd

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "original"))
from eijgenraam_reference import data as rings

MATERIAL, FLOODED, DEATH = 1.6, 0.012, 6.7      # factor on direct damage; M EUR per resident flooded; M EUR per death
PER_HOME = 2.1
zeta = np.median([p["zeta"] for p in rings.values()])
people = pd.read_csv(os.path.join(here, "dutch_areas.csv")).set_index("ring")

# cost per metre of a dike of height H: exp(a + g H), fitted on 800 / 1500 / 2500 EUR/m at 3.25 / 6.5 / 9 m (Cerema)
g, a = np.polyfit([3.25, 6.5, 9.0], np.log([800, 1500, 2500]), 1)
new_dike = np.exp(a + g*5.0)                    # EUR per metre for a 5 m dike
fixed, per_cm, lam = 0.10*new_dike, g*new_dike/100, g/100

def costs(total, raise_cm):
  """Cost parameters such that a raise of raise_cm costs total (M EUR) today."""
  scale = total/((fixed + per_cm*raise_cm)*np.exp(lam*raise_cm))
  return dict(c=scale*fixed, b=scale*per_cm, lam=lam)

def ipccSpeed(scenario):
  """Median rise of the sea from 2020 to 2100 at every place of the IPCC file (cm per year), and the places."""
  f = h5py.File(os.path.join(sys.argv[1], "ipcc", "total_%s.nc" % scenario))
  years, quantiles = list(f["years"][:]), f["quantiles"][:]
  median = f["sea_level_change"][np.argmin(abs(quantiles - 0.5))][[years.index(2020), years.index(2100)]].astype(float)
  median[median == -32768] = np.nan                               # no value
  return (median[1] - median[0])/80/10, f["lon"][:], f["lat"][:], f["locations"][:] < 10**6   # tide gauges, else grid

SPEED = {scenario: ipccSpeed(scenario) for scenario in ("ssp245", "ssp585")}

def sea_level_rise(lon, lat, scenario="ssp245"):
  """Local rise of the sea (cm per year): nearest tide gauge within 50 km, else nearest point of the 1-degree grid."""
  speed, x, y, gauge = SPEED[scenario]
  km = 111*np.hypot((x - lon)*np.cos(np.radians(lat)), y - lat)
  km[np.isnan(speed)] = np.inf
  nearest = np.argmin(np.where(gauge, km, np.inf))
  return speed[nearest] if km[nearest] < 50 else speed[np.argmin(np.where(gauge, np.inf, km))]

outline = pd.read_csv(os.path.join(here, "..", "dutch_rings.csv")).groupby("ring")[["lon", "lat"]].mean()
outline.loc[4] = [4.98, 53.27]                                     # Vlieland, not drawn on the maps

def dutch(ring):
  i = people.loc[ring]
  return dict(country="NL", ring=ring, income_ratio=i["income_keur"]/30.8, house_value=i["woz_keur"], price=i["woz_keur"],
              region="Netherlands", second_home_share=0.0)

rows = []

######################## Dutch coast ########################
sections = pd.read_csv(os.path.join(here, "dutch_sections.csv"))
flooded_ring = sections.groupby("ring")["affected"].transform("sum")
for k, i in sections.iterrows():
  residents = people.loc[i["ring"], "population"]*i["affected"]/flooded_ring[k]
  rows.append(dict(group="NL", id=2000 + k, name=i["name"], **dutch(i["ring"]), **costs(i["cost_factor_10"], i["decimation_cm"]),
                   alpha=np.log(10)/i["decimation_cm"], eta=sea_level_rise(*outline.loc[i["ring"]]),
                   eta_high=sea_level_rise(*outline.loc[i["ring"]], "ssp585"), zeta=zeta, P0=1/i["flood_probability"],
                   material=MATERIAL*i["damage"], people=FLOODED*i["affected"] + DEATH*i["deaths"],
                   residents=residents, homes=residents/PER_HOME, payers=residents,
                   flooded=i["affected"], homes_flooded=i["affected"]/PER_HOME, deaths=i["deaths"],
                   official_optimum=1/i["official_optimum"]))

######################## French coast ########################
observed = 290/240                              # M EUR per km actually spent

def frenchFloodProbability(i):
  """Yearly flood probability such that P0 x (residents flooded in the model) = residents flooded each year in the maps,
  among the residents of the mapped territories. 1/100 if the maps cover less than a quarter of the exposed residents."""
  if i["tri_covered"] < 0.25*i["residents"]: return 1/100
  per_year = i["tri_frequent"]*(1/30 - 1/100) + i["tri_medium"]*(1/100 - 1/1000) + i["tri_rare"]/1000
  return per_year/(0.5*i["tri_covered"])

for k, i in pd.read_csv(os.path.join(here, "french_areas.csv")).iterrows():
  material = lambda per_home: MATERIAL*1.20*0.5*i["homes"]*per_home/1000
  rows.append(dict(group="FR", country="FR", id=1000 + k, name=i["name"], **costs(observed*i["km_of_coast"], 50),
                   alpha=0.06, eta=sea_level_rise(i["lon"], i["lat"]),
                   eta_high=sea_level_rise(i["lon"], i["lat"], "ssp585"), zeta=zeta, P0=frenchFloodProbability(i), official_maps=i["tri_covered"] >= 0.25*i["residents"],
                   material=material(i["loss_dutch"]), material_french=material(i["loss_french"]),
                   people=0.5*(FLOODED*i["residents"] + DEATH*i["deaths"]),
                   residents=i["residents"], homes=i["homes"], payers=i["payers"],
                   flooded=0.5*i["residents"], homes_flooded=0.5*i["homes"], deaths=0.5*i["deaths"],
                   income_ratio=i["income_ratio"], second_home_share=i["second"]/i["homes"], region=i["region"],
                   house_value=i["price_m2"]*i["floor"]/1000, price=i["price_m2"], km=i["km_of_coast"], lon=i["lon"], lat=i["lat"]))

######################## Rings of the paper ########################
for r, p in rings.items():                      # their losses already include the deaths; everybody is flooded
  n = people.loc[r, "population"]
  rows.append(dict(group="paper", id=r, name=people.loc[r, "name"], **dutch(r), c=p["c"], b=p["b"], lam=p["lam"], alpha=p["alpha"],
                   eta=p["eta"], zeta=p["zeta"], P0=p["P0"], legal_standard=p["max_Pf"], material=p["V0"], people=0.0,
                   residents=n, homes=n/PER_HOME, payers=n, flooded=n, homes_flooded=n/PER_HOME))

table = pd.DataFrame(rows)
table["material_french"] = table["material_french"].fillna(table["material"])
table["V0"] = table["material"] + table["people"]
# same measure of density in both countries: homes flooded per M EUR needed to divide the flood probability by 10
cm = np.log(10)/table["alpha"]
table["homes_per_euro"] = table["homes_flooded"]/((table["c"] + table["b"]*cm)*np.exp(table["lam"]*cm))
table = table.round(8)
table.to_csv(os.path.join(here, "..", "areas.csv"), index=False)
assert table["name"].is_unique

t = table.groupby("group", sort=False)
print(t[["residents", "homes", "flooded", "deaths", "material", "people", "V0"]].sum().round())
print("Loss per resident flooded (k EUR):", (1000*t["V0"].sum()/t["flooded"].sum()).round(1).to_dict())
print("Share of the losses that is not material:", (t["people"].sum()/t["V0"].sum()).round(2).to_dict())
