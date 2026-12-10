"""Pick the study block: slide a 10 x 10 km window across Sangrur district in 5 km steps (windows fully inside the
district only), count VIIRS fire points in each (15 Sep - 15 Dec 2025), and add the cropland and built-up share of each
window from the Esri / Impact Observatory 2023 land-cover map (classes 5 = crops, 7 = built area).
Needs data/sangrur_osm.geojson (district outline from OpenStreetMap) and the FIRMS files (see burnmap/firms.py).
Writes results/block_candidates.csv."""
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import box
from . import firms


def candidates(step=5000, size=10000):
    d = gpd.read_file("data/sangrur_osm.geojson").to_crs(32643)
    dist = d.geometry.iloc[0]
    fp = firms.load((75.5, 29.7, 76.25, 30.6), "2025-09-15", "2025-12-15").to_crs(32643)
    inside = fp[fp.within(dist)]
    x0, y0, x1, y1 = d.total_bounds
    rows = []
    for x in np.arange(x0, x1, step):
        for y in np.arange(y0, y1, step):
            b = box(x, y, x + size, y + size)
            if dist.contains(b):
                rows.append((x, y, int(inside.within(b).sum())))
    return pd.DataFrame(rows, columns=["x", "y", "fires"])


def add_landcover(c, size=10000):
    import pystac_client, planetary_computer as pc, odc.stac
    cells = gpd.GeoDataFrame(c, geometry=[box(x, y, x + size, y + size) for x, y in zip(c.x, c.y)], crs=32643)
    bb = list(cells.to_crs(4326).total_bounds)
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
    items = [i for i in cat.search(collections=["io-lulc-annual-v02"], bbox=bb).items() if i.properties["start_datetime"].startswith("2023")]
    lc = odc.stac.load(items, bands=["data"], crs="EPSG:32643", resolution=50, bbox=bb).data.isel(time=0)
    share = []
    for _, r in cells.iterrows():
        sub = lc.sel(x=slice(r.x, r.x + size), y=slice(r.y + size, r.y)).values
        share.append(((sub == 5).mean(), (sub == 7).mean()))
    cells["crop"], cells["built"] = zip(*share)
    g = cells.geometry.centroid.to_crs(4326); cells["cx"] = g.x; cells["cy"] = g.y
    return pd.DataFrame(cells.drop(columns="geometry"))


if __name__ == "__main__":
    c = add_landcover(candidates())
    c.to_csv("results/block_candidates.csv", index=False)
    print(c.sort_values("fires", ascending=False).head(5).round(3).to_string(index=False))
