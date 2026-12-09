"""Build ring_data.csv: who and what is behind each dike ring of the Eijgenraam data.

Sources (open data): Rijkswaterstaat dike-ring polygons 2012 (MapServer layer 2),
CBS neighborhood boundaries 2022 (PDOK), CBS 85318NED (population, income, house
values 2022), CBS 86211NED (land use 2022). Neighborhoods crossing a ring are split by area.
National averages 2022 (CBS 85318NED, NL00): income 30.8 k€ per inhabitant, WOZ 317 k€.
Needs shapely (not in the project venv). Run: python build_ring_data.py [cache_folder]
"""
import csv, json, os, sys, urllib.parse, urllib.request
from collections import defaultdict
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

# the 21 rings with parameters in eijgenraam_mordm_working.py
rings = [10, 11, 15, 16, 22, 23, 24, 35, 38, 41, 42, 43, 44, 45, 47, 48, 49, 50, 51, 52, 53]
cache_dir = sys.argv[1] if len(sys.argv) > 1 else "cache"
os.makedirs(cache_dir, exist_ok=True)

def get(name, url, **query):
    path = os.path.join(cache_dir, name)
    if not os.path.exists(path):
        url += "?" + urllib.parse.urlencode(query, safe="$,:()'=/")
        with urllib.request.urlopen(url.replace(" ", "%20"), timeout=300) as r:
            content = r.read()
        json.loads(content)                       # fail here if it is an error page
        open(path, "wb").write(content)
    return json.load(open(path))

def cbs(table, region, fields):
    rows, skip = {}, 0
    while True:
        page = get(f"{table}_{skip}.json", f"https://opendata.cbs.nl/ODataFeed/odata/{table}/TypedDataSet",
                   **{"$format": "json", "$skip": skip, "$filter": f"startswith({region},'BU')",
                      "$select": ",".join([region] + fields)})["value"]
        rows.update({r[region].strip(): r for r in page})
        if len(page) < 10000: return rows
        skip += 10000

polygons, names = defaultdict(list), {}
for f in get("rings.json", "https://geo.rijkswaterstaat.nl/arcgis/rest/services/GDR/dijkringen_historie/MapServer/2/query",
             where="1=1", outFields="*", outSR=28992, f="geojson")["features"]:
    nr = f["properties"]["dijkringnr"].strip()
    names[nr] = f["properties"]["dijkring"]
    if f["geometry"]: polygons[nr].append(shape(f["geometry"]).buffer(0))

buurten, i = [], 0
while True:
    page = get(f"buurten_{i}.json", "https://service.pdok.nl/cbs/wijkenbuurten/2022/wfs/v1_0", service="WFS", version="2.0.0",
               request="GetFeature", typeNames="wijkenbuurten:buurten", outputFormat="application/json",
               srsName="EPSG:28992", count=1000, startIndex=i)["features"]
    buurten += [f for f in page if f["properties"]["water"] == "NEE"]
    if len(page) < 1000: break
    i += 1000

people = cbs("85318NED", "WijkenEnBuurten", ["AantalInwoners_5", "GemiddeldInkomenPerInwoner_72",
                                             "k_40PersonenMetLaagsteInkomen_73", "GemiddeldeWOZWaardeVanWoningen_35"])
use = {"res": "Woonterrein_15", "com": "DetailhandelEnHoreca_16", "ind": "Bedrijfsterrein_19",
       "agri": "TotaalAgrarischTerrein_33", "green": "Glastuinbouw_34", "land": "TotaalLand_5"}
land = cbs("86211NED", "AlleRegioIndelingen", list(use.values()))
shapes = [shape(f["geometry"]).buffer(0) for f in buurten]
tree = STRtree(shapes)

out = []
for ring in rings:
    area, s, missing = unary_union(polygons[str(ring)]), defaultdict(float), 0
    for j in tree.query(area):
        code, share = buurten[j]["properties"]["buurtcode"], shapes[j].intersection(area).area / shapes[j].area
        if share < 0.02: continue                 # ignore slivers along the boundary
        p, l = people.get(code), land.get(code)
        if p and p["AantalInwoners_5"]:
            n = p["AantalInwoners_5"]*share
            s["pop"] += n
            for k, field in (("inc", "GemiddeldInkomenPerInwoner_72"), ("low40", "k_40PersonenMetLaagsteInkomen_73"),
                             ("woz", "GemiddeldeWOZWaardeVanWoningen_35")):
                if p[field] is not None: s["n_" + k] += n; s[k] += n*p[field]   # population-weighted means
        if l:
            for k, field in use.items():
                s[k] += (l[field] or 0)*share
        else: missing += 1
    built = s["res"] + s["com"] + s["ind"]
    out.append(dict(ring=ring, name=names[str(ring)], population=round(s["pop"]),
                    income_keur=round(s["inc"]/s["n_inc"], 2), low_income40_pct=round(s["low40"]/s["n_low40"], 1),
                    woz_keur=round(s["woz"]/s["n_woz"]), land_ha=round(s["land"]),
                    density_per_km2=round(s["pop"]/s["land"]*100), residential_ha=round(s["res"]), commercial_ha=round(s["com"]),
                    industrial_ha=round(s["ind"]), agricultural_ha=round(s["agri"]), greenhouse_ha=round(s["green"]),
                    share_res=round(s["res"]/built, 3), share_com=round(s["com"]/built, 3), share_ind=round(s["ind"]/built, 3),
                    share_agri_land=round(s["agri"]/s["land"], 3)))
    print(out[-1], "buurten without land use:", missing)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ring_data.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
