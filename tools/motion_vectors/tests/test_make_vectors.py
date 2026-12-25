import json
import tempfile
import unittest
from pathlib import Path

from tools.motion_vectors.make_vectors import (
    calculate_distance_km,
    destination_point,
    read_csv_features,
    write_geojson,
)


class MotionVectorTests(unittest.TestCase):
    def test_unit_conversion_one_mm_per_year_for_one_ma_is_one_km(self):
        self.assertEqual(calculate_distance_km(1, 1), 1)

    def test_geodesic_eastward_endpoint(self):
        end_lon, end_lat = destination_point(0, 0, 90, 111.1950802335)
        self.assertAlmostEqual(end_lon, 1.0, places=3)
        self.assertAlmostEqual(end_lat, 0.0, places=6)

    def test_zero_distance_keeps_anchor(self):
        self.assertEqual(destination_point(35, 25, 0, 0), (35.0, 25.0))

    def test_negative_speed_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            calculate_distance_km(-1, 2)

    def test_invalid_bearing_rejected(self):
        with self.assertRaisesRegex(ValueError, "bearing"):
            destination_point(0, 0, 360, 1)

    def test_antimeridian_crossing_rejected(self):
        with self.assertRaisesRegex(ValueError, "antimeridian"):
            destination_point(179, 0, 90, 300)

    def test_csv_feature_preserves_provenance_and_distance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "input.csv"
            csv_path.write_text(
                "feature_id,epoch_ma,anchor_lon,anchor_lat,bearing_deg,velocity_mm_yr,model,source\n"
                "site-1,2,0,0,90,5,MODEL-X,https://example.org/source\n",
                encoding="utf-8",
            )
            features = read_csv_features(csv_path)
            feature = features[0]
            self.assertEqual(feature["properties"]["distance_km"], 10)
            self.assertEqual(feature["properties"]["model"], "MODEL-X")
            self.assertEqual(feature["properties"]["source"], "https://example.org/source")
            self.assertEqual(feature["geometry"]["type"], "LineString")

    def test_output_file_is_not_overwritten_without_force(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "vectors.geojson"
            output.write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                write_geojson([], output)
            self.assertEqual(output.read_text(encoding="utf-8"), "keep")

    def test_geojson_write_is_valid(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "input.csv"
            output_path = Path(temp_dir) / "out.geojson"
            csv_path.write_text(
                "feature_id,epoch_ma,anchor_lon,anchor_lat,bearing_deg,velocity_mm_yr,model,source\n"
                "site-1,2,0,0,90,5,MODEL-X,source\n",
                encoding="utf-8",
            )
            result = write_geojson(read_csv_features(csv_path), output_path)
            data = json.loads(result.read_text(encoding="utf-8"))
            self.assertEqual(data["type"], "FeatureCollection")
            self.assertEqual(len(data["features"]), 1)


if __name__ == "__main__":
    unittest.main()
