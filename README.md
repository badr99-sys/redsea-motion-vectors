# Red Sea Motion Vectors

A small, dependency-free Python tool for turning explicit, cited motion assumptions into GeoJSON displacement lines. It is designed for reproducible GIS experiments around the Red Sea, but it does not contain or infer real Red Sea motion data.

> This project is a geometry utility, not a plate-reconstruction model. The included CSV is synthetic test data. Do not interpret it as a measurement, a published velocity model, or a tectonic conclusion.

## Features

- Converts speed (mm/yr) and elapsed time (Ma) to displacement distance using `1 mm/yr × 1 Ma = 1 km`.
- Computes a spherical forward-geodesic endpoint from an explicit WGS 84 starting point and bearing.
- Preserves the input model name and data-source note in every GeoJSON feature.
- Validates coordinates, bearings, ages, and speeds; refuses to overwrite output unless asked.
- Uses only the Python standard library at runtime.

## Quick start

```bash
python3 tools/motion_vectors/make_vectors.py \
  tools/motion_vectors/examples/demo_vectors.csv \
  --output /tmp/motion-vectors.geojson
```

Open the result in QGIS, ArcGIS Pro, or another GeoJSON-capable GIS. A GeoJSON `LineString` has no guaranteed arrowhead styling; configure the arrow marker in your GIS.

## Input CSV

Required columns:

| Column | Meaning |
|---|---|
| `feature_id` | Stable identifier for the vector/location |
| `epoch_ma` | Elapsed time in millions of years, non-negative |
| `anchor_lon`, `anchor_lat` | Starting coordinate in WGS 84 degrees |
| `bearing_deg` | Initial bearing, clockwise from north, `0 ≤ bearing < 360` |
| `velocity_mm_yr` | Non-negative speed in mm/year; direction comes from the bearing |
| `model` | Motion model name/version used to choose the input values |
| `source` | Citation, URL, or provenance note for those values |

Example:

```csv
feature_id,epoch_ma,anchor_lon,anchor_lat,bearing_deg,velocity_mm_yr,model,source
synthetic-A,2,0,0,90,5,DEMO_SYNTHETIC_ONLY,not an observation
```

The example is synthetic and only demonstrates the file format. Replace it with values from a documented model before making scientific claims.

## Install as a command

```bash
python3 -m pip install .
redsea-motion-vectors input.csv --output output.geojson
```

Use `--force` only when intentionally replacing an existing output file.

## Scientific scope and limitations

- The script draws a displacement from values supplied by the user; it does not estimate a velocity, Euler pole, plate boundary, or tectonic model.
- It does not read GPlates `.rot` files, reconstruct polygons, interpolate epochs, or turn PB2002 into a past boundary. PB2002 is a present-day boundary reference only.
- A modern GNSS velocity must not be extrapolated over millions of years unless the chosen scientific model justifies that assumption.
- The endpoint is calculated on a spherical Earth (mean radius 6371.0088 km), not on the WGS 84 ellipsoid. For precision geodesy, use an ellipsoidal GIS/geodesic library and document the method.
- A vector crossing the antimeridian is rejected rather than emitted as a misleading single line. Split it with a dateline-aware workflow.
- Sinai's independent-plate status, any velocity, and any plate assignment must remain model-dependent and cited. This software makes no conclusion about Sinai.
- No real Red Sea measurements are bundled. All input data and interpretation remain the user's responsibility.

## Reproducibility and provenance

Keep the model/version, source citation, coordinate reference system, epoch, bearing convention, and velocity reference frame with every input. Cite the upstream data/model separately from this utility. Do not combine a rotation file with plate polygons from an incompatible model.

## Tests

```bash
python3 -m unittest discover -s tools/motion_vectors/tests -v
```

The tests cover unit conversion, spherical geodesic direction, zero displacement, invalid values, antimeridian handling, provenance retention, overwrite protection, and valid GeoJSON output.

## العربية

أداة Python صغيرة بلا اعتماديات خارجية تحوّل مدخلات صريحة وموثقة إلى خطوط إزاحة بصيغة GeoJSON. المثال المرفق اصطناعي للاختبار فقط، ولا يحتوي على قياسات حقيقية للبحر الأحمر.

تحسب الأداة المسافة من السرعة والعمر وفق `1 مم/سنة × 1 مليون سنة = 1 كم`، ثم تحسب نقطة النهاية على كرة نصف قطرها 6371.0088 كم، وتحفظ اسم النموذج والمصدر مع كل معلم. لا تستنتج الأداة حركة الصفائح، ولا تقرأ ملفات `.rot`، ولا تعيد بناء المضلعات أو الحدود. استخدم PB2002 للحدود الحالية فقط، ولا تمدّ سرعة GNSS حديثة إلى ملايين السنين إلا بتبرير علمي موثق. حالة سيناء والسرعة المنسوبة إليها تظلّ معتمدة على النموذج والمصدر.

شغّل الاختبارات بالأمر أعلاه، واستبدل بيانات العرض ببيانات حقيقية ذات مصدر ومنهج واضحين قبل أي استنتاج علمي.
