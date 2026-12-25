# Visual & Material System Reference

Use this default layout unless the requested format differs. Preserve consistent
styling across a series. Examples of magnification are illustrative. Only label
a numerical enlargement when it matches the actual drawing scale relative to
the named parent view. Otherwise label the viewing direction or state.

## 1. Canvas & Suite Layout Geometry (4:3 Left/Right Standard)

- **Canvas**: `viewBox="0 0 1200 900"`, `width="1200"`, `height="900"`
- **Background**: Pure `#FFFFFF` (ready to embed directly into Word, PDF, PPT,
  or web specs without extraneous outer frames)
- **Raster Export**: 2× scale → `2400 × 1800` PNG
- **Outer Margins**: Keep all text, leaders, and graphics at least `30–40` SVG
  px from canvas edges (`x ∈ [32..1168]`, `y ∈ [36..864]`).

### Standard Regions

| Region | Coordinates (`x, y, w, h`) | Purpose |
| :--- | :--- | :--- |
| **Left Main View** | `x: 32..708`, `y: 42..860` | 3D axonometric main assembly + clean Chinese callouts |
| **Right-Top Card (`A-A`)** | `rect(728, 42, 440, 448, rx=8)` | Enlarged 2D cross-section (`剖切比例 2:1` or `3:1`) |
| **Right-Bottom Card (`B`)** | `rect(728, 514, 440, 346, rx=8)` | Macro circular viewport (`r=114`, `正视放大 3:1`–`8:1`) |
| **Card Header Bar** | Height `34` px (`fill="#EFF6FF"`, divider `#CBD5E1`) | Bold `#1E3A8A` (`14.5px`) title left, `#64748B` (`11.5px`) scale right |

- Card container styling: `fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"`.
- Macro circular viewport in Card `B`: center around `(860, 706)`, radius `114`,
  clipped with `<clipPath>` and framed by `stroke="#2563EB" stroke-width="2.0"`,
  leaving `x: 990..1156` open for 4–5 neatly aligned right-side callouts.

## 2. Typography & Callout Grammar

- **Font Stack**:
  `"Microsoft YaHei", "PingFang SC", "Noto Sans SC", "SimHei", "Segoe UI", sans-serif`
- **Main View Callout Label**: `13.5px`, `font-weight="700"`, `fill="#0F172A"`
- **Main View Subtitle**: `11px`, regular, `fill="#64748B"`, `dy=+17px`
- **Detail Panel Callout Label**: `12.5px`, `font-weight="600"`, `fill="#0F172A"`
- **Orientation Badges** (bottom of `A-A`): rounded pills (`rx=4`, height `24px`),
  e.g. light blue `#EFF6FF`/`#BFDBFE` (`#1D4ED8`) for primary/outlet side vs.
  neutral `#F1F5F9`/`#CBD5E1` (`#475569`) for secondary/inlet side.
- **Leader Lines**: `#334155`, `stroke-width="1.15"` (panels) or `1.25` (main),
  crisp single-elbow orthogonal routing.
- **Target Dots**: `r="2.7–3.2"`, `fill="#FFFFFF" stroke="#1E293B" stroke-width="1.35–1.5"`
  (white-filled dots remain 100% legible on BOTH light steel and dark gaskets!).
- **Section & Zoom Indicators (`A-A`, `B`)**:
  - Cobalt blue `#2563EB`, dashed `7,4` (cut plane) / `5,3` (zoom circle) / `4,3`
    (connector to right cards).
  - Circular letter badges (`r=10.5`, `fill="#FFFFFF" fill-opacity="0.95"`,
    `stroke="#2563EB" stroke-width="1.3"`, bold `13px` `#1D4ED8` centered text).
- **Bidirectional Arrow Marker (Critical SVG Rule)**:
  Always define a single horizontal right-pointing marker with
  `orient="auto-start-reverse"`:
  ```xml
  <marker id="blueArrow" viewBox="0 0 10 10" refX="8" refY="5"
          markerWidth="6" markerHeight="6" orient="auto-start-reverse">
    <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="#2563EB"/>
  </marker>
  ```
  Apply `marker-start="url(#blueArrow)" marker-end="url(#blueArrow)"` on any
  vertical, horizontal, or angled line—never pre-rotate vertical triangles with
  `orient="auto"`.

## 3. Material & Color Recipes

| Material | Surface Palette (Top / Front / Side) | Distinctive Visual Cues | Cross-Section Hatch |
| :--- | :--- | :--- | :--- |
| **Anodized Aluminum Extrusion (阳极氧化铝型材)** | `#EFF4F8→#C8D5E2` / `#E4ECF4→#B8C8D8` / `#B9C8D8→#879DB4` | Longitudinal micro-grooves on side walls, 45° miter corners, hollow corner-key chamber + inner clamping barbs | `#B2C4D6` + 45° `#475569` hatch |
| **Galvanized Steel Sheet (镀锌钢板)** | `#E4ECF2→#B8C6D3` / `#D5DFE8→#AAB9C8` / `#A6B7C8→#7B90A5` | Subtle crystal spangle `<pattern>` (`opacity 0.18–0.24`), 90° sheet-metal lap seams + corner rivets | `#A5B7C9` + 45° `#475569` hatch |
| **Brushed Stainless Steel (拉丝不锈钢板)** | Brighter specular highlights (`#F4F7FA` bands) + subtle brushed streaks, slightly warmer neutral metallic steel | Crisp lap seams, flush stainless rivets, higher contrast specular band on deep walls | `#9EB0C2` + 45° `#334155` hatch |
| **Black EPDM Sealing Gasket (黑色密封垫)** | `#2D3540→#15191F` (front), `#434E5E→#2C3440` (top), `#242B35→#12161C` (side) | 45° corner miter seams, subtle top bevel highlight `#64748B`, white-filled callout dots | `#2F3742→#1A2028` + diagonal rubber ticks |
| **High-Temp Red Silicone (砖红耐高温硅胶)** | Terracotta/brick-red `#C94D3B` / `#B23D2D` / `#8F2D20` | 45° corner miter seams on gasket; cured resin stipple dots inside potting sealant | `#B84231→#993122` + pale stipple dots |
| **Polyurethane Sealant (聚氨酯灌封胶)** | `#EFE9D8 → #E2D9C2` | Fine warm-brown cured-resin stipple dots (`#8C7B60`) | Same + `#92836A` border |
| **White Non-Woven / Chemical Fiber (无纺布/化纤)** | `#FCFDFE → #E9EFF5` | Deterministic curved random fiber strokes (`#94A3B8`/`#CBD5E1`/`#FFFFFF`) | `#FAFBFD` + entangled fiber strokes |
| **F7 Pink Fiberglass (F7 标准浅粉色玻纤)** | Tasteful blush-pink `#F9E4EB` / `#F0CAD6` / `#DDA9BA` (avoid neon!) | Soft inflated lobe gradients, twin-needle horizontal spacer stitch seams, backing scrim | `#F7DCE4` + pink-gray fiber strokes |
| **Corrugated Aluminum Separator (波纹铝箔隔板)** | `#EEF3F8` crest highlight, `#64748B` valley shadow | Sinusoidal waves in front view; alternating shaded horizontal bands in longitudinal `A-A`; rolled/hemmed tail tips in `B` | Steel-gray shaded bands |

## 4. 3D Axonometric Camera Guidelines

- **Standard Square Deep Box (Depth 35%–70% of Width)**: `yaw = 38°–42°`,
  `pitch = 22°–24°` (maximizes visibility of side channels, flanges, and box
  depth while keeping the front face readable).
- **Thin Square Panel (Depth < 10% of Width)**: `yaw = 34°–36°`, `pitch = 20°–22°`.
- **Wide 2:1 to 3:1 Horizontal Bar**: `yaw = 28°–32°`, `pitch = 22°–26°`
  (prevents excessive horizontal foreshortening while letting the viewer look
  down into top channels/rails).
- **V-Pleat Visibility Rule**: When projecting deep V-pleats at `yaw`, verify
  the dot product of BOTH left and right pleat flank normals against camera eye
  vector `E` is positive (`n · E > 0`), or adjust visual valley depth slightly
  so both sunlit and shaded flanks remain cleanly visible without turning
  edge-on.
