"""Measure what Chapter 8 says about selections and summaries.

  python-qgis.bat qgis/check_ch08.py

With the population joined to `desa` as in Chapter 7, prints: the desa selected by `"kepadatan" > 3000`; the
hospitals of OpenStreetMap and the desa that contain one; the population per kecamatan by the registry (Statistics
by categories) against BPS (L50); and the mean of the 86 densities and shares of women against the values for
Sleman as a whole. The numbers are in the ledger.
"""
import statistics
import sys
from pathlib import Path

from qgis.core import (QgsApplication, QgsProcessingFeatureSourceDefinition, QgsExpression, QgsFeatureRequest, QgsField, QgsProject, QgsVectorLayer,
                       QgsVectorLayerJoinInfo)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "sample-data"
app = QgsApplication([], False)
app.initQgis()
sys.path.append(str(Path(QgsApplication.pkgDataPath()) / "python" / "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()


def main():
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

    desa.selectByExpression('"kepadatan" > 3000')
    chosen = desa.selectedFeatures()
    print(f'"kepadatan" > 3000: {len(chosen)} desa, {sum(f["pop_jml"] for f in chosen):,} people, '
          f'{sum(f["LUASWH"] for f in chosen):.2f} km2; in kecamatan {sorted({f["WADMKC"] for f in chosen})}')
    desa.removeSelection()

    facilities = QgsVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=facilities", "facilities", "ogr")
    project.addMapLayer(facilities)
    facilities.selectByExpression("\"amenity\" = 'hospital'")
    print("hospitals:", facilities.selectedFeatureCount())
    processing.run("native:selectbylocation", {"INPUT": desa, "PREDICATE": [1], "INTERSECT": QgsProcessingFeatureSourceDefinition(facilities.id(), selectedFeaturesOnly=True), "METHOD": 0})
    with_h = desa.selectedFeatures()
    print(f"desa that contain a selected hospital: {len(with_h)}, {sum(f['pop_jml'] for f in with_h):,} people")
    inside = sum(1 for h in facilities.selectedFeatures() if any(d.geometry().contains(h.geometry()) for d in desa.getFeatures()))
    print(f"hospitals inside a desa of Sleman: {inside} of {facilities.selectedFeatureCount()}")
    desa.invertSelection()
    without = desa.selectedFeatures()
    print(f"after Invert selection: {len(without)} desa, {sum(f['pop_jml'] for f in without):,} people")
    desa.removeSelection()

    out = processing.run("qgis:statisticsbycategories", {"INPUT": desa, "VALUES_FIELD_NAME": "pop_jml", "CATEGORIES_FIELD_NAME": ["WADMKC"], "OUTPUT": "memory:"})["OUTPUT"]
    print("statistics by categories fields:", out.fields().names())
    bps = {}
    for line in (DATA / "sleman_kecamatan_2025.csv").read_text(encoding="utf-8").splitlines()[1:18]:
        name, people = line.split(";")[:2]
        bps[name] = float(people.replace(".", "").replace(",", ".")) * 1000
    rows = sorted(((f["WADMKC"], int(f["sum"]), int(f["count"])) for f in out.getFeatures()), key=lambda r: r[1] - bps[r[0]])
    for name, total, count in rows:
        print(f"   {name}: {count} desa, registry {total:,}, BPS {bps[name]:,.0f}, difference {total - bps[name]:+,.0f} ({(total - bps[name]) / bps[name]:+.1%})")
    print(f"   sum: registry {sum(r[1] for r in rows):,}, BPS {sum(bps.values()):,.0f}")

    feats = list(desa.getFeatures())
    dens = [f["kepadatan"] for f in feats]
    people = sum(f["pop_jml"] for f in feats)
    area = sum(f["LUASWH"] for f in feats)
    print(f"density: mean of the 86 desa {statistics.mean(dens):,.1f}, median {statistics.median(dens):,.1f}, Sleman {people / area:,.1f}")
    women = [f["pop_p"] * 100 / f["pop_jml"] for f in feats]
    print(f"women %: mean of the 86 desa {statistics.mean(women):.3f}, Sleman {sum(f['pop_p'] for f in feats) * 100 / people:.3f}")
    print(f"women %: lowest {min(women):.2f}, highest {max(women):.2f}")
    areas = [f["LUASWH"] for f in feats]
    print(f"Pearson correlation of area and density over the 86 desa: {statistics.correlation(areas, dens):.2f}")
    small = [f for f in feats if f["LUASWH"] < statistics.median(areas)]
    print(f"the 43 smaller desa: mean density {statistics.mean(f['kepadatan'] for f in small):,.0f}; the 43 larger: "
          f"{statistics.mean(f['kepadatan'] for f in feats if f not in small):,.0f}")
    alg = QgsApplication.processingRegistry().algorithmById("native:selectbylocation")
    print(f"Select by location: name '{alg.displayName()}', group '{alg.group()}'; statistics by categories group "
          f"'{QgsApplication.processingRegistry().algorithmById('qgis:statisticsbycategories').group()}'")
    stats = processing.run("native:basicstatisticsforfields", {"INPUT_LAYER": desa, "FIELD_NAME": "kepadatan"})
    print("basic statistics of kepadatan:", {k: round(v, 1) for k, v in stats.items() if k in ("MEAN", "SUM", "COUNT", "MIN", "MAX", "MEDIAN")})
    big = [f for f in feats if f["kepadatan"] > 3000]
    print(f"desa above 3000: {len(big)} of 86 desa hold {sum(f['pop_jml'] for f in big) / people:.1%} of the people on {sum(f['LUASWH'] for f in big) / area:.1%} of the land")


main()
app.exitQgis()
