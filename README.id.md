# QGIS Tingkat Dasar: Memetakan Kabupaten

Tutorial dari [OSGeo Indonesia](https://osgeo.id/): kursus pertama SIG yang lengkap dengan QGIS. Pembaca mulai dari
komputer yang kosong dan berakhir dengan atlas **Kabupaten Sleman** (D.I. Yogyakarta), satu halaman untuk setiap
kecamatan. Semua dikerjakan di jendela QGIS, tanpa plugin dan tanpa pemrograman. English: [README.md](README.md).

**Baca di [osgeo.id/basic-atlas](https://osgeo.id/basic-atlas/)**, dalam bahasa Indonesia atau bahasa Inggris.

15 bab dalam tujuh bagian. Setiap bab mulai dari tempat bab sebelumnya berakhir:

| Bagian | | Bab | English |
|---|---|---|---|
| I. Memulai | 1 | [Memasang QGIS dan mengenal jendela QGIS](id/01-installing-qgis.qmd) | [Installing QGIS and the QGIS window](en/01-installing-qgis.qmd) |
|  | 2 | [Proyek pertama dan data spasial](id/02-first-project.qmd) | [A first project and spatial data](en/02-first-project.qmd) |
|  | 3 | [Mencari data untuk Indonesia](id/03-finding-data.qmd) | [Finding data for Indonesia](en/03-finding-data.qmd) |
| II. Koordinat | 4 | [Sistem referensi koordinat](id/04-coordinate-reference-systems.qmd) | [Coordinate reference systems](en/04-coordinate-reference-systems.qmd) |
|  | 5 | [Koordinat di Indonesia](id/05-coordinates-in-indonesia.qmd) | [Coordinates in Indonesia](en/05-coordinates-in-indonesia.qmd) |
| III. Data atribut | 6 | [Tabel atribut](id/06-attribute-tables.qmd) | [Attribute tables](en/06-attribute-tables.qmd) |
|  | 7 | [Spreadsheet dan join tabel](id/07-spreadsheets-and-joins.qmd) | [Spreadsheets and joins](en/07-spreadsheets-and-joins.qmd) |
|  | 8 | [Seleksi dan ringkasan](id/08-selections-and-summaries.qmd) | [Selections and summaries](en/08-selections-and-summaries.qmd) |
| IV. Menampilkan data | 9 | [Simbol dan peta koroplet](id/09-symbols-and-choropleth-maps.qmd) | [Symbols and choropleth maps](en/09-symbols-and-choropleth-maps.qmd) |
|  | 10 | [Label, aturan, dan peta dasar](id/10-labels-rules-and-basemaps.qmd) | [Labels, rules and basemaps](en/10-labels-rules-and-basemaps.qmd) |
| V. Membuat data | 11 | [Georeferensi peta lama](id/11-georeferencing.qmd) | [Georeferencing an old map](en/11-georeferencing.qmd) |
|  | 12 | [Digitasi dan formulir](id/12-digitizing-and-forms.qmd) | [Digitizing and forms](en/12-digitizing-and-forms.qmd) |
| VI. Analisis | 13 | [Analisis vektor](id/13-vector-analysis.qmd) | [Vector analysis](en/13-vector-analysis.qmd) |
|  | 14 | [Raster dan medan](id/14-rasters-and-terrain.qmd) | [Rasters and terrain](en/14-rasters-and-terrain.qmd) |
| VII. Atlas | 15 | [Halaman peta dan atlas Sleman](id/15-map-page-and-atlas.qmd) | [The map page and the atlas of Sleman](en/15-map-page-and-atlas.qmd) |

Tutorial ini ditulis dalam bahasa Inggris lebih dahulu; edisi bahasa Indonesia diterjemahkan darinya. Nama menu dan
dialog QGIS tetap dalam bahasa Inggris, seperti yang tampak di gambar, karena QGIS 4.4.0 tidak menyediakan antarmuka
bahasa Indonesia.

## Untuk siapa

Siapa saja yang ingin belajar QGIS dari awal. Tidak perlu pengalaman dengan peta dan tidak perlu bisa memprogram.

## Cakupan dan batasan

- **Sebuah kursus, bukan atlas resmi.** Peta-petanya dibuat dari data terbuka untuk mengajarkan sebuah metode. Batas
  wilayahnya bukan rujukan hukum dan angkanya bukan statistik resmi.
- **Satu tempat, satu hasil.** Setiap bab bekerja di Sleman dan dibangun di atas bab sebelumnya.
- **Kesalahan yang disengaja.** Banyak bab dimulai dari kesalahan yang benar-benar dibuat pemula, mengukur seberapa
  jauh hasilnya bergeser, lalu memperbaikinya.
- **Tanpa plugin.** Hanya yang dipasang oleh QGIS: alat-alatnya sendiri dan alat GDAL.

## Mengikuti bab-babnya

1. **Pasang [QGIS](https://qgis.org/).** Bab 1 menunjukkan caranya. Bab-bab ini dibuat dengan QGIS 4.4.0 di
   Windows 11.
2. **Unduh repositori ini** (di GitHub: **Code > Download ZIP**). Data untuk bab-bab ini ada di `sample-data/`.
3. **Buka halaman bab** di situs web, atau file `.qmd` di `id/` atau `en/`, dan ikuti langkahnya di QGIS.

## Dari mana angka-angkanya berasal

Setiap angka dan fakta di bab-bab ini berasal dari satu baris di [`ledger.md`](ledger.md), yang diterbitkan sebagai
halaman sumber di situs web. Setiap baris menyebutkan bagaimana sebuah fakta diukur, dengan skrip apa dan kapan, atau
di mana dan kapan dibaca. Tabel itu ditulis dalam bahasa Inggris.

## Susunan repositori

| Path | Isinya |
|---|---|
| `en/`, `id/` | bab-bab dan halaman beranda, dalam bahasa Inggris dan bahasa Indonesia |
| `tutorial.yml` | judul, ringkasan, bagian, dan urutan bab dalam kedua bahasa; menu dan tabel bab dibangun darinya |
| `ledger.md` | tabel sumber |
| `sample-data/` | potongan kecil data dan skrip yang membuatnya |
| `qgis/` | skrip di balik angka dan gambar: `check_chNN.py` mengukur apa yang dinyatakan sebuah bab (dijalankan dengan Python milik QGIS); `shoot.py` membuka QGIS dengan profil bersih dan menjalankan `shots_chNN.py` di dalamnya untuk mengambil tangkapan layar |
| `figures/` | `hero.py`, yang menggambar citra di bagian atas halaman beranda dari `sample-data/`; `annotate.py`, yang memotong tangkapan layar yang ditulis `qgis/shoot.py` ke `figures/raw/`, memberi tanda bernomor pada sebagian, dan menulisnya ke `en/images/` dan `id/images/` |
| `tools/` | alat situs web (`site.py`, `prepare.py`, `check_site.py`, `check_size.py`), dan `translations.py` |
| `.github/workflows/` | `publish.yml`, yang merender bab-bab dan menerbitkan situs |
| `_quarto.yml`, `index.qmd`, `assets/` | situs web, dengan struktur dan gaya [osgeo.id](https://osgeo.id/) |

Untuk membangun situs sendiri: `python tools/site.py render` (Quarto 1.11 atau lebih baru dan Python dengan
`pyyaml`; tambahkan `--outside <folder>` jika repositori berada di folder yang disinkronkan ke cloud), atau
`python tools/site.py preview` selama menulis.

## Berkontribusi

Koreksi dan terjemahan sangat diterima: lihat [CONTRIBUTING.id.md](CONTRIBUTING.id.md). Pertanyaan dan koreksi:
[issues](https://github.com/osgeoid/basic-atlas/issues).

## Lisensi dan sitasi

Kode berlisensi [Mozilla Public License 2.0](LICENSE); teks dan gambar berlisensi [CC BY 4.0](LICENSE-CONTENT.md).
Data mengikuti ketentuannya masing-masing, yang tercantum di halaman beranda dan halaman sumber. Untuk mengutip
tutorial ini, gunakan [CITATION.cff](CITATION.cff) ("Cite this repository" di GitHub).

Dikelola oleh Benny Istanto untuk OSGeo Indonesia.
