"""Builds dutch_areas.csv: who lives behind each Dutch dike ring that we use, and dutch_rings.csv: the outline of these
rings, only to draw the maps. Two groups: the rings of the coast, and the 21 rings of Eijgenraam et al. (2014).

Sources (open data)
  dike rings                    Rijkswaterstaat, polygons of 2012
  neighbourhoods                CBS, boundaries of 2022 (PDOK)
  residents, income, house value, land area      CBS 2022, tables 85318NED and 86211NED
A neighbourhood crossed by the limit of a ring is shared in proportion to its area.

Needs shapely and pyproj. The downloads are kept in a cache folder.
  python data/build/build_dutch_areas.py CACHE_FOLDER"""
import json, os, sys, urllib.parse, urllib.request
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

here = os.path.dirname(os.path.abspath(__file__))
cache = sys.argv[1]
COAST = [1, 2, 3, 4, 5, 6, 12, 13, 14, 17, 18, 19, 20, 25, 26, 27, 28, 29, 30, 31, 32]
PAPER = [10, 11, 15, 16, 22, 23, 24, 35, 38, 41, 42, 43, 44, 45, 47, 48, 49, 50, 51, 52, 53]

######################## Downloads ########################

def download(name, url, **query):
  """JSON content of a web page, kept in the cache."""
  path = os.path.join(cache, name)
  if not os.path.exists(path):
    url += "?" + urllib.parse.urlencode(query, safe="$,:()'=/").replace("+", "%20")
    with urllib.request.urlopen(url, timeout=300) as page: content = page.read()
    json.loads(content)                                           # stop here if it is an error page
    with open(path, "wb") as f: f.write(content)
  with open(path) as f: return json.load(f)

def cbsTable(table, region, columns):
  """One row per neighbourhood. The service gives 10 000 rows at a time."""
  rows = []
  while len(rows) % 10000 == 0:
    page = download(f"{table}_{len(rows)}.json", f"https://opendata.cbs.nl/ODataFeed/odata/{table}/TypedDataSet",
                    **{"$format": "json", "$skip": len(rows), "$filter": f"startswith({region},'BU')",
                       "$select": ",".join([region] + columns)})["value"]
    if len(page) == 0: break
    rows += page
  t = pd.DataFrame(rows)
  return t.set_index(t[region].str.strip())[columns]

rings = download("rings_28992.json", "https://geo.rijkswaterstaat.nl/arcgis/rest/services/GDR/dijkringen_historie/MapServer/2/query",
                 where="1=1", outFields="*", outSR=28992, f="geojson")["features"]

places = []
while len(places) % 1000 == 0:
  page = download(f"buurten_{len(places)}.json", "https://service.pdok.nl/cbs/wijkenbuurten/2022/wfs/v1_0", service="WFS",
                  version="2.0.0", request="GetFeature", typeNames="wijkenbuurten:buurten", outputFormat="application/json",
                  srsName="EPSG:28992", count=1000, startIndex=len(places))["features"]
  if len(page) == 0: break
  places += page
places = [p for p in places if p["properties"]["water"] == "NEE"]
codes = np.array([p["properties"]["buurtcode"] for p in places])
shapes = shapely.make_valid(shapely.from_geojson([json.dumps(p["geometry"]) for p in places]))

PEOPLE = {"AantalInwoners_5": "residents", "GemiddeldInkomenPerInwoner_72": "income",
          "GemiddeldeWOZWaardeVanWoningen_35": "house_value"}
people = cbsTable("85318NED", "WijkenEnBuurten", list(PEOPLE)).rename(columns=PEOPLE)
land = cbsTable("86211NED", "AlleRegioIndelingen", ["TotaalLand_5"])["TotaalLand_5"]     # hectares

######################## Residents of each ring ########################

to_lonlat = Transformer.from_crs(28992, 4326, always_xy=True)
tree = shapely.STRtree(shapes)
table, outline = [], []
for ring in COAST + PAPER:
  parts = [f for f in rings if f["geometry"] and f["properties"]["dijkringnr"].strip() == str(ring)]
  name = parts[0]["properties"]["dijkring"]
  area = shapely.union_all([shapely.make_valid(shapely.from_geojson(json.dumps(f["geometry"]))) for f in parts])

  near = tree.query(area)
  share = shapely.area(shapely.intersection(shapes[near], area))/shapely.area(shapes[near])
  near, share = near[share >= 0.02], share[share >= 0.02]         # less than 2%: the lines do not match exactly
  x = people.reindex(codes[near])
  residents = x["residents"].fillna(0)*share
  hectares = (land.reindex(codes[near]).fillna(0)*share).sum()
  mean = lambda v: np.average(v[v.notna()], weights=residents[v.notna()])
  table.append([ring, name, round(residents.sum()), round(mean(x["income"]), 2), round(mean(x["house_value"])),
                round(residents.sum()/hectares*100)])

  for k, part in enumerate(shapely.get_parts(area.simplify(200))):
    if part.area < 1e6: continue                                  # too small to be seen on a map
    lon, lat = to_lonlat.transform(*shapely.get_coordinates(part.exterior).T)
    outline += [(ring, k, x, y) for x, y in zip(lon.round(4), lat.round(4))]

columns = ["ring", "name", "population", "income_keur", "woz_keur", "density_per_km2"]
table = pd.DataFrame(table, columns=columns)
table.to_csv(os.path.join(here, "dutch_areas.csv"), index=False)
pd.DataFrame(outline, columns=["ring", "part", "lon", "lat"]).to_csv(os.path.join(here, "..", "dutch_rings.csv"), index=False)
print(table.to_string())
