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
import sys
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


def validate_svg(svg_path: pathlib.Path, expected_w: int, expected_h: int) -> None:
    tree = ET.parse(svg_path)
    root = tree.getroot()
    vb = root.attrib.get("viewBox", "")
    expected_vb = f"0 0 {expected_w} {expected_h}"
    print(f"[OK] Valid XML: {svg_path.name} ({svg_path.stat().st_size:,} bytes, viewBox='{vb}')")
    if vb != expected_vb:
        print(f"[WARN] Expected viewBox='{expected_vb}', got '{vb}'", file=sys.stderr)


def read_png_dimensions(png_path: pathlib.Path) -> tuple[int, int]:
    with open(png_path, "rb") as f:
        header = f.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG file: {png_path}")
    return struct.unpack(">II", header[16:24])


def render_png(
    svg_path: pathlib.Path,
    png_path: pathlib.Path,
    width: int,
    height: int,
    scale: int,
) -> None:
    browser = find_browser()
    png_path.parent.mkdir(parents=True, exist_ok=True)
    svg_uri = svg_path.resolve().as_uri()

    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        f"<style>html,body{{margin:0;padding:0;width:{width}px;height:{height}px;"
        "overflow:hidden;background:#fff;}</style></head>"
        f"<body><img src='{svg_uri}' width='{width}' height='{height}'/></body></html>"
    )

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".html", encoding="utf-8", delete=False
    ) as tmp:
        tmp.write(html)
        tmp_html = pathlib.Path(tmp.name)

    try:
        cmd = [
            browser,
            "--headless",
            "--disable-gpu",
            f"--window-size={width},{height}",
            f"--force-device-scale-factor={scale}",
            f"--screenshot={png_path.resolve()}",
            tmp_html.resolve().as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if result.returncode != 0 and not png_path.exists():
            raise RuntimeError(
                f"Browser exited with code {result.returncode}: {result.stderr.strip()}"
            )
    finally:
        tmp_html.unlink(missing_ok=True)

    actual_w, actual_h = read_png_dimensions(png_path)
    expected_pw, expected_ph = width * scale, height * scale
    print(
        f"[OK] Rendered PNG: {png_path.name} "
        f"({actual_w}x{actual_h}, {png_path.stat().st_size:,} bytes)"
    )
    if (actual_w, actual_h) != (expected_pw, expected_ph):
        raise ValueError(
            f"PNG size mismatch: expected {expected_pw}x{expected_ph}, got {actual_w}x{actual_h}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate SVG and render scaled PNG.")
    parser.add_argument("--svg", required=True, help="Input SVG file path")
    parser.add_argument("--png", help="Output PNG file path (defaults to <svg>.png)")
    parser.add_argument("--width", type=int, default=1200, help="Logical viewport width")
    parser.add_argument("--height", type=int, default=900, help="Logical viewport height")
    parser.add_argument("--scale", type=int, default=2, help="Device pixel scale factor")
    args = parser.parse_args()

    svg_path = pathlib.Path(args.svg)
    png_path = pathlib.Path(args.png) if args.png else svg_path.with_suffix(".png")

    validate_svg(svg_path, args.width, args.height)
    render_png(svg_path, png_path, args.width, args.height, args.scale)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
