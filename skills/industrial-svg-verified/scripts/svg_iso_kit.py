"""Reusable 3D axonometric projection and industrial SVG diagram primitives.

Import this module in diagram generator scripts to guarantee consistent camera
math, painter's ordering helpers, 4:3 suite cards, badges, callout leaders,
and standard industrial material definitions.
"""

from __future__ import annotations

import math
from html import escape
from typing import Iterable, Optional, Sequence, Tuple

Point2D = Tuple[float, float]
Point3D = Tuple[float, float, float]


def pts_str(pts: Iterable[Point2D]) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def _format_attrs(attrs: dict) -> str:
    return " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())


def _dot_attr(part_id):
    return "" if part_id is None else f' data-part="{escape(part_id, quote=True)}"'


class IsoCamera:
    """Orthographic/axonometric 3D camera viewing from the Front-Right-Top octant (+x, +y, -z).

    Coordinate convention (typically 1 unit = 1 mm):
      - x: left (-W/2) to right (+W/2)
      - y: bottom (-H/2) to top (+H/2)
      - z: front (0) to rear (+D); front-mounted gaskets may extend to z < 0
    """

    def __init__(
        self,
        yaw_deg: float = 36.0,
        pitch_deg: float = 22.0,
        cx: float = 356.0,
        cy: float = 475.0,
        scale: float = 0.72,
    ) -> None:
        self.yaw_deg = yaw_deg
        self.pitch_deg = pitch_deg
        self.cx = cx
        self.cy = cy
        self.scale = scale

        yaw = math.radians(yaw_deg)
        pitch = math.radians(pitch_deg)

        # Camera right (+screen x)
        self.R: Point3D = (math.cos(yaw), 0.0, math.sin(yaw))
        # Camera up (-screen y)
        self.U: Point3D = (
            -math.sin(yaw) * math.sin(pitch),
            math.cos(pitch),
            math.cos(yaw) * math.sin(pitch),
        )
        # Camera eye direction (toward viewer; larger dot product = closer)
        self.E: Point3D = (
            math.sin(yaw) * math.cos(pitch),
            math.sin(pitch),
            -math.cos(yaw) * math.cos(pitch),
        )

    def proj(self, x: float, y: float, z: float) -> Point2D:
        sx = self.cx + self.scale * (x * self.R[0] + y * self.R[1] + z * self.R[2])
        sy = self.cy - self.scale * (x * self.U[0] + y * self.U[1] + z * self.U[2])
        return (sx, sy)

    def depth(self, x: float, y: float, z: float) -> float:
        return x * self.E[0] + y * self.E[1] + z * self.E[2]

    def facing_camera(self, normal: Point3D) -> float:
        """Return dot(normal, E); > 0 means the outward face is visible to the camera."""
        return normal[0] * self.E[0] + normal[1] * self.E[1] + normal[2] * self.E[2]

    def poly3d(self, coords_3d: Sequence[Point3D], **attrs) -> str:
        pts = [self.proj(*p) for p in coords_3d]
        return f'<polygon points="{pts_str(pts)}" {_format_attrs(attrs)}/>'

    def path_ring3d(
        self, outer_3d: Sequence[Point3D], inner_3d: Sequence[Point3D], **attrs
    ) -> str:
        o = [self.proj(*p) for p in outer_3d]
        i = [self.proj(*p) for p in inner_3d]
        d = (
            "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in o) + " Z "
            "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in i) + " Z"
        )
        return f'<path d="{d}" fill-rule="evenodd" {_format_attrs(attrs)}/>'

    def line3d(self, p1: Point3D, p2: Point3D, **attrs) -> str:
        x1, y1 = self.proj(*p1)
        x2, y2 = self.proj(*p2)
        return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" {_format_attrs(attrs)}/>'

    def rivet3d(
        self,
        center: Point3D,
        u_vec: Point3D,
        v_vec: Point3D,
        radius: float = 3.8,
        ring_fill: str = "#64748B",
        dome_fill: str = "#E8EEF4",
    ) -> str:
        """Render a 3D projected rivet head lying in the plane spanned by u_vec and v_vec."""
        ring_pts = []
        inner_pts = []
        for k in range(16):
            th = 2.0 * math.pi * k / 16.0
            c, s = math.cos(th), math.sin(th)
            ring_pts.append(
                self.proj(
                    center[0] + radius * (c * u_vec[0] + s * v_vec[0]),
                    center[1] + radius * (c * u_vec[1] + s * v_vec[1]),
                    center[2] + radius * (c * u_vec[2] + s * v_vec[2]),
                )
            )
            inner_pts.append(
                self.proj(
                    center[0] + (radius * 0.48) * (c * u_vec[0] + s * v_vec[0]),
                    center[1] + (radius * 0.48) * (c * u_vec[1] + s * v_vec[1]),
                    center[2] + (radius * 0.48) * (c * u_vec[2] + s * v_vec[2]),
                )
            )
        return (
            f'<polygon points="{pts_str(ring_pts)}" fill="{ring_fill}" stroke="#334155" stroke-width="0.85"/>\n'
            f'<polygon points="{pts_str(inner_pts)}" fill="{dome_fill}" stroke="none"/>'
        )

    def leader3d(
        self,
        pt3d: Point3D,
        tx: float,
        ty: float,
        label: str,
        sublabel: Optional[str] = None,
        align: str = "start",
        elbow: Optional[Point2D] = None,
        part_id: Optional[str] = None,
    ) -> str:
        """Draw a main-view Chinese callout leader anchored to a 3D model point."""
        px, py = self.proj(*pt3d)
        if elbow:
            d = f"M {px:.1f},{py:.1f} L {elbow[0]:.1f},{elbow[1]:.1f} L {tx:.1f},{ty:.1f}"
        else:
            d = f"M {px:.1f},{py:.1f} L {tx:.1f},{ty:.1f}"
        dx = 7 if align == "start" else -7
        out = [
            f'<path d="{d}" fill="none" stroke="#334155" stroke-width="1.25"/>',
            f'<circle{_dot_attr(part_id)} cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="#FFFFFF" stroke="#1E293B" stroke-width="1.5"/>',
            f'<text x="{tx + dx:.1f}" y="{ty + 4:.1f}" font-size="13.5" font-weight="700" fill="#0F172A" text-anchor="{align}">{escape(str(label))}</text>',
        ]
        if sublabel:
            out.append(
                f'<text x="{tx + dx:.1f}" y="{ty + 21:.1f}" font-size="11" fill="#64748B" text-anchor="{align}">{escape(str(sublabel))}</text>'
            )
        return "\n".join(out)


def panel_card(
    x: float, y: float, w: float, h: float, title: str, scale_label: str
) -> str:
    """Standard 4:3 suite right-side technical card container with light-blue header."""
    return "\n".join(
        [
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>',
            f'<rect x="{x}" y="{y}" width="{w}" height="34" rx="8" fill="#EFF6FF" stroke="none"/>',
            f'<rect x="{x}" y="{y + 22}" width="{w}" height="12" fill="#EFF6FF" stroke="none"/>',
            f'<line x1="{x}" y1="{y + 34}" x2="{x + w}" y2="{y + 34}" stroke="#CBD5E1" stroke-width="1"/>',
            f'<text x="{x + 16}" y="{y + 22}" font-size="14.5" font-weight="700" fill="#1E3A8A">{escape(str(title))}</text>',
            f'<text x="{x + w - 16}" y="{y + 21}" font-size="11.5" fill="#64748B" text-anchor="end">{escape(str(scale_label))}</text>',
        ]
    )


def section_badge(cx: float, cy: float, letter: str, radius: float = 10.5) -> str:
    """High-contrast white-halo circular cobalt-blue section/detail badge (e.g., A or B)."""
    return "\n".join(
        [
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius}" fill="#FFFFFF" fill-opacity="0.95" stroke="#2563EB" stroke-width="1.3"/>',
            f'<text x="{cx:.1f}" y="{cy + 4.5:.1f}" font-size="13" font-weight="700" fill="#1D4ED8" text-anchor="middle">{escape(str(letter))}</text>',
        ]
    )


def callout2d(
    px: float,
    py: float,
    tx: float,
    ty: float,
    text: str,
    align: str = "start",
    elbow: Optional[Point2D] = None,
    part_id: Optional[str] = None,
) -> str:
    """2D detail-panel callout with white-filled dot (legible on both light & dark fills)."""
    if elbow:
        d = f"M {px:.1f},{py:.1f} L {elbow[0]:.1f},{elbow[1]:.1f} L {tx:.1f},{ty:.1f}"
    else:
        d = f"M {px:.1f},{py:.1f} L {tx:.1f},{ty:.1f}"
    dx = 6 if align == "start" else -6
    return "\n".join(
        [
            f'<path d="{d}" fill="none" stroke="#334155" stroke-width="1.15"/>',
            f'<circle{_dot_attr(part_id)} cx="{px:.1f}" cy="{py:.1f}" r="2.8" fill="#FFFFFF" stroke="#1E293B" stroke-width="1.35"/>',
            f'<text x="{tx + dx:.1f}" y="{ty + 4:.1f}" font-size="12.5" font-weight="600" fill="#0F172A" text-anchor="{align}">{escape(str(text))}</text>',
        ]
    )


STANDARD_DEFS = """    <style>
      text {
        font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", "SimHei", "Segoe UI", sans-serif;
      }
    </style>

    <!-- Bidirectional & Directional Cobalt-Blue Technical Arrow -->
    <marker id="blueArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#2563EB"/>
    </marker>

    <!-- Ground Drop Shadow -->
    <linearGradient id="groundShadow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#94A3B8" stop-opacity="0.34"/>
      <stop offset="65%" stop-color="#CBD5E1" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>

    <!-- Anodized Silver Aluminum Gradients -->
    <linearGradient id="aluTopWall" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#EFF4F8"/>
      <stop offset="50%" stop-color="#DCE5EE"/>
      <stop offset="100%" stop-color="#C8D5E2"/>
    </linearGradient>
    <linearGradient id="aluFrontFace" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#E4ECF4"/>
      <stop offset="50%" stop-color="#CFDCE8"/>
      <stop offset="100%" stop-color="#B8C8D8"/>
    </linearGradient>
    <linearGradient id="aluRightWall" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#B9C8D8"/>
      <stop offset="50%" stop-color="#9FB2C5"/>
      <stop offset="100%" stop-color="#879DB4"/>
    </linearGradient>

    <!-- Galvanized Steel Gradients & Subtle Spangle Pattern -->
    <linearGradient id="galvTopWall" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#E4ECF2"/>
      <stop offset="50%" stop-color="#CDD8E2"/>
      <stop offset="100%" stop-color="#B8C6D3"/>
    </linearGradient>
    <linearGradient id="galvFrontFace" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#D5DFE8"/>
      <stop offset="55%" stop-color="#BFCBD8"/>
      <stop offset="100%" stop-color="#AAB9C8"/>
    </linearGradient>
    <linearGradient id="galvRightWall" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#A6B7C8"/>
      <stop offset="50%" stop-color="#90A3B6"/>
      <stop offset="100%" stop-color="#7B90A5"/>
    </linearGradient>
    <pattern id="galvSpangle" width="22" height="22" patternUnits="userSpaceOnUse">
      <polygon points="0,0 11,4 7,13 0,9" fill="#FFFFFF" opacity="0.55"/>
      <polygon points="11,4 22,0 22,12 14,15" fill="#64748B" opacity="0.32"/>
      <polygon points="7,13 14,15 19,22 5,22" fill="#E2E8F0" opacity="0.48"/>
      <polygon points="0,9 7,13 5,22 0,22" fill="#94A3B8" opacity="0.28"/>
    </pattern>

    <!-- Black EPDM & Brick-Red High-Temp Silicone Gradients -->
    <linearGradient id="gasketBlackFront" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#2D3540"/>
      <stop offset="50%" stop-color="#1E242C"/>
      <stop offset="100%" stop-color="#15191F"/>
    </linearGradient>
    <linearGradient id="siliconeRedFront" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#CF523F"/>
      <stop offset="55%" stop-color="#B53E2E"/>
      <stop offset="100%" stop-color="#942E20"/>
    </linearGradient>

    <!-- Standard 45-Degree Metal Cross-Section Hatch -->
    <pattern id="metalSectionHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="8" height="8" fill="#A5B7C9"/>
      <line x1="0" y1="0" x2="0" y2="8" stroke="#475569" stroke-width="1.2" opacity="0.55"/>
    </pattern>
"""
