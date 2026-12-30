"""Writes each desktop app's installer background from src/.

Run by generate.sh inside its pinned container, which supplies rsvg-convert,
and fontconfig seeing fonts/ and nothing else. It owns installer-background/
whole: it is emptied and written again, so an output nobody writes any more
disappears with it.
"""

import pathlib
import re
import shutil
import string
import struct
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET
import zlib
from xml.sax.saxutils import escape

SVG = "http://www.w3.org/2000/svg"

ROOT = pathlib.Path(sys.argv[1])
TEMPLATE = ROOT / "src" / "installer-background.svg"
COLOURS = ROOT / "src" / "colours.toml"
APPS = ROOT / "src" / "apps.toml"
FONTS = ROOT / "fonts"
INSTALLER_BACKGROUND = ROOT / "installer-background"

HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{6}")
LOWERCASE_NAME = re.compile(r"[a-z]+")

# Each weight a text may ask for, and the name a font gives its instance of that weight.
WEIGHT_STYLES = {
    "100": "Thin", "200": "ExtraLight", "300": "Light", "400": "Regular", "500": "Medium",
    "600": "SemiBold", "700": "Bold", "800": "ExtraBold", "900": "Black",
}
# The installer background's scales: 1x, at 72 pixels to the inch, and 2x, at 144, for a Retina screen.
SCALES = (1, 2)


def colours():
    """src/colours.toml: each colour the template may name, as #rrggbb."""
    with COLOURS.open("rb") as file:
        found = tomllib.load(file)
    for name, value in found.items():
        if LOWERCASE_NAME.fullmatch(name) is None or name == "app":
            raise SystemExit(f"{COLOURS}: {name!r} must be lowercase letters, and not app, which stands for an app's name")
        if not isinstance(value, str) or HEX_COLOUR.fullmatch(value) is None:
            raise SystemExit(f"{COLOURS}: {name} must be a #rrggbb colour, not {value!r}")
    return found


def apps():
    """src/apps.toml: each desktop app, keyed in lowercase letters, by the name it gives itself."""
    with APPS.open("rb") as file:
        found = tomllib.load(file)
    if not found:
        raise SystemExit(f"{APPS}: names no app")
    for key, app in found.items():
        if LOWERCASE_NAME.fullmatch(key) is None or not isinstance(app, dict) or set(app) != {"name"} \
                or not isinstance(app["name"], str) or not app["name"]:
            raise SystemExit(f"{APPS}: [{key}] must be keyed in lowercase letters and have a name and nothing else")
    return {key: app["name"] for key, app in found.items()}


def font_styles():
    """Each family and style fontconfig offers rsvg-convert, which must be fonts/'s every font and
    nothing else, so that no other font draws a text in place of one fonts/ lacks."""
    listed = [
        line.split("\t") for line in subprocess.run(
            ["fc-list", "--format", "%{file}\t%{family[0]}\t%{style[0]}\n"],
            check=True, capture_output=True, text=True).stdout.splitlines()
    ]
    offered = sorted({file for file, _, _ in listed})
    shipped = sorted(str(path) for path in FONTS.glob("*.ttf"))
    if offered != shipped:
        raise SystemExit(f"fontconfig offers {', '.join(offered)}, where it must offer fonts/'s {', '.join(shipped)}")
    return {(family, style) for _, family, style in listed}


def installer_background(palette, name, styles):
    """The template filled in for the app of this name, and its size: every colour named, and every
    text in a family and at a weight one of fonts/ has."""
    template = TEMPLATE.read_text()
    named = "$" + ", $".join(palette)
    if HEX_COLOUR.search(template):
        raise SystemExit(f"{TEMPLATE}: names each colour, as {named}, never writes one as #rrggbb")
    try:
        filled = string.Template(template).substitute(palette, app=escape(name))
    except KeyError as error:
        raise SystemExit(f"{TEMPLATE}: ${error.args[0]} is neither $app nor one of {named}") from None
    except ValueError as error:
        raise SystemExit(f"{TEMPLATE}: {error}") from None
    root = ET.fromstring(filled)
    width, height = root.get("width", ""), root.get("height", "")
    if not (width.isdigit() and height.isdigit()) or root.get("viewBox") != f"0 0 {width} {height}":
        raise SystemExit(f"{TEMPLATE}: the width and height must be whole points, and the viewBox 0 0 width height")
    for text in root.iter(f"{{{SVG}}}text"):
        family, weight = text.get("font-family"), text.get("font-weight")
        if (family, WEIGHT_STYLES.get(weight)) not in styles:
            raise SystemExit(f"{TEMPLATE}: {text.text!r} is in {family!r} at weight {weight!r}, which no font in fonts/ has")
    return filled, int(width), int(height)


def unfilter(kind, row, above):
    """A PNG row of 3-byte RGB pixels as it was before its filter, given the row above it as it was."""
    if kind == 1:
        for i in range(3, len(row)):
            row[i] = (row[i] + row[i - 3]) & 0xFF
    elif kind == 2:
        row = bytearray((value + up) & 0xFF for value, up in zip(row, above))
    elif kind == 3:
        for i in range(len(row)):
            row[i] = (row[i] + ((row[i - 3] if i >= 3 else 0) + above[i]) // 2) & 0xFF
    elif kind == 4:
        for i in range(len(row)):
            left, up, up_left = (row[i - 3] if i >= 3 else 0), above[i], (above[i - 3] if i >= 3 else 0)
            guess = left + up - up_left
            nearest = min((abs(guess - left), 0, left), (abs(guess - up), 1, up), (abs(guess - up_left), 2, up_left))
            row[i] = (row[i] + nearest[2]) & 0xFF
    elif kind != 0:
        raise SystemExit(f"rsvg-convert wrote a PNG row with filter {kind}, which PNG does not have")
    return row


def opaque_rgb(png):
    """The width, height and RGB rows of a PNG rsvg-convert wrote of an opaque picture: cairo writes
    one as 8-bit RGB, not interlaced, and one with any transparency as RGBA."""
    if png[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("rsvg-convert wrote something other than a PNG")
    position, header, compressed = 8, None, bytearray()
    while position < len(png):
        length, kind = struct.unpack_from(">I4s", png, position)
        if kind == b"IHDR":
            header = struct.unpack_from(">IIBBBBB", png, position + 8)
        elif kind == b"IDAT":
            compressed += png[position + 8:position + 8 + length]
        position += 12 + length
    width, height, depth, colour_type, _, _, interlace = header
    if (depth, colour_type, interlace) != (8, 2, 0):
        raise SystemExit(f"{TEMPLATE}: rsvg-convert wrote it as other than 8-bit RGB, so it is not opaque throughout")
    raw = zlib.decompress(compressed)
    stride = 3 * width
    rgb, above = bytearray(), bytes(stride)
    for y in range(height):
        start = y * (stride + 1)
        above = unfilter(raw[start], bytearray(raw[start + 1:start + 1 + stride]), above)
        rgb += above
    return width, height, bytes(rgb)


def write_tiff(images, path):
    """A TIFF of each of images, (pixels to the inch, width, height, RGB rows), in turn, each in one
    Deflate-compressed strip: the scales of one picture, of which macOS draws the one its screen takes."""
    tiff = bytearray(b"II*\x00\x00\x00\x00\x00")
    link = 4
    for density, width, height, rgb in images:
        strip = zlib.compress(rgb, 9)
        strip_at = len(tiff)
        tiff += strip + b"\x00" * (len(strip) % 2)
        bits_at = len(tiff)
        tiff += struct.pack("<3H", 8, 8, 8)
        resolution_at = len(tiff)
        tiff += struct.pack("<2I", density, 1)
        # Each tag, its type (3 short, 4 long, 5 rational), its count and its value, or where its values are.
        entries = (
            (256, 4, 1, width),
            (257, 4, 1, height),
            (258, 3, 3, bits_at),
            (259, 3, 1, 8),  # Deflate
            (262, 3, 1, 2),  # RGB
            (273, 4, 1, strip_at),
            (277, 3, 1, 3),  # samples to the pixel
            (278, 4, 1, height),  # rows to the strip
            (279, 4, 1, len(strip)),
            (282, 5, 1, resolution_at),
            (283, 5, 1, resolution_at),
            (284, 3, 1, 1),  # each pixel's samples together
            (296, 3, 1, 2),  # resolution in inches
        )
        struct.pack_into("<I", tiff, link, len(tiff))
        tiff += struct.pack("<H", len(entries))
        for tag, kind, count, value in entries:
            tiff += struct.pack("<HHI", tag, kind, count)
            tiff += struct.pack("<HH", value, 0) if kind == 3 and count == 1 else struct.pack("<I", value)
        link = len(tiff)
        tiff += struct.pack("<I", 0)
    path.write_bytes(tiff)


def main():
    palette, names, styles = colours(), apps(), font_styles()
    shutil.rmtree(INSTALLER_BACKGROUND, ignore_errors=True)
    INSTALLER_BACKGROUND.mkdir()
    with tempfile.TemporaryDirectory() as scratch:
        for key, name in names.items():
            filled, width, height = installer_background(palette, name, styles)
            svg = pathlib.Path(scratch, f"{key}.svg")
            svg.write_text(filled)
            images = []
            for scale in SCALES:
                png = pathlib.Path(scratch, f"{key}@{scale}x.png")
                subprocess.run(
                    ["rsvg-convert", "-w", str(scale * width), "-h", str(scale * height), "-o", str(png), str(svg)],
                    check=True)
                images.append((72 * scale, *opaque_rgb(png.read_bytes())))
            write_tiff(images, INSTALLER_BACKGROUND / f"{key}.tiff")


main()
