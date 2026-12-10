"""Second-sensor check: same char rule on Landsat 8/9 field medians; compare with the Sentinel-2 classes."""
import numpy as np, pandas as pd
from .classify import DARK, FLAT

def run(dark=DARK, flat=FLAT):
    L = pd.read_parquet("results/landsat_field_dates.parquet")
    cls = pd.read_csv("results/field_classes.csv", index_col=0, parse_dates=["harvest_date", "burn_date"])
    L = L.merge(cls[["cls", "harvest_date", "burn_date", "rice_like"]], left_on="seg", right_index=True)
    L = L[L.rice_like & (L.date >= L.harvest_date)]
    L["char"] = (L.NDVI < 0.30) & (L.swir16 < dark) & (L.NBR2 < flat)
    res = {}
    # same-day agreement (Landsat 8 and Sentinel-2 both on 4 Nov)
    s2 = pd.read_parquet("results/field_dates.parquet")
    s2 = s2[s2.date == "2025-11-04"].copy(); s2["NBR2"] = (s2.B11 - s2.B12) / (s2.B11 + s2.B12)
    s2["char_s2"] = (s2.NDVI < 0.30) & (s2.B11 < dark) & (s2.NBR2 < flat)
    same = L[L.date == "2025-11-04"].merge(s2[["seg", "char_s2"]], on="seg")
    ct = pd.crosstab(same.char, same.char_s2, rownames=["Landsat 4 Nov char"], colnames=["S2 4 Nov char"])
    res["same_day_4nov"] = ct
    # fields that Landsat sees as char on a date with no Sentinel-2 view, split by S2 class
    for d in ["2025-10-27", "2025-11-05", "2025-11-13"]:
        x = L[L.date == d]
        res[d] = x.groupby("cls").char.agg(["sum", "size"])
    anyL = L.groupby("seg").char.any()
    tab = pd.crosstab(cls.loc[anyL.index, "cls"], anyL, rownames=["S2 class"], colnames=["Landsat char on any date"])
    res["any_date"] = tab
    return res, anyL

if __name__ == "__main__":
    res, anyL = run()
    for k, v in res.items():
        print("==", k); print(v)
    anyL.to_csv("results/landsat_char_any.csv")
