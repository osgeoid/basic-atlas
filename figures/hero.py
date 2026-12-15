"""Hero image of the two home pages (en/index.qmd, id/index.qmd): Sleman from the crater of Merapi to the city.

A strip 10.5 km wide along the meridian of the summit of Merapi, from 2 km north of the summit to the southern edge of
Sleman, drawn north-up in EPSG:9489 and then turned a quarter turn, so north is on the left and the city on the right.
Inside Sleman each desa is coloured by people per km² in the five Natural Breaks classes of Chapter 9 (ledger L58),
OrRd, over a hillshade of the DEM (sun 45 degrees high, from the north-east, so that it falls from the upper
left once the strip is turned); outside Sleman only the hillshade.
Kecamatan borders in white, rivers in blue, main roads in dark grey, the railway in black.

Reads sample-data/ only: sleman_dem.tif, sleman_boundaries.gpkg, sleman_population_2025.csv, sleman_osm.gpkg.
Writes assets/hero/hero.webp, 1800 x 517 px like the hero of the other OSGeo Indonesia tutorials, and prints the
numbers the caption uses. Run from the repository root: python figures/hero.py
"""
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask, rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "sample-data"
OUT = ROOT / "assets" / "hero" / "hero.webp"
W, H = 1800, 517                       # final image, north on the left
SCALE = 2                              # drawn at twice the size, then reduced, for clean lines
CRS = "EPSG:9489"
BREAKS = [402, 1366, 2419, 3642, 5375, 8279]             # Natural Breaks of kepadatan, Chapter 9 (ledger L58)
COLOURS = ["#fef0d9", "#fdcc8a", "#fc8d59", "#e34a33", "#b30000"]  # OrRd, 5 classes
NORTH_OF_SUMMIT = 2000                 # m of the strip north of the summit
LIGHT = 45                             # sun from the north-east: the upper left once north is on the left

# ---- the strip ---------------------------------------------------------------------------------------------------
desa = gpd.read_file(DATA / "sleman_boundaries.gpkg", layer="desa").to_crs(CRS)
kec = gpd.read_file(DATA / "sleman_boundaries.gpkg", layer="kecamatan").to_crs(CRS)
sleman = desa.dissolve()

with rasterio.open(DATA / "sleman_dem.tif") as src:
    dem4326, t4326, crs4326 = src.read(1).astype("float32"), src.transform, src.crs
r, c = np.unravel_index(np.argmax(dem4326), dem4326.shape)
lon, lat = rasterio.transform.xy(t4326, r, c)
summit = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs=4326).to_crs(CRS).iloc[0]
north = summit.y + NORTH_OF_SUMMIT
south = sleman.total_bounds[1]
length = north - south
width = length * H / W
west, east = summit.x - width / 2, summit.x + width / 2
res = length / (W * SCALE)
print(f"summit {dem4326.max():.0f} m at {lon:.4f} E, {lat:.4f}; strip {width / 1000:.1f} x {length / 1000:.1f} km, "
      f"{res * SCALE:.1f} m per pixel")

# ---- hillshade ---------------------------------------------------------------------------------------------------
cols, rows = H * SCALE, W * SCALE      # north-up grid: H across (west-east), W down (north-south)
grid = from_origin(west, north, res, res)
dem = np.full((rows, cols), np.nan, dtype="float32")
reproject(dem4326, dem, src_transform=t4326, src_crs=crs4326, dst_transform=grid, dst_crs=CRS,
          resampling=Resampling.bilinear, dst_nodata=np.nan)
assert not np.isnan(dem).any(), "the strip reaches beyond the DEM"
drow, dcol = np.gradient(dem, res)
nx, ny = -dcol, drow                   # surface normal (-dz/dx east, -dz/dy north): rows run south
norm = np.sqrt(nx ** 2 + ny ** 2 + 1)
az, alt = np.radians(LIGHT), np.radians(45)
shade = (nx * np.sin(az) * np.cos(alt) + ny * np.cos(az) * np.cos(alt) + np.sin(alt)) / norm
shade = np.clip(shade, 0, 1)

# ---- density per desa --------------------------------------------------------------------------------------------
pop = pd.read_csv(DATA / "sleman_population_2025.csv", dtype={"kode_wil": str})
desa = desa.merge(pop[["kode_wil", "jml"]], left_on="KDEPUM", right_on="kode_wil", how="left")
assert desa["jml"].notna().all(), "a desa without population"
desa["kepadatan"] = desa["jml"] / desa["LUASWH"]
desa["cls"] = np.clip(np.searchsorted(BREAKS, desa["kepadatan"], side="left") - 1, 0, 4)
cls = rasterize(((g, k + 1) for g, k in zip(desa.geometry, desa["cls"])), out_shape=(rows, cols),
                transform=grid, fill=0, dtype="uint8")
inside = cls > 0
shown = desa[desa.intersects(gpd.GeoSeries.from_xy([west, east], [south, north], crs=CRS).union_all().envelope)]
print(f"desa in the strip: {len(shown)} of {len(desa)}; kecamatan: {', '.join(sorted(shown['WADMKC'].unique()))}")

rgb = np.ones((rows, cols, 3), dtype="float32") * np.array([0.96, 0.95, 0.92])       # outside: pale paper
pal = np.array([matplotlib.colors.to_rgb(c) for c in COLOURS], dtype="float32")
rgb[inside] = pal[cls[inside] - 1]
light = 0.55 + 0.45 * shade[..., None]                                             # hillshade, multiplied
rgb = np.clip(rgb * np.where(inside[..., None], light, 0.5 + 0.5 * shade[..., None]), 0, 1)

# ---- lines -------------------------------------------------------------------------------------------------------
fig = plt.figure(figsize=(cols / 100, rows / 100), dpi=100)
ax = fig.add_axes((0, 0, 1, 1))
ax.imshow(rgb, extent=(west, east, south, north), interpolation="bilinear")
box = gpd.GeoSeries.from_xy([west, east], [south, north], crs=CRS).union_all().envelope.buffer(500)
clip = lambda g: gpd.clip(g, box)                                                 # noqa: E731
water = gpd.read_file(DATA / "sleman_osm.gpkg", layer="waterways").to_crs(CRS)
water = clip(water[water["waterway"] == "river"])
roads = gpd.read_file(DATA / "sleman_osm.gpkg", layer="roads").to_crs(CRS)
roads = clip(roads[roads["highway"].isin(["trunk", "primary", "secondary"])])
rail = clip(gpd.read_file(DATA / "sleman_osm.gpkg", layer="railways").to_crs(CRS))
water.plot(ax=ax, color="#3d7fb0", linewidth=1.3, alpha=0.9)
clip(kec.boundary.to_frame("geometry")).plot(ax=ax, color="white", linewidth=1.6, alpha=0.9)
roads.plot(ax=ax, color="#3a3a3a", linewidth=1.2, alpha=0.8)
rail.plot(ax=ax, color="black", linewidth=1.6)
clip(sleman.boundary.to_frame("geometry")).plot(ax=ax, color="#2b2b2b", linewidth=2.4)
ax.set_xlim(west, east)
ax.set_ylim(south, north)
ax.axis("off")
fig.canvas.draw()
img = Image.frombuffer("RGBA", fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert("RGB")
plt.close(fig)

img = img.transpose(Image.Transpose.ROTATE_90).resize((W, H), Image.Resampling.LANCZOS)  # north to the left
OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT, "WEBP", quality=88, method=6)
print(f"wrote {OUT.relative_to(ROOT).as_posix()}: {img.size[0]} x {img.size[1]} px, {OUT.stat().st_size:,} bytes")
