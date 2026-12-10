"""Load every Sentinel-2 L2A scene over the block from Microsoft Planetary Computer."""
import sys, concurrent.futures as cf
import numpy as np, pystac_client, planetary_computer as pc, odc.stac, xarray as xr
from pyproj import Transformer
from . import config as C

def bbox_ll():
    t = Transformer.from_crs(C.CRS, "EPSG:4326", always_xy=True)
    x0, y0, x1, y1 = C.BBOX_UTM
    xs, ys = t.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
    return [min(xs), min(ys), max(xs), max(ys)]

def load(max_cloud=80, out="data/s2_block.zarr"):
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
    items = list(cat.search(collections=["sentinel-2-l2a"], bbox=bbox_ll(), datetime="/".join(C.SEASON),
                            query={"eo:cloud_cover": {"lt": max_cloud}}).items())
    print(len(items), "items", flush=True)
    with cf.ThreadPoolExecutor(8) as pool:
        ds = odc.stac.load(items, bands=C.S2_BANDS, crs=C.CRS, resolution=10, x=(C.BBOX_UTM[0], C.BBOX_UTM[2]),
                           y=(C.BBOX_UTM[1], C.BBOX_UTM[3]), groupby="solar_day", chunks={}, pool=pool,
                           resampling={"SCL": "nearest", "*": "bilinear"})
        ds = ds.compute()
    ds.attrs["n_items"] = len(items)
    ds.drop_vars("spatial_ref", errors="ignore").to_zarr(out, mode="w")
    print(ds, flush=True)
    return ds

if __name__ == "__main__":
    load()
