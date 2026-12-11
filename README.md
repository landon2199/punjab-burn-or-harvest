# Burn or harvest? Crop-residue burning in Sangrur, Punjab, 2025

Take-home analysis: tell rice fields that burned their straw after the October-November 2025 harvest apart from fields
that were only harvested, in one 10 x 10 km block of Sangrur district, with free Sentinel-2 imagery, and compare the
result with NASA FIRMS VIIRS active fires.

**Block:** 588,460-598,460 E, 3,328,910-3,338,910 N, UTM 43N (EPSG:32643); centre 75.97 E, 30.13 N.

## Result
About 30 % of the rice land in the block (roughly 2,650 of 8,850 ha; plausible range 20 to 47 %) burned its straw after
the 2025 harvest. Sentinel-2 saw fresh char directly on 1,223 field segments (1,028 ha, 12 % of rice land), a minimum
because char lasts a day or two and clear images come every few days. A blind visual check of 60 random segments (30 per
mapped class) found 29 of 29 judgeable mapped-burned segments burned and 5 of 24 mapped harvested-only segments burned;
weighting by class area gives the 30 % (12 % + 88 % x 5/24, Wilson interval on 5/24). VIIRS fire points cannot confirm
single fields at this scale (burned and harvested segments are equally likely to have a fire point within 375 m), but
they confirm timing: 71 % of fire / burned-field pairs turn black 0 to 6 days after the fire, against 51 % (95 % range
42-60 %) with shuffled fire dates. All numbers: `results/metrics.json` and `results/label_check.json`.

## Method
0. `burnmap/blocks.py`: 10 x 10 km windows slid across Sangrur in 5 km steps; VIIRS fire points per window
   (15 Sep - 15 Dec 2025) and cropland share (Esri / Impact Observatory 2023 land cover). The block is the window with the
   second-most fire points (60; the top window, 72, is 91 % cropland against 93.5 %).
1. `burnmap/s2.py`: every Sentinel-2 L2A scene, 1 Sep to 10 Dec 2025, from Microsoft Planetary Computer, 10 m.
   Reflectance = (DN - 1000) / 10000 (processing baseline 04.00 and later).
2. `burnmap/features.py`: clear = scene classification 4, 5, 6 and more than 1 km from flagged cloud, cirrus or shadow.
3. `burnmap/fields.py`: Felzenszwalb segmentation of post-harvest SWIR1 and NIR dates (median segment 0.65 ha).
4. `burnmap/fieldstats.py`: per-segment, per-date band medians (segment at least 60 % clear that date).
5. `burnmap/classify.py`: rice-like (NDVI >= 0.65 in September, < 0.30 by end of November), harvest date
   (first NDVI < 0.35), burned = after harvest, NDVI < 0.30, SWIR1 (B11) < 0.15 and NBR2 = (B11 - B12)/(B11 + B12) < 0.05
   on at least one date. Char is black and flat across both SWIR bands; wet soil is dark but has high NBR2; straw is bright.
   Dates where fewer than half the segments are clear are dropped.
6. `burnmap/firms_check.py`: VIIRS S-NPP and NOAA-20 points from the FIRMS public country files (2025, India):
   proximity both ways with baselines, burned-share density around fires vs random points, and a timing permutation test.
7. `burnmap/landsat.py`, `burnmap/cross_sensor.py`: same rule on Landsat 8/9 Collection 2 L2 as a second sensor.
8. `burnmap/radar.py`, `burnmap/radar_test.py`: Sentinel-1 RTC VV/VH per field, AUC burned vs harvested by date.
9. `burnmap/sensitivity.py`: date window shifted by two weeks; darkness and flatness thresholds.
10. `burnmap/landcover.py`: the phenology rice mask checked against ESA WorldCover 2021 and Esri 2023 land cover.
11. `burnmap/markers.py`: burn markers from the time series. Fields lined up on their own harvest date; how long char
    stays visible (one image for 90 % of burned fields); a lasting NIR / BAI marker 15-40 days after harvest (straw
    gone), checked against fields only Landsat saw burn; separation (AUC) by index and day; a Gaussian mixture on the
    darkest post-harvest spectrum (no thresholds); `from_labels()` scores everything against blind visual labels.
12. `run.py`: runs steps 5-11 and writes `results/metrics.json`.
13. `burnmap/label_page.py`: the blind labelling page (60 random segments, class hidden); `burnmap/markers.py`
    `from_labels()` scores the map against the labels in `results/field_labels.csv` with `results/label_key.csv`.
14. `burnmap/make_figures.py`: the three figures; `burnmap/memo.py`: the two-page memo (DOCX and PDF, needs LibreOffice).

## Data you need (not in the repo)
- FIRMS VIIRS active fires, 2025, India, standard country files for S-NPP and NOAA-20 (no login), from
  https://firms.modaps.eosdis.nasa.gov/country/ , saved as `data/firms/viirs-snpp_2025_India.csv` and
  `data/firms/viirs-jpss1_2025_India.csv`.
- District and state outlines from OpenStreetMap (Nominatim), saved as `data/sangrur_osm.geojson` and
  `data/punjab_osm.geojson`, for example:
  `requests.get("https://nominatim.openstreetmap.org/search", params={"q": "Sangrur district, Punjab, India", "polygon_geojson": 1, "format": "geojson"}, headers={"User-Agent": "burnmap"})`
  (use `"state": "Punjab", "country": "India"` for the state).
- Sentinel-2, Landsat, Sentinel-1 and land cover are read from Microsoft Planetary Computer by the loaders (no login).

## How to run
1. Get the data above.
2. `python -m burnmap.blocks` (block choice), then the loaders: `python -m burnmap.s2`, `burnmap.features`,
   `burnmap.fields`, `burnmap.fieldstats`, `burnmap.landsat`, `burnmap.radar`.
3. `python run.py`, then `python -m burnmap.make_figures` and `python -m burnmap.memo`.
Outputs (figures, memo, labelling page) go to `outputs/`; set the environment variable `BURNMAP_OUT` to write elsewhere.
Environment: conda env with odc-stac, pystac-client, planetary-computer, xarray, zarr, geopandas, scikit-learn,
scikit-image, matplotlib, contextily (figures) and python-docx and pymupdf (memo).

## What the data cannot answer
Ground truth. The blind labels are visual reads of the same Sentinel-2 images, not field visits, so they check the
map's consistency, not its accuracy against the ground. A field check or near-daily very-high-resolution imagery
(PlanetScope, Airbus) would be needed to measure how many burns the 2 to 8 day Sentinel-2 gaps miss. Walker (2024)
measured 72 % missed with Sentinel-2 against ground data in Punjab.

## References
- Walker, K. (2024). Overcoming Common Pitfalls to Improve the Accuracy of Crop Residue Burning Measurement Based on
  Remote Sensing Data. Remote Sensing, 16(2), 342. https://doi.org/10.3390/rs16020342
- Liu, T., Marlier, M. E., Karambelas, A., Jain, M., Singh, S., Singh, M. K., Gautam, R., & DeFries, R. S. (2019). Missing
  emissions from post-monsoon agricultural fires in northwestern India: regional limitations of MODIS burned area and
  active fire products. Environmental Research Communications, 1, 011007. https://doi.org/10.1088/2515-7620/ab056c
- Arbain & Imasu (2025). Sensors, 25(17), 5588. https://doi.org/10.3390/s25175588 (dNBR threshold of 0.1).
