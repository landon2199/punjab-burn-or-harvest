"""Study block and season. Block: 10 km x 10 km in Sangrur district, UTM 43N (EPSG:32643)."""
CRS = "EPSG:32643"
X0, Y0 = 588460, 3328910           # lower-left corner (m)
SIZE = 10_000
BBOX_UTM = (X0, Y0, X0 + SIZE, Y0 + SIZE)
SEASON = ("2025-09-01", "2025-12-10")
S2_BANDS = ["B02", "B03", "B04", "B08", "B8A", "B11", "B12", "SCL"]
