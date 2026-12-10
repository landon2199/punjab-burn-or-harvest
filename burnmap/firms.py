"""Load VIIRS active-fire points (FIRMS standard country files) for a bounding box and date window."""
import pandas as pd, geopandas as gpd

FILES = {"S-NPP": "data/firms/viirs-snpp_2025_India.csv", "NOAA-20": "data/firms/viirs-jpss1_2025_India.csv"}

def load(bbox, start, end, root="."):
    w, s, e, n = bbox
    out = []
    for sat, f in FILES.items():
        df = pd.read_csv(f"{root}/{f}", dtype={"acq_time": str})
        df = df[(df.latitude.between(s, n)) & (df.longitude.between(w, e))]
        df = df[(df.acq_date >= start) & (df.acq_date <= end)]
        df["sat"] = sat
        out.append(df)
    df = pd.concat(out, ignore_index=True)
    return gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.longitude, df.latitude), crs="EPSG:4326")
