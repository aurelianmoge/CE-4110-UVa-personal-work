"""Build loire_vals.csv: who lives behind the main Loire levees (vals of Orléans, Tours, Authion), like build_ring_data.py.

Sources (open data):
  - Flood maps of the EU Floods Directive, "TRI" of Orléans, Tours, Angers-Authion-Saumur (Géorisques, 2013):
    flood zone of the medium scenario (02Moy) and the protection works (levee lines, used for lengths)
  - INSEE Filosofi 2019, 200 m grid: population (ind) and sum of standards of living (ind_snv) per cell
A val = grid cells inside the 02Moy flood zone, in the val's communes, on the val's side of the Loire
(cut by the latitude of a Loire bridge for the communes that straddle the river: Orléans, Tours, Saumur).
The Cisse val is not covered by a TRI map: its income is the population-weighted mean over its communes (whole communes).
National reference: mean standard of living over the whole metropolitan grid, same data and year.
Needs shapely, pyshp, pyproj, py7zr (not in the project venv). Run: python build_loire_data.py [cache_folder]"""
import csv, glob, io, os, sys, urllib.request, zipfile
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

# --- vals: TRI, communes (INSEE codes), side of the Loire for straddling communes -------------------------
# side: commune -> ("S" or "N", lon, lat of a Loire bridge): keep the cells south / north of that latitude
vals = {
    "Orléans": dict(tri="45", communes="45173 45123 45300 45274 45286 45272 45298 45232 45234 45144 45241 45335 45226 45164 45311 45324 45282",
                    side={"45234": ("S", 1.9047, 47.8962)}),                            # Pont George V
    "Tours": dict(tri="37", communes="37261 37233 37195 37219 37273 37156",
                  side={"37261": ("S", 0.6876, 47.3973)}),                              # Pont Wilson
    "Authion": dict(tri="49", communes="37227 37031 37193 37058 37074 37228 37232 37120 49361 49374 49002 49041 49328 49304 49272 "
                                      "49261 49201 49307 49032 49117 49042 49004 49106 49194 49021 49147 49049 49378 49180 49224 "
                                      "49030 49311 49107 49353 49246 49261",   # old codes merged since 2012 simply match no cell
                    side={"49328": ("N", -0.0757, 47.2611),                             # Pont Cessart, Saumur
                          "49261": ("N", -0.2247, 47.3528),                             # Gennes-Val-de-Loire (Les Rosiers bridge)
                          "49246": ("N", -0.5244, 47.4246)}),                           # Les Ponts-de-Cé
}
# right bank between Blois and Tours; codes checked with geo.api.gouv.fr (2025 communes)
cisse_communes = "37281 37270 37171 37203 37163 37185 37131 37043 41167 41055"     # Vouvray ... Valloire-sur-Cisse (whole communes)
to93 = Transformer.from_crs(4326, 2154, always_xy=True)
from3035 = Transformer.from_crs(3035, 2154, always_xy=True)

def tri_layers(dep):
    z = fetch(f"TRI_{dep}.zip", f"https://files.georisques.fr/di/TRI_{dep}_SIG_DI.zip")
    out = os.path.join(cache, f"TRI_{dep}")
    if not os.path.exists(out): zipfile.ZipFile(z).extractall(out)
    find = lambda pat: glob.glob(os.path.join(out, "**", pat), recursive=True)[0]
    zone = shapefile.Reader(find("n_tri_*_inondable_s_*.shp"), encoding="latin1")
    moy = unary_union([shape(s.shape.__geo_interface__).buffer(0) for s in zone.shapeRecords() if s.record["scenario"] == "02Moy"])
    levees = shapefile.Reader(find("n_tri_*_ouv_protec_l_*.shp"), encoding="latin1")
    return moy, {s.record["nom"]: shape(s.shape.__geo_interface__) for s in levees.shapeRecords()}

# --- INSEE 200 m grid -----------------------------------------------------------------------------------
grid_csv = os.path.join(cache, "carreaux_200m_met.csv")
if not os.path.exists(grid_csv):
    import py7zr
    z = fetch("filosofi2019_200m.zip", "https://www.insee.fr/fr/statistiques/fichier/7655475/Filosofi2019_carreaux_200m_csv.zip")
    seven = zipfile.ZipFile(z).namelist()[0]; zipfile.ZipFile(z).extract(seven, cache)
    py7zr.SevenZipFile(os.path.join(cache, seven)).extract(cache, targets=["carreaux_200m_met.csv"])
wanted = {c for v in vals.values() for c in v["communes"].split()} | set(cisse_communes.split())
cells, nat_ind, nat_snv = [], 0.0, 0.0
with open(grid_csv) as f:
    for r in csv.DictReader(f):
        ind, snv = float(r["ind"]), float(r["ind_snv"])
        nat_ind += ind; nat_snv += snv
        if r["lcog_geo"] in wanted or r["lcog_geo"][:5] in wanted:
            i = r["idcar_200m"]; n, e = int(i[i.rindex("N") + 1:i.rindex("E")]), int(i[i.rindex("E") + 1:])   # CRS3035RES200mN...E...
            cells.append((r["lcog_geo"][:5], e + 100, n + 100, ind, snv))
national = nat_snv/nat_ind
code, e, n, ind, snv = (np.array(x) for x in zip(*cells))
x, y = from3035.transform(e.astype(float), n.astype(float))

rows = []
for name, v in vals.items():
    moy, levees = tri_layers(v["tri"])
    keep = np.isin(code, v["communes"].split()) & contains_xy(moy, x, y)
    for c, (s, lon, lat) in v["side"].items():
        _, yb = to93.transform(lon, lat)
        keep &= ~((code == c) & ((y < yb) if s == "N" else (y > yb)))
    rows.append(dict(val=name, population=round(ind[keep].sum()), income_keur=round(snv[keep].sum()/ind[keep].sum()/1000, 2),
                     income_ratio=round(snv[keep].sum()/ind[keep].sum()/national, 3), method="200 m cells in 02Moy flood zone",
                     levee_km_tri=round(sum(g.length for g in levees.values())/1000, 1)))
keep = np.isin(code, cisse_communes.split())
rows.append(dict(val="Cisse", population=round(ind[keep].sum()), income_keur=round(snv[keep].sum()/ind[keep].sum()/1000, 2),
                 income_ratio=round(snv[keep].sum()/ind[keep].sum()/national, 3), method="whole communes (no TRI map)", levee_km_tri=""))
with open(os.path.join(here, "loire_vals.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print("national mean standard of living 2019 (k€):", round(national/1000, 2))
for r in rows: print(r)
