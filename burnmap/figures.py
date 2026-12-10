"""Memo figures: class map with VIIRS points, burned vs harvested chart, FIRMS timing check."""
import numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from .classify import DARK
from . import config as C

import os
OUT = os.path.join(os.environ.get("BURNMAP_OUT", "outputs"), "figures")   # set BURNMAP_OUT to write somewhere else
os.makedirs(OUT, exist_ok=True)
COL = {"burned": "#a63a32", "harvested, not burned": "#e3c16f", "not rice / unclear": "#c9c9c9"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

def fig_map():
    """Figure 1: the one map, as a zoom sequence. a. India -> b. Punjab -> c. Sangrur district (fire count per 10 km
    square) -> d. the study block with the three classes. Each panel's box marks the next panel, joined by lines."""
    import contextily as cx
    from shapely.geometry import box
    from matplotlib.patches import ConnectionPatch, Rectangle
    GRAY = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_{}/MapServer/tile/{{z}}/{{y}}/{{x}}"
    seg = np.load("results/segments.npy")
    cls = pd.read_csv("results/field_classes.csv", index_col=0)
    order = list(COL)
    code = cls.cls.map({k: i for i, k in enumerate(order)}).reindex(np.arange(seg.max() + 1)).fillna(2).astype(int).values
    img = code[seg]
    fp = pd.read_csv("results/firms_points_block.csv")
    g = gpd.GeoSeries(gpd.points_from_xy(fp.longitude, fp.latitude), crs=4326).to_crs(32643)
    x0, y0, x1, y1 = C.BBOX_UTM
    blk = gpd.GeoSeries([box(x0, y0, x1, y1)], crs=32643).to_crs(3857)
    pun = gpd.read_file("data/punjab_osm.geojson").to_crs(3857)
    dis = gpd.read_file("data/sangrur_osm.geojson").to_crs(3857)
    c = pd.read_csv("results/block_candidates.csv")
    cells = gpd.GeoDataFrame(c, geometry=[box(x + 2500, y + 2500, x + 7500, y + 7500) for x, y in zip(c.x, c.y)], crs=32643).to_crs(3857)
    ext = lambda b, p: (b[0] - p, b[2] + p, b[1] - p, b[3] + p)   # xmin, xmax, ymin, ymax with padding
    e_ind = tuple(gpd.GeoSeries([box(66.5, 6.5, 97.5, 37.0)], crs=4326).to_crs(3857).total_bounds[[0, 2, 1, 3]])
    e_pun = ext(pun.total_bounds, 25000)
    e_dis = ext(dis.total_bounds, 8000)
    RED, BOX = COL["burned"], "#d62828"

    fig = plt.figure(figsize=(10.5, 7.4))
    gs = fig.add_gridspec(3, 2, width_ratios=[1, 2.05], height_ratios=[1, 1, 1.25], wspace=0.08, hspace=0.08)
    a1, a2, a3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[2, 0])
    ax = fig.add_subplot(gs[:, 1])

    def frame(a, e):
        a.set_xlim(e[0], e[1]); a.set_ylim(e[2], e[3]); a.set_aspect("equal")
        a.set_xticks([]); a.set_yticks([]); a.set_xlabel(""); a.set_ylabel("")

    def tag(a, t):
        a.text(0.02, 0.98, t, transform=a.transAxes, ha="left", va="top", fontsize=7, zorder=10,
               bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="0.7", lw=0.5, alpha=0.92))
        a.set_xlabel(""); a.set_ylabel("")

    def scalebar(a, km, label):
        x_, y_ = a.get_xlim(), a.get_ylim(); L = km * 1000 / np.cos(np.radians(30.3))   # web mercator stretch at 30 N
        xs = x_[0] + 0.06 * (x_[1] - x_[0]); ys = y_[0] + 0.07 * (y_[1] - y_[0])
        a.plot([xs, xs + L], [ys, ys], color="k", lw=2.5); a.text(xs + L / 2, ys + 0.03 * (y_[1] - y_[0]), label, ha="center", fontsize=6.5)

    def mark(a, e, b):
        """Box on panel a for extent e, and lines from it to panel b."""
        a.add_patch(Rectangle((e[0], e[2]), e[1] - e[0], e[3] - e[2], fill=False, ec=BOX, lw=1.4, zorder=5))
        for (xa, ya), (xb, yb) in [((e[0], e[2]), (0, 1)), ((e[1], e[2]), (1, 1))]:
            fig.add_artist(ConnectionPatch(xyA=(xa, ya), coordsA=a.transData, xyB=(xb, yb), coordsB=b.transAxes,
                                           color=BOX, lw=0.7, alpha=0.8))

    # a. India
    frame(a1, e_ind)
    cx.add_basemap(a1, source=cx.providers.Esri.WorldImagery, zoom=4, attribution=False)
    pun.plot(ax=a1, color="#ffd23f", alpha=0.9)
    a1.text(0.62, 0.45, "INDIA", transform=a1.transAxes, color="white", fontsize=8.5, fontweight="bold")
    tag(a1, "a. India")
    scalebar(a1, 500, "500 km")
    # b. Punjab
    frame(a2, e_pun)
    cx.add_basemap(a2, source=GRAY.format("Base"), zoom=7, attribution=False)
    pun.boundary.plot(ax=a2, color="0.2", linewidth=1.0)
    dis.plot(ax=a2, color="#9ecae1", alpha=0.9); dis.boundary.plot(ax=a2, color="0.2", linewidth=0.6)
    cx.add_basemap(a2, source=GRAY.format("Reference"), zoom=7, attribution=False)
    tag(a2, "b. Punjab state")
    scalebar(a2, 50, "50 km")
    # c. Sangrur district
    frame(a3, e_dis)
    cx.add_basemap(a3, source=GRAY.format("Base"), zoom=9, attribution=False)
    cells.plot(ax=a3, column="fires", cmap="Blues", vmin=0, vmax=c.fires.max(), alpha=0.85, edgecolor="white", linewidth=0.4)
    dis.boundary.plot(ax=a3, color="0.15", linewidth=0.9)
    cx.add_basemap(a3, source=GRAY.format("Reference"), zoom=9, attribution=False)
    me = cells.loc[((c.x + 5000 - (x0 + x1) / 2) ** 2 + (c.y + 5000 - (y0 + y1) / 2) ** 2).idxmin()]
    top = cells.loc[c.fires.idxmax()]
    for r, txt, dx, dy in [(top, f"most fires: {int(top.fires)}\n{100 * top.crop:.0f} % cropland", 26000, 30000)]:
        p = r.geometry.centroid
        a3.annotate(txt, xy=(p.x, p.y), xytext=(p.x + dx, p.y + dy), fontsize=6.5, arrowprops=dict(arrowstyle="-", color="0.2", lw=0.7),
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="0.6", lw=0.5))
    tag(a3, "c. Sangrur district")
    pm = me.geometry.centroid
    a3.annotate(f"study block: {int(me.fires)} fires\n{100 * me.crop:.1f} % cropland", xy=(pm.x + 4000, pm.y - 4000), xytext=(pm.x + 14000, pm.y - 30000),
                fontsize=6.5, arrowprops=dict(arrowstyle="-", color="0.2", lw=0.7), bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="0.6", lw=0.5))
    scalebar(a3, 10, "10 km")
    sm = plt.cm.ScalarMappable(cmap="Blues", norm=plt.Normalize(0, c.fires.max()))
    cb = fig.colorbar(sm, ax=a3, orientation="horizontal", fraction=0.05, pad=0.02, shrink=0.85); cb.ax.tick_params(labelsize=6.5)
    cb.set_label("c: VIIRS fire points in the 10 km window centred on each\n5 km tile, 15 Sep - 15 Dec 2025", fontsize=6.5)
    # d. the block
    ax.imshow(img, cmap=ListedColormap([COL[k] for k in order]), vmin=-0.5, vmax=2.5, extent=(0, 10, 0, 10), interpolation="nearest")
    ax.scatter((g.x - x0) / 1000, (g.y - y0) / 1000, s=24, facecolor="none", edgecolor="#00a6d6", linewidth=1.2)
    ax.plot([0.4, 2.4], [0.4, 0.4], color="k", lw=3); ax.text(1.4, 0.6, "2 km", ha="center", fontsize=8)
    ax.annotate("N", xy=(9.5, 9.6), xytext=(9.5, 8.8), ha="center", arrowprops=dict(arrowstyle="-|>", color="k"))
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_edgecolor(BOX); sp.set_linewidth(1.4)
    n = cls.groupby("cls").size(); ha = cls.groupby("cls").area_ha.sum()
    h = [Patch(color=COL[k], label=f"{k}: {n.get(k, 0):,} fields, {ha.get(k, 0):,.0f} ha") for k in order]
    h.append(Line2D([], [], marker="o", ls="", mfc="none", mec="#00a6d6", label=f"VIIRS daytime fire point, Oct-Nov 2025 ({len(fp)})"))
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, frameon=False, fontsize=7.5)
    ax.set_title("d. The study block, 10 x 10 km centred 75.97 E, 30.13 N, after the 2025 rice harvest", loc="left", fontsize=8.5)
    # zoom boxes and connector lines: a -> b -> c -> d
    mark(a1, e_pun, a2); mark(a2, e_dis, a3)
    bb = blk.total_bounds
    a3.add_patch(Rectangle((bb[0], bb[1]), bb[2] - bb[0], bb[3] - bb[1], fill=False, ec=BOX, lw=1.8, zorder=5))
    for (xa, ya), (xb, yb) in [((bb[2], bb[3]), (0, 1)), ((bb[2], bb[1]), (0, 0))]:
        fig.add_artist(ConnectionPatch(xyA=(xa, ya), coordsA=a3.transData, xyB=(xb, yb), coordsB=ax.transAxes, color=BOX, lw=0.7, alpha=0.8))
    fig.suptitle("Figure 1. Where the study block is, and which fields burned", x=0.01, ha="left", fontsize=10.5, fontweight="bold")
    fig.text(0.01, 0.004, "Base maps: Esri World Imagery (a), Esri Light Gray Canvas (b, c). Outlines: OpenStreetMap. Classes: Sentinel-2 L2A, "
             "1 Sep - 10 Dec 2025 (Microsoft Planetary Computer).\nFire points: NASA FIRMS VIIRS S-NPP and NOAA-20. Cropland: Esri / Impact Observatory 2023 land cover.",
             fontsize=6, color="0.35")
    for a_ in (a1, a2, a3): a_.set_xlabel(""); a_.set_ylabel("")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.91, bottom=0.1)
    fig.savefig(f"{OUT}/fig1_map.png", dpi=300); plt.close(fig)

def fig_chart():
    """Figure 2: how a burned field and a harvested-only field differ. Top: over time (SWIR1, NBR) and across bands.
    Bottom: one burned and one harvested field from the blind check, in Sentinel-2 true colour."""
    from skimage.segmentation import find_boundaries
    df = pd.read_parquet("results/field_dates.parquet")
    cls = pd.read_csv("results/field_classes.csv", index_col=0, parse_dates=["harvest_date", "burn_date"])
    b = cls[(cls.cls == "burned") & (cls.burn_date == "2025-11-02")].index
    h = cls[(cls.cls == "harvested, not burned") & (cls.harvest_date <= "2025-11-02")].index
    from .classify import usable
    df = usable(df)
    d = df[(df.date >= "2025-09-01") & (df.date <= "2025-12-10")]
    HARV = "#b8892b"
    fig = plt.figure(figsize=(10.5, 7.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 1.25], hspace=0.38)
    top = gs[0].subgridspec(1, 3, wspace=0.28); ax = [fig.add_subplot(top[i]) for i in range(3)]
    for idx, name, c in [(b, f"burned (char first seen 2 Nov, n={len(b)})", COL["burned"]),
                         (h, f"harvested by 2 Nov, no char seen (n={len(h):,})", HARV)]:
        s = d[d.seg.isin(idx)].groupby("date")
        mk = "o" if c == COL["burned"] else "s"
        for k, v in enumerate(["B11", "NBR"]):
            q = s[v].quantile([0.25, 0.5, 0.75]).unstack()
            ax[k].fill_between(q.index, q[0.25], q[0.75], color=c, alpha=0.18, lw=0)
            ax[k].plot(q.index, q[0.5], color=c, lw=1.6, marker=mk, ms=2.5, ls="-" if mk == "o" else "--", label=name)
    ax[0].axhline(DARK, color="k", lw=0.8, ls=":"); ax[0].text(pd.Timestamp("2025-09-20"), DARK + 0.006, f"char line {DARK}", fontsize=7)
    ax[0].set_title("a. SWIR1 (band 11): the burned fields drop\nbelow 0.15 for one image; harvested never do", loc="left", fontsize=8.5)
    ax[1].set_title("b. NBR, the standard burn index: both\nfall together, so it mostly measures harvest", loc="left", fontsize=8.5)
    for a in ax[:2]:
        a.xaxis.set_major_locator(matplotlib.dates.DayLocator(bymonthday=[1])); a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
        a.tick_params(labelsize=7)
    ax[0].set_ylabel("reflectance", fontsize=8); ax[1].set_ylabel("NBR", fontsize=8)
    ax[0].legend(frameon=False, fontsize=6.5, loc="upper left")
    s2 = df[df.date == "2025-11-02"]
    bands = ["B02", "B03", "B04", "B08", "B11", "B12"]; wl = [0.49, 0.56, 0.665, 0.842, 1.61, 2.19]
    for idx, name, c in [(b, "burned", COL["burned"]), (h, "harvested", HARV)]:
        ax[2].plot(wl, s2[s2.seg.isin(idx)][bands].median().values, color=c, marker="o" if c == COL["burned"] else "s", lw=1.6,
                   ls="-" if c == COL["burned"] else "--", label=name)
    ax[2].axvspan(1.5, 2.3, color="0.93", zorder=0); ax[2].text(1.9, 0.065, "SWIR", ha="center", fontsize=7, color="0.4")
    ax[2].set_xlabel("wavelength (µm): bands 2, 3, 4, 8, 11, 12", fontsize=7.5); ax[2].set_ylabel("reflectance", fontsize=8)
    ax[2].tick_params(labelsize=7); ax[2].legend(frameon=False, fontsize=7, loc="upper left")
    ax[2].set_title("c. On 2 Nov, burned fields are dark and flat\nacross both SWIR bands; straw is bright", loc="left", fontsize=8.5)
    # bottom: image strip, one burned and one harvested field (both harvested 23 Oct), true colour
    dates = ["2025-10-13", "2025-10-25", "2025-11-02", "2025-11-09", "2025-11-17"]
    fields = [(11710, "burned", COL["burned"]), (9955, "harvested only", HARV)]
    z = np.load("results/features.npz"); t = pd.to_datetime(z["times"])
    keep = [int(np.argmin(abs(t - pd.Timestamp(x)))) for x in dates]
    f = {bb: z[bb][keep] for bb in ["B02", "B03", "B04"]}
    seg = np.load("results/segments.npy"); half = 20
    bot = gs[1].subgridspec(2, len(dates), wspace=0.03, hspace=0.06)
    for fi, (sid, lab, c) in enumerate(fields):
        rr, cc = np.nonzero(seg == sid); r0, c0 = int(rr.mean()), int(cc.mean())
        rs = slice(r0 - half, r0 + half); cs = slice(c0 - half, c0 + half)
        edge = find_boundaries(seg[rs, cs] == sid, mode="outer")
        for k in range(len(dates)):
            im = np.clip(np.dstack([f["B04"][k][rs, cs], f["B03"][k][rs, cs], f["B02"][k][rs, cs]]) / 0.22, 0, 1) ** 0.85
            im = np.nan_to_num(im); im[edge] = [0, 1, 1]
            a = fig.add_subplot(bot[fi, k]); a.imshow(im, interpolation="nearest"); a.set_xticks([]); a.set_yticks([])
            for sp in a.spines.values(): sp.set_visible(True); sp.set_edgecolor(c); sp.set_linewidth(1.8)
            if fi == 0: a.set_title(t[keep[k]].strftime("%d %b"), fontsize=8)
            if k == 0: a.set_ylabel(lab, fontsize=8, color=c, fontweight="bold")
            if fi == 0 and k == 0: first = a
    first.annotate("d. What they look like: one burned and one harvested-only field from the blind check, Sentinel-2 true colour\n"
                   "(400 m across, field outlined in cyan). Both were harvested about 23 Oct; the burned field turns dark on 2 Nov.",
                   xy=(0, 1.22), xycoords="axes fraction", fontsize=8.5, va="bottom", annotation_clip=False)
    fig.suptitle("Figure 2. How a burned field and a harvested-only field differ, over time and across bands (1 Sep - 10 Dec 2025)",
                 x=0.01, ha="left", fontsize=10.5, fontweight="bold")
    fig.text(0.01, 0.005, "Lines: median of all fields in the group; shading: middle 50 % of fields. Sentinel-2 L2A, 33 clear dates "
             "(Microsoft Planetary Computer).", fontsize=6.3, color="0.35")
    fig.subplots_adjust(left=0.06, right=0.99, top=0.88, bottom=0.04)
    fig.savefig(f"{OUT}/fig2_burned_vs_harvested.png", dpi=300); plt.close(fig)

def fig_firms(pairs_days, null_hist, obs_share, null_share, null95):
    """Figure 3: what VIIRS can and cannot confirm. a. one fire pixel covers many fields; b. nearness to a fire point
    does not single out burned fields; c. but the timing matches."""
    import json
    from skimage.segmentation import find_boundaries
    px = json.load(open("results/metrics.json"))["firms_proximity"]; r375 = px["375"]; under = px["fire_points_by_class_under"]
    seg = np.load("results/segments.npy")
    cls = pd.read_csv("results/field_classes.csv", index_col=0)
    order = list(COL)
    code = cls.cls.map({k: i for i, k in enumerate(order)}).reindex(np.arange(seg.max() + 1)).fillna(2).astype(int).values
    fp = pd.read_csv("results/firms_points_block.csv")
    g = gpd.GeoSeries(gpd.points_from_xy(fp.longitude, fp.latitude), crs=4326).to_crs(32643)
    x0, y0, x1, y1 = C.BBOX_UTM
    col = ((g.x - x0) / 10).values; row = ((y1 - g.y) / 10).values
    # pick a typical fire point: inside the block, a burned patch in its pixel, patch count nearest the median
    cnt, hasb = [], []
    for r_, c_ in zip(row, col):
        r0, c0 = int(r_ - 18.75), int(c_ - 18.75)
        if r0 < 0 or c0 < 0 or r0 + 38 > seg.shape[0] or c0 + 38 > seg.shape[1]:
            cnt.append(-1); hasb.append(False); continue
        ids = np.unique(seg[r0:r0 + 38, c0:c0 + 38]); cnt.append(len(ids)); hasb.append(bool((code[ids] == 0).any()))
    cnt = np.array(cnt); ok = (cnt > 0) & np.array(hasb)
    med = np.median(cnt[cnt > 0]); k = np.where(ok)[0][np.argmin(abs(cnt[ok] - med))]
    rk, ck = row[k], col[k]; w = 70
    rs = slice(int(rk - w), int(rk + w)); cs = slice(int(ck - w), int(ck + w))
    sub = seg[rs, cs]; im = np.array([COL[o] for o in order])
    from matplotlib.colors import to_rgb
    rgb = np.array([to_rgb(COL[o]) for o in order])[code[sub]]
    rgb[find_boundaries(sub, mode="inner")] = [1, 1, 1]

    fig = plt.figure(figsize=(10.5, 3.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1.2, 1.45], wspace=0.22)
    a, b_, c_ = fig.add_subplot(gs[0]), fig.add_subplot(gs[1]), fig.add_subplot(gs[2])
    # a
    a.imshow(rgb, extent=(-w * 10, w * 10, -w * 10, w * 10), interpolation="nearest")
    a.add_patch(plt.Rectangle((-187.5, -187.5), 375, 375, fill=False, ec="#00a6d6", lw=2.2))
    a.add_patch(plt.Circle((0, 0), 375, fill=False, ec="#00a6d6", lw=1, ls="--"))
    a.plot(0, 0, "o", mfc="none", mec="#00a6d6", mew=2, ms=7)
    a.set_xticks([]); a.set_yticks([])
    a.plot([-650, -400], [-640, -640], color="k", lw=3); a.text(-525, -610, "250 m", ha="center", fontsize=7)
    a.set_title(f"a. One fire pixel spans many fields\n({int(cnt[k])} patches here)", loc="left", fontsize=8.5)
    a.text(0.5, -0.04, "Square: one 375 m VIIRS pixel. Dashed circle: the 375 m\nsearch radius. White lines: field patches. Colours as in Figure 1.", transform=a.transAxes, ha="center", va="top", fontsize=6.5, color="0.3")
    # b
    pct = lambda s: float(s.split("(")[1].rstrip("%)"))
    rows = [("Burned fields with a fire point\nwithin 375 m", pct(r375["burned_fields_with_fire_any_date"]), COL["burned"]),
            ("Harvested fields with a fire point\nwithin 375 m", float(r375["baseline_harvested_fields_with_fire"].rstrip("%")), "#c9a24a"),
            ("Fire points with a burned field\nwithin 375 m", 100 - pct(r375["fire_points_with_no_burned_field"]), COL["burned"]),
            ("Random points in rice with a\nburned field within 375 m", 100 - float(r375["baseline_random_rice_points_with_no_burned_field"].rstrip("%")), "0.65")]
    ypos = [3.6, 2.9, 1.1, 0.4]
    for (lab, v, cl), y in zip(rows, ypos):
        b_.barh(y, v, height=0.32, color=cl)
        b_.text(0, y + 0.2, lab.replace("\n", " "), va="bottom", fontsize=7)
        b_.text(v + 1.5, y, f"{v:.0f} %", va="center", fontsize=8)
    b_.set_yticks([]); b_.spines["left"].set_visible(False); b_.set_ylim(-0.1, 4.2)
    b_.set_xlim(0, 112); b_.set_xlabel("share (%)", fontsize=8); b_.tick_params(axis="x", labelsize=7)
    b_.set_title("b. Being near a fire point does not single\nout burned fields: each pair is about equal", loc="left", fontsize=8.5)
    b_.text(0, -1.25, f"Fire points by the patch they land on: {under['burned']} burned, {under['harvested, not burned']} harvested, "
            f"{under['not rice / unclear']} not rice.", fontsize=6.8, color="0.25", transform=b_.transData)
    # c
    bins = np.arange(-12.5, 21.5, 1); centers = (bins[:-1] + bins[1:]) / 2
    obs, _ = np.histogram(pairs_days, bins=bins)
    c_.axvspan(-0.5, 6.5, color="#0072B2", alpha=0.10, zorder=0)
    c_.bar(centers, obs, width=0.9, color=COL["burned"], zorder=2, label="observed fire-field pairs")
    c_.step(centers, null_hist, where="mid", color="0.2", lw=1.4, zorder=3, label="expected if fire dates were random")
    c_.text(9, max(obs) * 0.98, f"0-6 days after a fire:\n{obs_share:.0%} of pairs\nvs {null_share:.0%} if random\n(95 % range {null95[0]:.0%}-{null95[1]:.0%})", ha="left", va="top", fontsize=7, bbox=dict(fc="white", ec="none", alpha=0.85))
    c_.set_xlabel("days from fire point to the field first looking black", fontsize=8); c_.set_ylabel("fire-field pairs", fontsize=8)
    c_.tick_params(labelsize=7); c_.set_xlim(-12.5, 21.5)
    c_.legend(frameon=False, fontsize=6.8, loc="upper right", bbox_to_anchor=(1.0, 0.66))
    c_.set_title("c. But the timing matches: nearby fields turn\nblack within a week of a fire", loc="left", fontsize=8.5)
    fig.suptitle("Figure 3. What NASA's VIIRS fire points can and cannot confirm (fields within 375 m of 60 fire points, Oct-Nov 2025)",
                 x=0.01, ha="left", fontsize=10, fontweight="bold")
    fig.subplots_adjust(left=0.02, right=0.99, top=0.8, bottom=0.22)
    print("fire pixel patch count: median", med, "chosen", int(cnt[k]))
    fig.savefig(f"{OUT}/fig3_firms.png", dpi=300); plt.close(fig)


def fig_markers():
    """Appendix figure: burn markers learned from the time series (markers.py must have run)."""
    import json
    from .markers import load, BANDS, WL
    df, cls = load()
    m = json.load(open("results/markers.json"))
    cd = pd.read_csv("results/char_duration.csv", parse_dates=["first_char"])
    ha = pd.read_csv("results/markers_harvest_aligned.csv")
    HARV = "#b8892b"; LS = "#0072B2"
    fig, ax = plt.subplots(2, 2, figsize=(10.5, 6.6))
    # a. burned fields aligned on their first char look: how long char lasts
    d = df.merge(cd[["seg", "first_char"]], on="seg")
    d["k"] = (d.date - d.first_char).dt.days
    q = d[(d.k >= -10) & (d.k <= 20)].groupby("k").B11.quantile([.25, .5, .75]).unstack()
    n = d.groupby("k").size(); q = q[n.reindex(q.index) >= 30]
    a = ax[0, 0]
    a.fill_between(q.index, q[0.25], q[0.75], color=COL["burned"], alpha=0.18, lw=0)
    a.plot(q.index, q[0.5], color=COL["burned"], lw=2, marker="o", ms=3)
    a.axhline(DARK, color="0.3", lw=0.8, ls="--"); a.text(12, DARK - 0.012, f"char line {DARK}", fontsize=7.5)
    cdm = m["char_duration"]
    a.set_title(f"a. Char lasts one look: {cdm['fields_with_one_char_look_pct']:.0f}% of burned fields are dark on a single date",
                loc="left", fontsize=8.5)
    a.set_xlabel("days from first char look (burned fields)"); a.set_ylabel("SWIR1 (B11) reflectance")
    # b. lasting marker: NIR 15-40 days after harvest, three groups
    lc = pd.read_csv("results/landsat_char_any.csv").set_index("seg").char.reindex(cls.index).fillna(False).astype(bool)
    grp = pd.Series(None, index=cls.index, dtype=object)
    grp[cls.cls == "harvested, not burned"] = "harvested, no char seen"
    grp[(cls.cls == "harvested, not burned") & lc] = "harvested in S2, char in Landsat"
    grp[cls.cls == "burned"] = "burned (S2 char)"
    e = df.merge(cls[["harvest_date"]], left_on="seg", right_index=True)
    e["dsh"] = (e.date - e.harvest_date).dt.days; e["g"] = grp.reindex(e.seg).values
    e = e.dropna(subset=["g"]); e["bin"] = (e.dsh // 5) * 5 + 2.5
    a = ax[0, 1]
    for name, c in [("burned (S2 char)", COL["burned"]), ("harvested in S2, char in Landsat", LS), ("harvested, no char seen", HARV)]:
        qq = e[(e.g == name) & (e.dsh >= -20) & (e.dsh < 50)].groupby("bin").B08.median()
        a.plot(qq.index, qq.values, color=c, lw=2, marker="o", ms=3, label=f"{name} (n={int((grp == name).sum()):,})")
    a.axvspan(15, 40, color="0.9", zorder=0); a.text(16, a.get_ylim()[1] * 0.97, "15-40 days", fontsize=7.5, va="top")
    a.set_title("b. A lasting marker: burned fields stay darker in NIR for weeks", loc="left", fontsize=8.5)
    a.set_xlabel("days since the field's harvest"); a.set_ylabel("NIR (B08) reflectance, median"); a.legend(frameon=False, fontsize=7)
    # c. separation by days since harvest
    a = ax[1, 0]
    pal = {"SWIR1 (B11)": "#D55E00", "NBR2 (B11-B12)/(B11+B12)": "#CC79A7", "NBR (B08-B12)/(B08+B12)": "#0072B2",
           "BAI 1/((0.1-red)^2+(0.06-NIR)^2)": "#009E73", "SWIR2 (B12)": "#E69F00"}
    short = {"SWIR1 (B11)": "SWIR1*", "NBR2 (B11-B12)/(B11+B12)": "NBR2*", "NBR (B08-B12)/(B08+B12)": "NBR",
             "BAI 1/((0.1-red)^2+(0.06-NIR)^2)": "BAI", "SWIR2 (B12)": "SWIR2"}
    for name, c in pal.items():
        g = ha[ha["index"] == name]; x = (g.bin_start + g.bin_end) / 2
        a.plot(x, g.separation, color=c, lw=2, ls="--" if g.in_rule.iloc[0] else "-", marker="o", ms=3, label=short[name])
        a.text(x.iloc[-1] + 1, g.separation.iloc[-1], short[name], fontsize=7, va="center", color="0.2")
    a.axvline(0, color="0.6", lw=0.8)
    a.set_title("c. Burned vs harvested separation by days since harvest (* = used in the rule)", loc="left", fontsize=8.5)
    a.set_xlabel("days since the field's harvest (5-10 day bins)"); a.set_ylabel("separation = |AUC - 0.5| x 2"); a.set_ylim(0, 0.6)
    a.legend(frameon=False, fontsize=7, ncol=5, loc="upper left")
    # d. unsupervised groups of the darkest post-harvest spectrum
    a = ax[1, 1]
    comps = m["mixture"]["components_dark_to_bright"]
    greys = ["0.25", "0.45", "0.6", "0.72", "0.82"]
    gi = 0
    for i, cp in enumerate(comps):
        s = [cp["median_spectrum"][b] for b in BANDS]
        lab = f"{cp['n_fields']:,} fields, {100 * cp['share_rule_burned']:.0f}% mapped burned"
        if i == 0:
            a.plot(WL, s, color=COL["burned"], lw=2.4, marker="o", ms=4, label="dark & flat: " + lab, zorder=3)
        else:
            a.plot(WL, s, color=greys[gi], lw=1.4, marker="o", ms=3, label=lab); gi += 1
    a.set_title(f"d. Groups found with no thresholds (Gaussian mixture, k={m['mixture']['k_by_bic']} by BIC)", loc="left", fontsize=8.5)
    a.set_xlabel("wavelength (micrometres): B2 B3 B4 B8 B11 B12"); a.set_ylabel("reflectance, darkest look after harvest")
    a.legend(frameon=False, fontsize=6.5, loc="lower right")
    plt.tight_layout(); fig.savefig(f"{OUT}/figA_burn_markers.png", dpi=200); plt.close(fig)


def fig_location():
    """Figure 1: where the block sits in Sangrur district, on the 10 km grid of VIIRS fire counts used to pick it."""
    from shapely.geometry import box
    d = gpd.read_file("data/sangrur_osm.geojson").to_crs(4326)
    c = pd.read_csv("results/block_candidates.csv")
    cells = gpd.GeoDataFrame(c, geometry=[box(x, y, x + 10000, y + 10000) for x, y in zip(c.x, c.y)], crs=32643).to_crs(4326)
    x0, y0, x1, y1 = C.BBOX_UTM
    blk = gpd.GeoSeries([box(x0, y0, x1, y1)], crs=32643).to_crs(4326)
    fig, ax = plt.subplots(figsize=(6.4, 6.6))
    cells.plot(ax=ax, column="fires", cmap="Blues", edgecolor="white", linewidth=0.6, legend=True,
               legend_kwds={"label": "VIIRS fire points, Oct-Nov 2025, per 10 km square", "shrink": 0.6, "orientation": "horizontal", "pad": 0.1})
    d.boundary.plot(ax=ax, color="0.2", linewidth=1.0)
    blk.boundary.plot(ax=ax, color=COL["burned"], linewidth=2.6)
    top = cells.loc[cells.fires.idxmax()]
    me = cells.loc[((cells.x + 5000 - (x0 + x1) / 2) ** 2 + (cells.y + 5000 - (y0 + y1) / 2) ** 2).idxmin()]
    for r, txt, dx in [(me, f"study block: {int(me.fires)} fires,\n{100 * me.crop:.1f} % cropland", 0.17),
                       (top, f"most fires: {int(top.fires)},\n{100 * top.crop:.0f} % cropland", 0.2)]:
        cx, cy = r.geometry.centroid.x, r.geometry.centroid.y
        ax.annotate(txt, xy=(cx, cy), xytext=(cx + dx, cy + 0.04), fontsize=8, arrowprops=dict(arrowstyle="-", color="0.3", lw=0.8),
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="0.7", lw=0.5))
    ax.set_xlim(75.5, 76.45)
    ax.set_xlabel("longitude (degrees E)"); ax.set_ylabel("latitude (degrees N)")
    ax.set_title("Where the study block is: Sangrur district, Punjab, India", loc="left", fontsize=9.5)
    fig.text(0.02, 0.01, f"Grid: {len(cells)} squares of 10 x 10 km that lie inside the district (OpenStreetMap outline); "
             "cropland share from Esri / Impact Observatory 2023 land cover.", fontsize=6.5, color="0.35")
    plt.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(f"{OUT}/extras_for_call/location.png", dpi=200, bbox_inches="tight", pad_inches=0.05); plt.close(fig)


def fig_examples():
    """Figure 3: what a burned field and a harvested-only field look like in Sentinel-2, from the blind check."""
    from skimage.segmentation import find_boundaries
    dates = ["2025-10-13", "2025-10-25", "2025-11-02", "2025-11-04", "2025-11-09", "2025-11-17"]
    fields = [(2345, "Burned: the map and my check agree"), (9955, "Harvested only: the map and my check agree (tilled soil is flat too, but stays bright)"),
              (10077, "A burn the map missed: dark and flat on 9 Nov, but SWIR1 0.18, just above the 0.15 line")]
    z = np.load("results/features.npz"); t = pd.to_datetime(z["times"])
    keep = [int(np.argmin(abs(t - pd.Timestamp(dd)))) for dd in dates]
    f = {b: z[b][keep] for b in ["B02", "B03", "B04", "B08", "B12"]}
    seg = np.load("results/segments.npy"); half = 20
    fig, ax = plt.subplots(2 * len(fields), len(dates), figsize=(7.2, 9.0))
    for fi, (sid, lab) in enumerate(fields):
        rr, cc = np.nonzero(seg == sid); r0, c0 = int(rr.mean()), int(cc.mean())
        rs = slice(max(r0 - half, 0), r0 + half); cs = slice(max(c0 - half, 0), c0 + half)
        edge = find_boundaries(seg[rs, cs] == sid, mode="outer")
        for k in range(len(dates)):
            tc = np.dstack([f["B04"][k][rs, cs], f["B03"][k][rs, cs], f["B02"][k][rs, cs]])
            tc = np.clip(tc / 0.25, 0, 1) ** 0.8
            fc = np.clip(np.dstack([f["B12"][k][rs, cs] / 0.4, f["B08"][k][rs, cs] / 0.45, f["B04"][k][rs, cs] / 0.25]), 0, 1)
            for row, im in enumerate([tc, fc]):
                im = np.nan_to_num(im.copy()); im[edge] = [0, 1, 1]
                a = ax[2 * fi + row, k]; a.imshow(im, interpolation="nearest"); a.set_xticks([]); a.set_yticks([])
                for sp in a.spines.values(): sp.set_visible(False)
            if fi == 0: ax[0, k].set_title(t[keep[k]].strftime("%d %b"), fontsize=8.5)
        ax[2 * fi, 0].set_ylabel("true colour", fontsize=7); ax[2 * fi + 1, 0].set_ylabel("SWIR-NIR-red", fontsize=7)
        if fi == 0: fig.text(0.02, 0.905, lab, fontsize=8.5, fontweight="bold")
    ax[0, 0].figure.suptitle("Three fields from the blind check, 13 Oct to 17 Nov 2025 (400 m across, field outlined in cyan)",
                             x=0.01, ha="left", fontsize=9.5)
    fig.text(0.02, 0.005, "True colour: char is black, straw is pale, bare soil is brown.\nSWIR-NIR-red: straw and soil are bright pink or tan, green crops are green, char is near black.", fontsize=6.8, color="0.3")
    plt.subplots_adjust(wspace=0.03, hspace=0.06, left=0.05, right=0.99, top=0.89, bottom=0.05)
    for fi in range(1, len(fields)):
        pos = ax[2 * fi, 0].get_position(); fig.text(0.02, pos.y1 + 0.006, fields[fi][1], fontsize=8.5, fontweight="bold")
    fig.savefig(f"{OUT}/extras_for_call/example_fields.png", dpi=200); plt.close(fig)
