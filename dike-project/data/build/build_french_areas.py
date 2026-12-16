"""Builds french_areas.csv: every low-lying area on the coast of mainland France, with the same rule everywhere.

1. WHO IS EXPOSED. Residents and homes of the INSEE 200 m grid (Filosofi 2019) whose ground is lower than the 100-year sea
   level at the nearest places of the coast (4 points per cell; dikes ignored).
     ground     RGE ALTI of IGN, the French mapping agency (free web service), heights in the French system (IGN69)
     sea level  french_sea_levels.csv: Cerema-Shom (2022) extreme levels, read on their published maps (about +/- 0.25 m).
                Gulf of Lion and Provence: 2 m, the level of the official flood plans, which includes the waves
   Check: about 0.77 million residents, against 0.85 million in the official estimate (Cerema 2019).
2. AREAS. One area per intercommunality, the body that collects the flood tax. Exposed places of an intercommunality with
   no coast of its own (polders behind Dunkirk) go to the nearest coastal one within 20 km; places farther away (Bordeaux,
   Rouen, Nantes) are exposed through their river and are left out. At least 500 exposed homes; mainland, without Corsica.
3. LENGTH TO PROTECT. Coastline (OpenStreetMap) within 500 m of exposed homes, and at least the side of a square as large
   as the exposed cells. Check: 374 km in Charente-Maritime and Vendee, where 240 km were reinforced after Xynthia; about
   2,700 km in all, against about 1,350 km of sea dikes in France: dunes and natural coast protect part of it, so this is
   probably too long. [A]
4. SECOND HOMES. Homes of the cells x (second homes / main homes) of the municipality (INSEE 2021).
5. LOSS PER HOME. Depth = 100-year sea level - ground, at 4 points per cell. Floor area, houses and flats: INSEE grid. Two methods:
     Dutch    SSM2017 (Slager and Wagenaar, Deltares 2017), Table 4.1 and Figures 4.3-4.4 (read on the graphs): 1000 EUR/m2 of
              building + 70 000 EUR of contents, times a share that grows with depth. The same value everywhere, as in the Netherlands
     French   CEPRI (2014), tables p. 60 and 65: building (sea water) + contents, in EUR/m2, flood shorter than 48 hours
   Only flats on the ground floor are damaged: one flat in three [A]. Second homes are like the main homes of the same cell [A].
6. DEATHS. Dutch official method too (SSM2017, eq. 4): share of the flooded residents who die = lognormal function of the depth
   (7.60; 2.75), when 15% of them have been evacuated (value of the Dutch cost-benefit study for the coast).
7. HOUSE PRICE. Median EUR/m2 of the sales of 2022-2025 within 300 m of exposed homes (DVF, the tax register of sales;
   sales of a single home, with or without a garage).
8. FLOODED TODAY. Official flood maps of the European Floods Directive (TRI maps, 2020 reporting, Georisques): the zones
   flooded by the sea in a frequent (10 to 30 years), medium (100 years or more, dikes may fail) and rare (1000 years) event.
   Exposed residents whose cell centre is in each zone, and in the outline of a territory with a map of sea floods (covered):
   the maps exist only for the territories at high risk (TRI).

Files needed in the cache folder:
  insee.zip     see build_neighbourhoods.py
  loge.zip      https://www.insee.fr/fr/statistiques/fichier/8202349/base-cc-logement-2021_csv.zip
  communes.json https://geo.api.gouv.fr/communes?fields=code,nom,codeEpci,codeDepartement,population&format=json
  epci.json     https://geo.api.gouv.fr/epcis?fields=code,nom,population
  osm_coast.json  {id: [[lon, lat], ...]}, the ways natural=coastline of mainland France (Overpass API)
The sales and the flood maps are downloaded by the script (sales.csv.gz, about 150 MB; tri/*.zip, about 1.6 GB).
Also writes french_cells.npz in the cache: the exposed share of each cell, used by build_neighbourhoods.py (run this first).
  python data/build/build_french_areas.py CACHE_FOLDER"""
import io, json, os, sys, time, urllib.error, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import shapefile                                                     # pyshp, to read the flood maps
import shapely
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.stats import norm

here, cache = os.path.dirname(os.path.abspath(__file__)), sys.argv[1]
path = lambda name: os.path.join(cache, name)
to_grid = Transformer.from_crs(4326, 3035, always_xy=True)
to_lonlat = Transformer.from_crs(3035, 4326, always_xy=True)

######################## Cells and coastline ########################
table = path("carreaux_200m_met.csv")
if not os.path.exists(table):
  import py7zr
  z = zipfile.ZipFile(path("insee.zip")); seven = z.namelist()[0]; z.extract(seven, cache)
  with py7zr.SevenZipFile(path(seven)) as s: s.extract(cache, targets=["carreaux_200m_met.csv"])
  os.remove(path(seven))
cells = pd.read_csv(table, usecols=["idcar_200m", "lcog_geo", "ind", "ind_snv", "men", "men_surf", "men_coll"], dtype={"lcog_geo": str})
corner = cells["idcar_200m"].str.extract(r"N(\d+)E(\d+)").astype(float)
cells["n"], cells["e"], cells["town"] = corner[0], corner[1], cells["lcog_geo"].str[:5]
national_income = cells["ind_snv"].sum()/cells["ind"].sum()

coast = []                                                           # one point every 100 m
for way in json.load(open(path("osm_coast.json"))).values():
  line = shapely.LineString(np.column_stack(to_grid.transform(*np.array(way).T)))
  coast.append(shapely.get_coordinates(shapely.line_interpolate_point(line, np.arange(0, max(line.length, 1), 100))))
coast = np.vstack(coast)
coast_tree = cKDTree(coast)

cells["to_coast"] = coast_tree.query(cells[["e", "n"]].values + 100)[0]
cells = cells[(cells["to_coast"] < 60e3) & ~cells["town"].str.startswith("2A") & ~cells["town"].str.startswith("2B")].reset_index(drop=True)

######################## Sea level and ground ########################
places = pd.read_csv(os.path.join(here, "french_sea_levels.csv"))
tree = cKDTree(np.column_stack(to_grid.transform(places["lon"].values, places["lat"].values)))
distance, nearest = tree.query(cells[["e", "n"]].values + 100, k=2)
w = 1/np.maximum(distance, 100)
level = (places["level_ign_m"].values[nearest]*w).sum(axis=1)/w.sum(axis=1)
lon, lat = to_lonlat.transform(cells["e"].values + 100, cells["n"].values + 100)
level = np.where((lat < 44) & (lon > 2.5), 2.0, level)
OFFSETS = [(50, 50), (150, 50), (50, 150), (150, 150)]               # (east, north) of the 4 points of a cell

def ign_heights(lon, lat):
  """Ground heights (m, IGN69) from the IGN web service: 4000 points per request, 3 requests at a time."""
  def ask(a):
    body = json.dumps(dict(lon="|".join("%.6f" % x for x in lon[a:a+4000]), lat="|".join("%.6f" % x for x in lat[a:a+4000]),
                           resource="ign_rge_alti_wld", delimiter="|", zonly="true")).encode()
    for attempt in range(8):
      try:
        r = urllib.request.Request("https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json", data=body,
                                   headers={"Content-Type": "application/json"})
        z = json.load(urllib.request.urlopen(r, timeout=60))["elevations"]
        if len(z) == len(lon[a:a+4000]): return z
      except Exception as problem:
        print("retry", problem, flush=True); time.sleep(5*(attempt + 1))
    raise SystemExit("The height service does not answer: run again later")          # never leave holes in the data
  out = []
  with ThreadPoolExecutor(3) as pool:
    for k, z in enumerate(pool.map(ask, range(0, len(lon), 4000))):
      out += z
      if k % 10 == 0: print("heights: %d of %d points" % (len(out), len(lon)), flush=True)
  out = np.array(out, float)
  return np.where(out < -90, np.nan, out)

# first the centre of each cell, then the 4 points of the cells that are low enough to matter; kept in the cache
heights = path("ign_heights.npy")
if not os.path.exists(heights):
  centre = ign_heights(lon, lat)
  z = np.full((len(OFFSETS), len(cells)), np.nan)
  check = np.nonzero(centre < level + 4)[0]
  for k, (dx, dy) in enumerate(OFFSETS):
    z[k, check] = ign_heights(*to_lonlat.transform(cells["e"].values[check] + dx, cells["n"].values[check] + dy))
  np.save(heights, z)
z = np.load(heights)
shares = np.zeros(len(cells))
for v in z: shares += np.where(np.isnan(v), 0, v < level)/4
cells["share"] = shares
np.savez(path("french_cells.npz"), n=cells["n"].values, e=cells["e"].values, share=shares)
print("Exposed residents: %.0f thousand" % ((cells["share"]*cells["ind"]).sum()/1e3))

######################## Areas ########################
towns = {t["code"]: t for t in json.load(open(path("communes.json")))}
names = {t["code"]: t["nom"] for t in json.load(open(path("epci.json")))}
group = lambda code: (towns.get(code) or {}).get("codeEpci") or code
housing = pd.read_csv(zipfile.ZipFile(path("loge.zip")).open("base-cc-logement-2021.CSV"), sep=";",
                      usecols=["CODGEO", "P21_RP", "P21_RSECOCC"], dtype={"CODGEO": str}).set_index("CODGEO")
payers = {}                                                          # inhabitants + 1 per second home
for code, t in towns.items():
  payers[group(code)] = payers.get(group(code), 0) + (t.get("population") or 0) + housing["P21_RSECOCC"].get(code, 0)

x = cells[cells["share"] > 0].copy()
# municipality codes of 2019 that no longer exist: Marseille's districts, and merged towns (code of the nearest known town)
x.loc[x["town"].str.startswith("132"), "town"] = "13055"
known = cells[cells["town"].isin(towns)]
old = ~x["town"].isin(towns)
x.loc[old, "town"] = known["town"].values[cKDTree(known[["e", "n"]].values).query(x.loc[old, ["e", "n"]].values)[1]]
x["area"] = x["town"].map(group)
low = x[x["share"] >= 0.25]
distance, nearest = cKDTree(low[["e", "n"]].values + 100).query(coast)
front = distance < 500                                                # coast in front of exposed homes
front_area = low["area"].values[nearest[front]]
km = pd.Series(0.1, index=front_area).groupby(level=0).sum()
own_coast = x["area"].map(km).fillna(0) >= 1
has_coast = np.isin(front_area, km.index[km >= 1])
distance, nearest = cKDTree(coast[front][has_coast]).query(x[["e", "n"]].values + 100)
river = (distance >= 20e3) | (x["area"] == "243300316").values           # Bordeaux: through the Garonne only
x.loc[~own_coast, "area"] = np.where(river, "river", front_area[has_coast][nearest])[~own_coast]
print("Exposed residents left out (through a river): %.0f thousand"
      % ((x["share"]*x["ind"])[x["area"] == "river"].sum()/1e3))
x = x[x["area"] != "river"]

second = (housing["P21_RSECOCC"]/housing["P21_RP"]).to_dict()
x["residents"], x["income"] = x["share"]*x["ind"], x["share"]*x["ind_snv"]
x["main"] = x["share"]*x["men"]
x["second"] = x["main"]*x["town"].map(second).fillna(0)
x["km2"] = 0.04*x["share"]

######################## Loss per home ########################
# data/depth_curves.csv, by depth of the water (m). Dutch method, share of the value that is lost: building (houses, 1000 EUR/m2),
# contents (houses, 70 000 EUR), flat (flats on the ground floor, building and contents). French method, EUR/m2 of building and
# contents: french_house (mean of with and without upper floor), french_flat
curves = pd.read_csv(os.path.join(here, "..", "depth_curves.csv"))
GROUND_FLOOR = 1/3

homes = x["main"] + x["second"]
floor = x["men_surf"]/x["men"]                                        # m2 per home
flats = (x["men_coll"]/x["men"]).clip(0, 1)
dutch, french, depth, mortality = 0, 0, 0, 0
for v in z:                                                          # the 4 points of each cell
  water = np.nan_to_num(level[x.index] - v[x.index], nan=0).clip(0, 5)
  curve = lambda name: np.interp(water, curves["depth"], curves[name])
  dutch += ((1 - flats)*(curve("building")*floor + 70*curve("contents")) + flats*GROUND_FLOOR*curve("flat")*(floor + 70))/4
  french += floor*((1 - flats)*curve("french_house") + flats*GROUND_FLOOR*curve("french_flat"))/1000/4
  depth += water/4
  mortality += 0.85*norm.cdf((np.log(np.maximum(water, 0.01)) - 7.60)/2.75)*(water > 0)/4
both = (x["men"]*(1 + x["second"]/x["main"])).values                  # homes of the whole cell: the 4 points already count its dry part
x["loss_dutch"], x["loss_french"], x["depth"] = dutch*both, french*both, depth*both
x["floor"], x["flats"] = floor*homes, flats*homes
x["deaths"] = mortality*x["ind"]                                      # if all the exposed residents are flooded

######################## House prices ########################
COAST = "06 11 13 14 17 22 29 30 33 34 35 40 44 50 56 59 62 64 66 76 80 83 85".split()
if not os.path.exists(path("sales.csv.gz")):
  sales = []
  for year in range(2022, 2026):
    for department in COAST:
      page = urllib.request.urlopen(f"https://files.data.gouv.fr/geo-dvf/latest/csv/{year}/departements/{department}.csv.gz", timeout=300)
      s = pd.read_csv(io.BytesIO(page.read()), compression="gzip", usecols=["id_mutation", "nature_mutation", "valeur_fonciere",
                      "type_local", "surface_reelle_bati", "longitude", "latitude"], low_memory=False)
      s = s[(s["nature_mutation"] == "Vente") & s["type_local"].isin(["Maison", "Appartement"])]
      s = s[~s["id_mutation"].duplicated(keep=False)]               # one home, with or without a garage
      sales.append(s.drop(columns=["id_mutation", "nature_mutation", "type_local"]))
  pd.concat(sales).dropna().to_csv(path("sales.csv.gz"), index=False)
sales = pd.read_csv(path("sales.csv.gz"))
sales["price"] = sales["valeur_fonciere"]/sales["surface_reelle_bati"]
sales = sales[(sales["surface_reelle_bati"] >= 15) & sales["price"].between(300, 20000)]   # outside: errors or sales between relatives
low = x[x["share"] >= 0.25]
distance, nearest = cKDTree(low[["e", "n"]].values + 100).query(
  np.column_stack(to_grid.transform(sales["longitude"].values, sales["latitude"].values)))
price = sales["price"][distance < 300].groupby(low["area"].values[nearest[distance < 300]]).median()
print("Sales near exposed homes:", (distance < 300).sum())

######################## Flooded today: official flood maps ########################
os.makedirs(path("tri"), exist_ok=True)
SCENARIOS = {"01for": "frequent", "02moy": "medium", "04fai": "rare"}
zones = {s: ([], []) for s in [*SCENARIOS.values(), "covered"]}     # outer rings, holes; covered: outline of the territory

def readRings(z, name, zone):
  """Adds the rings of a shapefile of the zip z to zones[zone] (a hole turns counter-clockwise, area > 0)."""
  read = lambda ext: io.BytesIO(z.read(name[:-4] + ext))
  for shape in shapefile.Reader(shp=read(".shp"), shx=read(".shx"), dbf=read(".dbf")).shapes():
    for ring in np.split(np.array(shape.points), shape.parts[1:]):
      dx, dy = ring[:, 0] - ring[0, 0], ring[:, 1] - ring[0, 1]
      area = (dx[:-1]*dy[1:] - dx[1:]*dy[:-1]).sum()/2
      hole = area > 0 and zone != "covered"                           # an outline has no holes
      if len(ring) >= 4 and abs(area) > 1: zones[zone][hole].append(shapely.polygons(ring))

for department in sorted(set(x["town"].str[:2])):
  file = path("tri/tri%s.zip" % department)
  if not os.path.exists(file):
    try: urllib.request.urlretrieve("https://files.georisques.fr/di_2020/tri_2020_sig_di_%s.zip" % department, file)
    except urllib.error.HTTPError: continue                          # no territory at high risk in this department
  z = zipfile.ZipFile(file)
  sea = {n.split("/")[-2] for n in z.namelist() if "_inondable_03_" in n.lower()}   # territories with a map of sea floods
  for name in z.namelist():                                          # folder/n_tri_NAME_inondable_03_01for_s_017.shp: 03 = the sea
    folder, layer = name.split("/")[-2], name.split("/")[-1].lower()
    if folder not in sea: continue
    if "_inondable_03_" in layer and layer[-15:-10] in SCENARIOS: readRings(z, name, SCENARIOS[layer[-15:-10]])
    elif layer.endswith(".shp") and layer[-14:-7] == "_tri_s_": readRings(z, name, "covered")   # n_tri_NAME_tri_s_017.shp

centre = shapely.points(*Transformer.from_crs(3035, 2154, always_xy=True).transform(x["e"].values + 100, x["n"].values + 100))
def within(polygons):
  inside = np.zeros(len(x), bool)
  if polygons: inside[shapely.STRtree(polygons).query(centre, predicate="within")[0]] = True
  return inside
for scenario, (outer, holes) in zones.items():
  inside = within(outer) & ~within(holes)
  x["tri_" + scenario] = x["residents"]*inside
  print("Exposed residents in the %s flood zone of the official maps: %.0f thousand" % (scenario, x["tri_" + scenario].sum()/1e3))
x["tri_covered"] = np.maximum(x["tri_covered"], x["tri_rare"])        # flooded in the maps, so in a mapped territory

######################## One row per area ########################
REGION = {"Hauts-de-France": "59 62 80", "Normandie": "76 14 50", "Bretagne": "35 22 29 56", "Pays de la Loire": "44 85",
          "Nouvelle-Aquitaine": "17 33 40 64", "Occitanie": "30 34 11 66", "Provence": "13 83 06"}
region = {department: r for r, departments in REGION.items() for department in departments.split()}
x["homes_e"], x["homes_n"] = x["main"]*(x["e"] + 100), x["main"]*(x["n"] + 100)
a = x.groupby("area")[["residents", "income", "main", "second", "km2", "homes_e", "homes_n",
                       "loss_dutch", "loss_french", "depth", "floor", "flats", "deaths",
                       "tri_covered", "tri_frequent", "tri_medium", "tri_rare"]].sum()
a["homes"] = a["main"] + a["second"]
a["lon"], a["lat"] = to_lonlat.transform((a["homes_e"]/a["main"]).values, (a["homes_n"]/a["main"]).values)   # centre of the homes
for c in ("loss_dutch", "loss_french", "depth", "floor", "flats"): a[c] = a[c]/a["homes"]      # mean of the exposed homes (k EUR, m, m2)
a["price_m2"] = price.reindex(a.index)
a["region"] = x.assign(region=x["town"].str[:2].map(region)).groupby("area")["region"].agg(lambda r: r.mode()[0])
a["income_ratio"] = a["income"]/a["residents"]/national_income
a["km_of_coast"] = np.maximum(km.reindex(a.index).fillna(0), np.sqrt(a["km2"]))
a["payers"] = a.index.map(payers)
short = lambda s: s.split(" (")[0].replace("CA du ", "").replace("CC du ", "").replace("CA de la ", "").replace("CC de la ", "") \
  .replace("CA de ", "").replace("CC de ", "").replace("CU de ", "").replace("CA d'", "").replace("CA ", "").replace("CC ", "").replace("CU ", "")
a["name"] = [short(names.get(i, (towns.get(i) or {}).get("nom", i))) for i in a.index]
NICER = {"Métropole Nice Côte d'Azur": "Nice", "Région Nazairienne et de l'Estuaire": "Saint-Nazaire", "Métropole d'Aix-Marseille-Provence": "Aix-Marseille-Provence",
         "Métropole Toulon-Provence-Méditerranée": "Toulon", "Le Havre Seine Métropole": "Le Havre", "des Villes Soeurs": "Villes Soeurs",
         "Grand Calais Terres et Mers": "Calais", "Pays de Saint Malo Agglomération": "Saint-Malo", "l'Ile de Ré": "Île de Ré",
         "l'Ile d'Oléron": "Île d'Oléron", "l'Ile de Noirmoutier": "Île de Noirmoutier", "Le Grand Narbonne": "Narbonne",
         "Sète Agglopôle Méditerranée": "Sète", "Perpignan Méditerranée Métropole": "Perpignan", "Béziers-Méditerranée": "Béziers",
         "des Deux Baies en Montreuillois": "Deux Baies en Montreuillois", "Estérel Côte d'Azur Agglomération": "Estérel Côte d'Azur",
         "Pays de Dol et de la Baie du Mont Saint-Michel": "Pays de Dol", "Golfe du Morbihan - Vannes Agglomération": "Vannes",
         "Presqu'île de Guérande Atlantique": "Presqu'île de Guérande", "Les Sables d'Olonne Agglomération": "Les Sables d'Olonne",
         "Saint-Brieuc Armor Agglomération": "Saint-Brieuc", "Arles-Crau-Camargue-Montagnette": "Arles-Camargue"}
a["name"] = a["name"].replace(NICER)
a = a[a["homes"] >= 500].sort_values("homes", ascending=False)
out = a[["name", "residents", "homes", "second", "income_ratio", "km_of_coast", "payers", "km2", "lon", "lat",
         "region", "depth", "floor", "flats", "loss_dutch", "loss_french", "deaths", "price_m2",
         "tri_covered", "tri_frequent", "tri_medium", "tri_rare"]].round(3)
out.to_csv(os.path.join(here, "french_areas.csv"), index_label="code")
print(len(out), "areas,", round(out["residents"].sum()), "residents,", round(out["homes"].sum()), "homes,", round(out["km_of_coast"].sum()), "km")
print(out.head(30).to_string())

# a light coastline to draw the maps (1 km precision; small islands left out)
ways = [np.column_stack(to_grid.transform(*np.array(way).T)) for way in json.load(open(path("osm_coast.json"))).values()]
rows = []
for k, line in enumerate(shapely.get_parts(shapely.line_merge(shapely.multilinestrings([shapely.LineString(w) for w in ways])))):
  if line.length < 3000 or (line.is_ring and line.length < 10e3): continue
  xy = shapely.get_coordinates(line.simplify(500))
  rows += [(k, *p) for p in zip(*[v.round(3) for v in to_lonlat.transform(xy[:, 0], xy[:, 1])])]
pd.DataFrame(rows, columns=["line", "lon", "lat"]).to_csv(os.path.join(here, "..", "french_coastline.csv"), index=False)
