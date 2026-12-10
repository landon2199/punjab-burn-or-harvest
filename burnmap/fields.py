"""Split the block into field-like segments (Felzenszwalb graph segmentation on post-harvest SWIR/NIR dates)."""
import numpy as np, pandas as pd
from skimage.segmentation import felzenszwalb, find_boundaries
from skimage.morphology import remove_small_objects

DATES = ["2025-10-25", "2025-11-02", "2025-11-07", "2025-11-12", "2025-11-22"]

def segment(f, scale=60, sigma=0.5, min_size=25):
    t = pd.to_datetime(f["times"])
    layers = []
    for d in DATES:
        i = int(np.argmin(abs(t - pd.Timestamp(d))))
        for b in ["B11", "B08"]:
            a = f[b][i].copy()
            a = np.where(np.isfinite(a), a, np.nanmedian(a))
            layers.append((a - np.nanpercentile(a, 2)) / (np.nanpercentile(a, 98) - np.nanpercentile(a, 2)))
    img = np.clip(np.dstack(layers), 0, 1)
    seg = felzenszwalb(img, scale=scale, sigma=sigma, min_size=min_size, channel_axis=-1)
    return seg

if __name__ == "__main__":
    f = np.load("results/features.npz")
    seg = segment(f)
    np.save("results/segments.npy", seg)
    n = seg.max() + 1
    sizes = np.bincount(seg.ravel())
    print("segments", n, "median size px", np.median(sizes), "= ha", np.median(sizes) / 100, "p10/p90 ha", np.percentile(sizes, [10, 90]) / 100)
