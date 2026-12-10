"""Run the analysis after the data loads (python -m burnmap.s2, burnmap.features, burnmap.fields, burnmap.fieldstats,
burnmap.landsat, burnmap.radar). Writes every number used in the memo to results/metrics.json."""
import json, numpy as np, pandas as pd
from burnmap import classify as K, firms_check, cross_sensor, radar_test, sensitivity

df = pd.read_parquet("results/field_dates.parquet")
out = K.classify(df)
out["area_ha"] = df.groupby("seg").npx.first().reindex(out.index) / 100
out.to_csv("results/field_classes.csv")
m = {}
s = out.groupby("cls").agg(fields=("cls", "size"), area_ha=("area_ha", "sum"))
s["area_pct"] = 100 * s.area_ha / s.area_ha.sum()
m["classes"] = s.round(2).to_dict(orient="index")
m["usable_s2_dates"] = sorted(K.usable(df).date.dt.strftime("%Y-%m-%d").unique().tolist())
m["segments"] = {"n": int(len(out)), "median_ha": float(out.area_ha.median()), "p10_ha": float(out.area_ha.quantile(.1)), "p90_ha": float(out.area_ha.quantile(.9))}
m["burn_first_seen"] = out[out.cls == "burned"].burn_date.dt.strftime("%m-%d").value_counts().sort_index().to_dict()
m["harvest_date"] = out[out.rice_like].harvest_date.dt.strftime("%m-%d").value_counts().sort_index().to_dict()
m["threshold_sensitivity"] = {f"dark<{d} flat<{fl}": round(float((K.classify(df, dark=d, flat=fl).cls == "burned").sum() / out.rice_like.sum()), 4)
                              for d in [0.13, 0.14, 0.15, 0.16, 0.17] for fl in [0.03, 0.05, 0.08]}
m["window_sensitivity"] = sensitivity.run().to_dict(orient="records")
m["firms_proximity"] = firms_check.run()
m["firms_density"] = firms_check.density_test()
m["firms_timing_375"] = firms_check.timing_test(375); m["firms_timing_200"] = firms_check.timing_test(200)
res, anyL = cross_sensor.run()
m["landsat"] = {k: (v.to_dict() if hasattr(v, "to_dict") else v) for k, v in res.items()}
from burnmap import spectra; m["spectra"] = spectra.run(); m["cohorts"] = spectra.cohorts()
r, nb, nh = radar_test.run(); m["radar"] = {"n_burned_cohort": nb, "n_harvested_cohort": nh, "table": r.to_dict(orient="records")}
from burnmap import markers, landcover; m["markers"] = markers.run(); m["landcover"] = landcover.run()
def conv(o):
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return str(o)
json.dump(m, open("results/metrics.json", "w"), indent=1, default=conv)
print(json.dumps({k: m[k] for k in ["classes", "segments", "burn_first_seen", "firms_timing_375", "firms_density"]}, indent=1, default=conv))
from burnmap import make_figures  # noqa: E402,F401  (draws the figures on import, after the classes are written)
