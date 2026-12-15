"""Screenshots of Chapter 12: the New GeoPackage Layer dialog, the Attributes Form page with a value map, the form of
a new place (empty and filled), the snapping toolbar, what was drawn on the 1944 sheet, and the categories that
free typing makes. Run with: python qgis/shoot.py ch12
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from osgeo import gdal  # noqa: E402
from qgis.core import (Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem,  # noqa: E402
                       QgsCoordinateTransform, QgsDefaultValue, QgsEditorWidgetSetup, QgsExpressionContextUtils,
                       QgsFeature, QgsField, QgsFieldConstraints, QgsFields, QgsGeometry, QgsLineSymbol,
                       QgsPalLayerSettings, QgsPointXY, QgsProject, QgsRectangle, QgsRendererCategory,
                       QgsSingleSymbolRenderer, QgsSnappingConfig, QgsSymbol, QgsTextBufferSettings, QgsTextFormat,
                       QgsTolerance, QgsVectorFileWriter, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
                       QgsVectorLayerUtils, QgsWkbTypes)
from qgis.PyQt.QtCore import QMetaType  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import (QAbstractItemView, QAction, QApplication, QComboBox, QLineEdit,  # noqa: E402
                                 QPushButton, QToolBar, QToolButton, QWidget)
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
GPKG = DATA / "sheet_1944.gpkg"
GRID = ("+proj=lcc +lat_1=-8 +lat_0=-8 +lon_0=110 +k_0=0.9997 +x_0=550000 +y_0=400000 +ellps=bessel "
        "+towgs84=-377,681,-50,0,0,0,0 +units=m +no_defs")
GCPS = [((590000, 434000), (1520.6, 618.9)), ((595000, 432000), (2340.8, 943.7)), ((602000, 433000), (3489.0, 786.0)),
        ((585000, 428000), (701.1, 1591.5)), ((592000, 425000), (1851.4, 2083.4)), ((598000, 427000), (2836.0, 1761.8)),
        ((590000, 420000), (1524.2, 2899.8)), ((596000, 421000), (2508.6, 2739.8)), ((601000, 420000), (3330.1, 2906.4))]
DECAUVILLE = [(437302.8, 9139366.5), (437292.9, 9139171.4), (437275.0, 9138885.7), (437253.6, 9138600.0), (437228.6, 9138314.3)]
PLACES = [("Kembang", "kampung", "Kembang", (437500.0, 9139725.0)), ("Nanggoelan", "kampung", "Nanggulan", (437464.0, 9140154.0)),
          ("Tandjoengtirto", "plantation", "", (439428.6, 9140564.3))]
SOURCE = "'AMS 1944, sheet 47/XLII-B'"
VIEW = QgsRectangle(436300, 9138250, 440100, 9140850)
notes = []


def folder():
    DATA.mkdir(parents=True)
    for name in ("sleman_boundaries.gpkg", "sleman_osm.gpkg", "jogjakarta_1944.jpg"):
        shutil.copy(SAMPLE / name, DATA)
    gcps = [gdal.GCP(e, n, 0, x, y) for (e, n), (x, y) in GCPS]
    gdal.Translate(str(s.WORK / "sheet.vrt"), str(DATA / "jogjakarta_1944.jpg"), format="VRT", GCPs=gcps, outputSRS=GRID)
    gdal.Warp(str(DATA / "jogjakarta_1944_georef.tif"), str(s.WORK / "sheet.vrt"), dstSRS=GRID, polynomialOrder=1,
              resampleAlg="near", creationOptions=["COMPRESS=DEFLATE"])
    iface.messageBar().clearWidgets()
    iface.newProject()
    s.sheet = iface.addRasterLayer(str(DATA / "jogjakarta_1944_georef.tif"), "jogjakarta_1944_georef")
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:9489"))
    s.desa = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    fill = s.desa.renderer().symbol().symbolLayer(0)
    fill.setFillColor(QColor(0, 0, 0, 0))
    fill.setStrokeColor(QColor("#3d3d3d"))
    fill.setStrokeWidth(0.4)
    s.rail = iface.addVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=railways", "railways", "ogr")
    s.rail.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"line_color": "#000000", "line_width": "0.6"})))
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:9489"))


def by_class(parent, name):
    return [w for w in parent.findChildren(QWidget) if w.metaObject().className() == name]


def new_gpkg_dialog():
    """Layer > Create Layer > New GeoPackage Layer…, filled in for the places of 1941."""
    def look(d):
        d.resize(620, 760)
        notes.append("new gpkg dialog widgets: " + " | ".join(f"{w.metaObject().className()} {w.objectName()}"
                                                              for w in d.findChildren(QWidget) if w.objectName().startswith("m") and w.isVisible())[:1500])
        from qgis.gui import QgsFileWidget, QgsProjectionSelectionWidget
        from qgis.PyQt import sip
        for w in by_class(d, "QgsFileWidget"):
            sip.cast(w, QgsFileWidget).setFilePath(str(GPKG))
        d.findChild(QLineEdit, "mTableNameEdit").setText("places_1941")
        geometry = d.findChild(QComboBox, "mGeometryTypeBox")
        notes.append("geometry types: " + " | ".join(geometry.itemText(i) for i in range(geometry.count())))
        geometry.setCurrentIndex(next(i for i in range(geometry.count()) if geometry.itemText(i) == "Point"))
        for w in by_class(d, "QgsProjectionSelectionWidget"):
            sip.cast(w, QgsProjectionSelectionWidget).setCrs(QgsCoordinateReferenceSystem("EPSG:9489"))
        types = d.findChild(QComboBox, "mFieldTypeBox")
        notes.append("field types: " + " | ".join(types.itemText(i) for i in range(types.count())))
        for name, kind in (("name_map", "Text (string)"), ("name_today", "Text (string)"), ("kind", "Text (string)"), ("desa", "Text (string)"),
                           ("source", "Text (string)"), ("added", "Date & Time")):
            d.findChild(QLineEdit, "mFieldNameEdit").setText(name)
            index = types.findText(kind)
            if index >= 0:
                types.setCurrentIndex(index)
            d.findChild(QToolButton, "mAddAttributeButton").click()
    act = next(a for a in iface.mainWindow().findChildren(QAction) if a.objectName() == "mActionNewGeoPackageLayer")
    s.snap_dialog("12-new-geopackage", act.trigger, look)


def layers():
    """Make the two layers the chapter makes by hand, with the same fields."""
    def make(name, geometry, fields):
        layer = QgsVectorLayer(f"{geometry}?crs=EPSG:9489", name, "memory")
        layer.dataProvider().addAttributes([QgsField(n, t) for n, t in fields])
        layer.updateFields()
        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "GPKG"
        options.layerName = name
        if GPKG.exists():
            options.actionOnExistingFile = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
        error = QgsVectorFileWriter.writeAsVectorFormatV3(layer, str(GPKG), QgsProject.instance().transformContext(), options)
        notes.append(f"write {name}: {error[0]} {error[1]}")
        return iface.addVectorLayer(f"{GPKG}|layername={name}", name, "ogr")
    text, when, whole = QMetaType.Type.QString, QMetaType.Type.QDateTime, QMetaType.Type.Int
    s.places = make("places_1941", "Point", [("name_map", text), ("name_today", text), ("kind", text), ("desa", text),
                                             ("source", text), ("added", when)])
    s.lines = make("decauville", "LineString", [("estate", text), ("length_m", whole), ("source", text)])


def form_setup():
    p = s.places
    p.setFieldConstraint(p.fields().indexOf("name_map"), QgsFieldConstraints.Constraint.ConstraintNotNull,
                         QgsFieldConstraints.ConstraintStrength.ConstraintStrengthHard)
    p.setEditorWidgetSetup(p.fields().indexOf("kind"), QgsEditorWidgetSetup(
        "ValueMap", {"map": [{"kampung": "kampung"}, {"plantation (Og.)": "plantation"}, {"station": "station"}, {"other": "other"}]}))
    p.setDefaultValueDefinition(p.fields().indexOf("desa"), QgsDefaultValue("array_first(overlay_within('desa', \"WADMKD\"))"))
    p.setDefaultValueDefinition(p.fields().indexOf("source"), QgsDefaultValue(SOURCE))
    p.setDefaultValueDefinition(p.fields().indexOf("added"), QgsDefaultValue("now()"))
    line = s.lines
    line.setEditorWidgetSetup(line.fields().indexOf("estate"), QgsEditorWidgetSetup(
        "ValueMap", {"map": [{"Tandjoengtirto": "Tandjoengtirto"}, {"unknown": "unknown"}]}))
    line.setDefaultValueDefinition(line.fields().indexOf("length_m"), QgsDefaultValue("round($length)", True))
    line.setDefaultValueDefinition(line.fields().indexOf("source"), QgsDefaultValue(SOURCE))


def form_page():
    def look(d):
        d.resize(1000, 700)
        views = [v for v in d.findChildren(QAbstractItemView) if v.isVisible()]
        notes.append("form page views: " + " | ".join(f"{v.metaObject().className()} {v.objectName()}" for v in views))
        for view in views:
            model = view.model()
            hits = model.match(model.index(0, 0), 0, "kind", 1, Qt.MatchFlag.MatchRecursive | Qt.MatchFlag.MatchExactly)
            if hits:
                view.setCurrentIndex(hits[0])
                view.scrollTo(hits[0])
                notes.append(f"selected kind in {view.objectName()}")
                break
        QApplication.processEvents()
        notes.append("form page labels: " + " | ".join(sorted({w.text() for w in d.findChildren(QPushButton) + d.findChildren(QComboBox)
                                                               if w.isVisible() and hasattr(w, 'text') and w.text()})))
    s.snap_dialog("12-form-page", lambda: iface.showLayerProperties(s.places, "mOptsPage_AttributesForm"), look)


def new_place(name, kind, today, xy):
    context = s.places.createExpressionContext()
    f = QgsVectorLayerUtils.createFeature(s.places, QgsGeometry.fromPointXY(QgsPointXY(*xy)), {}, context)
    if name:
        f["name_map"] = name
        f["kind"] = kind
        f["name_today"] = today or None
    return f


def form(name, place):
    def step():
        s.places.startEditing()
        f = new_place(*place)
        notes.append(f"{name}: defaults desa={f['desa']} source={f['source']} added set={f['added'] is not None}")
        s.snap_dialog(name, lambda: iface.openFeatureForm(s.places, f, False, True), lambda d: d.resize(520, 420))
    step.__name__ = "form_" + name.replace("-", "_")
    return step


def draw():
    """What the reader draws: three places and one Decauville line, defaults filled as the form fills them."""
    for place in PLACES:
        s.places.addFeature(new_place(place[0], place[1], place[2], place[3]))
    s.places.commitChanges()
    s.lines.startEditing()
    geometry = QgsGeometry.fromPolylineXY([QgsPointXY(*p) for p in DECAUVILLE])
    f = QgsVectorLayerUtils.createFeature(s.lines, geometry, {s.lines.fields().indexOf("estate"): "unknown"}, s.lines.createExpressionContext())
    s.lines.addFeature(f)
    s.lines.commitChanges()
    for f in s.places.getFeatures():
        notes.append(f"place {f['name_map']}: desa {f['desa']}, source {f['source']}")
    for f in s.lines.getFeatures():
        notes.append(f"decauville: length_m {f['length_m']}, estate {f['estate']}")
    s.lines.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"line_color": "#e31a1c", "line_width": "1.2"})))
    symbol = QgsSymbol.defaultSymbol(QgsWkbTypes.GeometryType.PointGeometry)
    symbol.setColor(QColor("#e31a1c"))
    symbol.setSize(3)
    s.places.setRenderer(QgsSingleSymbolRenderer(symbol))
    settings = QgsPalLayerSettings()
    settings.fieldName = "name_map"
    text = QgsTextFormat()
    text.setSize(10)
    buffer = QgsTextBufferSettings()
    buffer.setEnabled(True)
    buffer.setSize(1.2)
    text.setBuffer(buffer)
    settings.setFormat(text)
    settings.dist = 2
    s.places.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    s.places.setLabelsEnabled(True)


def snapping():
    config = QgsProject.instance().snappingConfig()
    config.setEnabled(True)
    config.setMode(Qgis.SnappingMode.AdvancedConfiguration)
    for layer in (s.desa, s.rail, s.places, s.lines):
        on = layer in (s.rail, s.lines)
        config.setIndividualLayerSettings(layer, QgsSnappingConfig.IndividualLayerSettings(
            on, Qgis.SnappingType.Vertex | Qgis.SnappingType.Segment, 12, QgsTolerance.UnitType.Pixels, 0, 0))
    QgsProject.instance().setSnappingConfig(config)
    bars = [b for b in iface.mainWindow().findChildren(QToolBar) if "snap" in b.objectName().lower()]
    notes.append("snapping toolbars: " + " | ".join(b.objectName() for b in bars))
    for b in bars:
        b.show()
    for a in bars[0].actions():
        if a.text() == "Enable Tracing" and not a.isChecked():
            a.trigger()
    trace = [a for a in iface.mainWindow().findChildren(QAction) if "trac" in a.objectName().lower()]
    notes.append("tracing actions: " + " | ".join(f"{a.objectName()}={a.text()} checked {a.isChecked()}" for a in trace))
    s.bars = bars


def snapping_picture():
    for b in s.bars:
        s.snap("12-snapping-toolbar", b)
        notes.append("snapping toolbar buttons: " + " | ".join(a.text() for a in b.actions() if a.text()))


def view():
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:9489"))
    iface.mapCanvas().setExtent(VIEW)
    iface.mapCanvas().refresh()


def canvas(name):
    def step():
        s.snap(name, iface.mapCanvas())
        notes.append(f"{name}: scale 1:{iface.mapCanvas().scale():,.0f}")
    step.__name__ = "canvas_" + name.replace("-", "_")
    return step


def mistake():
    typed = QgsVectorLayer("Point?crs=EPSG:9489&field=name_map:string&field=kind:string", "places_typed", "memory")
    for (name, _, _, xy), kind in zip(PLACES + [("Gondangan", "", "", (437700.0, 9140300.0)), ("Djogalan", "", "", (439500.0, 9139150.0))],
                                       ("kampung", "Kampung", "plantation", "kampung ", "kampung")):
        f = QgsFeature(typed.fields())
        f["name_map"], f["kind"] = name, kind
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(*xy)))
        typed.dataProvider().addFeature(f)
    QgsProject.instance().addMapLayer(typed)
    categories = []
    colours = ["#1b9e77", "#d95f02", "#7570b3", "#e7298a"]
    for i, value in enumerate(sorted(typed.uniqueValues(1))):
        symbol = QgsSymbol.defaultSymbol(QgsWkbTypes.GeometryType.PointGeometry)
        symbol.setColor(QColor(colours[i % 4]))
        categories.append(QgsRendererCategory(value, symbol, repr(value).strip("'")))
    typed.setRenderer(QgsCategorizedSymbolRenderer("kind", categories))
    notes.append(f"typed kinds: {len(categories)} categories {[c.value() for c in categories]}")
    s.typed = typed
    s.snap_dialog("12-mistake", lambda: iface.showLayerProperties(typed, "mOptsPage_Style"), lambda d: d.resize(1000, 600))


def menus():
    """Which menu holds each action the chapter names."""
    from qgis.PyQt.QtWidgets import QMenu
    for name in ("mActionNewGeoPackageLayer", "mActionToggleEditing", "mActionAddFeature", "mActionSaveLayerEdits",
                 "mActionSnappingOptions", "mActionVertexTool"):
        acts = [a for a in iface.mainWindow().findChildren(QAction) if a.objectName() == name]
        for act in acts[:1]:
            menus = [m for m in act.associatedObjects() if isinstance(m, QMenu)]
            parents = [f"{m.parent().title() if isinstance(m.parent(), QMenu) else ''} > {m.title()}" for m in menus]
            notes.append(f"menu: {name} '{act.text()}' shortcut {act.shortcut().toString()} in {parents}")
    iface.setActiveLayer(s.lines)
    act = iface.actionAddFeature()
    notes.append(f"add feature on a line layer: '{act.text()}'")
    iface.setActiveLayer(s.places)
    notes.append(f"add feature on a point layer: '{iface.actionAddFeature().text()}'")


def write_notes():
    (s.OUT / "ch12-checks.txt").write_text("\n".join(str(n) for n in notes) + "\n", encoding="utf-8")


from qgis.PyQt.QtCore import Qt  # noqa: E402

s.run("ch12", [s.light, folder, new_gpkg_dialog, layers, form_setup, form_page,
               form("12-form-empty", ("", "", "", PLACES[0][3])), form("12-form-filled", PLACES[0]),
               draw, snapping, snapping_picture, view, canvas("12-drawn"), mistake, menus, write_notes])
