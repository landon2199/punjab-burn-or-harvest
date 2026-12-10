"""Land-cover check of the rice mask: how the phenology-based rice-like fields sit on two public 10 m land-cover maps.

ESA WorldCover 2021 (v200) and Esri / Impact Observatory annual land cover 2023 (io-lulc-annual-v02), both from
Microsoft Planetary Computer, put on the block's 10 m grid (nearest neighbour). Each segment gets the majority class.
"""
import json
import numpy as np, pandas as pd, pystac_client, planetary_computer as pc, odc.stac
from . import config as C
from .s2 import bbox_ll

WC = {10: "tree", 20: "shrub", 30: "grass", 40: "cropland", 50: "built-up", 60: "bare", 80: "water", 90: "wetland"}
IO = {1: "water", 2: "trees", 4: "flooded veg", 5: "crops", 7: "built area", 8: "bare", 11: "rangeland"}

def load(collection, asset, year):
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
    items = list(cat.search(collections=[collection], bbox=bbox_ll(), datetime=f"{year}-01-01/{year}-12-31").items())
    items = [i for i in items if str(year) in i.id] or items   # the search window also returns the neighbouring year
    ds = odc.stac.load(items, bands=[asset], crs=C.CRS, resolution=10, x=(C.BBOX_UTM[0], C.BBOX_UTM[2]),
                       y=(C.BBOX_UTM[1], C.BBOX_UTM[3]), resampling="nearest").compute()
    a = ds[asset].values
    return (a.max(axis=0) if a.ndim == 3 else a), [i.id for i in items]

def seg_majority(lc, seg):
    df = pd.DataFrame({"seg": seg.ravel(), "lc": lc.ravel()})
    return df.groupby("seg").lc.agg(lambda s: s.value_counts().idxmax())

def run():
    seg = np.load("results/segments.npy")
    cls = pd.read_csv("results/field_classes.csv", index_col=0)
    area = cls.area_ha
    out = {}
    for name, coll, asset, year, names in [("esa_worldcover_2021", "esa-worldcover", "map", 2021, WC),
                                           ("esri_io_lulc_2023", "io-lulc-annual-v02", "data", 2023, IO)]:
        lc, ids = load(coll, asset, year)
        assert lc.shape == seg.shape, (lc.shape, seg.shape)
        crop_code = 40 if names is WC else 5
        maj = seg_majority(lc, seg).map(names).reindex(cls.index)
        cls[name] = maj
        px = pd.Series(lc.ravel()).map(names).value_counts(normalize=True).round(4)
        rice_area = area[cls.rice_like].sum()
        rice_on_crop = area[cls.rice_like & (maj == names[crop_code])].sum()
        crop_area = area[maj == names[crop_code]].sum()
        tab = (cls.groupby(["cls", name]).area_ha.sum().unstack(fill_value=0).round(1))
        out[name] = {"items": ids, "block_pixel_share": px.to_dict(),
                     "rice_like_area_on_cropland_pct": round(100 * rice_on_crop / rice_area, 1),
                     "cropland_segments_area_ha": round(crop_area, 1),
                     "cropland_area_that_is_rice_like_pct": round(100 * rice_on_crop / crop_area, 1),
                     "area_ha_by_class_and_landcover": tab.to_dict(orient="index")}
    cls[["esa_worldcover_2021", "esri_io_lulc_2023"]].to_csv("results/landcover_segments.csv")
    json.dump(out, open("results/landcover.json", "w"), indent=1)
    return out

if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
