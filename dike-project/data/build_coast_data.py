"""Build coast_sites.csv: who lives in the sea-flood zones of six French coastal sites (same method as build_loire_data.py).

Sources (open data):
  - Flood maps of the EU Floods Directive (Géorisques, 2013-2014), sea flooding (typ_inond 03), medium scenario 02Moy
    (100-300 yr, centennial level + 20 cm in the post-Xynthia doctrine): TRI La Rochelle-Ré (ROCH), Littoral charentais
    (CHAR), Baie de l'Aiguillon (AIGU), Dunkerque (DUNK; also 03Mcc = medium with climate change)
  - INSEE Filosofi 2019, 200 m grid: population (ind) and sum of standards of living (ind_snv) per cell
  - permanent and seasonal housing per commune: the TRI commune layer (hab_perm, tx_hab_sai)
A site = grid cells inside the 02Moy zone of its TRI, in its communes (islands split from the mainland by commune).
Needs shapely, pyshp, pyproj, py7zr. Run: python build_coast_data.py [cache_folder]"""
import csv, glob, os, sys, urllib.request, zipfile
import numpy as np
import shapefile
from pyproj import Transformer
from shapely import contains_xy
from shapely.geometry import shape
from shapely.ops import unary_union

cache = sys.argv[1] if len(sys.argv) > 1 else "cache"
os.makedirs(cache, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))

def fetch(name, url):
    path = os.path.join(cache, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=600) as r:
            open(path, "wb").write(r.read())
    return path

RE = "17286 17369 17297 17019 17161 17360 17051 17121 17318 17207"
OLERON = "17385 17140 17337 17485 17411 17093 17486 17323"
sites = {  # name: (department archive, TRI code, communes to keep or None = all, communes to drop)
    "Île de Ré": ("17", "roch", RE, ""),
    "La Rochelle": ("17", "roch", None, RE),
    "Île d'Oléron": ("17", "char", OLERON, ""),
    "Rochefort-Marennes-Royan": ("17", "char", None, OLERON),
    "Baie de l'Aiguillon": ("85", "aigu", None, ""),
    "Dunkerque": ("59", "dunk", None, ""),
}
from3035 = Transformer.from_crs(3035, 2154, always_xy=True)

def tri(dep, code):
    z = fetch(f"TRI_{dep}.zip", f"https://files.georisques.fr/di/TRI_{dep}_SIG_DI.zip")
    out = os.path.join(cache, f"TRI_{dep}")
    if not os.path.exists(out): zipfile.ZipFile(z).extractall(out)
    find = lambda pat: glob.glob(os.path.join(out, f"TRI_{code.upper()}_SIG_DI", pat))[0]
    zone = shapefile.Reader(find(f"n_tri_{code}_inondable_s_*.shp"), encoding="latin1")
    zones = {sc: unary_union([shape(s.shape.__geo_interface__).buffer(0) for s in zone.shapeRecords()
                              if s.record["scenario"] == sc and s.record["typ_inond"] == "03"]) for sc in ("02Moy", "03Mcc")}
    com = shapefile.Reader(find(f"n_tri_{code}_commune_s_*.shp"), encoding="latin1")
    communes = {r["code_insee"]: (r["nom_com"], r["hab_perm"], r["tx_hab_sai"]) for r in com.records() if r["code_insee"][:2].isdigit()}
    return zones, communes

layers = {(d, c): tri(d, c) for d, c, *_ in sites.values()}
members = {}
for name, (d, c, keep, drop) in sites.items():
    allc = set(layers[(d, c)][1])
    members[name] = (set(keep.split()) if keep else allc) - set(drop.split())

grid_csv = os.path.join(cache, "carreaux_200m_met.csv")
if not os.path.exists(grid_csv):
    import py7zr
    z = fetch("filosofi2019_200m.zip", "https://www.insee.fr/fr/statistiques/fichier/7655475/Filosofi2019_carreaux_200m_csv.zip")
    seven = zipfile.ZipFile(z).namelist()[0]; zipfile.ZipFile(z).extract(seven, cache)
    py7zr.SevenZipFile(os.path.join(cache, seven)).extract(cache, targets=["carreaux_200m_met.csv"])
wanted = set().union(*members.values())
cells, nat_ind, nat_snv = [], 0.0, 0.0
with open(grid_csv) as f:
    for r in csv.DictReader(f):
        ind, snv = float(r["ind"]), float(r["ind_snv"])
        nat_ind += ind; nat_snv += snv
        if r["lcog_geo"][:5] in wanted:
            i = r["idcar_200m"]; n, e = int(i[i.rindex("N") + 1:i.rindex("E")]), int(i[i.rindex("E") + 1:])
            cells.append((r["lcog_geo"][:5], e + 100, n + 100, ind, snv))
national = nat_snv/nat_ind
code, e, n, ind, snv = (np.array(x) for x in zip(*cells))
x, y = from3035.transform(e.astype(float), n.astype(float))

rows = []
for name, (d, c, *_) in sites.items():
    zones, communes = layers[(d, c)]
    inside = np.isin(code, list(members[name])) & contains_xy(zones["02Moy"], x, y)
    perm = sum(communes[k][1] for k in members[name] if k in communes)
    seasonal = sum(communes[k][1]*communes[k][2]/100 for k in members[name] if k in communes)   # tx_hab_sai: % of permanent
    row = dict(site=name, tri=c.upper(), communes=len(members[name]), population=round(ind[inside].sum()),
               income_keur=round(snv[inside].sum()/ind[inside].sum()/1000, 2),
               income_ratio=round(snv[inside].sum()/ind[inside].sum()/national, 3),
               flood_zone_km2=round(zones["02Moy"].area/1e6, 1) if name not in ("Île de Ré", "Île d'Oléron", "La Rochelle",
                                                                                  "Rochefort-Marennes-Royan") else "",
               seasonal_per_permanent=round(seasonal/perm, 2),
               communes_population=perm)   # whole communes (TRI commune layer, hab_perm): the tax base
    if not zones["03Mcc"].is_empty:
        cc = np.isin(code, list(members[name])) & contains_xy(zones["03Mcc"], x, y)
        row["population_with_climate_change"] = round(ind[cc].sum())
    rows.append(row)
keys = list(dict.fromkeys(k for r in rows for k in r))
with open(os.path.join(here, "coast_sites.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
print("national mean standard of living 2019 (k€):", round(national/1000, 2))
for r in rows: print(r)
