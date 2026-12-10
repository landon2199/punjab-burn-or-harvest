"""Per-segment, per-date medians of each band (only when at least 60 % of the segment is clear that date)."""
import numpy as np, pandas as pd
from scipy import ndimage

BANDS = ["B02", "B03", "B04", "B08", "B11", "B12"]

def compute(f, seg, min_clear=0.6):
    t = pd.to_datetime(f["times"])
    lab = seg + 1
    idx = np.arange(1, lab.max() + 1)
    npx = ndimage.sum(np.ones_like(lab), lab, idx)
    rows = []
    for i, d in enumerate(t):
        clear = f["clear"][i]
        if clear.mean() < 0.05:
            continue
        frac = ndimage.sum(clear, lab, idx) / npx
        rec = {"seg": idx - 1, "date": d, "clear_frac": frac}
        for b in BANDS:
            a = np.where(clear, f[b][i], np.nan)
            med = ndimage.labeled_comprehension(a, lab, idx, lambda v: np.nanmedian(v) if np.isfinite(v).any() else np.nan, float, np.nan)
            rec[b] = med
        df = pd.DataFrame(rec)
        rows.append(df[df.clear_frac >= min_clear])
    out = pd.concat(rows, ignore_index=True)
    out["NDVI"] = (out.B08 - out.B04) / (out.B08 + out.B04)
    out["NBR"] = (out.B08 - out.B12) / (out.B08 + out.B12)
    out["npx"] = npx[out.seg.values]
    return out

if __name__ == "__main__":
    f = np.load("results/features.npz"); seg = np.load("results/segments.npy")
    df = compute(f, seg)
    df.to_parquet("results/field_dates.parquet")
    print(df.shape, df.date.nunique(), "dates;", df.seg.nunique(), "segments")
