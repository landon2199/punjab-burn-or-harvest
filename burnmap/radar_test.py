"""Can Sentinel-1 tell the Sentinel-2 burned fields from harvested-only fields? AUC per date, one orbit at a time."""
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score

def run():
    s1 = pd.read_parquet("results/s1_field_dates.parquet")
    cls = pd.read_csv("results/field_classes.csv", index_col=0, parse_dates=["harvest_date", "burn_date"])
    # cohort: fields first seen as char on 2 Nov vs fields harvested by 2 Nov with no char seen
    b = cls[(cls.cls == "burned") & (cls.burn_date == "2025-11-02")].index
    h = cls[(cls.cls == "harvested, not burned") & (cls.harvest_date <= "2025-11-02")].index
    rows = []
    for (d, o), g in s1.groupby(["date", "orbit"]):
        g = g.set_index("seg")
        x = pd.concat([g.loc[g.index.intersection(b)].assign(y=1), g.loc[g.index.intersection(h)].assign(y=0)]).dropna()
        r = {"date": d.strftime("%m-%d"), "orbit": o[:4]}
        for v in ["vh_db", "vv_db"]:
            r[v + "_burned"] = round(x[x.y == 1][v].median(), 2); r[v + "_harv"] = round(x[x.y == 0][v].median(), 2)
            a = roc_auc_score(x.y, x[v]); r["auc_" + v[:2]] = round(max(a, 1 - a), 3)
        x["ratio"] = x.vh_db - x.vv_db
        a = roc_auc_score(x.y, x.ratio); r["auc_vh-vv"] = round(max(a, 1 - a), 3)
        rows.append(r)
    return pd.DataFrame(rows), len(b), len(h)

if __name__ == "__main__":
    t, nb, nh = run()
    print("burned cohort (char first seen 2 Nov):", nb, " harvested-only cohort:", nh)
    print(t.to_string(index=False))
    t.to_csv("results/radar_auc.csv", index=False)
