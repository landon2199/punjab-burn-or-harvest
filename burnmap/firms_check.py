"""Compare mapped burned fields with VIIRS active-fire points (FIRMS), both directions, against a random baseline."""
import numpy as np, pandas as pd, geopandas as gpd
from scipy import ndimage
from scipy.spatial import cKDTree
from . import config as C, firms

def run(radii=(200, 375, 750), seed=0):
    seg = np.load("results/segments.npy"); f = np.load("results/features.npz")
    xs, ys = f["x"], f["y"]
    cls = pd.read_csv("results/field_classes.csv", index_col=0, parse_dates=["harvest_date", "burn_date"])
    fp = firms.load((75.85, 30.0, 76.2, 30.3), "2025-10-01", "2025-11-30").to_crs(32643)
    x0, y0, x1, y1 = C.BBOX_UTM
    fp = fp[(fp.geometry.x > x0) & (fp.geometry.x < x1) & (fp.geometry.y > y0) & (fp.geometry.y < y1)].copy()
    fp["date"] = pd.to_datetime(fp.acq_date)
    # field centroids
    lab = seg + 1; idx = np.arange(1, lab.max() + 1)
    rr, cc = np.indices(seg.shape)
    cy = ndimage.mean(rr, lab, idx); cx = ndimage.mean(cc, lab, idx)
    cls["cx"] = xs[0] + (cx[cls.index.values]) * 10; cls["cy"] = ys[0] - (cy[cls.index.values]) * 10
    burned = cls[cls.cls == "burned"]
    tb = cKDTree(burned[["cx", "cy"]].values)
    tf = cKDTree(np.c_[fp.geometry.x, fp.geometry.y])
    # class of the field under each fire point
    col = ((fp.geometry.x - xs[0]) / 10).round().astype(int).clip(0, seg.shape[1] - 1)
    row = ((ys[0] - fp.geometry.y) / 10).round().astype(int).clip(0, seg.shape[0] - 1)
    fp["seg"] = seg[row.values, col.values]
    fp["cls_under"] = cls.cls.reindex(fp.seg).values
    rng = np.random.default_rng(seed)
    rice = cls[cls.rice_like]
    rpts = rice[["cx", "cy"]].values[rng.integers(0, len(rice), 5000)] + rng.uniform(-50, 50, (5000, 2))
    res = {"n_fire_points": len(fp), "n_burned_fields": len(burned), "fire_dates": fp.date.dt.strftime("%m-%d").value_counts().sort_index().to_dict(),
           "fire_points_by_class_under": fp.cls_under.value_counts().to_dict()}
    for r in radii:
        # fields -> fires: burned fields with a fire point within r (any date), and with a fire 0-6 days before the char date
        near = tf.query_ball_point(burned[["cx", "cy"]].values, r)
        any_ = np.array([len(n) > 0 for n in near])
        timed = []
        for n, bd in zip(near, burned.burn_date):
            dd = (bd - fp.date.iloc[n]).dt.days if len(n) else pd.Series(dtype=float)
            timed.append(bool(((dd >= 0) & (dd <= 6)).any()) if len(n) else False)
        timed = np.array(timed)
        # baseline for fields: harvested-not-burned fields with a fire within r
        hnb = cls[cls.cls == "harvested, not burned"]
        any_h = np.array([len(n) > 0 for n in tf.query_ball_point(hnb[["cx", "cy"]].values, r)])
        # fires -> fields: fire points with no burned field within r; random-point baseline
        fn = tb.query_ball_point(np.c_[fp.geometry.x, fp.geometry.y], r)
        miss = np.array([len(n) == 0 for n in fn])
        rn = tb.query_ball_point(rpts, r)
        rmiss = np.mean([len(n) == 0 for n in rn])
        res[r] = {"burned_fields_with_fire_any_date": f"{any_.sum()} / {len(burned)} ({any_.mean():.1%})",
                  "burned_fields_with_fire_0to6d_before": f"{timed.sum()} / {len(burned)} ({timed.mean():.1%})",
                  "baseline_harvested_fields_with_fire": f"{any_h.mean():.1%}",
                  "fire_points_with_no_burned_field": f"{miss.sum()} / {len(fp)} ({miss.mean():.1%})",
                  "baseline_random_rice_points_with_no_burned_field": f"{rmiss:.1%}"}
    fp.drop(columns="geometry").to_csv("results/firms_points_block.csv", index=False)
    return res

if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=1, default=str))

def density_test(radii=(375, 750, 1500), n_rand=5000, n_boot=2000, seed=1):
    """Is the mapped burned share higher around fire points than around random rice points? Bootstrap 95 % interval."""
    seg = np.load("results/segments.npy"); f = np.load("results/features.npz")
    xs, ys = f["x"], f["y"]
    cls = pd.read_csv("results/field_classes.csv", index_col=0)
    burnpx = (pd.Series(cls.cls == "burned").reindex(np.arange(seg.max() + 1)).fillna(False).values)[seg]
    ricepx = (pd.Series(cls.cls != "not rice / unclear").reindex(np.arange(seg.max() + 1)).fillna(False).values)[seg]
    fp = pd.read_csv("results/firms_points_block.csv")
    g = gpd.GeoSeries(gpd.points_from_xy(fp.longitude, fp.latitude), crs=4326).to_crs(32643)
    rng = np.random.default_rng(seed)
    rr, cc = np.nonzero(ricepx); k = rng.integers(0, len(rr), n_rand)
    out = {}
    for r in radii:
        rp = int(r / 10); yy, xx = np.ogrid[-rp:rp + 1, -rp:rp + 1]; disk = (yy**2 + xx**2) <= rp**2
        def share(row, col):
            r0, r1, c0, c1 = max(row - rp, 0), min(row + rp + 1, seg.shape[0]), max(col - rp, 0), min(col + rp + 1, seg.shape[1])
            d = disk[(r0 - row + rp):(r1 - row + rp), (c0 - col + rp):(c1 - col + rp)]
            b = burnpx[r0:r1, c0:c1][d]; ri = ricepx[r0:r1, c0:c1][d]
            return b.sum() / max(ri.sum(), 1)
        frow = ((ys[0] - g.y) / 10).round().astype(int).values; fcol = ((g.x - xs[0]) / 10).round().astype(int).values
        fs = np.array([share(a, b) for a, b in zip(frow, fcol)])
        rs = np.array([share(a, b) for a, b in zip(rr[k], cc[k])])
        boot = [rng.choice(fs, len(fs)).mean() - rng.choice(rs, len(rs)).mean() for _ in range(n_boot)]
        out[r] = {"burned_share_around_fires": round(fs.mean(), 3), "around_random_rice": round(rs.mean(), 3),
                  "difference_95ci": [round(np.percentile(boot, 2.5), 3), round(np.percentile(boot, 97.5), 3)]}
    return out

def timing_test(r=375, lag=(0, 6), n_perm=5000, seed=2):
    """For burned fields within r of a fire point: share whose first-char date falls 0-6 days after that fire.
    Null: shuffle fire dates among fire points (keeps where fires are and how dates are spread)."""
    seg = np.load("results/segments.npy"); f = np.load("results/features.npz")
    xs, ys = f["x"], f["y"]
    cls = pd.read_csv("results/field_classes.csv", index_col=0, parse_dates=["burn_date"])
    lab = seg + 1; idx = np.arange(1, lab.max() + 1); rr, cc = np.indices(seg.shape)
    cy = ndimage.mean(rr, lab, idx); cx = ndimage.mean(cc, lab, idx)
    b = cls[cls.cls == "burned"].copy()
    b["cx"] = xs[0] + cx[b.index.values] * 10; b["cy"] = ys[0] - cy[b.index.values] * 10
    fp = pd.read_csv("results/firms_points_block.csv", parse_dates=["date"])
    g = gpd.GeoSeries(gpd.points_from_xy(fp.longitude, fp.latitude), crs=4326).to_crs(32643)
    tb = cKDTree(b[["cx", "cy"]].values)
    pairs = [(i, j) for i, n in enumerate(tb.query_ball_point(np.c_[g.x, g.y], r)) for j in n]
    fi = np.array([p[0] for p in pairs]); bj = np.array([p[1] for p in pairs])
    bd = b.burn_date.values[bj].astype("datetime64[D]")
    def stat(dates):
        d = (bd - dates[fi].astype("datetime64[D]")).astype(int)
        return np.mean((d >= lag[0]) & (d <= lag[1]))
    obs = stat(fp.date.values)
    rng = np.random.default_rng(seed)
    null = np.array([stat(rng.permutation(fp.date.values)) for _ in range(n_perm)])
    return {"pairs": len(pairs), "observed_share": round(obs, 3), "null_mean": round(null.mean(), 3),
            "null_95": [round(np.percentile(null, 2.5), 3), round(np.percentile(null, 97.5), 3)], "p_one_sided": round((null >= obs).mean(), 4)}
