"""Put numbers and letters on the screenshots of QGIS, and save them as the figures of the chapters.

  python figures/annotate.py ch01

The screenshots are in figures/raw/, made by `python qgis/shoot.py ch01`. Next to each picture of the whole
window is a .json file that says where the parts of the window are, so a number sits on its part even
when a later QGIS version moves it. The marks are numbers and letters only, without words, so the same
figure serves the English and the Indonesian chapter; the words are in the list under the figure.
"""
import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "figures" / "raw"
OUT = [ROOT / "en" / "images", ROOT / "id" / "images"]
MARK, INK, EDGE = "#b3261e", "#ffffff", "#8a8a8a"          # mark fill, mark text, picture border
FONT = "C:/Windows/Fonts/segoeuib.ttf"


def mark(draw, x, y, text, r=15):
    draw.ellipse([x - r, y - r, x + r, y + r], fill=MARK, outline=INK, width=2)
    draw.text((x, y - 1), text, fill=INK, font=ImageFont.truetype(FONT, int(r * 1.25)), anchor="mm")


def save(image, name):
    image = image.convert("RGB")
    ImageDraw.Draw(image).rectangle([0, 0, image.width - 1, image.height - 1], outline=EDGE)
    for folder in OUT:
        folder.mkdir(parents=True, exist_ok=True)
        image.save(folder / name, optimize=True)
    print(f"{name}: {image.width} x {image.height}")


def centre(box, fx=0.5, fy=0.5):
    x, y, w, h = box
    return x + w * fx, y + h * fy


def ch01():
    # The first start and the window with everything hidden need no marks
    for name in ("01-first-start", "01-map-only", "01-options-general"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")

    # The parts of the window
    image = Image.open(RAW / "01-window.png").convert("RGB")
    parts = json.loads((RAW / "01-window.json").read_text(encoding="utf-8"))
    draw = ImageDraw.Draw(image)
    bars = [box for key, box in parts.items() if key.startswith("toolbar:")]
    top, bottom = min(b[1] for b in bars), max(b[1] + b[3] for b in bars)
    places = {
        "1": centre(parts["menubar"], 0.47, 0.5),
        "2": (image.width * 0.905, (top + bottom) / 2),
        "3": centre(parts["panel:Browser"], 0.78, 0.5),
        "4": centre(parts["panel:Layers"], 0.78, 0.5),
        "5": centre(parts["canvas"], 0.5, 0.86),
        "6": centre(parts["panel:ProcessingToolboxDockWidget"], 0.78, 0.5),
        "7": centre(parts["status:LocatorWidget"], 1.4, 0.5),
        "8": centre(parts["statusbar"], 0.40, 0.5),
    }
    for text, (x, y) in places.items():
        mark(draw, x, min(max(y, 16), image.height - 16), text)
    save(image, "01-window.png")

    # The status bar, larger, with letters above its parts
    x0 = parts["status:mCoordsEdit"][0] - 16
    y0, h = parts["statusbar"][1], parts["statusbar"][3]
    scale, room = 1.6, 40
    strip = Image.open(RAW / "01-window.png").convert("RGB").crop((x0, y0, image.width, y0 + h))
    strip = strip.resize((int(strip.width * scale), int(strip.height * scale)), Image.LANCZOS)
    page = Image.new("RGB", (strip.width, strip.height + room), "#ffffff")
    page.paste(strip, (0, room))
    draw = ImageDraw.Draw(page)
    letters = {"a": "status:mCoordsEdit", "b": "status:mScaleWidget", "c": "status:mMagnifierWidget",
               "d": "status:mRotationEdit", "e": "status:mRenderSuppressionCBox",
               "f": "status:mOntheFlyProjectionStatusButton", "g": "status:mMessageLogViewerButton"}
    for text, key in letters.items():
        x = (centre(parts[key])[0] - x0) * scale
        mark(draw, x, room / 2, text, r=14)
    save(page, "01-status-bar.png")


def ch02():
    """No marks in this chapter: the pictures go in as they are, the Project Properties window cut to its top part."""
    for name in ("02-browser", "02-vector", "02-raster", "02-cells", "02-unavailable"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    window = Image.open(RAW / "02-project-properties.png")
    save(window.crop((0, 0, window.width, 250)), "02-project-properties.png")


def ch03():
    """No marks. The dialog of the mixed GeoJSON loses its first line (a temporary path); the web page is kept as
    taken in the built-in browser on 2026-12-14."""
    for name in ("03-information", "03-metadata", "03-browser-geojson"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    dialog = Image.open(RAW / "03-add-geojson.png")
    save(dialog.crop((0, 26, dialog.width, dialog.height)), "03-add-geojson.png")
    save(Image.open(RAW / "03-overpass-turbo.jpg"), "03-overpass-turbo.png")


def ch04():
    """No marks: the pictures go in as they are."""
    for name in ("04-world-4326", "04-world-3857", "04-world-8857", "04-sleman-degrees", "04-sleman-metres",
                 "04-project-crs", "04-buffer"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch05():
    """No marks. The measurement settings are cut from the Project Properties picture of Chapter 2."""
    for name in ("05-srgi2013", "05-area-degrees", "05-area-metres"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    window = Image.open(RAW / "02-project-properties.png")
    save(window.crop((150, 250, window.width, 440)), "05-measurements.png")


def ch06():
    """No marks."""
    for name in ("06-table", "06-sorted", "06-filtered", "06-fields", "06-text-sorted", "06-refactor", "06-number-sorted"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch07():
    """No marks. The Delimited Text picture loses the list of pages at the left, which Chapter 3 showed."""
    for name in ("07-joins", "07-desa-joined", "07-bps-detected", "07-kec-wrong", "07-kec-fixed"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    window = Image.open(RAW / "07-delimited.png")
    save(window.crop((350, 0, window.width, 830)), "07-delimited.png")


def ch08():
    """No marks."""
    for name in ("08-crowded", "08-statistics", "08-select-location", "08-no-hospital", "08-by-kecamatan"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch09():
    """No marks."""
    for name in ("09-status", "09-equal", "09-quantile", "09-jenks", "09-symbology", "09-counts"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch10():
    """No marks. The Browser picture is not used: a fresh profile has no XYZ connection to show."""
    for name in ("10-labels", "10-label-page", "10-roads-far", "10-roads-near", "10-rules-page", "10-osm", "10-rbi"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch11():
    """Two crops of the scanned sheet itself (its grid labels and its grid note), and the QGIS pictures unmarked."""
    sheet = Image.open(ROOT / "sample-data" / "jogjakarta_1944.jpg")
    save(sheet.crop((280, 2960, 900, 3200)), "11-grid-corner.png")
    save(sheet.crop((2850, 3220, 3700, 3440)), "11-grid-note.png")
    for name in ("11-custom-crs", "11-coordinates", "11-transform", "11-georeferencer", "11-result", "11-result-near"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    table = Image.open(RAW / "11-mistake-table.png")
    save(table.crop((0, 0, 675, table.height)), "11-mistake-table.png")


def ch12():
    """No marks; the snapping toolbar is cut to its buttons."""
    for name in ("12-new-geopackage", "12-form-page", "12-form-empty", "12-form-filled", "12-drawn", "12-mistake"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    bar = Image.open(RAW / "12-snapping-toolbar.png")
    save(bar.crop((0, 0, 300, bar.height)), "12-snapping-toolbar.png")


def ch13():
    """No marks."""
    for name in ("13-validity", "13-duplicates", "13-buffer", "13-degrees", "13-buffers", "13-coverage", "13-join"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch14():
    """No marks."""
    for name in ("14-warp", "14-heights", "14-calc", "14-slope", "14-terrain", "14-zonal", "14-lc-nearest", "14-lc-bilinear", "14-population"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch15():
    """No marks."""
    for name in ("15-designer", "15-map-props", "15-scalebar-props", "15-atlas-panel", "15-auto-minggir", "15-auto-pakem", "15-fixed-minggir",
                 "15-package"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


if __name__ == "__main__":
    {"ch01": ch01, "ch02": ch02, "ch03": ch03, "ch04": ch04, "ch05": ch05, "ch06": ch06, "ch07": ch07, "ch08": ch08, "ch09": ch09, "ch10": ch10, "ch11": ch11, "ch12": ch12, "ch13": ch13, "ch14": ch14, "ch15": ch15}[sys.argv[1]]()
