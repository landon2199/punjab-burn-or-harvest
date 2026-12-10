"""Per-pixel time-series features: clear-sky mask, rice mask, harvest date, darkest post-harvest state."""
import numpy as np, pandas as pd
from scipy import ndimage
from .io import open_s2

def clear_stack(ds, buffer_px=100):
    """Clear = SCL vegetation/bare/water AND more than buffer_px (1 km) from any SCL cloud, cirrus or shadow that date."""
    scl = ds.SCL.values
    good = np.isin(scl, [4, 5, 6])
    bad = np.isin(scl, [3, 8, 9, 10])
    out = np.zeros_like(good)
    for t in range(scl.shape[0]):
        if bad[t].any():
            near = ndimage.binary_dilation(bad[t], iterations=1, structure=np.ones((3, 3)))
            dist = ndimage.distance_transform_edt(~bad[t])
            out[t] = good[t] & (dist > buffer_px)
        else:
            out[t] = good[t]
    return out

def compute(path="data/s2_block.zarr", out="results/features.npz"):
    ds = open_s2(path).compute()
    times = pd.to_datetime(ds.time.values).normalize()
    clear = clear_stack(ds)
    g = {b: ds[b].values.astype("float32") for b in ["B02", "B03", "B04", "B08", "B11", "B12"]}
    ndvi = (g["B08"] - g["B04"]) / (g["B08"] + g["B04"])
    nbr = (g["B08"] - g["B12"]) / (g["B08"] + g["B12"])
    for a in [ndvi, nbr] + list(g.values()):
        a[~clear] = np.nan
    np.savez_compressed(out, times=times.values.astype("datetime64[D]"), clear=clear, ndvi=ndvi, nbr=nbr,
                        x=ds.x.values, y=ds.y.values, **g)
    print("saved", out, "dates", len(times), "clear fraction per date:", np.round(clear.mean((1, 2)), 2).tolist())

if __name__ == "__main__":
    compute()
