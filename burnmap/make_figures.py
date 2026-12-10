import os, numpy as np, pandas as pd, geopandas as gpd
from scipy import ndimage
from scipy.spatial import cKDTree
from . import figures as F
from .firms_check import timing_test
os.makedirs(F.OUT, exist_ok=True)
F.fig_map(); F.fig_chart()
# pair day differences for the histogram (same pairing as timing_test)
seg = np.load("results/segments.npy"); f = np.load("results/features.npz"); xs, ys = f["x"], f["y"]
cls = pd.read_csv("results/field_classes.csv", index_col=0, parse_dates=["burn_date"])
lab = seg + 1; idx = np.arange(1, lab.max() + 1); rr, cc = np.indices(seg.shape)
cy = ndimage.mean(rr, lab, idx); cx = ndimage.mean(cc, lab, idx)
b = cls[cls.cls == "burned"].copy(); b["cx"] = xs[0] + cx[b.index.values] * 10; b["cy"] = ys[0] - cy[b.index.values] * 10
fp = pd.read_csv("results/firms_points_block.csv", parse_dates=["date"])
g = gpd.GeoSeries(gpd.points_from_xy(fp.longitude, fp.latitude), crs=4326).to_crs(32643)
pairs = [(i, j) for i, n in enumerate(cKDTree(b[["cx", "cy"]].values).query_ball_point(np.c_[g.x, g.y], 375)) for j in n]
days = [(b.burn_date.iloc[j] - fp.date.iloc[i]).days for i, j in pairs]
t = timing_test(375)
rng = np.random.default_rng(3); I = np.array([i for i, _ in pairs]); J = np.array([j for _, j in pairs])
bd = b.burn_date.values[J].astype("datetime64[D]"); bins = np.arange(-12.5, 21.5, 1)
null_hist = np.mean([np.histogram((bd - rng.permutation(fp.date.values)[I].astype("datetime64[D]")).astype(int), bins=bins)[0]
                     for _ in range(2000)], axis=0)
F.fig_firms(days, null_hist, t["observed_share"], t["null_mean"], t["null_95"])
print("figures written", t)
F.fig_markers()
