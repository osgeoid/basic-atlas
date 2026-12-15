"""Screenshots of Chapter 15: the layout designer with the finished page, the properties of the map, the scale bar
and the legend, the Atlas panel, pages of the atlas at their own scale and at one fixed scale, and the Package layers
dialog. Run with: python qgis/shoot.py ch15
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsField, QgsFillSymbol, QgsGraduatedSymbolRenderer,  # noqa: E402
                       QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemPicture,
                       QgsLayoutItemScaleBar, QgsLayoutPoint, QgsLayoutSize, QgsLegendStyle, QgsLineSymbol,
                       QgsPalLayerSettings, QgsPrintLayout, QgsProject, QgsRuleBasedRenderer, QgsStyle, QgsSymbol,
                       QgsTextBufferSettings, QgsTextFormat, QgsVectorLayer, QgsVectorLayerJoinInfo,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import QMetaType, QSize  # noqa: E402
from qgis.PyQt.QtGui import QColor, QFont  # noqa: E402
from qgis.PyQt.QtWidgets import QAbstractButton, QComboBox, QDockWidget, QLabel, QMenu  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
UTM = QgsCoordinateReferenceSystem("EPSG:9489")
FIXED = 110000
CREDITS = ("Boundaries: BIG, June 2026. Population 2025: Geoportal DIY.\n"
           "Roads: © OpenStreetMap contributors, ODbL. Projection: SRGI2013 / UTM zone 49S (EPSG:9489).")
notes = []


def text_format(size, bold=False, buffer=False):
    t = QgsTextFormat()
    font = QFont()
    font.setBold(bold)
    t.setFont(font)
    t.setSize(size)
    t.setColor(QColor("#1f1f1f"))
    if buffer:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(1)
        b.setColor(QColor("#ffffff"))
        t.setBuffer(b)
    return t


def folder():
    import processing
    DATA.mkdir(parents=True)
    for name in ("sleman_boundaries.gpkg", "sleman_osm.gpkg", "sleman_population_2025.csv"):
        shutil.copy(SAMPLE / name, DATA)
    iface.messageBar().clearWidgets()
    iface.newProject()
    mapping = [{"expression": f'"{n}"', "name": n, "type": t, "length": length, "precision": 0}
               for n, t, length in (("kode_wil", 10, 13), ("kal_kel", 10, 40), ("jml", 2, 0))]
    csv = QgsVectorLayer(str(DATA / "sleman_population_2025.csv"), "csv", "ogr")
    processing.run("native:refactorfields", {"INPUT": csv, "FIELDS_MAPPING": mapping, "OUTPUT": str(DATA / "population_2025.gpkg")})
    s.pop = iface.addVectorLayer(str(DATA / "population_2025.gpkg"), "population_2025", "ogr")
    s.desa = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(s.pop)
    info.setJoinFieldName("kode_wil")
    info.setTargetFieldName("KDEPUM")
    info.setPrefix("pop_")
    info.setJoinFieldNamesSubset(["jml"])
    info.setUsingMemoryCache(True)
    s.desa.addJoin(info)
    s.desa.addExpressionField('"pop_jml" / "LUASWH"', QgsField("kepadatan", QMetaType.Type.Double))
    renderer = QgsGraduatedSymbolRenderer("kepadatan")
    symbol = QgsSymbol.defaultSymbol(s.desa.geometryType())
    symbol.symbolLayer(0).setStrokeColor(QColor("#ffffff"))
    symbol.symbolLayer(0).setStrokeWidth(0.15)
    renderer.setSourceSymbol(symbol)
    renderer.setClassificationMethod(QgsApplication.classificationMethodRegistry().method("Jenks"))
    renderer.updateClasses(s.desa, 5)
    renderer.updateColorRamp(QgsStyle.defaultStyle().colorRamp("OrRd"))
    fmt = renderer.labelFormat()
    fmt.setPrecision(0)
    renderer.setLabelFormat(fmt, True)
    s.desa.setRenderer(renderer)
    s.roads = iface.addVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=roads", "roads", "ogr")
    root = QgsRuleBasedRenderer.Rule(None)
    for label, expression, colour, width in (("Main roads", "\"highway\" IN ('trunk', 'trunk_link', 'primary', 'primary_link')", "#6b6b6b", 0.6),):
        root.appendChild(QgsRuleBasedRenderer.Rule(QgsLineSymbol.createSimple({"line_color": colour, "line_width": str(width)}), 0, 0, expression, label))
    s.roads.setRenderer(QgsRuleBasedRenderer(root))
    s.kec = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    root = QgsRuleBasedRenderer.Rule(None)
    for label, expression, colour, width in (("This kecamatan", "@atlas_featureid = $id", "#000000", 1.2),
                                             ("Other kecamatan", "@atlas_featureid <> $id OR @atlas_featureid IS NULL", "#3d3d3d", 0.4)):
        root.appendChild(QgsRuleBasedRenderer.Rule(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": colour, "outline_width": str(width)}),
                                                   0, 0, expression, label))
    s.kec.setRenderer(QgsRuleBasedRenderer(root))
    settings = QgsPalLayerSettings()
    settings.fieldName = "WADMKC"
    settings.setFormat(text_format(9, True, True))
    s.kec.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    s.kec.setLabelsEnabled(True)
    QgsProject.instance().setCrs(UTM)
    iface.mapCanvas().setDestinationCrs(UTM)


def layout():
    project = QgsProject.instance()
    project.setCrs(UTM)
    iface.mapCanvas().setDestinationCrs(UTM)
    notes.append(f"project CRS at layout: {project.crs().authid()}")
    s.layout = QgsPrintLayout(project)
    s.layout.initializeDefaults()
    s.layout.setName("Atlas of Sleman")
    project.layoutManager().addLayout(s.layout)
    m = QgsLayoutItemMap(s.layout)
    m.attemptMove(QgsLayoutPoint(10, 20))
    m.attemptResize(QgsLayoutSize(190, 180))
    m.setFrameEnabled(True)
    s.layout.addLayoutItem(m)
    from qgis.core import QgsCoordinateTransform
    m.zoomToExtent(QgsCoordinateTransform(s.kec.crs(), UTM, project).transformBoundingBox(s.kec.extent()))
    s.map = m
    title = QgsLayoutItemLabel(s.layout)
    title.setText("[% 'Kecamatan ' || @atlas_pagename %]")
    title.setTextFormat(text_format(20, True))
    title.attemptMove(QgsLayoutPoint(10, 6))
    title.attemptResize(QgsLayoutSize(190, 12))
    s.layout.addLayoutItem(title)
    s.title = title
    legend = QgsLayoutItemLegend(s.layout)
    legend.setLinkedMap(m)
    legend.setTitle("Atlas of Sleman")
    s.layout.addLayoutItem(legend)
    legend.setAutoUpdateModel(False)
    group = legend.model().rootGroup()
    node = group.findLayer(s.pop.id())
    if node is not None:
        group.removeChildNode(node)
    node = group.findLayer(s.desa.id())
    node.setCustomProperty("legend/title-label", "People per km² (2025)")
    legend.attemptMove(QgsLayoutPoint(210, 20))
    legend.adjustBoxSize()
    s.legend = legend
    bar = QgsLayoutItemScaleBar(s.layout)
    bar.setLinkedMap(m)
    bar.applyDefaultSettings()
    bar.applyDefaultSize()
    notes.append(f"scale bar as added: units {bar.units()}, label '{bar.unitLabel()}', {bar.unitsPerSegment()} per segment")
    from qgis.core import Qgis
    bar.setUnits(Qgis.DistanceUnit.Kilometers)
    bar.setUnitLabel("km")
    bar.setSegmentSizeMode(Qgis.ScaleBarSegmentSizeMode.Fixed)
    bar.setUnitsPerSegment(1)
    bar.setNumberOfSegments(2)
    bar.setNumberOfSegmentsLeft(0)
    s.layout.addLayoutItem(bar)
    bar.attemptMove(QgsLayoutPoint(210, 150))
    s.bar = bar
    arrow = QgsLayoutItemPicture(s.layout)
    arrow.setPicturePath(str(Path(QgsApplication.pkgDataPath()) / "svg" / "arrows" / "NorthArrow_02.svg"))
    arrow.attemptMove(QgsLayoutPoint(265, 135))
    arrow.attemptResize(QgsLayoutSize(14, 14))
    s.layout.addLayoutItem(arrow)
    credits = QgsLayoutItemLabel(s.layout)
    credits.setText(CREDITS)
    credits.setTextFormat(text_format(7))
    credits.attemptMove(QgsLayoutPoint(210, 170))
    credits.attemptResize(QgsLayoutSize(80, 22))
    s.layout.addLayoutItem(credits)
    page_no = QgsLayoutItemLabel(s.layout)
    page_no.setText("[% @atlas_featurenumber || ' / ' || @atlas_totalfeatures %]")
    page_no.setTextFormat(text_format(9))
    page_no.attemptMove(QgsLayoutPoint(210, 194))
    page_no.attemptResize(QgsLayoutSize(40, 6))
    s.layout.addLayoutItem(page_no)
    atlas = s.layout.atlas()
    atlas.setCoverageLayer(s.kec)
    atlas.setPageNameExpression('"WADMKC"')
    atlas.setFilenameExpression("'atlas_' || \"WADMKC\"")
    atlas.setEnabled(True)
    m.setAtlasDriven(True)
    m.setAtlasScalingMode(QgsLayoutItemMap.AtlasScalingMode.Auto)
    m.setAtlasMargin(0.10)
    s.designer = iface.openLayoutDesigner(s.layout)
    s.win = s.designer.window()
    s.win.resize(1500, 950)
    menus = {}
    for menu in s.win.menuBar().findChildren(QMenu):
        title = menu.title().replace("&", "")
        if title in ("Add Item", "Atlas", "Layout"):
            menus[title] = [a.text().replace("&", "") for a in menu.actions() if a.text()]
    notes.append(f"designer menus: {menus}")


def preview_on():
    """Turn on the atlas preview of the designer, so the page shows the first kecamatan."""
    from qgis.PyQt.QtWidgets import QAction
    act = next(a for a in s.win.findChildren(QAction) if a.text().replace("&", "") == "Preview Atlas")
    if not act.isChecked():
        act.trigger()
    s.layout.atlas().seekTo(0)
    s.designer.view().zoomFull()
    notes.append(f"preview atlas: {act.isChecked()}, first page {s.layout.atlas().nameForPage(0)}")


def snap_window(name):
    def step():
        s.snap(name, s.win)
    step.__name__ = "window_" + name.replace("-", "_")
    return step


def dock(title_part, item=None, name=None):
    def step():
        if item is not None:
            s.layout.setSelectedItem(getattr(s, item))
        docks = {d.windowTitle(): d for d in s.win.findChildren(QDockWidget)}
        if not hasattr(s, "dock_titles"):
            s.dock_titles = True
            notes.append(f"designer docks: {sorted(docks)}")
        d = next(d for t, d in docks.items() if title_part in t)
        d.show()
        d.raise_()
        s.current_dock = d
    step.__name__ = f"dock_{title_part.replace(' ', '_')}_{item}"
    return step


def expand(*titles, collapse=()):
    """Open and close sections of the current dock (collapsible group boxes)."""
    def step():
        from qgis.PyQt.QtWidgets import QGroupBox
        boxes = s.current_dock.findChildren(QGroupBox)
        from qgis.gui import QgsCollapsibleGroupBoxBasic
        from qgis.PyQt import sip
        for box in (sip.cast(b, QgsCollapsibleGroupBoxBasic) for b in boxes if b.metaObject().className().startswith("QgsCollapsibleGroupBox")):
            if box.title() in titles:
                box.setCollapsed(False)
            elif box.title() in collapse:
                box.setCollapsed(True)
    step.__name__ = "expand_" + "_".join(t.replace(" ", "") for t in titles)
    return step


def degrees_option():
    """What the scale bar offers when its map is in degrees (notes only)."""
    from qgis.PyQt.QtWidgets import QApplication
    s.map.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
    s.layout.setSelectedItem(s.map)
    s.layout.setSelectedItem(s.bar)
    QApplication.processEvents()
    d = next(d for d in s.win.findChildren(QDockWidget) if "Item Properties" in d.windowTitle())
    units = [c for c in d.findChildren(QComboBox) if c.isVisible() and any("Kilometers" == c.itemText(i) for i in range(c.count()))]
    notes.append(f"scale bar units with the map in EPSG:4326: {[c.itemText(0) for c in units]}")
    s.map.setCrs(QgsCoordinateReferenceSystem())
    s.map.refresh()


def dock_picture(name, height=None):
    def step():
        d = s.current_dock
        if height:
            d.setFloating(True)
            d.resize(420, height)
        from qgis.PyQt.QtWidgets import QApplication
        QApplication.processEvents()
        notes.append(f"{name}: labels {' | '.join(sorted({w.text() for w in d.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 60}))}")
        notes.append(f"{name}: buttons {' | '.join(sorted({w.text() for w in d.findChildren(QAbstractButton) if w.isVisible() and w.text() and len(w.text()) < 60}))}")
        notes.append(f"{name}: combos {' | '.join(c.currentText() + ' [' + ' / '.join(c.itemText(i) for i in range(min(c.count(), 14))) + ']' for c in d.findChildren(QComboBox) if c.isVisible())}")
        s.snap(name, d)
        if height:
            d.setFloating(False)
    step.__name__ = "dock_picture_" + name.replace("-", "_")
    return step


def pages(mode):
    """Render chosen atlas pages to images, with the scale of each page."""
    def step():
        atlas = s.layout.atlas()
        if mode == "fixed":
            s.map.setAtlasScalingMode(QgsLayoutItemMap.AtlasScalingMode.Fixed)
            s.map.setScale(FIXED)
        atlas.beginRender()
        scales = []
        for i in range(atlas.count()):
            atlas.seekTo(i)
            s.map.refresh()
            scales.append((atlas.nameForPage(i), round(s.map.scale())))
            if atlas.nameForPage(i) in ("Pakem", "Minggir"):
                image = QgsLayoutExporter(s.layout).renderPageToImage(0, QSize(1485, 1050))
                image.save(str(s.OUT / f"15-{mode}-{atlas.nameForPage(i).lower()}.png"))
        atlas.endRender()
        notes.append(f"pages, {mode}: " + ", ".join(f"{n} 1:{v:,}" for n, v in scales))
    step.__name__ = f"pages_{mode}"
    return step


def export_pdf():
    pdf = HOME / "atlas_sleman.pdf"
    result, error = QgsLayoutExporter.exportToPdf(s.layout.atlas(), str(pdf), QgsLayoutExporter.PdfExportSettings())
    data = pdf.read_bytes()
    notes.append(f"atlas PDF: result {result}, {pdf.stat().st_size:,} bytes, pages {data.count(b'/Type /Page') - data.count(b'/Type /Pages')}")


def package_dialog():
    import processing
    s.dlg = processing.createAlgorithmDialog("native:package", {"LAYERS": [s.desa, s.kec, s.roads], "OVERWRITE": True})
    s.dlg.show()
    s.dlg.resize(900, 600)
    notes.append("package dialog labels: " + " | ".join(sorted({w.text() for w in s.dlg.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 90})))
    from qgis.PyQt.QtWidgets import QCheckBox
    notes.append("package dialog checkboxes: " + " | ".join(f"{c.text()}={c.isChecked()}" for c in s.dlg.findChildren(QCheckBox) if c.isVisible()))
    alg = QgsApplication.processingRegistry().algorithmById("native:package")
    layers = next(d for d in alg.parameterDefinitions() if d.name() == "LAYERS")
    notes.append(f"package LAYERS type: {layers.layerType()}")


def dialog_picture(name):
    def step():
        s.dlg.grab().save(str(s.OUT / f"{name}.png"))
        s.dlg.close()
    step.__name__ = "picture_" + name.replace("-", "_")
    return step


def write_notes():
    (s.OUT / "ch15-checks.txt").write_text("\n".join(str(n) for n in notes) + "\n", encoding="utf-8")


s.run("ch15", [s.light, folder, layout, preview_on, snap_window("15-designer"),
               dock("Item Properties", "map"), expand("Controlled by Atlas", collapse=("Layers", "Extents")), dock_picture("15-map-props", 900),
               dock("Item Properties", "bar"), dock_picture("15-scalebar-props", 900), degrees_option,
               dock("Item Properties", "legend"), dock_picture("15-legend-props", 900),
               dock("Atlas"), dock_picture("15-atlas-panel", 700),
               pages("auto"), pages("fixed"), export_pdf, package_dialog, dialog_picture("15-package"), write_notes])
