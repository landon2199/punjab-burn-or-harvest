"""Blind labelling page: 60 random fields (30 mapped burned, 30 mapped harvested-not-burned), shuffled, class hidden.
Each field shows six post-harvest Sentinel-2 dates in true colour and in SWIR-NIR-red, with the field outlined."""
import io, base64, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from skimage.segmentation import find_boundaries

DATES = ["2025-10-25", "2025-11-02", "2025-11-04", "2025-11-07", "2025-11-09", "2025-11-12"]
import os
OUT = os.path.join(os.environ.get("BURNMAP_OUT", "outputs"), "label_fields.html")

def strip(f, seg, sid, half=30):
    t = pd.to_datetime(f["times"])
    rr, cc = np.nonzero(seg == sid); r0, c0 = int(rr.mean()), int(cc.mean())
    rs = slice(max(r0 - half, 0), r0 + half); cs = slice(max(c0 - half, 0), c0 + half)
    edge = find_boundaries(seg[rs, cs] == sid, mode="outer")
    fig, ax = plt.subplots(2, len(DATES), figsize=(len(DATES) * 1.35, 2.9))
    for k, d in enumerate(DATES):
        i = int(np.argmin(abs(t - pd.Timestamp(d))))
        tc = np.dstack([f["B04"][i][rs, cs], f["B03"][i][rs, cs], f["B02"][i][rs, cs]])
        lo, hi = np.nanpercentile(tc, 1), np.nanpercentile(tc, 99.5)
        tc = np.clip((tc - lo) / (hi - lo + 1e-6), 0, 1)
        fc = np.clip(np.dstack([f["B12"][i][rs, cs] / 0.4, f["B08"][i][rs, cs] / 0.45, f["B04"][i][rs, cs] / 0.25]), 0, 1)
        for row, im in enumerate([tc, fc]):
            im = np.nan_to_num(im.copy()); im[edge] = [0, 1, 1]
            ax[row, k].imshow(im, interpolation="nearest"); ax[row, k].set_xticks([]); ax[row, k].set_yticks([])
        ax[0, k].set_title(t[i].strftime("%d %b"), fontsize=8)
    ax[0, 0].set_ylabel("true colour", fontsize=7); ax[1, 0].set_ylabel("SWIR-NIR-red", fontsize=7)
    plt.subplots_adjust(wspace=0.04, hspace=0.04, left=0.04, right=0.99, top=0.9, bottom=0.01)
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=95); plt.close(fig)
    return base64.b64encode(b.getvalue()).decode()

def build(n=30, seed=7):
    z = np.load("results/features.npz")
    t = pd.to_datetime(z["times"]); keep = [int(np.argmin(abs(t - pd.Timestamp(d)))) for d in DATES]
    f = {"times": z["times"][keep]}
    for b in ["B02", "B03", "B04", "B08", "B12"]:
        f[b] = z[b][keep]                                   # load each band once (npz re-reads on every access)
    seg = np.load("results/segments.npy")
    cls = pd.read_csv("results/field_classes.csv", index_col=0)
    big = cls[cls.area_ha >= 0.3]
    rng = np.random.default_rng(seed)
    pick = pd.concat([big[big.cls == "burned"].sample(n, random_state=seed), big[big.cls == "harvested, not burned"].sample(n, random_state=seed)])
    pick = pick.sample(frac=1, random_state=seed)
    key = pd.DataFrame({"item": range(1, len(pick) + 1), "seg": pick.index, "mapped_class": pick.cls.values})
    key.to_csv("results/label_key.csv", index=False)       # kept out of the page: the page never shows the mapped class
    items = [{"item": int(i), "seg": int(s), "img": strip(f, seg, s)} for i, s in zip(key.item, key.seg)]
    html = PAGE.replace("__ITEMS__", json.dumps(items))
    open(OUT, "w", encoding="utf-8").write(html)
    print("wrote", OUT, len(items), "fields")

PAGE = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Label fields: burned or not</title>
<style>body{font-family:Segoe UI,sans-serif;max-width:900px;margin:20px auto;color:#222}
.card{border:1px solid #ddd;border-radius:8px;padding:10px;margin:14px 0}.card img{width:100%}
button{font-size:15px;margin:4px 8px 0 0;padding:6px 14px;border-radius:6px;border:1px solid #888;background:#f6f6f6;cursor:pointer}
button.on{background:#1f6f5c;color:#fff}#bar{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:1px solid #ddd}</style></head><body>
<div id="bar"><b>Label each outlined field.</b> Burned = the field turns black / very dark grey on one date after being pale straw, with sharp field edges (cyan outline).
Not burned = pale straw that turns to brown soil without a black stage. Can't tell = haze, mixed field, or unsure.
<br><span id="count"></span> <button onclick="exportCsv()">Download my labels (CSV)</button></div><div id="list"></div>
<script>
const items = __ITEMS__; const KEY="labels_burn_2025"; let L = JSON.parse(localStorage.getItem(KEY)||"{}");
function render(){const el=document.getElementById('list'); el.innerHTML='';
 items.forEach(it=>{const d=document.createElement('div'); d.className='card';
  d.innerHTML=`<b>Field ${it.item}</b><br><img src="data:image/png;base64,${it.img}">`+
   ['burned','not burned','cannot tell'].map(v=>`<button class="${L[it.item]==v?'on':''}" onclick="setL(${it.item},'${v}')">${v}</button>`).join('');
  el.appendChild(d);}); document.getElementById('count').textContent=Object.keys(L).length+' of '+items.length+' labelled.';}
function setL(i,v){L[i]=v; localStorage.setItem(KEY,JSON.stringify(L)); const y=scrollY; render(); scrollTo(0,y);}
function exportCsv(){let s='item,label\n'+items.map(it=>it.item+','+(L[it.item]||'')).join('\n');
 const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([s],{type:'text/csv'})); a.download='field_labels.csv'; a.click();}
render();</script></body></html>"""

if __name__ == "__main__":
    build()
