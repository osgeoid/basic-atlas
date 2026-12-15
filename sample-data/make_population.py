"""Make sample-data/sleman_population_2025.csv: people per kalurahan of Sleman, from the DIY geoportal.

  python sample-data/make_population.py <rows.json>

Source: the layer "Jumlah Penduduk per Kalurahan di Daerah Istimewa Yogyakarta Tahun 2025" of the geoportal
of Daerah Istimewa Yogyakarta, by Dinas Pemberdayaan Masyarakat Kalurahan, Kependudukan dan Pencatatan
Sipil DIY with Dinas Pertanahan dan Tata Ruang DIY. It is a count from the civil registry, not a census.
rows.json is the table of that layer without its shapes, saved on 2026-12-14 from

  https://geoportal.jogjaprov.go.id/server/rest/services/DISPERINDAG/DIY_34_DPMKKPS_PENDUDUK_PERKALURAHAN_2025_AR/FeatureServer/0/query?where=1=1&outFields=*&returnGeometry=false&f=json

The script keeps the 86 rows of Sleman and six columns, with the names and values of the source:
kode_wil (the Kemendagri code, with dots), kal_kel, kec_kapn, l (men), p (women), jml (all). It then checks
the table against sample-data/sleman_boundaries.gpkg. Needs Python with geopandas.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import geopandas as gpd

HERE = Path(__file__).resolve().parent
OUT = HERE / "sleman_population_2025.csv"
COLUMNS = ["kode_wil", "kal_kel", "kec_kapn", "l", "p", "jml"]


def main() -> None:
    features = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["features"]
    rows = sorted((f["attributes"] for f in features if f["attributes"]["kab_kota"] == "Sleman"), key=lambda r: r["kode_wil"])
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{OUT.name}: {len(rows)} rows, {OUT.stat().st_size} bytes, SHA-1 {hashlib.sha1(OUT.read_bytes()).hexdigest()}")
    print(f"men {sum(r['l'] for r in rows):,}, women {sum(r['p'] for r in rows):,}, all {sum(r['jml'] for r in rows):,}")
    print("rows where l + p is not jml:", sum(1 for r in rows if r["l"] + r["p"] != r["jml"]))

    # Against the boundaries: do the codes and the names agree?
    desa = gpd.read_file(HERE / "sleman_boundaries.gpkg", layer="desa", ignore_geometry=True)
    table = {r["kode_wil"]: r for r in rows}
    print("codes in the table without a desa:", sorted(set(table) - set(desa.KDEPUM)))
    print("desa without a row in the table:", sorted(set(desa.KDEPUM) - set(table)))
    other = [(d.KDEPUM, d.WADMKD, table[d.KDEPUM]["kal_kel"]) for d in desa.itertuples()
             if d.KDEPUM in table and d.WADMKD != table[d.KDEPUM]["kal_kel"]]
    print(f"same code, name written differently: {len(other)}", other)
    by_name = sum(1 for d in desa.itertuples() if any(r["kal_kel"] == d.WADMKD and r["kec_kapn"] == d.WADMKC for r in rows))
    print("desa found by name and kecamatan name alone:", by_name)
    kec = {}
    for r in rows:
        kec[r["kec_kapn"]] = kec.get(r["kec_kapn"], 0) + r["jml"]
    print("people per kecamatan:", dict(sorted(kec.items())))
    big, small = max(rows, key=lambda r: r["jml"]), min(rows, key=lambda r: r["jml"])
    print(f"most people: {big['kal_kel']} ({big['kec_kapn']}) {big['jml']:,}; fewest: {small['kal_kel']} ({small['kec_kapn']}) {small['jml']:,}")


if __name__ == "__main__":
    main()
