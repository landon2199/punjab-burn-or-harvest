"""Burn markers learned from the per-field time series.

1. Harvest-aligned curves: every rice field put on "days since its own harvest", so fields harvested weeks apart line
   up. Per index and per 5-day bin: median and quartiles for burned vs harvested, and AUC (how often a random burned
   field sits on the burned side of a random harvested one; 0.5 = no separation, 1.0 = perfect).
   CAUTION: the classes come from the char rule (NDVI, SWIR1 = B11, NBR2), so those three separate partly by
   construction. Indices not in the rule (NBR, BAI, NIR/SWIR1, B12, visible brightness) are the fairer test; the
   blind labels (from_labels) are the real one.
2. How long char stays visible: for each burned field, first and last char look and the next non-char look.
3. Unsupervised check (no thresholds): Gaussian mixture on each rice field's darkest post-harvest spectrum (6 bands);
   which groups appear on their own, and does one look like char?
4. from_labels(): once Landon's blind labels exist, AUC per index and the best SWIR1 line on labelled fields.
"""
import json
import numpy as np, pandas as pd
from scipy.stats import rankdata
from sklearn.mixture import GaussianMixture
from .classify import usable, DARK, FLAT, WIN

BANDS = ["B02", "B03", "B04", "B08", "B11", "B12"]
WL = [0.49, 0.56, 0.665, 0.842, 1.61, 2.19]
IDX = {  # name: (column, in the char rule?)
    "SWIR1 (B11)": ("B11", True), "NBR2 (B11-B12)/(B11+B12)": ("NBR2", True), "NDVI": ("NDVI", True),
    "NBR (B08-B12)/(B08+B12)": ("NBR", False), "BAI 1/((0.1-red)^2+(0.06-NIR)^2)": ("BAI", False),
    "NIR/SWIR1": ("NIR_SWIR1", False), "SWIR2 (B12)": ("B12", False), "visible mean (B02-B04)": ("VIS", False)}

def add_indices(df):
    df = df.copy()
    df["NBR2"] = (df.B11 - df.B12) / (df.B11 + df.B12)
    df["BAI"] = 1 / ((0.1 - df.B04) ** 2 + (0.06 - df.B08) ** 2)
    df["NIR_SWIR1"] = df.B08 / df.B11
    df["VIS"] = df[["B02", "B03", "B04"]].mean(axis=1)
    return df

def auc(pos, neg):
    """P(random pos > random neg), ties half. >0.5: burned higher; <0.5: burned lower."""
    pos, neg = np.asarray(pos), np.asarray(neg)
    if len(pos) < 10 or len(neg) < 10:
        return np.nan
    r = rankdata(np.r_[pos, neg])
    return (r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))

def load():
    df = add_indices(usable(pd.read_parquet("results/field_dates.parquet")))
    cls = pd.read_csv("results/field_classes.csv", index_col=0, parse_dates=["harvest_date", "burn_date"])
    return df, cls

def harvest_aligned(df, cls, edges=(-30, -20, -10, 0, 5, 10, 15, 20, 25, 30, 40, 50)):
    keep = cls[cls.cls.isin(["burned", "harvested, not burned"])]
    d = df.merge(keep[["cls", "harvest_date"]], left_on="seg", right_index=True)
    d["dsh"] = (d.date - d.harvest_date).dt.days
    d["bin"] = pd.cut(d.dsh, edges, right=False)
    rows = []
    for name, (col, in_rule) in IDX.items():
        for b, g in d.groupby("bin", observed=True):
            p, n = g.loc[g.cls == "burned", col], g.loc[g.cls != "burned", col]
            a = auc(p, n)
            rows.append({"index": name, "in_rule": in_rule, "bin_start": b.left, "bin_end": b.right,
                         "n_burned_looks": len(p), "n_harvested_looks": len(n),
                         "burned_q25": p.quantile(.25), "burned_med": p.median(), "burned_q75": p.quantile(.75),
                         "harv_q25": n.quantile(.25), "harv_med": n.median(), "harv_q75": n.quantile(.75),
                         "auc": a, "separation": abs(a - 0.5) * 2 if np.isfinite(a) else np.nan})
    return pd.DataFrame(rows)

def char_duration(df, cls, dark=DARK, flat=FLAT):
    """Days between first and last char look of each burned field (lower bound on how long char lasts), and days to the
    next clear non-char look (upper bound)."""
    b = cls[cls.cls == "burned"]
    d = df[df.seg.isin(b.index) & (df.date >= WIN[0]) & (df.date <= "2025-12-10")].copy()
    d["char"] = (d.NDVI < 0.30) & (d.B11 < dark) & (d.NBR2 < flat)
    out = []
    for s, g in d.sort_values("date").groupby("seg"):
        c = g[g.char]
        if c.empty:
            continue
        first, last = c.date.min(), c.date.max()
        after = g[(g.date > last) & ~g.char]
        nxt = after.date.min() if len(after) else pd.NaT
        prev = g[(g.date < first)].date.max()
        out.append({"seg": s, "first_char": first, "last_char": last, "n_char_looks": len(c),
                    "lower_days": (last - first).days, "upper_days": (nxt - first).days if pd.notna(nxt) else np.nan,
                    "gap_before_first_char_days": (first - prev).days if pd.notna(prev) else np.nan})
    return pd.DataFrame(out)

def darkest_look(df, cls):
    """Each rice field's darkest (lowest SWIR1) clear look after harvest, inside the burn window, with NDVI < 0.30."""
    rice = cls[cls.rice_like]
    d = df.merge(rice[["harvest_date", "cls", "area_ha"]], left_on="seg", right_index=True)
    d = d[(d.date >= d.harvest_date) & (d.date >= WIN[0]) & (d.date <= WIN[1]) & (d.NDVI < 0.30)]
    return d.loc[d.groupby("seg").B11.idxmin()].set_index("seg")

def mixture(dl, kmax=6, seed=0):
    X = dl[BANDS].values
    mu, sd = X.mean(0), X.std(0); Z = (X - mu) / sd
    fits = {k: GaussianMixture(k, covariance_type="full", n_init=5, random_state=seed).fit(Z) for k in range(2, kmax + 1)}
    bic = {k: m.bic(Z) for k, m in fits.items()}
    k = min(bic, key=bic.get); m = fits[k]
    lab = m.predict(Z); dl = dl.assign(comp=lab)
    comps = []
    for c in range(k):
        g = dl[dl.comp == c]
        spec = g[BANDS].median()
        comps.append({"comp": c, "n_fields": len(g), "area_ha": round(g.area_ha.sum(), 1),
                      "median_spectrum": spec.round(3).to_dict(), "B12_over_B11": round(spec.B12 / spec.B11, 2),
                      "share_rule_burned": round((g.cls == "burned").mean(), 3),
                      "rule_class_counts": g.cls.value_counts().to_dict(),
                      "median_date": str(g.date.median().date())})
    comps.sort(key=lambda c: c["median_spectrum"]["B11"])
    return {"k_by_bic": k, "bic": {str(kk): round(v) for kk, v in bic.items()}, "components_dark_to_bright": comps}, dl

def lasting_marker(df, cls, days=(15, 40)):
    """Char lasts one look, but burned fields stay low in NIR (no straw left) for weeks. Per field: median of each index
    15-40 days after its harvest. Independent check: fields Sentinel-2 called harvested but Landsat saw as char
    (cross_sensor.py, results/landsat_char_any.csv) should look like burned fields if the marker is real."""
    d = df.merge(cls[["cls", "harvest_date", "area_ha"]], left_on="seg", right_index=True)
    d["dsh"] = (d.date - d.harvest_date).dt.days
    p = d[(d.dsh >= days[0]) & (d.dsh <= days[1])].groupby("seg")[["BAI", "NBR", "B08", "B11", "B12"]].median()
    lc = pd.read_csv("results/landsat_char_any.csv").set_index("seg").char.reindex(cls.index).fillna(False).astype(bool)
    g = pd.Series(None, index=cls.index, dtype=object)
    g[cls.cls == "harvested, not burned"] = "other harvested"
    g[(cls.cls == "harvested, not burned") & lc] = "harvested, Landsat char"
    g[cls.cls == "burned"] = "S2 burned"
    p["grp"] = g.reindex(p.index); p = p.dropna(subset=["grp"])
    o = p[p.grp == "other harvested"]
    res = {"days_after_harvest": list(days), "n_fields": p.grp.value_counts().to_dict(),
           "median_by_group": p.groupby("grp")[["BAI", "NBR", "B08", "B11", "B12"]].median().round(3).to_dict(orient="index"),
           "auc_vs_other_harvested": {}}
    for col in ["BAI", "NBR", "B08"]:
        res["auc_vs_other_harvested"][col] = {"S2 burned": round(auc(p[p.grp == "S2 burned"][col], o[col]), 3),
                                              "harvested, Landsat char": round(auc(p[p.grp == "harvested, Landsat char"][col], o[col]), 3)}
    # one BAI line set on S2 burned vs other harvested (Youden J), then: how many Landsat-only burns does it catch, and
    # what share of rice area sits above it? That share is "straw gone", an upper range for burning (balers also remove straw).
    b = p[p.grp == "S2 burned"].BAI.values; h = o.BAI.values; best = None
    for t in np.percentile(np.r_[b, h], np.arange(5, 96)):
        j = (b >= t).mean() + (h < t).mean() - 1
        if best is None or j > best[1]:
            best = (float(t), float(j))
    t = best[0]
    rice_area = cls[cls.rice_like].area_ha.sum()
    above = p[p.BAI >= t].index
    res["bai_line"] = round(t, 1); res["youden_j"] = round(best[1], 3)
    res["s2_burned_above_line_pct"] = round(100 * (b >= t).mean(), 1)
    res["other_harvested_above_line_pct"] = round(100 * (h >= t).mean(), 1)
    res["landsat_only_burns_above_line_pct"] = round(100 * (p[p.grp == "harvested, Landsat char"].BAI >= t).mean(), 1)
    res["rice_area_above_line_pct"] = round(100 * cls.loc[above, "area_ha"].sum() / rice_area, 1)
    res["rice_area_with_a_15_40_day_look_pct"] = round(100 * cls.loc[p.index, "area_ha"].sum() / rice_area, 1)
    p.to_csv("results/lasting_marker_fields.csv")
    return res

def from_labels(path, key="results/label_key.csv"):
    """Blind labels -> rule precision and recall in the sample, AUC per index on the darkest look, best SWIR1 line."""
    df, cls = load()
    lab = pd.read_csv(path).merge(pd.read_csv(key), on="item")
    lab = lab[lab.label.isin(["burned", "not burned"])]
    dl = darkest_look(df, cls).reindex(lab.seg)
    y = (lab.label.values == "burned"); mapped = (lab.mapped_class.values == "burned")
    lm = pd.read_csv("results/lasting_marker_fields.csv", index_col=0).reindex(lab.seg)   # run() first
    res = {"n_labelled": int(len(lab)), "n_cannot_tell": int(len(pd.read_csv(path)) - len(lab)),
           "mapped_burned_labelled_burned": f"{(y & mapped).sum()} / {mapped.sum()}",
           "mapped_harvested_labelled_burned": f"{(y & ~mapped).sum()} / {(~mapped).sum()}", "auc": {}}
    for name, (col, _) in IDX.items():
        v = dl[col].values; ok = np.isfinite(v)
        res["auc"][name] = round(auc(v[ok & y], v[ok & ~y]), 3)
    for col in ["BAI", "NBR", "B08"]:   # lasting marker, 15-40 days after harvest
        v = lm[col].values; ok = np.isfinite(v)
        res["auc"][f"lasting {col} (15-40 d after harvest)"] = round(auc(v[ok & y], v[ok & ~y]), 3)
    v = dl.B11.values; ok = np.isfinite(v); best = None
    for t in np.arange(0.08, 0.25, 0.005):   # Youden J = sensitivity + specificity - 1
        pred = v < t; j = (pred & y & ok).sum() / max((y & ok).sum(), 1) + (~pred & ~y & ok).sum() / max((~y & ok).sum(), 1) - 1
        if best is None or j > best[1]:
            best = (round(t, 3), round(j, 3))
    res["best_swir1_line"], res["youden_j"] = best
    json.dump(res, open("results/label_check.json", "w"), indent=1)
    return res

def run():
    df, cls = load()
    ha = harvest_aligned(df, cls); ha.to_csv("results/markers_harvest_aligned.csv", index=False)
    cd = char_duration(df, cls); cd.to_csv("results/char_duration.csv", index=False)
    dl = darkest_look(df, cls)
    mx, dl = mixture(dl); dl[["comp", "cls", "date", "B11", "B12"]].to_csv("results/mixture_fields.csv")
    best = (ha[ha.n_burned_looks >= 30].sort_values("separation", ascending=False)
            .groupby("index").head(1).set_index("index")[["in_rule", "bin_start", "bin_end", "auc", "separation"]])
    rice_area = cls[cls.rice_like].area_ha.sum()
    darkest_comp = mx["components_dark_to_bright"][0]
    res = {"best_bin_per_index": best.round(3).reset_index().to_dict(orient="records"),
           "char_duration": {"n_burned_fields": len(cd), "fields_with_one_char_look_pct": round(100 * (cd.n_char_looks == 1).mean(), 1),
                             "lower_days_median": float(cd.lower_days.median()),
                             "upper_days_median": float(cd.upper_days.median()),
                             "upper_days_q25_q75": [float(cd.upper_days.quantile(.25)), float(cd.upper_days.quantile(.75))],
                             "gap_before_first_char_days_median": float(cd.gap_before_first_char_days.median())},
           "lasting_marker": lasting_marker(df, cls),
           "mixture": mx,
           "mixture_darkest_component_share_of_rice_area_pct": round(100 * darkest_comp["area_ha"] / rice_area, 1)}
    json.dump(res, open("results/markers.json", "w"), indent=1, default=str)
    return res

if __name__ == "__main__":
    print(json.dumps(run(), indent=1, default=str))
