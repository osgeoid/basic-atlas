"""Measure what Chapter 7 says about loading tables and joining them.

  python-qgis.bat qgis/check_ch07.py

Prints: how QGIS reads `sleman_kecamatan_2025.csv` (BPS, semicolons and decimal commas) as a plain file and through
Delimited Text with and without the decimal comma; the join of that table to the kecamatan by name, with the total row
that is also called Sleman; and the join of the population table of the desa by code and by name, with the density.
The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import QgsApplication, QgsProject, QgsVectorLayer, QgsVectorLayerJoinInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "sample-data"
app = QgsApplication([], False)
app.initQgis()


def show(layer, label, rows=(0, 16, 17)):
    feats = list(layer.getFeatures())
    print(f"{label}: valid {layer.isValid()}, {len(feats)} rows; fields " + " | ".join(f"{f.name()} {f.typeName()}" for f in layer.fields()))
    for i in rows:
        if i < len(feats):
            print("   row", i + 1, [feats[i][n] for n in layer.fields().names()])


def delimited(options):
    uri = (DATA / "sleman_kecamatan_2025.csv").as_uri() + "?" + options
    return QgsVectorLayer(uri, "sleman_kecamatan_2025", "delimitedtext")


def join(target, source, target_field, source_field, prefix):
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(source)
    info.setJoinFieldName(source_field)
    info.setTargetFieldName(target_field)
    info.setPrefix(prefix)
    info.setUsingMemoryCache(True)
    target.addJoin(info)


def main():
    project = QgsProject.instance()
    show(QgsVectorLayer(str(DATA / "sleman_kecamatan_2025.csv"), "plain", "ogr"), "plain file (ogr)")
    show(delimited("delimiter=;&detectTypes=yes&geomType=none"), "delimited text, decimal point")
    bps = delimited("delimiter=;&decimalPoint=,&detectTypes=yes&geomType=none")
    show(bps, "delimited text, decimal comma")
    text = delimited("delimiter=;&detectTypes=no&geomType=none")
    show(text, "delimited text, types not detected", rows=(0,))
    from qgis.core import QgsExpression, QgsExpressionContext, QgsExpressionContextUtils
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(text))
    fix = {"Kepadatan": "to_real(replace(replace(\"Kepadatan\", '.', ''), ',', '.'))",
           "Penduduk": "to_real(replace(replace(\"Penduduk_ribu\", '.', ''), ',', '.')) * 1000"}
    totals = {k: 0 for k in fix}
    for i, f in enumerate(text.getFeatures()):
        context.setFeature(f)
        got = {k: QgsExpression(e).evaluate(context) for k, e in fix.items()}
        if i in (0, 16, 17):
            print("   fixed row", i + 1, f["Kecamatan"], got)
        if i < 17:
            totals["Penduduk"] += got["Penduduk"]
    print("   sum of the fixed Penduduk over the 17 kecamatan:", round(totals["Penduduk"]))
    bps = text
    project.addMapLayer(bps)

    kec = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    project.addMapLayer(kec)
    join(kec, bps, "WADMKC", "Kecamatan", "bps_")
    missing = [f["WADMKC"] for f in kec.getFeatures() if f["bps_Penduduk_ribu"] is None]
    print(f"kecamatan joined by name: {kec.featureCount()} kecamatan, {len(missing)} without a match {missing}")
    for f in kec.getFeatures():
        if f["WADMKC"] in ("Sleman", "Depok"):
            print(f"   {f['WADMKC']}: bps_Penduduk_ribu {f['bps_Penduduk_ribu']}, bps_Kepadatan {f['bps_Kepadatan']}, LUASWH {f['LUASWH']:.2f}")
    # the same join with the total row placed first
    lines = (DATA / "sleman_kecamatan_2025.csv").read_text(encoding="utf-8").splitlines()
    import tempfile
    moved = Path(tempfile.mkdtemp()) / "total_first.csv"
    moved.write_text("\n".join([lines[0], lines[-1]] + lines[1:-1]) + "\n", encoding="utf-8")
    first = QgsVectorLayer(moved.as_uri() + "?delimiter=;&detectTypes=no&geomType=none", "total_first", "delimitedtext")
    project.addMapLayer(first)
    kec2 = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan2", "ogr")
    project.addMapLayer(kec2)
    join(kec2, first, "WADMKC", "Kecamatan", "bps_")
    print("   with the total row first, kecamatan Sleman gets:", [f["bps_Penduduk_ribu"] for f in kec2.getFeatures() if f["WADMKC"] == "Sleman"])

    pop = QgsVectorLayer(str(DATA / "sleman_population_2025.csv") + "", "pop", "ogr")
    pop = delimited_pop = QgsVectorLayer((DATA / "sleman_population_2025.csv").as_uri() + "?delimiter=,&detectTypes=yes&geomType=none", "population_2025", "delimitedtext")
    show(delimited_pop, "population table through Delimited Text", rows=(0,))
    project.addMapLayer(pop)
    for target_field, source_field in (("KDEPUM", "kode_wil"), ("WADMKD", "kal_kel")):
        desa = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
        project.addMapLayer(desa)
        join(desa, pop, target_field, source_field, "pop_")
        missing = [f["WADMKD"] for f in desa.getFeatures() if f["pop_jml"] is None]
        print(f"desa joined on {target_field} = {source_field}: {len(missing)} of {desa.featureCount()} without a match {missing}")
        if target_field == "KDEPUM":
            names = [f["WADMKD"] for f in desa.getFeatures()]
            print("   desa names used twice:", sorted({n for n in names if names.count(n) > 1}))
            dens = sorted(((f["pop_jml"] / f["LUASWH"], f["WADMKD"], f["WADMKC"]) for f in desa.getFeatures()), reverse=True)
            print("   people per km2, highest:", [(n, k, round(d)) for d, n, k in dens[:3]], "lowest:", [(n, k, round(d)) for d, n, k in dens[-2:]])
            total = sum(f["pop_jml"] for f in desa.getFeatures())
            area = sum(f["LUASWH"] for f in desa.getFeatures())
            print(f"   Sleman: {total} people on {area:.2f} km2 = {total / area:.0f} per km2")
            print("   joined field names:", [n for n in desa.fields().names() if n.startswith("pop_")])


main()
app.exitQgis()
