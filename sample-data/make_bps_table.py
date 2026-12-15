"""Make `sleman_kecamatan_2025.csv`: Tabel 3.1 of the BPS book *Statistik Daerah Kabupaten Sleman 2026*, page 16,
as a spreadsheet set to Indonesian would save it: semicolons between columns, decimal commas, dots between thousands,
and the total row at the end, as printed.

  python -I sample-data/make_bps_table.py <the book.pdf> [<result.csv>]

The book (Nomor Publikasi 34040.26009) is published by BPS Kabupaten Sleman at https://slemankab.bps.go.id; its notice
forbids commercial use without written permission from BPS (see LICENSE-CONTENT.md). The values are copied from the
text of the page, unchanged.
"""
import sys
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent


def main(book, result):
    lines = [line.strip() for line in fitz.open(book)[15].get_text().splitlines() if line.strip()]
    start = lines.index("Moyudan")
    end = lines.index("Sumber: Kabupaten Sleman Dalam Angka 2026")
    cells = lines[start:end]
    assert len(cells) == 18 * 4, len(cells)
    rows = ["Kecamatan;Penduduk_ribu;Kepadatan;Sex_ratio"]
    rows += [";".join(cells[i:i + 4]) for i in range(0, len(cells), 4)]
    Path(result).write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else HERE / "sleman_kecamatan_2025.csv")
