"""Measure what Chapter 2 says about projects, paths and shapefiles.

  python-qgis.bat qgis/check_ch02.py

It builds the reader's folder (atlas-sleman with data/ inside) in a temporary place, saves a project in it
with relative and with absolute paths, moves things around, and counts the layers that still open. It also
saves the villages as a shapefile and lists what changed. The numbers it prints are the ones in the ledger.
"""
import shutil
import tempfile
import zipfile
from pathlib import Path

from qgis.core import (Qgis, QgsApplication, QgsCoordinateTransformContext, QgsProject, QgsProviderRegistry, QgsRasterLayer, QgsVectorFileWriter,
                       QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
DATA = ["sleman_boundaries.gpkg", "sleman_osm.gpkg", "sleman_dem.tif"]
app = QgsApplication([], False)
app.initQgis()
project = QgsProject.instance()


def build(folder, absolute):
    """The project of the chapter: three boundary layers, roads, facilities and the heights."""
    (folder / "data").mkdir(parents=True)
    for name in DATA:
        if not (ROOT / "sample-data" / name).exists():
            print("  (not there yet:", name + ")")
            continue
        shutil.copy(ROOT / "sample-data" / name, folder / "data" / name)
    project.clear()
    project.setFilePathStorage(Qgis.FilePathType.Absolute if absolute else Qgis.FilePathType.Relative)
    layers = [QgsRasterLayer(str(folder / "data" / "sleman_dem.tif"), "sleman_dem")]
    for file, names in (("sleman_boundaries.gpkg", ["kabkota", "kecamatan", "desa"]), ("sleman_osm.gpkg", ["roads", "facilities"])):
        if not (folder / "data" / file).exists():
            continue
        layers += [QgsVectorLayer(f"{folder / 'data' / file}|layername={n}", n, "ogr") for n in names]
    assert all(layer.isValid() for layer in layers)
    project.addMapLayers(layers)
    assert project.write(str(folder / "atlas.qgz"))
    return len(layers)


def opens(path):
    """How many layers of a project file still find their data."""
    project.clear()
    project.read(str(path))
    layers = project.mapLayers().values()
    return sum(1 for layer in layers if layer.isValid()), len(layers)


def main():
    print("QGIS", Qgis.version(), "| default for new projects:", QgsProject().filePathStorage())
    work = Path(tempfile.mkdtemp(prefix="ch02-"))
    for label, absolute in (("relative paths (the default)", False), ("absolute paths", True)):
        home = work / ("abs" if absolute else "rel") / "atlas-sleman"
        n = build(home, absolute)
        with zipfile.ZipFile(home / "atlas.qgz") as z:
            names = z.namelist()
            text = z.read(next(x for x in names if x.endswith(".qgs"))).decode("utf-8")
        import re
        source = sorted(set(re.findall(r"<datasource>([^<]+)</datasource>", text)))[0]
        print(f"\n{label}: {n} layers; atlas.qgz is {(home / 'atlas.qgz').stat().st_size:,} bytes and holds {names}")
        print("  first data source in the project file:", source.replace(str(work).replace("\\", "/"), "<...>"))
        print("  opened where it was saved:", opens(home / "atlas.qgz"))
        project.clear()
        # 1. the project file alone goes somewhere else (sent by e-mail, moved to the desktop)
        alone = work / ("abs" if absolute else "rel") / "desktop"
        alone.mkdir()
        shutil.copy(home / "atlas.qgz", alone / "atlas.qgz")
        print("  project file copied without its data:", opens(alone / "atlas.qgz"), "(the data is still in the old place)")
        project.clear()
        # 2. the whole folder moves (renamed, so the old place no longer exists)
        moved = home.with_name("atlas-sleman-moved")
        home.rename(moved)
        print("  whole folder moved:", opens(moved / "atlas.qgz"))
        print("  project file without its data, old place gone:", opens(alone / "atlas.qgz"))
        project.clear()

    # Shapefile: what changes when the villages are saved in the old format
    desa = QgsVectorLayer(f"{ROOT / 'sample-data' / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "ESRI Shapefile"
    options.fileEncoding = "UTF-8"
    out = work / "shp" / "desa.shp"
    out.parent.mkdir()
    result = QgsVectorFileWriter.writeAsVectorFormatV3(desa, str(out), QgsCoordinateTransformContext(), options)
    assert result[0] == QgsVectorFileWriter.WriterError.NoError, result
    shp = QgsVectorLayer(str(out), "desa_shp", "ogr")
    files = sorted(p.name for p in out.parent.iterdir())
    before, after = [f.name() for f in desa.fields()], [f.name() for f in shp.fields()]
    print(f"\nshapefile: {len(files)} files {files}, {sum(p.stat().st_size for p in out.parent.iterdir()):,} bytes; features {shp.featureCount()}")
    print("  names only in the GeoPackage:", sorted(set(before) - set(after)), "| only in the shapefile:", sorted(set(after) - set(before)))
    print("  fields before:", len(before), "after:", len(after), "| longest name before:", max(before, key=len))
    gpkg = ROOT / "sample-data" / "sleman_boundaries.gpkg"
    print(f"  the GeoPackage: 1 file, {gpkg.stat().st_size:,} bytes, layers {[d.name() for d in QgsProviderRegistry.instance().querySublayers(str(gpkg))]}")
    kinds = {f.name(): f.typeName() for f in desa.fields()}
    print("  types in the GeoPackage:", {k: kinds[k] for k in ("LUASWH", "TIPADM", "KDEPUM")}, "| in the shapefile:",
          {f.name(): f"{f.typeName()}({f.length()},{f.precision()})" for f in shp.fields() if f.name() in ("LUASWH", "TIPADM", "KDEPUM")})
    shutil.rmtree(work, ignore_errors=True)


main()
app.exitQgis()
