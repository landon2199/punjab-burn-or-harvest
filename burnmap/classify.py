"""Field classes: burned / harvested, not burned / not rice or unclear.

Rules (field = segment median, clear dates only):
  rice-like      : median NDVI 10 Sep - 5 Oct >= 0.65 (paddy at full canopy) and NDVI < 0.30 at some date 10 Oct - 30 Nov.
  harvest date   : first date on or after 1 Oct with NDVI < 0.35.
  char seen      : on a date >= harvest date, within 15 Oct - 25 Nov:
                   NDVI < 0.30 and SWIR1 (B11) < DARK and NBR2 = (B11 - B12)/(B11 + B12) < FLAT.
                   Char is black and spectrally flat across both SWIR bands; wet soil is dark but water absorbs more
                   at 2.2 um (B12) than at 1.6 um (B11), so its NBR2 is high; straw is bright.
  burned         : rice-like and char seen on at least one date.
  harvested, not burned : rice-like, harvested by 25 Nov, char never seen, and at least MIN_OBS clear post-harvest dates.
  not rice / unclear    : everything else (not rice-like, harvested after 25 Nov, or too few clear post-harvest looks).
"""
import numpy as np, pandas as pd

DARK, FLAT, MIN_OBS = 0.15, 0.05, 4
WIN = ("2025-10-15", "2025-11-25")

MIN_DATE_COVER = 0.5   # drop dates where fewer than half the fields are clear (partial scenes with unflagged cloud edges)

def usable(df):
    n = df.seg.nunique()
    keep = df.groupby("date").seg.nunique() >= MIN_DATE_COVER * n
    return df[df.date.isin(keep[keep].index)]

def classify(df, dark=DARK, flat=FLAT, min_obs=MIN_OBS, win=WIN):
    df = usable(df).copy()
    df["NBR2"] = (df.B11 - df.B12) / (df.B11 + df.B12)
    peak = df[(df.date >= "2025-09-10") & (df.date <= "2025-10-05")].groupby("seg").NDVI.median()
    late = df[(df.date >= "2025-10-10") & (df.date <= "2025-11-30")]
    minnd = late.groupby("seg").NDVI.min()
    segs = pd.Index(sorted(df.seg.unique()), name="seg")
    out = pd.DataFrame(index=segs)
    out["peak_ndvi"] = peak.reindex(segs)
    out["min_ndvi"] = minnd.reindex(segs)
    out["rice_like"] = (out.peak_ndvi >= 0.65) & (out.min_ndvi < 0.30)
    h = df[(df.date >= "2025-10-01") & (df.NDVI < 0.35)].groupby("seg").date.min()
    out["harvest_date"] = h.reindex(segs)
    d = df.merge(out[["harvest_date"]], left_on="seg", right_index=True)
    post = d[(d.date >= d.harvest_date) & (d.date >= win[0]) & (d.date <= win[1])]
    out["n_post"] = post.groupby("seg").size().reindex(segs).fillna(0).astype(int)
    char = post[(post.NDVI < 0.30) & (post.B11 < dark) & (post.NBR2 < flat)]
    out["burn_date"] = char.groupby("seg").date.min().reindex(segs)
    out["n_char"] = char.groupby("seg").size().reindex(segs).fillna(0).astype(int)
    out["min_b11_post"] = post.groupby("seg").B11.min().reindex(segs)
    cls = np.full(len(out), "not rice / unclear", dtype=object)
    rice = out.rice_like.values
    burned = rice & (out.n_char.values > 0)
    harv = rice & ~burned & (out.harvest_date.values <= np.datetime64(win[1])) & (out.n_post.values >= min_obs)
    cls[burned] = "burned"; cls[harv] = "harvested, not burned"
    out["cls"] = cls
    return out

if __name__ == "__main__":
    df = pd.read_parquet("results/field_dates.parquet")
    out = classify(df)
    npx = df.groupby("seg").npx.first()
    out["area_ha"] = npx.reindex(out.index) / 100
    out.to_csv("results/field_classes.csv")
    s = out.groupby("cls").agg(fields=("cls", "size"), area_ha=("area_ha", "sum"))
    s["area_pct"] = (100 * s.area_ha / s.area_ha.sum()).round(1)
    print(s)
    b = out[out.cls == "burned"]
    print("burn date (first char seen):"); print(b.burn_date.dt.strftime("%m-%d").value_counts().sort_index().to_string())
    print("harvest dates (rice):"); print(out[out.rice_like].harvest_date.dt.strftime("%m-%d").value_counts().sort_index().to_string())
    for dk in [0.13, 0.14, 0.15, 0.16, 0.17]:
        for fl in [0.03, 0.05, 0.08]:
            o = classify(df, dark=dk, flat=fl)
            a = (o.cls == "burned").sum() / o.rice_like.sum()
            print(f"sensitivity dark<{dk} flat<{fl}: burned share of rice fields {a:.3f}")
