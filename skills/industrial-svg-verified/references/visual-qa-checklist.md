# Visual QA & Engineering Audit Checklist

Inspect the final render at full size and at intended reading size. Values below
refer to the default suite. For a custom layout use the requested dimensions.
Review the relevant checks after each change.

## 0. Model and view agreement

- [ ] Compare source and candidate at the same view. Keep accepted parts and other drawings unchanged.
- [ ] For assemblies, compare the actual contact pairs, clearances, coaxial fits and free paths with the requested state. Check the fixed load path and the moving torque path separately.
- [ ] Verify the cutting plane intersects each named feature. Match the visible face, rotation, hole pattern and part count across main, section and detail. Keep internal parts hidden away from cutaways.
- [ ] Reproject anchors and check the final SVG dots against the nearest visible solids. Inspect section dots against the actual section contours. Never move a target just to make a leader shorter.
- [ ] Record assumptions and skipped checks separately from measured results. Never claim tolerance, strength or safety certification from geometry alone.

## 1. File & Rendering Integrity

- [ ] SVG parses cleanly as valid XML (`xml.etree.ElementTree.parse`).
- [ ] `viewBox="0 0 1200 900"` matches canvas dimensions; PNG renders at exact
      `2400 × 1800` with zero browser scrollbars, cropping, or font fallback
      boxes (`□`).
- [ ] Pure white `#FFFFFF` background with balanced 4-side margins (≥ 30 SVG px
      / ≥ 60 PNG px at 2×; watch far-left subtitles and far-right `A-A`/`B`
      labels closely!).

## 2. Callout & Leader Precision (Most Common Defect Area!)

- [ ] **Exact target-dot placement**:
  - A dot labeling a **perforated/slotted plate** must land dead-center on a
    *solid metal bridge*, NEVER inside an empty punched hole.
  - A dot labeling an **open inlet channel / pocket mouth** must land inside the
    *open pocket interior*, NEVER on an adjacent metal divider ring.
  - A dot labeling a **rivet** must sit cleanly on or immediately adjacent to
    the rivet without obscuring the fastener itself.
  - Any dot on a **dark surface** (black EPDM gasket, dark shadow, brick-red
    silicone) uses a white-filled circle (`fill="#FFFFFF"`) for instant
    contrast.
- [ ] **Clean leader routing**:
  - Zero leader-line crossings.
  - Downward/upward vertical leaders from cross-section components (such as
    perforated guard plates) exit cleanly from the outermost segment rather than
    slicing straight across multiple other bars.
  - Dashed blue connectors (`A-A`, `B`) do not collide with main-view text or
    right-side callouts.
- [ ] **Annotation policy compliance**:
  - When pure structural callouts were requested, confirm **zero numeric
    dimension lines** or tolerance values (`592±1`, `300`, `15`, etc.) snuck in.
  - Text labels use natural, idiomatic Chinese engineering terminology (e.g.,
    `方格编织` rather than clipped phrasing).

## 3. Structural & Mechanical Accuracy

- [ ] **Exact proportions & counts**: Aspect ratio matches real mm specs
      (`W : H : D`), pleat count accounts for usable width, pitch and end margins, pocket count
      matches `NP` (literally count them in the PNG!), and rivet spacing looks
      mechanically plausible.
- [ ] **Omissions respected**: If the spec says *no outward flange*, *no tie
      bar*, *no clamping strip*, or *single-side mesh only*, verify those are
      visibly absent/asymmetric across 3D, `A-A`, and `B`.
- [ ] **Cross-view consistency**: Orientation cues (inlet vs. outlet, front vs.
      rear, top vs. bottom) match seamlessly between the 3D cut plane `A-A`,
      zoom circle `B`, and the two enlarged detail cards.
- [ ] **SVG marker orientation**: All directional and bidirectional arrows point
      strictly along their line axis (no rotated sideways arrowheads).

## 4. Suite Alignment (Multi-Diagram Series)

- [ ] Right-side cards sit at the exact same pixel coordinates
      (`728,42,440,448` and `728,514,440,346`) with identical header bar height
      (`34px`), corner radius (`rx=8`), typography weights, and blue `#2563EB`
      accent color as sibling diagrams in the series.
