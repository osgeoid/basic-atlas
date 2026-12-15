"""Screenshots of Chapter 13: the Check Validity dialog, two hospitals mapped twice, the Buffer dialog, the mistake of
buffering in degrees, 51 buffers and the area they cover, and the Join attributes by location dialog.
Run with: python qgis/shoot.py ch13
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFillSymbol,  # noqa: E402
                       QgsMarkerSymbol, QgsPalLayerSettings, QgsProject, QgsRectangle, QgsSingleSymbolRenderer,
                       QgsTextBufferSettings, QgsTextFormat, QgsVectorLayer, QgsVectorLayerJoinInfo,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QApplication, QComboBox, QLabel  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
UTM = QgsCoordinateReferenceSystem("EPSG:9489")
DUPLICATES = ["591454189", "13797621007", "13800401439", "364888110"]
notes = []


def run(alg, **params):
    import processing
    params.setdefault("OUTPUT", "memory:")
    return processing.run(alg, params)["OUTPUT"]


def add(layer, name, fill=None, stroke="#3d3d3d", width=0.3):
    layer.setName(name)
    QgsProject.instance().addMapLayer(layer)
    if fill is not None:
        layer.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
            {"color": fill, "outline_color": stroke, "outline_width": str(width)})))
    return layer


def folder():
    import processing
    DATA.mkdir(parents=True)
    for name in ("sleman_boundaries.gpkg", "sleman_osm.gpkg", "sleman_population_2025.csv"):
        shutil.copy(SAMPLE / name, DATA)
    iface.messageBar().clearWidgets()
    iface.newProject()
    s.desa = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    QgsProject.instance().setCrs(UTM)
    mapping = [{"expression": f'"{n}"', "name": n, "type": t, "length": length, "precision": 0}
               for n, t, length in (("kode_wil", 10, 13), ("kal_kel", 10, 40), ("jml", 2, 0))]
    csv = QgsVectorLayer(str(DATA / "sleman_population_2025.csv"), "csv", "ogr")
    processing.run("native:refactorfields", {"INPUT": csv, "FIELDS_MAPPING": mapping, "OUTPUT": str(DATA / "population_2025.gpkg")})
    s.pop = iface.addVectorLayer(str(DATA / "population_2025.gpkg"), "population_2025", "ogr")
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(s.pop)
    info.setJoinFieldName("kode_wil")
    info.setTargetFieldName("KDEPUM")
    info.setPrefix("pop_")
    info.setJoinFieldNamesSubset(["jml"])
    info.setUsingMemoryCache(True)
    s.desa.addJoin(info)
    s.desa_utm = add(run("native:reprojectlayer", INPUT=s.desa, TARGET_CRS=UTM), "desa_utm", "0,0,0,0", "#5a5a5a", 0.25)
    root = QgsProject.instance().layerTreeRoot()
    for layer in (s.desa, s.pop):
        root.findLayer(layer.id()).setItemVisibilityChecked(False)
    fac = QgsVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=facilities", "facilities", "ogr")
    hospitals = run("native:extractbyattribute", INPUT=fac, FIELD="amenity", OPERATOR=0, VALUE="hospital")
    s.h4326 = hospitals
    s.all_utm = run("native:reprojectlayer", INPUT=hospitals, TARGET_CRS=UTM)
    s.hosp = add(run("native:extractbyexpression", INPUT=s.all_utm,
                     EXPRESSION=f"\"osm_id\" NOT IN ({', '.join(repr(d) for d in DUPLICATES)})"), "hospitals_utm")
    s.hosp.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
        {"name": "circle", "color": "#d7301f", "outline_color": "#ffffff", "size": "2.6"})))
    notes.append(f"hospitals {hospitals.featureCount()}, after removing duplicates {s.hosp.featureCount()}")


def validity_dialog():
    import processing
    s.dlg = processing.createAlgorithmDialog("qgis:checkvalidity", {"INPUT_LAYER": s.desa})
    s.dlg.show()
    s.dlg.resize(900, 560)
    notes.append(f"check validity dialog '{s.dlg.windowTitle()}': " + " | ".join(
        f"{c.objectName()}={c.currentText()}" for c in s.dlg.findChildren(QComboBox) if c.isVisible()))


def dialog_picture(name):
    def step():
        s.dlg.grab().save(str(s.OUT / f"{name}.png"))
        s.dlg.close()
    step.__name__ = "picture_" + name.replace("-", "_")
    return step


def duplicates():
    near = run("native:buffer", INPUT=s.all_utm, DISTANCE=50, SEGMENTS=5, DISSOLVE=True)
    parts = run("native:multiparttosingleparts", INPUT=near)
    counted = run("native:countpointsinpolygon", POLYGONS=parts, POINTS=s.all_utm, FIELD="NUMPOINTS")
    notes.append(f"50 m groups: {counted.featureCount()}, with 2 points or more: {sum(1 for f in counted.getFeatures() if f['NUMPOINTS'] > 1)}")
    s.near = add(counted, "near_50m", "#fdd49e", "#d7301f", 0.4)
    s.all = add(run("native:reprojectlayer", INPUT=s.h4326, TARGET_CRS=UTM), "hospitals_all")
    s.all.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
        {"name": "circle", "color": "#d7301f", "outline_color": "#ffffff", "size": "3"})))
    settings = QgsPalLayerSettings()
    settings.fieldName = "name"
    text = QgsTextFormat()
    text.setSize(10)
    buffer = QgsTextBufferSettings()
    buffer.setEnabled(True)
    text.setBuffer(buffer)
    settings.setFormat(text)
    settings.placement = QgsPalLayerSettings.Placement.AroundPoint
    settings.dist = 2
    s.all.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    s.all.setLabelsEnabled(True)
    root = QgsProject.instance().layerTreeRoot()
    root.findLayer(s.hosp.id()).setItemVisibilityChecked(False)
    pair = [f.geometry().asPoint() for f in s.all.getFeatures() if f["name"] == "RS PARU PARU"]
    notes.append(f"RS PARU PARU points: {[(round(p.x()), round(p.y())) for p in pair]}")
    x, y = (pair[0].x() + pair[1].x()) / 2, (pair[0].y() + pair[1].y()) / 2
    iface.mapCanvas().setExtent(QgsRectangle(x - 150, y - 100, x + 150, y + 100))
    iface.mapCanvas().refresh()


def canvas(name):
    def step():
        s.snap(name, iface.mapCanvas())
        notes.append(f"{name}: scale 1:{iface.mapCanvas().scale():,.0f}")
    step.__name__ = "canvas_" + name.replace("-", "_")
    return step


def buffer_dialog():
    import processing
    root = QgsProject.instance().layerTreeRoot()
    for layer in (s.near, s.all):
        root.findLayer(layer.id()).setItemVisibilityChecked(False)
    root.findLayer(s.hosp.id()).setItemVisibilityChecked(True)
    s.dlg = processing.createAlgorithmDialog("native:buffer", {"INPUT": s.hosp, "DISTANCE": 2000, "SEGMENTS": 5, "DISSOLVE": False})
    s.dlg.show()
    s.dlg.resize(900, 640)
    notes.append("buffer dialog combos: " + " | ".join(f"{c.objectName()}={c.currentText()}" for c in s.dlg.findChildren(QComboBox) if c.isVisible()))


def buffer_degrees_dialog():
    """What the Buffer dialog shows for a layer in degrees (notes only)."""
    import processing
    QgsProject.instance().addMapLayer(s.h4326)
    s.h4326.setName("hospitals")
    d = processing.createAlgorithmDialog("native:buffer", {"INPUT": s.h4326, "DISTANCE": 2000})
    d.show()
    QApplication.processEvents()
    notes.append("buffer dialog, layer in EPSG:4326: " + " | ".join(
        f"{c.currentText()} [{' / '.join(c.itemText(i) for i in range(c.count()))}]" for c in d.findChildren(QComboBox) if c.isVisible()))
    notes.append("   labels: " + " | ".join(w.text() for w in d.findChildren(QLabel) if w.isVisible() and w.text() and "egree" in w.text()))
    d.close()


def degrees():
    """The mistake: the same 2 typed as a distance on the hospitals in EPSG:4326."""
    world = Path(QgsApplication.pkgDataPath()) / "resources" / "data" / "world_map.gpkg"
    s.world = iface.addVectorLayer(f"{world}|layername=countries", "World Map", "ogr")
    s.world.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"color": "#e8e4d8", "outline_color": "#9a9a9a", "outline_width": "0.2"})))
    wrong = run("native:buffer", INPUT=s.h4326, DISTANCE=2, SEGMENTS=5, DISSOLVE=False)
    notes.append(f"buffer 2 on EPSG:4326: extent {wrong.extent().toString(2)}")
    s.wrong = add(wrong, "buffer_degrees", "215,48,31,40", "#d7301f", 0.2)
    root = QgsProject.instance().layerTreeRoot()
    for layer in (s.world,):
        node = root.findLayer(layer.id())
        root.insertChildNode(len(root.children()), node.clone())
        node.parent().removeChildNode(node)
    to_map = QgsCoordinateTransform(s.wrong.crs(), UTM, QgsProject.instance())
    box = to_map.transformBoundingBox(s.wrong.extent())
    box.scale(1.15)
    iface.mapCanvas().setExtent(box)
    iface.mapCanvas().refresh()


def buffers():
    root = QgsProject.instance().layerTreeRoot()
    for layer in (s.wrong, s.world):
        root.findLayer(layer.id()).setItemVisibilityChecked(False)
    s.buf = add(run("native:buffer", INPUT=s.hosp, DISTANCE=2000, SEGMENTS=5, DISSOLVE=False), "buffer_2km", "49,130,189,50", "#3182bd", 0.3)
    one = next(s.buf.getFeatures()).geometry()
    notes.append(f"buffers: {s.buf.featureCount()}, one {one.area() / 1e6:.4f} km2, sum {sum(f.geometry().area() for f in s.buf.getFeatures()) / 1e6:.1f} km2")
    box = s.desa_utm.extent()
    box.scale(1.08)
    iface.mapCanvas().setExtent(box)
    iface.mapCanvas().refresh()


def coverage():
    merged = run("native:dissolve", INPUT=s.buf)
    sleman = run("native:dissolve", INPUT=s.desa_utm)
    clipped = run("native:clip", INPUT=merged, OVERLAY=sleman)
    notes.append(f"coverage: {sum(f.geometry().area() for f in clipped.getFeatures()) / 1e6:.1f} km2 of "
                 f"{next(sleman.getFeatures()).geometry().area() / 1e6:.1f} km2")
    QgsProject.instance().layerTreeRoot().findLayer(s.buf.id()).setItemVisibilityChecked(False)
    s.cov = add(clipped, "within_2km", "49,130,189,100", "#08519c", 0.5)
    s.merged = merged
    root = QgsProject.instance().layerTreeRoot()
    node = root.findLayer(s.hosp.id())
    root.insertChildNode(0, node.clone())
    node.parent().removeChildNode(node)
    iface.mapCanvas().refresh()


def join_dialog():
    import processing
    s.dlg = processing.createAlgorithmDialog("native:joinattributesbylocation", {"INPUT": s.desa_utm, "JOIN": s.buf, "PREDICATE": [0], "METHOD": 0,
                                                                             "DISCARD_NONMATCHING": True})
    s.dlg.show()
    s.dlg.resize(900, 700)
    notes.append("join dialog combos: " + " | ".join(f"{c.objectName()}={c.currentText()} [{' / '.join(c.itemText(i) for i in range(c.count()))}]"
                                                     for c in s.dlg.findChildren(QComboBox) if c.isVisible()))
    joined = run("native:joinattributesbylocation", INPUT=s.desa_utm, JOIN=s.buf, PREDICATE=[0], METHOD=0, DISCARD_NONMATCHING=True, JOIN_FIELDS=["name"])
    notes.append(f"one-to-many join: {joined.featureCount()} rows, sum pop_jml {sum(f['pop_jml'] for f in joined.getFeatures()):,}")
    labels = sorted({w.text() for w in s.dlg.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 80})
    notes.append("join dialog labels: " + " | ".join(labels))


def write_notes():
    (s.OUT / "ch13-checks.txt").write_text("\n".join(str(n) for n in notes) + "\n", encoding="utf-8")


s.run("ch13", [s.light, folder, validity_dialog, dialog_picture("13-validity"), duplicates, canvas("13-duplicates"),
               buffer_dialog, dialog_picture("13-buffer"), buffer_degrees_dialog, degrees, canvas("13-degrees"), buffers, canvas("13-buffers"),
               coverage, canvas("13-coverage"), join_dialog, dialog_picture("13-join"), write_notes])
