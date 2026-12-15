# QGIS Basics: Mapping a Kabupaten

A tutorial by [OSGeo Indonesia](https://osgeo.id/): a complete first course in GIS with QGIS. The reader starts with
an empty computer and ends with an atlas of **Kabupaten Sleman** (D.I. Yogyakarta), one page for each kecamatan.
Everything is done in the QGIS window, without plugins and without programming. Bahasa Indonesia:
[README.id.md](README.id.md).

**Read it at [osgeo.id/basic-atlas](https://osgeo.id/basic-atlas/)**, in English or Bahasa Indonesia.

15 chapters in seven parts. Each starts where the one before ends:

| Part | | Chapter | Bahasa Indonesia |
|---|---|---|---|
| I. Getting started | 1 | [Installing QGIS and the QGIS window](en/01-installing-qgis.qmd) | [Memasang QGIS dan mengenal jendela QGIS](id/01-installing-qgis.qmd) |
|  | 2 | [A first project and spatial data](en/02-first-project.qmd) | [Proyek pertama dan data spasial](id/02-first-project.qmd) |
|  | 3 | [Finding data for Indonesia](en/03-finding-data.qmd) | [Mencari data untuk Indonesia](id/03-finding-data.qmd) |
| II. Coordinates | 4 | [Coordinate reference systems](en/04-coordinate-reference-systems.qmd) | [Sistem referensi koordinat](id/04-coordinate-reference-systems.qmd) |
|  | 5 | [Coordinates in Indonesia](en/05-coordinates-in-indonesia.qmd) | [Koordinat di Indonesia](id/05-coordinates-in-indonesia.qmd) |
| III. Attribute data | 6 | [Attribute tables](en/06-attribute-tables.qmd) | [Tabel atribut](id/06-attribute-tables.qmd) |
|  | 7 | [Spreadsheets and joins](en/07-spreadsheets-and-joins.qmd) | [Spreadsheet dan join tabel](id/07-spreadsheets-and-joins.qmd) |
|  | 8 | [Selections and summaries](en/08-selections-and-summaries.qmd) | [Seleksi dan ringkasan](id/08-selections-and-summaries.qmd) |
| IV. Showing data | 9 | [Symbols and choropleth maps](en/09-symbols-and-choropleth-maps.qmd) | [Simbol dan peta koroplet](id/09-symbols-and-choropleth-maps.qmd) |
|  | 10 | [Labels, rules and basemaps](en/10-labels-rules-and-basemaps.qmd) | [Label, aturan, dan peta dasar](id/10-labels-rules-and-basemaps.qmd) |
| V. Making data | 11 | [Georeferencing an old map](en/11-georeferencing.qmd) | [Georeferensi peta lama](id/11-georeferencing.qmd) |
|  | 12 | [Digitizing and forms](en/12-digitizing-and-forms.qmd) | [Digitasi dan formulir](id/12-digitizing-and-forms.qmd) |
| VI. Analysis | 13 | [Vector analysis](en/13-vector-analysis.qmd) | [Analisis vektor](id/13-vector-analysis.qmd) |
|  | 14 | [Rasters and terrain](en/14-rasters-and-terrain.qmd) | [Raster dan medan](id/14-rasters-and-terrain.qmd) |
| VII. The atlas | 15 | [The map page and the atlas of Sleman](en/15-map-page-and-atlas.qmd) | [Halaman peta dan atlas Sleman](id/15-map-page-and-atlas.qmd) |

The tutorial is written in English first; the Indonesian edition is translated from it, with the names of the QGIS
interface left in English as they appear in the pictures.

## Who it is for

Anyone who wants to learn QGIS from the beginning. No experience with maps and no programming are needed.

## What it is, and is not

- **A course, not an official atlas.** The maps are made from open data to teach a method. The boundaries are not a
  legal reference and the numbers are not official statistics.
- **One place, one product.** Every chapter works on Sleman and builds on the chapter before it.
- **Mistakes on purpose.** Many chapters start from a mistake beginners really make, measure how far it moves the
  result, and fix it.
- **No plugins.** Only what QGIS installs: its own tools and those of GDAL.

## Following the chapters

1. **Install [QGIS](https://qgis.org/).** Chapter 1 shows how. The chapters were made with QGIS 4.4.0 on Windows 11.
2. **Download this repository** (on GitHub: **Code > Download ZIP**). The data of the chapters will be in
   `sample-data/`.
3. **Open the chapter pages** on the website, or the `.qmd` files in `en/` or `id/`, and follow them in QGIS.

## Where the numbers come from

Every number and fact in the chapters comes from a row of [`ledger.md`](ledger.md), published as the sources page of
the website. Each row says how a fact was measured, with which script and when, or where and when it was read.

## Repository layout

| Path | What it holds |
|---|---|
| `en/`, `id/` | the chapters and the home pages, in English and Bahasa Indonesia |
| `tutorial.yml` | chapter titles, summaries, parts and order in both languages; menus and chapter tables are built from it |
| `ledger.md` | the source ledger |
| `sample-data/` | small pieces of the data and the scripts that made them |
| `qgis/` | the scripts behind the numbers and pictures: `check_chNN.py` measures what a chapter states (run with the Python of QGIS); `shoot.py` starts QGIS with a clean profile and runs `shots_chNN.py` in it to take the screenshots |
| `figures/` | `hero.py`, which draws the image at the top of the home pages from `sample-data/`; `annotate.py`, which crops the screenshots that `qgis/shoot.py` writes to `figures/raw/`, puts numbered marks on some, and writes them to `en/images/` and `id/images/` |
| `tools/` | the site tools (`site.py`, `prepare.py`, `check_site.py`, `check_size.py`), and `translations.py` |
| `.github/workflows/` | `publish.yml`, which renders the chapters and publishes the site |
| `_quarto.yml`, `index.qmd`, `assets/` | the website, in the structure and style of [osgeo.id](https://osgeo.id/) |

To build the website yourself: `python tools/site.py render` (Quarto 1.11 or later and Python with `pyyaml`; add
`--outside <folder>` when the repository sits in a cloud-synced folder), or `python tools/site.py preview` while
writing.

## Contributing

Corrections and translations are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Questions and corrections:
[issues](https://github.com/osgeoid/basic-atlas/issues).

## Licence and citation

Code under the [Mozilla Public License 2.0](LICENSE); text and figures under [CC BY 4.0](LICENSE-CONTENT.md). The
data keep their own terms, listed on the home page and the sources page. To cite the tutorial, use
[CITATION.cff](CITATION.cff) ("Cite this repository" on GitHub).

Maintained by Benny Istanto for OSGeo Indonesia.
