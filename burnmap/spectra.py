"""Median spectra of the surface states named in the memo, from per-field post-harvest observations (NDVI < 0.30)."""
import pandas as pd
from .classify import usable

def run():
    df = usable(pd.read_parquet("results/field_dates.parquet"))
    p = df[(df.NDVI < 0.30) & (df.date >= "2025-10-15") & (df.date <= "2025-11-25")].copy()
    groups = {
        "char (B11 < 0.14, 2-12 Nov)": p[(p.B11 < 0.14) & (p.date >= "2025-11-02") & (p.date <= "2025-11-12")],
        "dark early, wet soil? (B11 < 0.14, 15-25 Oct)": p[(p.B11 < 0.14) & (p.date <= "2025-10-25")],
        "tilled soil (B11 0.17-0.22, 6-19 Nov)": p[(p.B11.between(0.17, 0.22)) & (p.date >= "2025-11-06") & (p.date <= "2025-11-19")],
        "straw (B11 > 0.28, 2 Nov)": p[(p.B11 > 0.28) & (p.date == "2025-11-02")],
    }
    out = {}
    for k, g in groups.items():
        m = g[["B02", "B03", "B04", "B08", "B11", "B12"]].median()
        out[k] = {"n_obs": int(len(g)), **{b: round(float(v), 3) for b, v in m.items()}, "B12/B11": round(float(m.B12 / m.B11), 2)}
    return out

if __name__ == "__main__":
    import json; print(json.dumps(run(), indent=1))

def cohorts():
    """Values for the Figure 2 cohorts (burned: char first seen 2 Nov; harvested by 2 Nov, no char seen), plus the dNBR test."""
    df = usable(pd.read_parquet("results/field_dates.parquet"))
    cls = pd.read_csv("results/field_classes.csv", index_col=0, parse_dates=["harvest_date", "burn_date"])
    b = cls[(cls.cls == "burned") & (cls.burn_date == "2025-11-02")].index
    h = cls[(cls.cls == "harvested, not burned") & (cls.harvest_date <= "2025-11-02")].index
    out = {}
    for name, idx in [("burned_2nov", b), ("harvested", h)]:
        d = df[df.seg.isin(idx)]
        out[name] = {"n": int(len(idx)),
                     "B11_2nov": round(float(d[d.date == "2025-11-02"].B11.median()), 3),
                     "B11_12to19nov": round(float(d[(d.date >= "2025-11-12") & (d.date <= "2025-11-19")].B11.median()), 3),
                     "NBR_13oct": round(float(d[d.date == "2025-10-13"].NBR.median()), 3),
                     "NBR_7to19nov": round(float(d[(d.date >= "2025-11-07") & (d.date <= "2025-11-19")].NBR.median()), 3)}
    # dNBR = NBR(13 Oct, before harvest) - NBR(12 Nov); share of each class with dNBR >= 0.1 (a published burn threshold)
    pre = df[df.date == "2025-10-13"].set_index("seg").NBR; post = df[df.date == "2025-11-12"].set_index("seg").NBR
    dnbr = (pre - post).dropna()
    for name, k in [("burned", "burned"), ("harvested, not burned", "harvested, not burned")]:
        s = dnbr[dnbr.index.isin(cls[cls.cls == k].index)]
        out[f"dNBR>=0.1 share, {name}"] = round(float((s >= 0.1).mean()), 3)
    # darkest SWIR1 date per rice-like field within 15 Oct - 25 Nov, all dates (not only after harvest)
    w = df[(df.date >= "2025-10-15") & (df.date <= "2025-11-25") & df.seg.isin(cls[cls.rice_like].index)]
    dmin = w.loc[w.groupby("seg").B11.idxmin(), "date"].dt.strftime("%m-%d").value_counts()
    out["darkest_B11_date_top"] = dmin.head(3).to_dict()
    return out
