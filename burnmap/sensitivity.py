"""How the burned share moves with the date window and the darkness / flatness thresholds."""
import pandas as pd
from .classify import classify

def run():
    df = pd.read_parquet("results/field_dates.parquet")
    rows = []
    for name, win in [("base 15 Oct - 25 Nov", ("2025-10-15", "2025-11-25")),
                      ("2 weeks earlier 1 Oct - 11 Nov", ("2025-10-01", "2025-11-11")),
                      ("2 weeks later 29 Oct - 9 Dec", ("2025-10-29", "2025-12-09")),
                      ("start 2 weeks later 29 Oct - 25 Nov", ("2025-10-29", "2025-11-25")),
                      ("end 2 weeks earlier 15 Oct - 11 Nov", ("2025-10-15", "2025-11-11"))]:
        o = classify(df, win=win)
        n = o.cls.value_counts()
        rows.append({"window": name, "burned": n.get("burned", 0), "harvested, not burned": n.get("harvested, not burned", 0),
                     "not rice / unclear": n.get("not rice / unclear", 0), "burned share of rice-like": round(n.get("burned", 0) / o.rice_like.sum(), 3)})
    return pd.DataFrame(rows)

if __name__ == "__main__":
    t = run(); print(t.to_string(index=False)); t.to_csv("results/sensitivity_window.csv", index=False)
