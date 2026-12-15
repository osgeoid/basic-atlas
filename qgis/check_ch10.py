"""Measure what Chapter 10 says about labels, rules and web layers.

  python-qgis.bat qgis/check_ch10.py

Prints: the XYZ connections QGIS 4.4 ships with, and the URL and credit of OpenStreetMap; whether the Rupabumi map
service of BIG and the population feature service of the DIY geoportal open as layers, with their CRS, size and
credit; and the road classes of the OpenStreetMap sample. Needs the internet. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import QgsApplication, QgsRasterLayer, QgsSettings, QgsVectorLayer

ROOT = Path(__file__).resolve().parents[1]
app = QgsApplication([], False)
app.initQgis()

RBI = "https://geoservices.big.go.id/rbi/rest/services/BASEMAP/Rupabumi_Indonesia/MapServer"
POP = "https://geoportal.jogjaprov.go.id/server/rest/services/DISPERINDAG/DIY_34_DPMKKPS_PENDUDUK_PERKALURAHAN_2025_AR/FeatureServer/0"


def main():
    settings = QgsSettings()
    keys = [k for k in settings.allKeys() if "xyz" in k.lower()]
    print("xyz settings keys:", len(keys), [k for k in keys if "url" in k.lower()][:12])
    try:
        from qgis.core import QgsXyzConnectionSettings
        print("xyz connections:", QgsXyzConnectionSettings.sTreeXyzConnections.items())
    except Exception as e:  # noqa: BLE001
        print("QgsXyzConnectionSettings:", type(e).__name__, e)

    osm = QgsRasterLayer("type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0", "OpenStreetMap", "wms")
    print(f"OpenStreetMap XYZ: valid {osm.isValid()}, {osm.crs().authid()}, attribution '{osm.metadata().rights()}' '{osm.attribution()}'"
          if hasattr(osm, "attribution") else f"OpenStreetMap XYZ: valid {osm.isValid()}, {osm.crs().authid()}")

    rbi = QgsRasterLayer(f"crs='EPSG:3857' format='PNG32' layer='' url='{RBI}'", "Rupabumi Indonesia", "arcgismapserver")
    print(f"BIG Rupabumi (arcgismapserver): valid {rbi.isValid()}, {rbi.crs().authid()}, error '{rbi.error().summary()[:200]}'")
    if rbi.isValid():
        print(f"   extent {rbi.extent().toString(0)}; rights {rbi.metadata().rights()}; abstract '{rbi.metadata().abstract()[:120]}'")

    pop = QgsVectorLayer(f"crs='EPSG:4326' url='{POP}'", "penduduk 2025", "arcgisfeatureserver")
    print(f"DIY population (arcgisfeatureserver): valid {pop.isValid()}, {pop.featureCount()} features, {pop.crs().authid()}, "
          f"fields {pop.fields().names()[:12]}")
    if pop.isValid():
        sleman = [f for f in pop.getFeatures() if "SLEMAN" in str([f[n] for n in pop.fields().names()]).upper()]
        print(f"   features naming Sleman: {len(sleman)}")

    roads = QgsVectorLayer(f"{ROOT / 'sample-data' / 'sleman_osm.gpkg'}|layername=roads", "roads", "ogr")
    values = [f["highway"] for f in roads.getFeatures()]
    print("roads by highway:", sorted(((v, values.count(v)) for v in set(values)), key=lambda x: -x[1]))


main()
app.exitQgis()
