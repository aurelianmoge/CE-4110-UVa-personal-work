"""Builds neighbourhoods.csv: who lives in places that would flood without dikes, everywhere in both countries.

The same rule in the Netherlands and in France (a "bathtub" rule as in Lockwood et al. 2024, dikes ignored):
  exposed to the sea      ground lower than the 100-year sea level at the nearest point of the coast (within 100 km)
                          Netherlands: DeltaDTM v1.1 (Pronk et al. 2024), bare earth, 30 m; COAST-RP (Dullaart et al. 2021)
                          France: IGN heights and Cerema-Shom sea levels, see build_french_areas.py
  exposed to a river      under water in the 100-year river flood without protections
                          Copernicus / JRC river flood hazard maps for Europe v3, 90 m
  exposed share           share of the residents of the neighbourhood who live in an exposed place (sea or river)

Neighbourhoods:
  Netherlands   CBS "buurten" 2022: income per resident, house value, density; residents located on CBS 100 m cells
  France        INSEE Filosofi 2019: 200 m cells, grouped in squares of 1 km (about the size of a buurt); income = mean
                standard of living. No house values. Mainland only.
Kept: neighbourhoods with at least 100 residents and a known income.
Incomes are not defined the same way in the two countries: compare each place with the mean of its own municipality or
country, never the two countries directly.

Needs rasterio, geopandas, pyogrio, h5py, py7zr, scipy. About 3 GB of downloads (links below), kept in a cache folder:
  python data/build/build_neighbourhoods.py CACHE_FOLDER"""
import glob, json, os, sys, zipfile
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import h5py
from pyproj import Transformer
from scipy.spatial import cKDTree

# file name in the cache : where it comes from
LINKS = {
  "coastrp.nc": "https://data.4tu.nl/datasets/4e291b8f-a37e-4378-8ca6-954a44fdc8fb (COAST-RP.nc)",
  "deltadtm.zip": "https://data.4tu.nl/datasets/1da2e70f-6c4d-4b03-86bd-b53e789cc629 (Europe.zip)",
  "river100.tif": "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/CEMS-EFAS/flood_hazard/Europe_RP100_filled_depth.tif",
  "vk100.zip": "https://download.cbs.nl/vierkant/100/2024-cbs_vk100_2022_v2.zip",
  "buurt.zip": "https://geodata.cbs.nl/files/Wijkenbuurtkaart/WijkBuurtkaart_2022_v3.zip",
  "cbs.json": "https://opendata.cbs.nl/ODataFeed/odata/85318NED/TypedDataSet (several pages: follow odata.nextLink; saved as {value: [all rows]})",
  "insee.zip": "https://www.insee.fr/fr/statistiques/fichier/7655475/Filosofi2019_carreaux_200m_csv.zip",
}
here = os.path.dirname(os.path.abspath(__file__))
cache = sys.argv[1]
for name, link in LINKS.items():
  if not os.path.exists(os.path.join(cache, name)): sys.exit(f"Missing {name}: download it from {link}")


######################## Flood exposure of a point ########################

def coast():
  """100-year sea level (m) at the coastal points of COAST-RP around the two countries."""
  with h5py.File(os.path.join(cache, "coastrp.nc")) as f:
    lon, lat = f["station_x_coordinate"][:], f["station_y_coordinate"][:]
    level = f["storm_tide_rp_0100"][:]
  keep = (lon > -7) & (lon < 12) & (lat > 41) & (lat < 56) & np.isfinite(level) & (level > 0) & (level < 20)
  x, y = Transformer.from_crs(4326, 3035, always_xy=True).transform(lon[keep], lat[keep])
  return cKDTree(np.column_stack([x, y])), level[keep]

def ground(lon, lat):
  """Ground elevation (m) in DeltaDTM; inf where there is no data (higher than the lowlands it covers)."""
  z = np.full(len(lon), np.inf)
  archive = os.path.join(cache, "deltadtm.zip")
  for tile in [n for n in zipfile.ZipFile(archive).namelist() if n.lower().endswith(".tif")]:
    with rasterio.open(f"/vsizip/{archive}/{tile}") as r:
      b = r.bounds
      i = np.nonzero((lon >= b.left) & (lon < b.right) & (lat > b.bottom) & (lat <= b.top))[0]
      if len(i) == 0: continue
      band = r.read(1)
      t = r.transform
      row, col = ((lat[i] - t.f)/t.e).astype(int), ((lon[i] - t.c)/t.a).astype(int)
      v = band[np.clip(row, 0, r.height - 1), np.clip(col, 0, r.width - 1)].astype(float)
      z[i] = np.where((v == r.nodata) | ~np.isfinite(v) | (np.abs(v) > 1000), np.inf, v)
  return z

def river_depth(lon, lat):
  with rasterio.open(os.path.join(cache, "river100.tif")) as r:
    window = rasterio.windows.from_bounds(lon.min() - .1, lat.min() - .1, lon.max() + .1, lat.max() + .1, r.transform)
    window = window.round_offsets().round_lengths()
    band, t = r.read(1, window=window), r.window_transform(window)
    row, col = ((lat - t.f)/t.e).astype(int), ((lon - t.c)/t.a).astype(int)
    v = band[np.clip(row, 0, band.shape[0] - 1), np.clip(col, 0, band.shape[1] - 1)].astype(float)
    return np.where((v == r.nodata) | ~np.isfinite(v), 0, np.maximum(v, 0))

TREE, LEVEL = coast()
def exposure(x, y, crs):
  """(exposed to the sea, exposed to a river) for points in a projected coordinate system."""
  lon, lat = Transformer.from_crs(crs, 4326, always_xy=True).transform(x, y)
  X, Y = Transformer.from_crs(crs, 3035, always_xy=True).transform(x, y)
  distance, nearest = TREE.query(np.column_stack([X, Y]))
  z = ground(lon, lat)
  print("  points with a ground elevation in the lowland map: %.0f%%" % (100*np.isfinite(z).mean()))
  sea = (distance < 100e3) & (z < LEVEL[nearest])
  return sea, river_depth(lon, lat) > 0


######################## Netherlands ########################
cells = gpd.read_file(f"/vsizip/{cache}/vk100.zip/cbs_vk100_2022_v2.gpkg", columns=["aantal_inwoners"], engine="pyogrio")
cells = cells[cells["aantal_inwoners"] > 0]
centre = cells.geometry.centroid
x, y, people = centre.x.values, centre.y.values, cells["aantal_inwoners"].values.astype(float)
sea, river = exposure(x, y, cells.crs.to_epsg() or 28992)
shape = [n for n in zipfile.ZipFile(os.path.join(cache, "buurt.zip")).namelist() if n.lower().endswith(".gpkg")][0]
import pyogrio
layer = [l for l in pyogrio.list_layers(f"/vsizip/{cache}/buurt.zip/{shape}")[:, 0] if "buurt" in l.lower()][0]
areas = gpd.read_file(f"/vsizip/{cache}/buurt.zip/{shape}", layer=layer, engine="pyogrio")
code = [c for c in areas.columns if c.lower() in ("buurtcode", "bu_code")][0]
points = gpd.GeoDataFrame(dict(people=people, sea=sea*people, river=river*people, exposed=(sea | river)*people),
                          geometry=gpd.points_from_xy(x, y), crs=cells.crs)
joined = gpd.sjoin(points, areas[[code, "geometry"]].to_crs(cells.crs), predicate="within")
b = joined.groupby(code)[["people", "sea", "river", "exposed"]].sum()
info = pd.DataFrame(json.load(open(os.path.join(cache, "cbs.json")))["value"])
info["code"] = info["WijkenEnBuurten"].str.strip()
info = info[info["code"].str.startswith("BU")].set_index("code")
nl = info.join(b, how="inner")
nl = pd.DataFrame(dict(country="NL", municipality=nl.index.str[2:6], residents=nl["AantalInwoners_5"],
                       income=nl["GemiddeldInkomenPerInwoner_72"], density=nl["Bevolkingsdichtheid_33"],
                       house_value=nl["GemiddeldeWOZWaardeVanWoningen_35"], sea=nl["sea"]/nl["people"],
                       river=nl["river"]/nl["people"], exposed=nl["exposed"]/nl["people"]))
centre = areas.drop_duplicates(code).set_index(code).geometry.centroid.to_crs(4326).reindex(nl.index)
nl["lon"], nl["lat"] = centre.x, centre.y                          # only for the maps

######################## France ########################
table = os.path.join(cache, "carreaux_200m_met.csv")
if not os.path.exists(table):
  import py7zr
  z = zipfile.ZipFile(os.path.join(cache, "insee.zip")); seven = z.namelist()[0]; z.extract(seven, cache)
  with py7zr.SevenZipFile(os.path.join(cache, seven)) as s: s.extract(cache, targets=["carreaux_200m_met.csv"])
  os.remove(os.path.join(cache, seven))
fr = pd.read_csv(table, usecols=["idcar_200m", "lcog_geo", "ind", "ind_snv"], dtype={"lcog_geo": str})
grid = fr["idcar_200m"].str.extract(r"N(\d+)E(\d+)").astype(float)
n, e = grid[0].values, grid[1].values                              # south-west corner, EPSG 3035
hits = {k: np.zeros(len(fr)) for k in ("sea", "river", "exposed")}
offsets = [(50, 50), (50, 150), (150, 50), (150, 150)]             # 4 points per 200 m cell = 100 m apart, as in NL
for dx, dy in offsets:
  s, r = exposure(e + dx, n + dy, 3035)
  for k, v in zip(hits, (s, r, s | r)): hits[k] += v/len(offsets)
# sea: the more precise French heights and sea levels of build_french_areas.py (run it first)
best = np.load(os.path.join(cache, "french_cells.npz"))
best = pd.Series(best["share"], index=pd.MultiIndex.from_arrays([best["n"], best["e"]]))
hits["sea"] = best.reindex(pd.MultiIndex.from_arrays([n, e])).fillna(0).values
hits["exposed"] = np.maximum(hits["sea"], hits["river"])
fr = fr.assign(square=[f"{int(a//1000)}_{int(b//1000)}" for a, b in zip(n, e)], municipality=fr["lcog_geo"].str[:5],
               **{k: v*fr["ind"] for k, v in hits.items()})
g = fr.groupby("square").agg(municipality=("municipality", lambda s: s.mode().iloc[0]), residents=("ind", "sum"),
                             income=("ind_snv", "sum"), sea=("sea", "sum"), river=("river", "sum"), exposed=("exposed", "sum"))
for k in ("income", "sea", "river", "exposed"): g[k] = g[k]/g["residents"]
g = g.assign(country="FR", income=g["income"]/1000, density=g["residents"], house_value=np.nan)    # residents per km2
north, east = np.array([[int(v) for v in k.split("_")] for k in g.index]).T
g["lon"], g["lat"] = Transformer.from_crs(3035, 4326, always_xy=True).transform(1000*east + 500, 1000*north + 500)

out = pd.concat([nl, g[nl.columns]])
out = out[(out["residents"] >= 100) & out["income"].notna()].round(3)
out = out[~((out["country"] == "FR") & out["municipality"].str[:2].isin(["2A", "2B"]))]      # without Corsica
out.to_csv(os.path.join(here, "..", "neighbourhoods.csv.gz"), index=False)
for c, s in out.groupby("country"):
  w = s["residents"]
  print(c, len(s), "neighbourhoods,", round(w.sum()/1e6, 1), "M residents; exposed: sea %.1f%%, river %.1f%%, either %.1f%%" %
        tuple(100*np.average(s[k], weights=w) for k in ("sea", "river", "exposed")))
