---
name: industrial-svg
description: Generate publication-grade 3D axonometric industrial and mechanical structural diagrams in clean layered SVG and 2x high-resolution PNG using deterministic Python 3D projection, a unified 4:3 multi-view suite layout (3D main view + enlarged cross-section A-A + macro detail B), headless browser rasterization, and a mandatory visual QA inspection loop. Use this skill whenever the user asks to draw or convert a technical product/equipment structural diagram (such as HVAC air filters, sheet-metal assemblies, enclosures, valves, pumps, or mechanical components) from specs, photos, or CAD sketches into SVG/PNG.
disable-model-invocation: true
---

# Industrial Mechanical 3D Structural Diagram (SVG + 2× PNG)

Produce clean, dimensionally faithful, publication-ready industrial structural
diagrams by writing deterministic Python SVG generators rather than hand-coding
fragile raw SVG coordinates.

## Core Principles

1. **Math-First 3D Geometry**: Model every part in real physical units (mm) and
   project all faces, seams, fasteners, meshes, pleats, and cut planes through a
   single orthographic/axonometric camera basis (`R`, `U`, `E`) so parallel
   edges, thickness, and occlusions are 100% consistent.
2. **Choose the Most Informative Angle**: Do not blindly copy a flat reference
   photo if key mechanical features (flanges, U-channels, recessed walls,
   stacking rails, rear bags) are occluded. Rotate yaw/pitch so all critical
   surfaces read clearly at a glance.
3. **Multi-View Clarity**: Pair a clean 3D axonometric main view with targeted
   2D enlarged cross-sections (`A-A`) and macro peel-back/detail viewports (`B`)
   to expose internal fastening, sealing, layering, and micro-geometry.
4. **Never Ship Uninspected Visuals**: Always rasterize the SVG to a 2× PNG and
   inspect it with `read_file` before delivering. Fix every label collision,
   misplaced callout dot, margin clip, or broken arrow marker.

## Workflow

### Step 1 — Reference Study & Lightweight Triage

1. If the user provided photos or CAD sketches, inspect them carefully via
   `read_file` first and reconcile any differences between the image and written
   technical specs (e.g., square vs. rectangular dimensions, added guard plates,
   omitted flanges or tie bars).
2. Ask **only 2–4 high-leverage clarification questions** for genuinely
   ambiguous decisions—skip anything already specified or derivable:
   - Orientation & posture (which face fronts the camera; inflated vs. flat;
     standalone vs. stacked assembly cue).
   - Unspecified mechanical details (frame edge profile/flange, corner
     fastening, mesh hole pattern, gasket/media color).
   - Callout style (pure structural labels only vs. explicit numeric dimension /
     tolerance lines).
   - Layout & deliverables (default: unified 4:3 Left/Right suite `1200×900`
     SVG + `2400×1800` 2× PNG; confirm if an ultra-wide aspect ratio prefers
     top/bottom layout).

### Step 2 — Author the Deterministic Python Generator

1. Consult [visual-system.md](./references/visual-system.md) for the exact 4:3
   canvas grid (`1200×900`), right-side dual-panel coordinates (`728,42,440,448`
   and `728,514,440,346`), material gradients/hatches, typography, and callout
   styling.
2. For HVAC air filters (or similar pleated/layered/framed assemblies), also
   check [hvac-filter-archetypes.md](./references/hvac-filter-archetypes.md) for
   verified structural patterns and proportions.
3. Import reusable primitives from [svg_iso_kit.py](./scripts/svg_iso_kit.py)
   (3D camera projection, 3D polygons/rings/rivets, standard panel cards,
   bidirectional markers, white-halo badges, and callout leaders).
4. Structure the output SVG cleanly:
   - Single `<defs>` block with reusable gradients, material patterns, and
     `<marker id="blueArrow" orient="auto-start-reverse">`.
   - Semantic top-level `<g>` layers (`layer-main-iso`, `layer-section-aa`,
     `layer-detail-b`, `layer-main-annotations`) so users can edit in
     Illustrator, Inkscape, or Figma.
   - Strict back-to-front painter's ordering verified against camera eye vector
     `E`.
   - Deterministic RNG seed (`random.Random(<int>)`) for any organic fiber or
     micro-texture strokes so outputs are reproducible.

### Step 3 — Validate XML & Render 2× PNG

Run the bundled validator and headless Edge/Chrome rasterizer:

```powershell
python .\scripts\render_and_validate.py `
  --svg "<output_dir>\<name>.svg" `
  --png "<output_dir>\<name>.png" `
  --width 1200 --height 900 --scale 2
```

Verify the command reports:
- Valid XML with expected `viewBox="0 0 1200 900"`
- Exact output PNG dimensions `2400x1800`

### Step 4 — Mandatory Visual QA & Polish Loop

1. Open the rendered PNG via `read_file` and audit every item in
   [visual-qa-checklist.md](./references/visual-qa-checklist.md):
   - **Callout dot precision**: Does every target dot land squarely on its
     named solid component (never in a punched hole gap, on an adjacent divider
     bar, or invisible on a dark gasket)?
   - **Zero collisions & clean margins**: No crossing leader lines, no text
     clipping at canvas/card borders (target ≥ 30 SVG px outer margin), no
     overlapping badges (`A`, `B`).
   - **Mechanical fidelity**: Exact part counts (e.g., pleat pitch count, pocket
     count, rivet locations), consistent front/rear orientation across 3D,
     `A-A`, and `B`, and faithful omission of excluded parts (e.g., no flange or
     no tie bar when excluded).
   - **Arrowhead & badge legibility**: Bidirectional arrows point cleanly along
     their axis; white halos behind dots/badges on dark surfaces.
2. Fix any defects in the Python generator, re-run Step 3, and re-inspect via
   `read_file` until 100% spotless.

> **Tip for Complex or Multi-Diagram Series**: For intricate assemblies or
> multi-model catalogs, pairing an authoring worker (`designer`) with an
> independent read-only visual auditing worker (`verifier`) via `/swarm` catches
> subtle callout-dot and alignment issues that a single pass can miss.

### Step 5 — Deliver

Provide clickable links to both the standalone `.svg` and the 2× `.png`, plus a
concise summary of the three views (`3D 主图`, `A-A 剖面`, `B 局部放大`) and key
structural features represented.
