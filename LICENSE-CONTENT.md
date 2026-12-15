# Licence of the tutorial text and figures

The code in this repository (the code cells of the chapters, `tools/`, `assets/*.lua` and the other
scripts) is under the Mozilla Public License 2.0 in [`LICENSE`](LICENSE).

The text of the chapters and pages, and the figures they contain, are under the
**Creative Commons Attribution 4.0 International licence (CC BY 4.0)**: you may share and adapt them for
any purpose, provided you give appropriate credit, link to the licence and say whether you made changes.

- Summary: <https://creativecommons.org/licenses/by/4.0/>
- Full legal text: <https://creativecommons.org/licenses/by/4.0/legalcode>

Suggested credit: "From *QGIS Basics: Mapping a Kabupaten* by Benny Istanto, https://osgeo.id/basic-atlas/,
CC BY 4.0."

The OSGeo Indonesia logo and emblem in `assets/brand/` and the fonts in `assets/fonts/` are not covered
by either licence: the fonts keep their own licences (the `OFL-*.txt` files next to them), and the logo
belongs to OSGeo Indonesia.

Two figures of Chapter 10 show basemaps of others, which keep their own terms: `10-osm.png` shows map tiles of
OpenStreetMap (credit: OpenStreetMap and its contributors, <https://www.openstreetmap.org/copyright>), and
`10-rbi.png` shows the Rupabumi Indonesia map of Badan Informasi Geospasial (© Badan Informasi Geospasial). Those
basemaps are not covered by the CC BY 4.0 of this tutorial (ledger L62, L63).

The hero image of the home pages, `assets/hero/hero.webp`, is drawn by `figures/hero.py` from four of the files below: `sleman_boundaries.gpkg` and `sleman_population_2025.csv` (desa coloured by people per km²), `sleman_osm.gpkg` (rivers, main roads, railway) and `sleman_dem.tif` (hillshade). The terms and credits of those files, given below, apply to what the image shows of them (ledger L88).

## Data in `sample-data/`

The data files keep the terms of their sources and are not covered by the two licences above.

`sleman_boundaries.gpkg` is cut from the administrative boundaries of Badan Informasi Geospasial (BIG), edition
June 2026 (ledger L10, L12). It may be used for **non-commercial purposes only**, with credit to BIG; this is the
maintainer's understanding of BIG's terms, because the files themselves carry no written licence (ledger L11). The
CC BY 4.0 licence of the text, which also allows commercial use, does not extend to this file. Boundaries with the
status "Batas Indikatif" are not a legal reference. For any other use, get the data from BIG and ask BIG.

`sleman_osm.gpkg` is cut from OpenStreetMap as it was on 14 December 2026, fetched through the Overpass API
(ledger L21). © OpenStreetMap contributors; the data is under the Open Database License 1.0,
<https://www.openstreetmap.org/copyright>.

`sleman_dem.tif` is cut from the Copernicus DEM GLO-30 (ledger L17, L19): produced using Copernicus WorldDEM-30
© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and
ESA; all rights reserved.

`sleman_landcover.tif` is cut from ESA WorldCover 2021 v200 (ledger L17, L19), CC BY 4.0: © ESA WorldCover project
2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.

`sleman_population.tif` is cut from WorldPop, Indonesia 2025, release R2025A (ledger L17, L19), CC BY 4.0,
DOI 10.5258/SOTON/WP00839.

`sleman_population_2025.csv` is the table of a layer of the geoportal of Daerah Istimewa Yogyakarta, made by Dinas
Pemberdayaan Masyarakat Kalurahan, Kependudukan dan Pencatatan Sipil DIY with Dinas Pertanahan dan Tata Ruang DIY
(ledger L15). The layer states no licence; it is used here with credit, for teaching.

`sleman_kecamatan_2025.csv` copies Tabel 3.1 of *Statistik Daerah Kabupaten Sleman 2026* of BPS Kabupaten Sleman
(ledger L50). The book forbids commercial use without written permission from BPS (ledger L32); the table is used
here with credit, for teaching, and is not covered by the CC BY 4.0 of this tutorial.

`jogjakarta_1944.jpg` is a map sheet of the U.S. Army Map Service of 1944, marked as public domain by Wikimedia
Commons (ledger L20).
