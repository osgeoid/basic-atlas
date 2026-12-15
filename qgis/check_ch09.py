"""Measure what Chapter 9 says about categorized and graduated symbols.

  python-qgis.bat qgis/check_ch09.py

With the population joined to `desa` as in Chapter 7, prints: the categories of `Status`; the five classes of
`kepadatan` by each classification method of QGIS, with the number of desa in each; the classes of `pop_jml`; the
desa that a map of counts and a map of densities put in different places; and the colour ramps the chapter names.
The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsCategorizedSymbolRenderer, QgsField, QgsGraduatedSymbolRenderer, QgsProject,
                       QgsStyle, QgsSymbol, QgsVectorLayer, QgsVectorLayerJoinInfo)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "sample-data"
app = QgsApplication([], False)
app.initQgis()


def desa_layer():
    project = QgsProject.instance()
    pop = QgsVectorLayer((DATA / "sleman_population_2025.csv").as_uri() + "?delimiter=,&detectTypes=yes&geomType=none", "population_2025", "delimitedtext")
    desa = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    project.addMapLayers([pop, desa])
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(pop)
    info.setJoinFieldName("kode_wil")
    info.setTargetFieldName("KDEPUM")
    info.setPrefix("pop_")
    info.setJoinFieldNamesSubset(["l", "p", "jml"])
    info.setUsingMemoryCache(True)
    desa.addJoin(info)
    desa.addExpressionField('"pop_jml" / "LUASWH"', QgsField("kepadatan", QMetaType.Type.Double))
    return desa


def classes(desa, field, method, n=5):
    renderer = QgsGraduatedSymbolRenderer(field)
    renderer.setSourceSymbol(QgsSymbol.defaultSymbol(desa.geometryType()))
    renderer.setClassificationMethod(QgsApplication.classificationMethodRegistry().method(method))
    renderer.updateClasses(desa, n)
    values = [f[field] for f in desa.getFeatures()]
    out = []
    for i, r in enumerate(renderer.ranges()):
        low = r.lowerValue()
        count = sum(1 for v in values if (low <= v if i == 0 else low < v) and v <= r.upperValue())
        out.append(f"{low:,.0f}-{r.upperValue():,.0f} ({count})")
    return renderer, out


def main():
    desa = desa_layer()
    print("classification methods:", QgsApplication.classificationMethodRegistry().methodNames())
    cat = QgsCategorizedSymbolRenderer("Status", [])
    values = [f["Status"] for f in desa.getFeatures()]
    print("Status categories:", {v: values.count(v) for v in sorted(set(values))})
    for method in ("EqualInterval", "Quantile", "Jenks", "Pretty", "StdDev"):
        _, out = classes(desa, "kepadatan", method)
        print(f"kepadatan, {method}: " + " | ".join(out))
    _, out = classes(desa, "pop_jml", "Quantile")
    print("pop_jml, Quantile: " + " | ".join(out))

    feats = list(desa.getFeatures())
    by_count = sorted(feats, key=lambda f: f["pop_jml"], reverse=True)
    by_dens = sorted(feats, key=lambda f: f["kepadatan"], reverse=True)
    top_count = {f["WADMKD"] for f in by_count[:17]}
    top_dens = {f["WADMKD"] for f in by_dens[:17]}
    print(f"top fifth by count and by density share {len(top_count & top_dens)} of 17 desa")
    for name in sorted(top_count - top_dens):
        f = next(x for x in feats if x["WADMKD"] == name)
        print(f"   in the top fifth by count only: {name} ({f['WADMKC']}) {f['pop_jml']:,} people, {f['LUASWH']:.2f} km2, {f['kepadatan']:,.0f}/km2, density rank {by_dens.index(f) + 1}")
    for name in sorted(top_dens - top_count):
        f = next(x for x in feats if x["WADMKD"] == name)
        print(f"   in the top fifth by density only: {name} ({f['WADMKC']}) {f['pop_jml']:,} people, {f['LUASWH']:.2f} km2, {f['kepadatan']:,.0f}/km2, count rank {by_count.index(f) + 1}")
    names = QgsStyle.defaultStyle().colorRampNames()
    print("colour ramps:", len(names), [n for n in names if n in ("Reds", "OrRd", "YlOrRd", "Spectral", "Viridis", "Blues", "RdYlGn", "Turbo")])


main()
app.exitQgis()
