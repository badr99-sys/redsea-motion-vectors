#!/usr/bin/env python3
"""Create geodesic motion-vector lines from an explicit CSV model.

This tool does not infer plate motion or reconstruct plate polygons. Each CSV
row must provide its own bearing, speed, epoch, model name, and source.
"""

import argparse
import csv
import json
import math
import os
import sys
import tempfile
from pathlib import Path

EARTH_RADIUS_KM = 6371.0088
REQUIRED_COLUMNS = (
    "feature_id",
    "epoch_ma",
    "anchor_lon",
    "anchor_lat",
    "bearing_deg",
    "velocity_mm_yr",
    "model",
    "source",
)


def _finite_number(value, field, row_number):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("row {}: {!r} must be a number".format(row_number, field))
    if not math.isfinite(number):
        raise ValueError("row {}: {!r} must be finite".format(row_number, field))
    return number


def calculate_distance_km(velocity_mm_yr, age_ma):
    """Return displacement in km using 1 mm/yr × 1 Ma = 1 km."""
    velocity = float(velocity_mm_yr)
    age = float(age_ma)
    if not math.isfinite(velocity) or velocity < 0:
        raise ValueError("velocity_mm_yr must be finite and non-negative")
    if not math.isfinite(age) or age < 0:
        raise ValueError("epoch_ma must be finite and non-negative")
    return velocity * age


def destination_point(lon_deg, lat_deg, bearing_deg, distance_km):
    """Calculate an endpoint on a spherical Earth using a forward geodesic."""
    lon = float(lon_deg)
    lat = float(lat_deg)
    bearing = float(bearing_deg)
    distance = float(distance_km)
    if not all(math.isfinite(value) for value in (lon, lat, bearing, distance)):
        raise ValueError("coordinates, bearing, and distance must be finite")
    if not -180.0 <= lon <= 180.0:
        raise ValueError("longitude must be between -180 and 180 degrees")
    if not -90.0 <= lat <= 90.0:
        raise ValueError("latitude must be between -90 and 90 degrees")
    if not 0.0 <= bearing < 360.0:
        raise ValueError("bearing must be in [0, 360) degrees clockwise from north")
    if distance < 0:
        raise ValueError("distance_km must be non-negative")

    phi1 = math.radians(lat)
    lam1 = math.radians(lon)
    theta = math.radians(bearing)
    angular_distance = distance / EARTH_RADIUS_KM

    sin_phi2 = (
        math.sin(phi1) * math.cos(angular_distance)
        + math.cos(phi1) * math.sin(angular_distance) * math.cos(theta)
    )
    phi2 = math.asin(max(-1.0, min(1.0, sin_phi2)))
    lam2 = lam1 + math.atan2(
        math.sin(theta) * math.sin(angular_distance) * math.cos(phi1),
        math.cos(angular_distance) - math.sin(phi1) * math.sin(phi2),
    )
    end_lon = (math.degrees(lam2) + 540.0) % 360.0 - 180.0
    end_lat = math.degrees(phi2)

    # A single GeoJSON LineString would draw the long way across the map when
    # a vector crosses the antimeridian. Stop rather than emit a misleading line.
    if abs(end_lon - lon) > 180.0:
        raise ValueError(
            "vector crosses the antimeridian; split or export it with a dateline-aware GIS workflow"
        )
    return end_lon, end_lat


def _build_feature(row, row_number):
    feature_id = (row.get("feature_id") or "").strip()
    model = (row.get("model") or "").strip()
    source = (row.get("source") or "").strip()
    if not feature_id:
        raise ValueError("row {}: feature_id is required".format(row_number))
    if not model:
        raise ValueError("row {}: model is required".format(row_number))
    if not source:
        raise ValueError("row {}: source is required".format(row_number))

    age = _finite_number(row.get("epoch_ma"), "epoch_ma", row_number)
    lon = _finite_number(row.get("anchor_lon"), "anchor_lon", row_number)
    lat = _finite_number(row.get("anchor_lat"), "anchor_lat", row_number)
    bearing = _finite_number(row.get("bearing_deg"), "bearing_deg", row_number)
    velocity = _finite_number(row.get("velocity_mm_yr"), "velocity_mm_yr", row_number)

    distance = calculate_distance_km(velocity, age)
    end_lon, end_lat = destination_point(lon, lat, bearing, distance)
    if not -180.0 <= lon <= 180.0:
        raise ValueError("row {}: anchor_lon must be between -180 and 180".format(row_number))
    if not -90.0 <= lat <= 90.0:
        raise ValueError("row {}: anchor_lat must be between -90 and 90".format(row_number))

    return {
        "type": "Feature",
        "geometry": {
            "type": "LineString",
            "coordinates": [[lon, lat], [end_lon, end_lat]],
        },
        "properties": {
            "feature_id": feature_id,
            "epoch_ma": age,
            "bearing_deg": bearing,
            "velocity_mm_yr": velocity,
            "distance_km": distance,
            "model": model,
            "source": source,
            "method": "spherical forward geodesic; distance_km = velocity_mm_yr * epoch_ma",
        },
    }


def read_csv_features(csv_path):
    features = []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV is empty or has no header")
        missing = [name for name in REQUIRED_COLUMNS if name not in reader.fieldnames]
        if missing:
            raise ValueError("CSV is missing required columns: {}".format(", ".join(missing)))
        for row_number, row in enumerate(reader, start=2):
            if not any((value or "").strip() for value in row.values()):
                continue
            features.append(_build_feature(row, row_number))
    if not features:
        raise ValueError("CSV contains no data rows")
    return features


def write_geojson(features, output_path, force=False):
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and not force:
        raise FileExistsError("output already exists; use --force to replace it: {}".format(output))
    payload = {
        "type": "FeatureCollection",
        "name": "explicit-motion-vectors",
        "description": (
            "Model-driven geodesic vectors. These lines are not plate boundaries or a plate reconstruction."
        ),
        "features": features,
    }
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=str(output.parent), delete=False
        ) as handle:
            temp_path = handle.name
            json.dump(payload, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
        if output.exists() and not force:
            raise FileExistsError("output already exists; use --force to replace it: {}".format(output))
        os.replace(temp_path, str(output))
        temp_path = None
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Create GeoJSON geodesic vectors from explicit model CSV rows."
    )
    parser.add_argument("input_csv", help="CSV with model, source, bearing, speed, and epoch")
    parser.add_argument("--output", required=True, help="Output GeoJSON file")
    parser.add_argument(
        "--force", action="store_true", help="replace an existing output GeoJSON file"
    )
    args = parser.parse_args(argv)

    input_path = Path(args.input_csv).resolve()
    output_path = Path(args.output).resolve()
    if input_path == output_path:
        parser.error("input CSV and output GeoJSON must be different files")

    try:
        features = read_csv_features(input_path)
        result = write_geojson(features, output_path, force=args.force)
    except (OSError, ValueError) as exc:
        print("error: {}".format(exc), file=sys.stderr)
        return 2

    print("Wrote {} vectors to {}".format(len(features), result))
    print("Each feature preserves its model/source and reports distance_km.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
