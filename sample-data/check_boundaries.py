"""Measure sample-data/sleman_boundaries.gpkg: counts, codes, areas and how well the three layers fit.

  python sample-data/check_boundaries.py

The numbers it prints are the ones in the ledger. Needs Python with geopandas and pyproj (not QGIS).
"""
from pathlib import Path

import geopandas as gpd
from pyproj import Geod

FILE = Path(__file__).resolve().parent / "sleman_boundaries.gpkg"
GEOD = Geod(ellps="WGS84")


def ellipsoid_km2(frame):
    return frame.geometry.apply(lambda g: abs(GEOD.geometry_area_perimeter(g)[0]) / 1e6)


def main() -> None:
    desa, kec, kab = (gpd.read_file(FILE, layer=name) for name in ("desa", "kecamatan", "kabkota"))
    sleman = kab[kab.WADMKK == "Sleman"]
    print(f"file: {FILE.stat().st_size / 1e6:.2f} MB; CRS {desa.crs.to_string()}; "
          f"desa {len(desa)}, kecamatan {len(kec)}, kabkota {len(kab)}")
    print("kabkota:", ", ".join(f"{r.WADMKK} ({r.WADMPR}, {r.KDPKAB})" for r in kab.sort_values("KDPKAB").itertuples()))
    print("extent of Sleman (W, S, E, N):", [round(float(v), 4) for v in sleman.total_bounds])
    print("vertices in desa:", int(desa.geometry.count_coordinates().sum()),
          "| invalid shapes:", int((~desa.is_valid).sum()), int((~kec.is_valid).sum()), int((~kab.is_valid).sum()))

    # Codes
    empty = [c for c in desa.columns if c != "geometry" and (desa[c].isna() | (desa[c].astype(str).str.strip() == "")).all()]
    print("fields of desa that are empty in all 86 rows:", empty)
    print("example codes:", desa.loc[desa.WADMKD == "Caturtunggal", ["WADMKD", "WADMKC", "KDEPUM", "KDCPUM", "KDPKAB"]].values.tolist())
    print("Status:", desa.Status.value_counts().to_dict(), "| rows with UUPP:", int(desa.UUPP.notna().sum()))
    print("desa per kecamatan:", desa.groupby("WADMKC").size().sort_values().to_dict())
    print("duplicate desa names:", desa.WADMKD[desa.WADMKD.duplicated(keep=False)].tolist())

    # Areas: the field of BIG, the geodatabase's own field in degrees, and four ways of measuring
    print(f"LUASWH (field alias says HA): sum desa {desa.LUASWH.sum():.2f}, kecamatan {kec.LUASWH.sum():.2f}, kabupaten {sleman.LUASWH.sum():.2f}")
    print(f"SHAPE_Area (square degrees): sum desa {desa.SHAPE_Area.sum():.6f}")
    ways = {"ellipsoid WGS 84": ellipsoid_km2(desa)}
    for code, label in ((32749, "UTM 49S (EPSG:32749)"), (32748, "UTM 48S, the wrong zone (EPSG:32748)"),
                        (23835, "TM-3 zone 49.1 (EPSG:23835)"), (3857, "Web Mercator (EPSG:3857)")):
        ways[label] = desa.to_crs(code).area / 1e6
    base = ways["ellipsoid WGS 84"].sum()
    for label, areas in ways.items():
        print(f"area of the 86 desa, {label}: {areas.sum():.2f} km2 ({(areas.sum() / base - 1) * 100:+.3f}% against the ellipsoid)")
    worst = (desa.LUASWH / ways["ellipsoid WGS 84"] - 1).abs().max() * 100
    print(f"LUASWH against the ellipsoid, largest difference for one desa: {worst:.3f}%")
    table = desa.assign(km2=ways["UTM 49S (EPSG:32749)"]).groupby("WADMKC").km2.sum().round(2)
    print("km2 per kecamatan (UTM 49S):", table.to_dict())
    big, small = desa.assign(km2=ways["ellipsoid WGS 84"]).sort_values("km2").iloc[[-1, 0]].itertuples()
    print(f"largest desa: {big.WADMKD} ({big.WADMKC}) {big.km2:.2f} km2; smallest: {small.WADMKD} ({small.WADMKC}) {small.km2:.2f} km2")

    # Fit: do the desa fill their kecamatan, and the kecamatan the kabupaten?
    utm = {name: frame.to_crs(32749) for name, frame in (("desa", desa), ("kec", kec), ("kab", sleman))}
    union = utm["desa"].union_all()
    whole = utm["kab"].geometry.iloc[0]
    print(f"desa union against the kabupaten shape: {union.difference(whole).area:.1f} m2 outside, {whole.difference(union).area:.1f} m2 missing")
    overlap = sum(a.intersection(b).area for i, a in enumerate(utm["desa"].geometry) for b in utm["desa"].geometry.iloc[i + 1:] if a.intersects(b))
    print(f"overlap between desa: {overlap:.1f} m2")
    for row in utm["kec"].itertuples():
        inside = utm["desa"][utm["desa"].KDCPUM == row.KDCPUM].union_all()
        if inside.symmetric_difference(row.geometry).area > 1:
            print(f"  kecamatan {row.WADMKC}: differs from its desa by {inside.symmetric_difference(row.geometry).area:.1f} m2")

    # Chapter 5: the extent of Sleman in SRGI2013 / UTM 49S, and how many desa are smaller than the error of the wrong zone
    srgi = desa.to_crs(9489)
    x0, y0, x1, y1 = srgi.total_bounds
    print(f"SRGI2013 / UTM 49S: eastings {x0:,.0f} to {x1:,.0f}, northings {y0:,.0f} to {y1:,.0f}")
    km2 = srgi.area / 1e6
    print("TIPADM values:", desa["TIPADM"].value_counts().to_dict())
    print(f"desa smaller than 4.6 km2: {(km2 < 4.6).sum()} of {len(km2)}; median desa {km2.median():.2f} km2")

    # What the file says about itself: the fields BIG fills with metadata (Chapter 3)
    for field in ("METADATA", "SRS_ID", "FCODE", "REMARK"):
        print(f"{field}: {desa[field].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
