"""Validate an SVG file and render it to a crisp scaled PNG via headless Edge/Chrome.

Usage:
  python render_and_validate.py --svg path/to/diagram.svg --png path/to/diagram.png \
      --width 1200 --height 900 --scale 2
"""

from __future__ import annotations

import argparse
import os
import pathlib
import shutil
import struct
import subprocess
import re
import base64
import tempfile
import xml.etree.ElementTree as ET


def find_browser() -> str:
    """Locate a Chromium-based browser executable (Edge or Chrome)."""
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    for cmd in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(cmd)
        if found:
            return found
    raise FileNotFoundError(
        "Could not find Microsoft Edge or Google Chrome for headless PNG rendering."
    )


LAYERS = {"layer-main-iso", "layer-section-aa", "layer-detail-b", "layer-main-annotations"}
SVG = "{http://www.w3.org/2000/svg}"


def validate_svg(svg_path, expected_w=1200, expected_h=900, *, suite=True):
    root = ET.parse(svg_path).getroot()
    if root.tag != SVG + "svg":
        raise ValueError("Expected an SVG root and SVG namespace")
    vb = [float(n) for n in root.get("viewBox", "").replace(",", " ").split()]
    if min(expected_w, expected_h) <= 0 or vb != [0, 0, expected_w, expected_h]:
        raise ValueError(f"Expected viewBox 0 0 {expected_w} {expected_h}, got {vb}")
    for key, expected in (("width", expected_w), ("height", expected_h)):
        size = root.get(key)
        if size is not None and float(size.removesuffix("px")) != expected:
            raise ValueError(f"Incorrect {key}: {size}")
    ids, refs = {}, set()
    for node in root.iter():
        key = node.get("id")
        if key is not None:
            if not key or key in ids:
                raise ValueError(f"Empty or duplicate id: {key}")
            ids[key] = node
        for k, value in node.attrib.items():
            if k.rsplit("}", 1)[-1] == "href":
                if value.startswith("#"):
                    refs.add(value[1:])
                elif not value.startswith("data:"):
                    raise ValueError(f"External href: {value[:120]}")
        values = list(node.attrib.values())
        if node.tag == SVG + "style":
            values.append(node.text or "")
        for value in values:
            for match in re.finditer(r"""url\(\s*['"]?([^'")]+?)['"]?\s*\)""", value, re.I):
                uri = match.group(1)
                if uri.startswith("#"):
                    refs.add(uri[1:])
                elif not uri.startswith("data:"):
                    raise ValueError(f"External url(): {uri[:120]}")
    missing = refs - ids.keys()
    if missing:
        raise ValueError(f"Unresolved SVG reference(s): {sorted(missing)}")
    if suite:
        if len(list(root.iter(SVG + "defs"))) != 1 or root.find(SVG + "defs") is None:
            raise ValueError("Use one top-level defs block")
        groups = {n.get("id") for n in root.findall(SVG + "g") if len(n)}
        if LAYERS - groups:
            raise ValueError(f"Missing or empty layer(s): {sorted(LAYERS-groups)}")
        marker = ids.get("blueArrow")
        if marker is None or marker.tag != SVG + "marker" or marker.get("orient") != "auto-start-reverse":
            raise ValueError("Expected marker blueArrow with orient=auto-start-reverse")
    print(f"[OK] {svg_path.name}: SVG {expected_w}x{expected_h}, {len(ids)} unique IDs, "
          f"{len(refs)} local references, suite={suite}")


def read_png_dimensions(png_path):
    with png_path.open("rb") as f:
        head = f.read(24)
        f.seek(-12, 2)
        tail = f.read()
    if (len(head) != 24 or head[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
            or tail != b"\x00\x00\x00\x00IEND\xaeB\x60\x82"):
        raise ValueError("Missing or incomplete PNG")
    return struct.unpack(">II", head[16:24])


def render_png(svg_path, png_path, width, height, scale):
    if scale < 1 or png_path.suffix.lower() != ".png" or svg_path.resolve() == png_path.resolve():
        raise ValueError("Expected a positive integer scale and separate PNG path")
    browser = find_browser()
    png_path.parent.mkdir(parents=True, exist_ok=True)
    # Keep source and previous output intact until a fresh screenshot passes.
    with tempfile.TemporaryDirectory(dir=png_path.parent.resolve()) as folder:
        tmp = pathlib.Path(folder)
        image, html = tmp / "preview.png", tmp / "preview.html"
        payload = base64.b64encode(svg_path.read_bytes()).decode("ascii")
        html.write_text(
            "<!doctype html><meta charset=utf-8>"
            "<style>body{margin:0;overflow:hidden}img{display:block}</style>"
            f'<img width="{width}" height="{height}" src="data:image/svg+xml;base64,{payload}">',
            encoding="utf-8")
        cmd = [browser, "--headless", "--disable-gpu", "--no-first-run",
               "--no-default-browser-check", f"--user-data-dir={tmp / 'profile'}",
               f"--window-size={width},{height}", f"--force-device-scale-factor={scale}",
               f"--screenshot={image}", html.as_uri()]
        proc = subprocess.run(cmd, capture_output=True, timeout=60)
        if proc.returncode or not image.is_file():
            detail = proc.stderr.decode("utf-8", "replace")[-1200:]
            raise RuntimeError(f"Browser failed ({proc.returncode}): {detail}")
        actual = read_png_dimensions(image)
        wanted = width * scale, height * scale
        if actual != wanted:
            raise ValueError(f"PNG size {actual}, expected {wanted}")
        os.replace(image, png_path)
    print(f"[OK] Fresh PNG {png_path.name}, {actual[0]}x{actual[1]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", required=True, type=pathlib.Path)
    parser.add_argument("--png", type=pathlib.Path)
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--scale", type=int, default=2)
    parser.add_argument("--svg-only", action="store_true", help="Skip browser render")
    parser.add_argument("--custom-layout", action="store_true",
                        help="Skip suite layer, defs and marker conventions only")
    args = parser.parse_args()
    validate_svg(args.svg, args.width, args.height, suite=not args.custom_layout)
    if not args.svg_only:
        render_png(args.svg, args.png or args.svg.with_suffix(".png"),
                   args.width, args.height, args.scale)


if __name__ == "__main__":
    main()
