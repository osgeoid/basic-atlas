"""Screenshots of Chapter 14: the Warp (reproject) dialog, the heights of Sleman clipped and coloured, the Raster
Calculator, slope, hillshade with contours, the Zonal statistics dialog, and the mistake of resampling land cover
with Bilinear.
Run with: python qgis/shoot.py ch14
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (QgsColorRampShader, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFillSymbol,  # noqa: E402
                       QgsGradientColorRamp, QgsLineSymbol, QgsPointXY, QgsProject, QgsRasterLayer, QgsRasterShader,
                       QgsRectangle, QgsSingleBandPseudoColorRenderer, QgsSingleSymbolRenderer, QgsVectorLayer)
from qgis.PyQt.QtGui import QColor, QPainter  # noqa: E402
from qgis.PyQt.QtWidgets import QAction, QCheckBox, QComboBox, QLabel, QLineEdit, QTextEdit  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
UTM = QgsCoordinateReferenceSystem("EPSG:9489")
notes = []


def run(alg, **params):
    import processing
    params.setdefault("OUTPUT", "memory:")
    return processing.run(alg, params)["OUTPUT"]


def labels(dialog):
    return " | ".join(sorted({w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 90}))


def combos(dialog):
    return " | ".join(f"{c.currentText()}" for c in dialog.findChildren(QComboBox) if c.isVisible())


def pseudocolor(layer, stops, lo, hi):
    ramp = QgsGradientColorRamp(QColor(stops[0]), QColor(stops[-1]))
    ramp.setStops([__import__("qgis.core", fromlist=["QgsGradientStop"]).QgsGradientStop(i / (len(stops) - 1), QColor(c))
                   for i, c in enumerate(stops[1:-1], 1)])
    shader = QgsColorRampShader(lo, hi, ramp)
    shader.classifyColorRamp(9, -1, QgsRectangle(), None)
    raster_shader = QgsRasterShader()
    raster_shader.setRasterShaderFunction(shader)
    renderer = QgsSingleBandPseudoColorRenderer(layer.dataProvider(), 1, raster_shader)
    renderer.setClassificationMin(lo)
    renderer.setClassificationMax(hi)
    layer.setRenderer(renderer)
    layer.triggerRepaint()


def outline(layer, colour="#5a5a5a", width=0.25):
    layer.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": colour, "outline_width": str(width)})))


def view(box):
    QgsProject.instance().setCrs(UTM)
    iface.mapCanvas().setDestinationCrs(UTM)
    iface.mapCanvas().setExtent(box)
    iface.mapCanvas().refresh()


def show_only(*layers):
    root = QgsProject.instance().layerTreeRoot()
    keep = {layer.id() for layer in layers}
    for node in root.findLayers():
        node.setItemVisibilityChecked(node.layerId() in keep)


def folder():
    DATA.mkdir(parents=True)
    for name in ("sleman_boundaries.gpkg", "sleman_dem.tif", "sleman_landcover.tif", "sleman_population.tif"):
        shutil.copy(SAMPLE / name, DATA)
    iface.messageBar().clearWidgets()
    iface.newProject()
    s.desa = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    s.kab = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kabkota", "kabkota", "ogr")
    s.dem = iface.addRasterLayer(str(DATA / "sleman_dem.tif"), "sleman_dem")
    QgsProject.instance().setCrs(UTM)
    outline(s.desa)
    outline(s.kab, "#3d3d3d", 0.5)


def warp_dialog():
    import processing
    s.dlg = processing.createAlgorithmDialog("gdal:warpreproject", {"INPUT": s.dem, "TARGET_CRS": UTM, "RESAMPLING": 1, "NODATA": -9999,
                                                                    "TARGET_RESOLUTION": 30})
    s.dlg.show()
    s.dlg.resize(900, 640)
    notes.append(f"warp dialog: {labels(s.dlg)}")
    notes.append(f"   combos: {combos(s.dlg)}")


def dialog_picture(name):
    def step():
        s.dlg.grab().save(str(s.OUT / f"{name}.png"))
        s.dlg.close()
    step.__name__ = "picture_" + name.replace("-", "_")
    return step


def other_dialog_notes():
    """Labels of the dialogs the chapter names but does not show."""
    import processing
    s.kab.selectByExpression("\"WADMKK\" = 'Sleman'")
    for alg, params in (("gdal:cliprasterbymasklayer", {"MASK": s.kab}), ("native:slope", {}), ("native:hillshade", {}), ("gdal:contour", {})):
        d = processing.createAlgorithmDialog(alg, params)
        d.show()
        notes.append(f"{alg} dialog: {labels(d)}")
        notes.append(f"   checkboxes: {' | '.join(f'{c.text()}={c.isChecked()}' for c in d.findChildren(QCheckBox) if c.isVisible())}")
        notes.append(f"   line edits: {' | '.join(e.text() for e in d.findChildren(QLineEdit) if e.isVisible() and e.text())}")
        d.close()


def heights():
    s.dem_utm = DATA / "dem_utm.tif"
    run("gdal:warpreproject", INPUT=str(DATA / "sleman_dem.tif"), TARGET_CRS=UTM, RESAMPLING=1, TARGET_RESOLUTION=30, NODATA=-9999, OUTPUT=str(s.dem_utm))
    s.sleman = run("native:saveselectedfeatures", INPUT=s.kab)
    path = DATA / "dem_sleman.tif"
    run("gdal:cliprasterbymasklayer", INPUT=str(s.dem_utm), MASK=s.sleman, CROP_TO_CUTLINE=True, NODATA=-9999, OUTPUT=str(path))
    s.kab.removeSelection()
    s.hgt = iface.addRasterLayer(str(path), "dem_sleman")
    st = s.hgt.dataProvider().bandStatistics(1)
    notes.append(f"dem_sleman: {s.hgt.width()} x {s.hgt.height()}, {s.hgt.crs().authid()}, min {st.minimumValue:.1f} max {st.maximumValue:.1f}")
    pseudocolor(s.hgt, ["#1a9850", "#91cf60", "#d9ef8b", "#fee08b", "#d8b365", "#8c510a", "#f5f5f5"], 0, 2900)
    show_only(s.hgt, s.desa)
    box = s.hgt.extent()
    box.scale(1.06)
    view(box)


def canvas(name):
    def step():
        s.snap(name, iface.mapCanvas())
        notes.append(f"{name}: scale 1:{iface.mapCanvas().scale():,.0f}")
    step.__name__ = "canvas_" + name.replace("-", "_")
    return step


def calculator():
    action = next(a for a in iface.mainWindow().findChildren(QAction) if a.text().replace("&", "").startswith("Raster Calculator"))
    notes.append(f"menu action: '{action.text()}'")

    def prepare(d):
        notes.append(f"raster calculator '{d.windowTitle()}' {d.metaObject().className()}: {labels(d)}")
        edit = next(e for e in d.findChildren(QTextEdit) if e.isVisible())
        edit.setPlainText('"dem_sleman@1" >= 1000')
        out = [e for e in d.findChildren(QLineEdit) if e.isVisible()]
        for e in out:
            if not e.text():
                e.setText(r"C:\Users\you\Documents\atlas-sleman\data\above_1000.tif")
                break
        d.resize(820, 720)
        notes.append(f"   after typing: {labels(d)}")
    s.snap_dialog("14-calc", action.trigger, prepare)


def slope():
    import processing
    path = DATA / "slope.tif"
    processing.run("native:slope", {"INPUT": s.hgt, "Z_FACTOR": 1, "OUTPUT": str(path)})
    s.slope = iface.addRasterLayer(str(path), "slope")
    pseudocolor(s.slope, ["#ffffcc", "#fed976", "#fd8d3c", "#e31a1c", "#800026"], 0, 40)
    show_only(s.slope, s.kab)
    geo = processing.run("native:slope", {"INPUT": str(DATA / "sleman_dem.tif"), "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
    s.geo = QgsRasterLayer(geo, "g")
    st = s.geo.dataProvider().bandStatistics(1)
    notes.append(f"slope of the DEM in EPSG:4326: {st.minimumValue:.1f} to {st.maximumValue:.1f}")
    iface.mapCanvas().refresh()


def terrain():
    import processing
    shade = DATA / "hillshade.tif"
    processing.run("native:hillshade", {"INPUT": s.hgt, "Z_FACTOR": 1, "AZIMUTH": 315, "V_ANGLE": 45, "OUTPUT": str(shade)})
    s.shade = iface.addRasterLayer(str(shade), "hillshade")
    lines = DATA / "contours.gpkg"
    processing.run("gdal:contour", {"INPUT": s.hgt, "BAND": 1, "INTERVAL": 100, "FIELD_NAME": "ELEV", "OUTPUT": str(lines)})
    s.cont = iface.addVectorLayer(str(lines), "contours", "ogr")
    s.cont.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "#7f3b08", "width": "0.2"})))
    notes.append(f"contours: {s.cont.featureCount()}")
    pseudocolor(s.hgt, ["#1a9850", "#91cf60", "#d9ef8b", "#fee08b", "#d8b365", "#8c510a", "#f5f5f5"], 0, 2900)
    s.hgt.setOpacity(0.55)
    root = QgsProject.instance().layerTreeRoot()
    for layer in (s.cont, s.hgt, s.shade):          # contours on top, then colour, then the shade below
        node = root.findLayer(layer.id())
        root.insertChildNode(len(root.children()), node.clone())
        node.parent().removeChildNode(node)
    s.hgt.renderer().setOpacity(0.55)
    show_only(s.shade, s.hgt, s.cont, s.kab)
    to_map = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), UTM, QgsProject.instance())
    a = to_map.transform(QgsPointXY(110.36, -7.70))
    b = to_map.transform(QgsPointXY(110.53, -7.53))
    view(QgsRectangle(a.x(), a.y(), b.x(), b.y()))


def zonal_dialog():
    import processing
    s.desa_utm = run("native:reprojectlayer", INPUT=s.desa, TARGET_CRS=UTM)
    s.desa_utm.setName("desa_utm")
    QgsProject.instance().addMapLayer(s.desa_utm, False)
    QgsProject.instance().layerTreeRoot().insertLayer(0, s.desa_utm)
    s.dlg = processing.createAlgorithmDialog("native:zonalstatisticsfb", {"INPUT": s.desa_utm, "INPUT_RASTER": s.hgt, "COLUMN_PREFIX": "h_",
                                                                          "STATISTICS": [2, 5, 6]})
    s.dlg.show()
    s.dlg.resize(900, 600)
    notes.append(f"zonal dialog: {labels(s.dlg)}")
    zonal = processing.run("native:zonalstatisticsfb", {"INPUT": s.desa_utm, "INPUT_RASTER": s.hgt, "COLUMN_PREFIX": "h_", "STATISTICS": [2, 5, 6],
                                                        "OUTPUT": "memory:"})["OUTPUT"]
    notes.append(f"zonal fields: {[f.name() for f in zonal.fields()][-3:]}")


def landcover():
    s.lc = {}
    for method, label in ((0, "nearest"), (1, "bilinear")):
        path = DATA / f"landcover_{label}.tif"
        run("gdal:warpreproject", INPUT=str(DATA / "sleman_landcover.tif"), TARGET_CRS=UTM, RESAMPLING=method, TARGET_RESOLUTION=10, OUTPUT=str(path))
        s.lc[label] = iface.addRasterLayer(str(path), f"landcover_{label}")
        notes.append(f"landcover_{label}: renderer {s.lc[label].renderer().type()}")
    to_map = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), UTM, QgsProject.instance())
    c = to_map.transform(QgsPointXY(110.335, -7.715))
    show_only(s.lc["nearest"])
    view(QgsRectangle(c.x() - 600, c.y() - 400, c.x() + 600, c.y() + 400))


def landcover_bilinear():
    show_only(s.lc["bilinear"])
    iface.mapCanvas().refresh()


def population():
    """The population raster in the north of the box: people high up on the Boyolali side, none on Sleman's side."""
    import processing
    from qgis.core import QgsPalLayerSettings, QgsTextBufferSettings, QgsTextFormat, QgsVectorLayerSimpleLabeling
    s.pop = iface.addRasterLayer(str(DATA / "sleman_population.tif"), "sleman_population")
    pseudocolor(s.pop, ["#ffffcc", "#fed976", "#fd8d3c", "#e31a1c", "#800026"], 0, 50)
    lines = processing.run("gdal:contour", {"INPUT": str(DATA / "sleman_dem.tif"), "BAND": 1, "INTERVAL": 500, "FIELD_NAME": "ELEV",
                                            "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
    s.c500 = QgsVectorLayer(lines, "contours_500", "ogr")
    s.c500.setSubsetString('"ELEV" >= 1000')
    QgsProject.instance().addMapLayer(s.c500)
    s.c500.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "#555555", "width": "0.3", "line_style": "dash"})))
    outline(s.kab, "#1f1f1f", 0.4)
    QgsProject.instance().addMapLayer(s.sleman)
    s.sleman.setName("Sleman")
    outline(s.sleman, "#1f1f1f", 1.0)
    settings = QgsPalLayerSettings()
    settings.fieldName = "WADMKK"
    text = QgsTextFormat()
    text.setSize(11)
    buffer = QgsTextBufferSettings()
    buffer.setEnabled(True)
    text.setBuffer(buffer)
    settings.setFormat(text)
    s.kab.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    s.kab.setLabelsEnabled(True)
    root = QgsProject.instance().layerTreeRoot()
    for position, layer in enumerate((s.sleman, s.kab, s.c500, s.pop)):
        node = root.findLayer(layer.id())
        root.insertChildNode(position, node.clone())
        node.parent().removeChildNode(node)
    show_only(s.pop, s.c500, s.kab, s.sleman)
    to_map = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), UTM, QgsProject.instance())
    a = to_map.transform(QgsPointXY(110.33, -7.665))
    b = to_map.transform(QgsPointXY(110.57, -7.50))
    view(QgsRectangle(a.x(), a.y(), b.x(), b.y()))
    notes.append(f"population picture: contours at {sorted({f['ELEV'] for f in s.c500.getFeatures()})}")


def write_notes():
    (s.OUT / "ch14-checks.txt").write_text("\n".join(str(n) for n in notes) + "\n", encoding="utf-8")


s.run("ch14", [s.light, folder, warp_dialog, dialog_picture("14-warp"), other_dialog_notes, heights, canvas("14-heights"), calculator,
               slope, canvas("14-slope"), terrain, canvas("14-terrain"), zonal_dialog, dialog_picture("14-zonal"),
               landcover, canvas("14-lc-nearest"), landcover_bilinear, canvas("14-lc-bilinear"), population, canvas("14-population"), write_notes])
