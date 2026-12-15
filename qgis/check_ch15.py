"""Measure what Chapter 15 says about the print layout, the atlas, its export and packaging the project.

  python-qgis.bat qgis/check_ch15.py [OUT_DIR]

Prints: the default page of a new layout; the default units of a scale bar for a map in degrees and in metres; the
scale of each atlas page with a margin around the feature and the smallest fixed scale that fits every kecamatan;
legend entries with and without the filter by map content; the exported atlas (pages, files); and what "Package
layers" keeps of a joined layer with a virtual field. The numbers are in the ledger.
"""
import math
import sqlite3
import sys
import tempfile
from pathlib import Path

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsField, QgsLayoutExporter, QgsLayoutItemLegend,
                       QgsLayoutItemMap, QgsLayoutItemScaleBar, QgsLayoutPoint, QgsLayoutSize, QgsPrintLayout, QgsProject,
                       QgsRectangle, QgsUnitTypes, QgsVectorLayer, QgsVectorLayerJoinInfo)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "sample-data"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
OUT.mkdir(parents=True, exist_ok=True)
app = QgsApplication([], False)
app.initQgis()
sys.path.append(str(Path(QgsApplication.pkgDataPath()) / "python" / "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()
project = QgsProject.instance()
UTM = QgsCoordinateReferenceSystem("EPSG:9489")
MAP_W, MAP_H = 190, 180          # mm: the map frame of the chapter's page


def layers():
    desa = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    kec = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    pop = QgsVectorLayer((DATA / "sleman_population_2025.csv").as_uri() + "?delimiter=,&detectTypes=yes&geomType=none", "population_2025", "delimitedtext")
    project.addMapLayers([desa, kec, pop])
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(pop)
    info.setJoinFieldName("kode_wil")
    info.setTargetFieldName("KDEPUM")
    info.setPrefix("pop_")
    info.setJoinFieldNamesSubset(["jml"])
    info.setUsingMemoryCache(True)
    desa.addJoin(info)
    desa.addExpressionField('"pop_jml" / "LUASWH"', QgsField("kepadatan", QMetaType.Type.Double))
    return desa, kec


def layout_with_map(crs, kec):
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    page = layout.pageCollection().page(0)
    m = QgsLayoutItemMap(layout)
    m.attemptMove(QgsLayoutPoint(10, 20))
    m.attemptResize(QgsLayoutSize(MAP_W, MAP_H))
    m.setCrs(crs)
    layout.addLayoutItem(m)
    box = kec.extent()
    if crs != kec.crs():
        from qgis.core import QgsCoordinateTransform
        box = QgsCoordinateTransform(kec.crs(), crs, project).transformBoundingBox(box)
    m.zoomToExtent(box)
    return layout, page, m


def scalebar(layout, m):
    bar = QgsLayoutItemScaleBar(layout)
    bar.setLinkedMap(m)
    bar.applyDefaultSettings()
    bar.applyDefaultSize()
    layout.addLayoutItem(bar)
    return bar


def main():
    desa, kec = layers()
    project.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
    layout, page, m = layout_with_map(QgsCoordinateReferenceSystem("EPSG:4326"), kec)
    print(f"new layout: {layout.pageCollection().pageCount()} page, {page.pageSize().width():.0f} x {page.pageSize().height():.0f} "
          f"{QgsUnitTypes.toString(page.pageSize().units())}")
    bar = scalebar(layout, m)
    print(f"scale bar, map in EPSG:4326: units {QgsUnitTypes.toString(bar.units())}, label '{bar.unitLabel()}', "
          f"segments {bar.numberOfSegments()} + {bar.numberOfSegmentsLeft()} left, {bar.unitsPerSegment()} per segment, style {bar.style()}; map scale 1:{m.scale():,.0f}")
    project.setCrs(UTM)
    layout2, _, m2 = layout_with_map(UTM, kec)
    bar2 = scalebar(layout2, m2)
    print(f"scale bar, map in EPSG:9489: units {QgsUnitTypes.toString(bar2.units())}, label '{bar2.unitLabel()}', "
          f"{bar2.unitsPerSegment()} per segment; map scale 1:{m2.scale():,.0f}")
    bar.setUnits(QgsUnitTypes.DistanceUnit.DistanceDegrees)
    bar.update()
    print(f"   the same bar of the EPSG:4326 map set to degrees: label '{bar.unitLabel()}'")

    # atlas: margin around feature, then a fixed scale
    layout2.atlas().setCoverageLayer(kec)
    layout2.atlas().setPageNameExpression('"WADMKC"')
    layout2.atlas().setEnabled(True)
    m2.setAtlasDriven(True)
    m2.setAtlasScalingMode(QgsLayoutItemMap.AtlasScalingMode.Auto)
    m2.setAtlasMargin(0.10)
    atlas = layout2.atlas()
    atlas.beginRender()
    scales = []
    for i in range(atlas.count()):
        atlas.seekTo(i)
        m2.refresh()
        scales.append((round(m2.scale()), atlas.nameForPage(i)))
    atlas.endRender()
    scales.sort()
    print(f"atlas, margin 10%: {len(scales)} pages, scales 1:{scales[0][0]:,} ({scales[0][1]}) to 1:{scales[-1][0]:,} ({scales[-1][1]}); "
          f"ratio {scales[-1][0] / scales[0][0]:.1f}")
    kec_utm = processing.run("native:reprojectlayer", {"INPUT": kec, "TARGET_CRS": UTM, "OUTPUT": "memory:"})["OUTPUT"]
    need = []
    for f in kec_utm.getFeatures():
        b = f.geometry().boundingBox()
        need.append((max(b.width() / (MAP_W / 1000), b.height() / (MAP_H / 1000)) * 1.1, f["WADMKC"], b.width(), b.height()))
    need.sort()
    print(f"scale needed per kecamatan with 10% margin in a {MAP_W} x {MAP_H} mm frame: 1:{need[0][0]:,.0f} ({need[0][1]}) to "
          f"1:{need[-1][0]:,.0f} ({need[-1][1]}, {need[-1][2] / 1000:.1f} x {need[-1][3] / 1000:.1f} km)")
    fixed = math.ceil(need[-1][0] / 5000) * 5000
    print(f"   smallest round fixed scale that fits all: 1:{fixed:,}")
    m2.setAtlasScalingMode(QgsLayoutItemMap.AtlasScalingMode.Fixed)
    m2.setScale(fixed)

    # legend
    legend = QgsLayoutItemLegend(layout2)
    legend.setLinkedMap(m2)
    layout2.addLayoutItem(legend)
    model = legend.model()
    print(f"legend, all layers: {model.rowCount()} top rows: {[model.data(model.index(r, 0), 0) for r in range(model.rowCount())]}")

    # export the atlas
    exporter = QgsLayoutExporter
    pdf = OUT / "atlas.pdf"
    settings = QgsLayoutExporter.PdfExportSettings()
    result, error = exporter.exportToPdf(atlas, str(pdf), settings)
    data = pdf.read_bytes()
    print(f"export atlas as one PDF: result {result}, {pdf.stat().st_size:,} bytes, pages (count of /Type /Page) {data.count(b'/Type /Page') - data.count(b'/Type /Pages')}")
    images = OUT / "pages"
    images.mkdir(exist_ok=True)
    print(f"default file name expression: {atlas.filenameExpression()}")
    atlas.setFilenameExpression("'atlas_' || \"WADMKC\"")
    result, error = exporter.exportToImage(atlas, str(images / "x.png"), "png", QgsLayoutExporter.ImageExportSettings())
    names = sorted(p.name for p in images.iterdir())
    print(f"export atlas as images: result {result}, {len(names)} files, e.g. {names[:2]}")

    # package layers: a joined layer with a virtual field
    gpkg = OUT / "atlas_package.gpkg"
    alg = QgsApplication.processingRegistry().algorithmById("native:package")
    print(f"tool native:package: '{alg.displayName()}' in '{alg.group()}', parameters {[(d.name(), d.description(), d.defaultValue()) for d in alg.parameterDefinitions()]}")
    processing.run("native:package", {"LAYERS": [desa, kec], "OUTPUT": str(gpkg), "OVERWRITE": True, "SAVE_STYLES": True})
    packed = QgsVectorLayer(f"{gpkg}|layername=desa", "p", "ogr")
    fields = [f.name() for f in packed.fields()]
    print(f"package: desa fields {len(fields)}; has pop_jml {'pop_jml' in fields}, has kepadatan {'kepadatan' in fields}; "
          f"desa in project {len(desa.fields())} fields")
    db = sqlite3.connect(f"file:{gpkg}?mode=ro", uri=True)
    print(f"   tables: {[r[0] for r in db.execute('select table_name from gpkg_contents')]}; styles: "
          f"{db.execute('select count(*) from layer_styles').fetchone()[0] if db.execute(chr(32).join(['select count(*) from sqlite_master where name=', repr('layer_styles')])).fetchone()[0] else 'none'}")


main()
app.exitQgis()
