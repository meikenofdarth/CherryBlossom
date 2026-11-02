"""Compute geographic features for all 20 JMA daily-weather stations.

Outputs:
    data/station_geography.csv — one row per station with:
        Site Name, Latitude, Longitude, Elevation_m,
        Coast_Distance_km (intentionally missing until a vetted GIS coastline is used),
        Coast_Distance_Rough_km, Coast_Bearing_deg, Coast_Distance_Status

Elevation values are Open-Meteo grid-elevation estimates, not verified JMA
station elevations. The embedded coastline is a hand-built waypoint trace,
not a validated GIS coastline. Its distances are retained only as rough
exploratory values; do not use them for inference. In particular, the trace
can pass inland or bridge islands/coast segments. A vetted coastline dataset
is required before coastal distance or coastal classification is analyzed.

Run:
    python3 scripts/compute_station_geography.py
"""

from pathlib import Path
import math
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------------------
# 1.  Load station metadata
# ---------------------------------------------------------------------------
coords = pd.read_csv(ROOT / "data/JMA-kaggle_dataest/station_coords_template.csv")
ids = pd.read_csv(ROOT / "data/jma_daily_station_ids.csv")
stations = ids[["Site Name"]].merge(coords, on="Site Name", how="left")

# Elevations from Open-Meteo multivar where available
multivar = ROOT / "data/openmeteo_multivar_nov_may.csv"
if multivar.exists():
    mv = pd.read_csv(multivar, usecols=["Site Name", "Elevation_m"])
    elev = mv.groupby("Site Name")["Elevation_m"].first().reset_index()
    stations = stations.merge(elev, on="Site Name", how="left")
else:
    stations["Elevation_m"] = np.nan
stations["Elevation_Source"] = np.where(
    stations["Elevation_m"].notna(), "Open-Meteo grid metadata", "missing")

# ---------------------------------------------------------------------------
# 2.  Simplified Japanese coastline for distance computation
# ---------------------------------------------------------------------------
# Approximate, hand-built waypoints around the main islands. This trace is not
# a validated GIS coastline and is retained only to expose rough exploratory
# estimates. It must not be used for coastal inference or classification.

JAPAN_COAST = [
    # Hokkaido (clockwise from Cape Soya)
    (45.52, 141.94), (45.40, 141.68), (45.33, 141.04), (44.93, 142.46),
    (44.37, 143.33), (44.02, 144.27), (43.38, 145.59), (43.08, 145.82),
    (42.97, 144.73), (42.30, 143.35), (42.07, 142.93), (42.30, 140.97),
    (41.77, 140.72), (41.42, 140.21), (41.78, 140.36), (42.00, 140.43),
    (42.33, 140.00), (42.68, 139.83), (43.07, 140.34), (43.17, 140.73),
    (43.37, 141.04), (43.37, 141.64), (43.72, 141.39), (44.14, 141.65),
    (44.37, 141.69), (44.72, 141.78), (45.05, 141.75), (45.52, 141.94),
    # Honshu — Sea of Japan side (clockwise from Shimokita → southwest)
    (41.53, 140.91), (41.28, 141.18), (40.52, 139.84), (40.21, 139.96),
    (39.95, 139.88), (39.72, 140.10), (39.87, 139.74), (39.55, 139.93),
    (39.10, 139.90), (38.90, 139.81), (38.55, 139.49), (38.27, 139.32),
    (37.95, 138.88), (37.54, 138.48), (37.07, 137.98), (36.77, 137.06),
    (36.28, 136.22), (35.72, 136.01), (35.60, 135.32), (35.47, 135.12),
    (35.25, 135.16), (35.05, 135.77), (34.65, 135.15), (34.58, 135.01),
    (34.27, 134.17), (34.22, 133.56), (34.35, 132.32), (34.07, 131.06),
    (33.95, 130.94), (33.75, 130.72), (33.58, 130.40),
    # Honshu — San'in/Sea of Japan side going back northeast
    (33.90, 130.87),
    (34.03, 131.06), (34.39, 131.42), (34.68, 131.82), (35.08, 132.07),
    (35.43, 132.77), (35.47, 133.07), (35.53, 133.94), (35.62, 134.23),
    (35.68, 134.77), (35.77, 135.16), (36.33, 136.27), (36.97, 137.20),
    (37.43, 138.52), (37.95, 139.43), (38.33, 139.43), (38.73, 139.62),
    (38.97, 139.83), (39.22, 139.90), (39.72, 140.00), (39.78, 139.92),
    (40.22, 139.86), (40.53, 139.90), (40.95, 140.42), (41.07, 140.79),
    (41.53, 140.91),
    # Honshu — Pacific side (Shimokita → Sendai → Tokyo → Shizuoka → Osaka)
    (41.28, 141.18), (40.88, 141.58), (40.53, 141.55), (40.22, 141.68),
    (39.63, 141.98), (39.27, 141.95), (38.77, 141.65), (38.43, 141.30),
    (38.30, 141.03), (38.10, 140.88), (37.85, 140.90), (37.40, 141.00),
    (36.97, 140.88), (36.78, 140.83), (36.37, 140.62), (35.93, 140.87),
    (35.77, 140.87), (35.30, 140.33), (35.25, 139.95), (35.13, 139.83),
    (35.32, 139.63), (35.45, 139.65), (35.63, 139.77), (35.47, 139.37),
    (35.28, 139.17), (35.22, 139.10), (35.15, 139.08), (35.08, 139.08),
    (35.10, 138.90), (34.97, 138.52), (34.95, 138.41), (34.78, 138.22),
    (34.63, 138.10), (34.60, 137.62), (34.67, 137.02), (34.63, 136.97),
    (34.73, 136.87), (34.72, 136.57), (34.52, 136.82), (34.37, 136.87),
    (34.27, 136.72), (34.17, 136.18), (33.97, 136.10), (33.88, 135.82),
    (33.53, 135.78), (33.47, 135.73), (33.68, 135.42), (33.90, 135.20),
    (34.17, 135.10), (34.27, 134.97), (34.38, 134.87), (34.58, 135.01),
    # Shikoku (clockwise from NE)
    (34.23, 134.64), (34.38, 134.58), (34.13, 134.10), (33.88, 133.67),
    (33.57, 133.55), (33.27, 133.17), (33.03, 132.72), (32.97, 132.50),
    (33.22, 132.57), (33.37, 132.67), (33.55, 132.78), (33.83, 133.20),
    (33.97, 133.57), (34.15, 134.16), (34.23, 134.64),
    # Kyushu (clockwise from NE)
    (33.93, 131.04), (33.73, 131.57), (33.27, 131.67), (32.77, 131.77),
    (32.58, 131.67), (31.93, 131.42), (31.43, 131.27), (31.27, 130.77),
    (31.17, 130.62), (31.37, 130.47), (31.57, 130.53), (32.03, 130.17),
    (32.33, 130.23), (32.58, 130.03), (32.73, 129.72), (33.00, 129.73),
    (33.23, 129.68), (33.38, 129.78), (33.57, 130.18), (33.58, 130.38),
    (33.77, 130.72), (33.93, 131.04),
]


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance between two points in km."""
    R = 6371.0
    lat1, lon1, lat2, lon2 = [math.radians(x) for x in [lat1, lon1, lat2, lon2]]
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    return R * 2 * math.asin(math.sqrt(a))


def bearing_deg(lat1, lon1, lat2, lon2):
    """Initial bearing from point 1 to point 2 in degrees."""
    lat1, lon1, lat2, lon2 = [math.radians(x) for x in [lat1, lon1, lat2, lon2]]
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def nearest_coast_distance(lat, lon, coastline):
    """Find distance to nearest coastline segment (point-to-segment, great-circle approx)."""
    min_dist = float("inf")
    min_bearing = 0
    min_coast_lat, min_coast_lon = 0, 0

    # Check distance to every coastline point (sufficient at this resolution)
    for clat, clon in coastline:
        d = haversine_km(lat, lon, clat, clon)
        if d < min_dist:
            min_dist = d
            min_coast_lat = clat
            min_coast_lon = clon
            min_bearing = bearing_deg(lat, lon, clat, clon)

    # Also check interpolated midpoints of each segment for better accuracy
    for i in range(len(coastline) - 1):
        lat1, lon1 = coastline[i]
        lat2, lon2 = coastline[i + 1]
        # Skip if segment endpoints are very far from station
        if (haversine_km(lat, lon, lat1, lon1) > 200 and
                haversine_km(lat, lon, lat2, lon2) > 200):
            continue
        # Interpolate at 10 internal points
        for t in np.linspace(0.1, 0.9, 9):
            mlat = lat1 + t * (lat2 - lat1)
            mlon = lon1 + t * (lon2 - lon1)
            d = haversine_km(lat, lon, mlat, mlon)
            if d < min_dist:
                min_dist = d
                min_coast_lat = mlat
                min_coast_lon = mlon
                min_bearing = bearing_deg(lat, lon, mlat, mlon)

    return min_dist, min_bearing


# ---------------------------------------------------------------------------
# 3.  Compute geographic features
# ---------------------------------------------------------------------------
print("Computing coastal distances...")
coast_dists = []
coast_bearings = []
for _, row in stations.iterrows():
    d, b = nearest_coast_distance(row["Latitude"], row["Longitude"], JAPAN_COAST)
    coast_dists.append(round(d, 1))
    coast_bearings.append(round(b, 1))
    print(f"  {row['Site Name']:12s}  coast={d:6.1f} km  bearing={b:5.1f}°")

stations["Coast_Distance_Rough_km"] = coast_dists
stations["Coast_Bearing_deg"] = coast_bearings
stations["Coast_Distance_km"] = np.nan
stations["Is_Coastal"] = pd.NA
stations["Coast_Distance_Status"] = "unvalidated hand-built waypoint trace; exclude from inference"

# ---------------------------------------------------------------------------
# 4.  Save
# ---------------------------------------------------------------------------
out = ROOT / "data/station_geography.csv"
stations.to_csv(out, index=False)
print(f"\nSaved {len(stations)} stations to {out.relative_to(ROOT)}")
print()
print(stations[["Site Name", "Latitude", "Longitude", "Elevation_m",
                "Coast_Distance_Rough_km", "Coast_Distance_Status"]].to_string(index=False))
