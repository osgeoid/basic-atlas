"""Measure what Chapter 6 says about attribute tables.

  python-qgis.bat qgis/check_ch06.py

Prints: the fields of `desa` with their types; the largest and smallest desa by `LUASWH`; the desa of the filter
"WADMKC" = 'Depok'; how QGIS reads `sleman_population_2025.csv` when it is opened like any other file (types, and
the order of `jml` sorted as text and as numbers); and the types after the Refactor fields tool. The numbers are in
the ledger.
"""
import sys
from pathlib import Path

from qgis.core import QgsApplication, QgsExpression, QgsFeatureRequest, QgsVectorLayer

ROOT = Path(__file__).resolve().parents[1]
app = QgsApplication([], False)
app.initQgis()
sys.path.append(str(Path(QgsApplication.pkgDataPath()) / "python" / "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()


def main():
    desa = QgsVectorLayer(f"{ROOT / 'sample-data' / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    fields = desa.fields()
    print(f"desa: {desa.featureCount()} features, {fields.count()} fields")
    print("  " + " | ".join(f"{f.name()} {f.typeName()}" for f in fields))
    rows = sorted(desa.getFeatures(), key=lambda f: f["LUASWH"])
    print(f"  LUASWH smallest: {rows[0]['WADMKD']} ({rows[0]['WADMKC']}) {rows[0]['LUASWH']:.2f}; largest: {rows[-1]['WADMKD']} ({rows[-1]['WADMKC']}) {rows[-1]['LUASWH']:.2f}")
    depok = [f["WADMKD"] for f in desa.getFeatures(QgsFeatureRequest(QgsExpression("\"WADMKC\" = 'Depok'")))]
    print(f"  filter \"WADMKC\" = 'Depok': {len(depok)} desa: {', '.join(sorted(depok))}")
    lower = [f["WADMKD"] for f in desa.getFeatures(QgsFeatureRequest(QgsExpression("\"WADMKC\" = 'depok'")))]
    print(f"  filter \"WADMKC\" = 'depok' (small d): {len(lower)} desa")

    csv = ROOT / "sample-data" / "sleman_population_2025.csv"
    table = QgsVectorLayer(str(csv), "sleman_population_2025", "ogr")
    print(f"csv opened like any file: provider {table.providerType()}, {table.featureCount()} rows, geometry {table.isSpatial()}")
    print("  " + " | ".join(f"{f.name()} {f.typeName()}" for f in table.fields()))
    rows = list(table.getFeatures())
    as_text = sorted(rows, key=lambda f: str(f["jml"]), reverse=True)
    as_number = sorted(rows, key=lambda f: int(f["jml"]), reverse=True)
    print("  jml sorted as text, from the top: " + ", ".join(f"{f['kal_kel']} {f['jml']}" for f in as_text[:4]))
    print("  jml sorted as numbers, from the top: " + ", ".join(f"{f['kal_kel']} {f['jml']}" for f in as_number[:4]))
    where = [i for i, f in enumerate(as_text) if f["kal_kel"] == as_number[0]["kal_kel"]][0]
    print(f"  the largest desa ({as_number[0]['kal_kel']}) is row {where + 1} of {len(rows)} when sorted as text")
    print("  sum of jml as numbers:", sum(int(f["jml"]) for f in rows))

    mapping = [{"expression": f'"{n}"', "name": n, "type": t, "length": length, "precision": 0}
               for n, t, length in (("kode_wil", 10, 13), ("kal_kel", 10, 40), ("kec_kapn", 10, 40), ("l", 2, 0), ("p", 2, 0), ("jml", 2, 0))]
    out = processing.run("native:refactorfields", {"INPUT": table, "FIELDS_MAPPING": mapping, "OUTPUT": "memory:"})["OUTPUT"]
    print("refactored: " + " | ".join(f"{f.name()} {f.typeName()}" for f in out.fields()))
    top = sorted(out.getFeatures(), key=lambda f: f["jml"], reverse=True)[0]
    print(f"  largest jml after refactor: {top['kal_kel']} {top['jml']}; kode_wil kept as {top['kode_wil']}")

    from osgeo import gdal
    options = gdal.GetDriverByName("CSV").GetMetadataItem("DMD_OPENOPTIONLIST")
    print("GDAL", gdal.__version__, "CSV option:", next(line for line in options.split("<Option ") if line.startswith("name='AUTODETECT_TYPE'")).strip())


main()
app.exitQgis()
