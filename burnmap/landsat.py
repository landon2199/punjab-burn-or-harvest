"""Landsat 8/9 Collection 2 L2 on the same 10 m grid, as a second sensor for the char test (fills Sentinel-2 gaps)."""
import concurrent.futures as cf
import numpy as np, pandas as pd, pystac_client, planetary_computer as pc, odc.stac
from scipy import ndimage
from . import config as C
from .s2 import bbox_ll

def load():
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
    items = list(cat.search(collections=["landsat-c2-l2"], bbox=bbox_ll(), datetime="2025-10-10/2025-11-30",
                            query={"eo:cloud_cover": {"lt": 60}, "platform": {"in": ["landsat-8", "landsat-9"]}}).items())
    with cf.ThreadPoolExecutor(8) as pool:
        ds = odc.stac.load(items, bands=["red", "nir08", "swir16", "swir22", "qa_pixel"], crs=C.CRS, resolution=10,
                           x=(C.BBOX_UTM[0], C.BBOX_UTM[2]), y=(C.BBOX_UTM[1], C.BBOX_UTM[3]), groupby="solar_day",
                           pool=pool, resampling={"qa_pixel": "nearest", "*": "bilinear"}).compute()
    return ds

def field_table(ds, seg, min_clear=0.6):
    lab = seg + 1; idx = np.arange(1, lab.max() + 1); npx = ndimage.sum(np.ones_like(lab), lab, idx)
    rows = []
    for i, t in enumerate(pd.to_datetime(ds.time.values).normalize()):
        qa = ds.qa_pixel.values[i].astype(np.uint16)
        # QA_PIXEL bits: 1 dilated cloud, 3 cloud, 4 cloud shadow, 6 clear
        clear = ((qa >> 6) & 1).astype(bool) & ~((qa >> 1) & 1).astype(bool) & ~((qa >> 3) & 1).astype(bool) & ~((qa >> 4) & 1).astype(bool)
        if clear.mean() < 0.05:
            continue
        sr = {b: np.where(clear, ds[b].values[i] * 0.0000275 - 0.2, np.nan) for b in ["red", "nir08", "swir16", "swir22"]}
        frac = ndimage.sum(clear, lab, idx) / npx
        rec = {"seg": idx - 1, "date": t, "clear_frac": frac, "platform": str(ds.time.values[i])}
        for b, a in sr.items():
            rec[b] = ndimage.labeled_comprehension(a, lab, idx, lambda v: np.nanmedian(v) if np.isfinite(v).any() else np.nan, float, np.nan)
        d = pd.DataFrame(rec); rows.append(d[d.clear_frac >= min_clear])
    out = pd.concat(rows, ignore_index=True)
    out["NDVI"] = (out.nir08 - out.red) / (out.nir08 + out.red)
    out["NBR2"] = (out.swir16 - out.swir22) / (out.swir16 + out.swir22)
    return out

if __name__ == "__main__":
    ds = load()
    print(ds.time.values)
    seg = np.load("results/segments.npy")
    t = field_table(ds, seg)
    t.to_parquet("results/landsat_field_dates.parquet")
    print(t.groupby("date").size())
