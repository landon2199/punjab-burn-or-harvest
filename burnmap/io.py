"""Open the stored Sentinel-2 stack and convert to surface reflectance."""
import numpy as np, xarray as xr

OFFSET, SCALE = 1000.0, 10000.0   # L2A processing baseline >= 04.00 (all 2025 scenes): reflectance = (DN - 1000) / 10000

def open_s2(path="data/s2_block.zarr"):
    ds = xr.open_zarr(path)
    refl = {b: ((ds[b] - OFFSET) / SCALE).where(ds[b] > 0) for b in ["B02", "B03", "B04", "B08", "B8A", "B11", "B12"]}
    out = xr.Dataset(refl)
    out["SCL"] = ds["SCL"]
    return out

def clear_mask(scl):
    # keep vegetation (4), bare/not-vegetated (5), water (6); drop shadow, cloud, cirrus, snow, saturated, no-data
    return scl.isin([4, 5, 6])
