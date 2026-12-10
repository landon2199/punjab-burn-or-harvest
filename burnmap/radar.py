"""Sentinel-1 RTC (VV, VH) per field: does burning leave a radar signal that harvest alone does not?"""
import concurrent.futures as cf
import numpy as np, pandas as pd, pystac_client, planetary_computer as pc, odc.stac
from scipy import ndimage
from . import config as C
from .s2 import bbox_ll

def load():
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
    items = list(cat.search(collections=["sentinel-1-rtc"], bbox=bbox_ll(), datetime="2025-09-15/2025-12-10").items())
    with cf.ThreadPoolExecutor(8) as pool:
        ds = odc.stac.load(items, bands=["vv", "vh"], crs=C.CRS, resolution=10, x=(C.BBOX_UTM[0], C.BBOX_UTM[2]),
                           y=(C.BBOX_UTM[1], C.BBOX_UTM[3]), groupby="solar_day", pool=pool).compute()
    orbit = {str(i.datetime.date()): i.properties["sat:orbit_state"] for i in items}
    return ds, orbit

def field_table(ds, orbit, seg):
    lab = seg + 1; idx = np.arange(1, lab.max() + 1)
    rows = []
    for i, t in enumerate(pd.to_datetime(ds.time.values)):
        rec = {"seg": idx - 1, "date": t.normalize(), "orbit": orbit.get(str(t.date()), "?")}
        for b in ["vv", "vh"]:
            a = ds[b].values[i].astype("float32"); a[a <= 0] = np.nan
            m = ndimage.labeled_comprehension(a, lab, idx, lambda v: np.nanmean(v) if np.isfinite(v).any() else np.nan, float, np.nan)
            rec[b + "_db"] = 10 * np.log10(m)            # average in linear power, then convert to dB
        rows.append(pd.DataFrame(rec))
    return pd.concat(rows, ignore_index=True)

if __name__ == "__main__":
    ds, orbit = load()
    seg = np.load("results/segments.npy")
    t = field_table(ds, orbit, seg)
    t.to_parquet("results/s1_field_dates.parquet")
    print(t.groupby(["date", "orbit"]).size())
