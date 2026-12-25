"""Mechanical diagram checks for named manifold3d solids in millimetres.

All functions raise on failure, including under python -O. Calls take a mapping
of stable part IDs to world-space solids. No global units or hidden exclusions.
"""
from itertools import combinations, product
from math import dist, isfinite, sqrt
from xml.etree import ElementTree as ET


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _valid(parts):
    if not parts:
        raise ValueError("Empty part set")
    boxes = {}
    for key, m in parts.items():
        volume = m.volume()
        box = m.bounding_box()
        if not key or not isfinite(volume) or volume <= 0 or not all(map(isfinite, box)):
            raise ValueError(f"Invalid or empty solid: {key}")
        boxes[key] = box
    return boxes


def _intersection(a, b, u, v):
    if any(min(u[i+3], v[i+3]) <= max(u[i], v[i]) for i in range(3)):
        return 0.0
    volume = (a ^ b).volume()
    if not isfinite(volume):
        raise ValueError("Non-finite intersection volume")
    return abs(volume)


def _nonnegative(value):
    if not isfinite(value) or value < 0:
        raise ValueError(f"Invalid tolerance or clearance: {value}")


def check_assembly(parts, contacts=(), clearances=(), *, gap_mm=1e-5, volume_mm3=1e-5):
    """Check all pairs for penetration and named interfaces for contact or free space.

    contacts: (a,b) pairs. clearances: (a,b,minimum_mm) triples.
    A touching pair is still tested for intersection. min_gap is capped,
    so use a search radius strictly larger than the threshold.
    """
    _nonnegative(gap_mm)
    _nonnegative(volume_mm3)
    boxes = _valid(parts)
    errors, pairs, touches, spaces = [], 0, 0, 0
    for a, b in combinations(parts, 2):
        pairs += 1
        volume = _intersection(parts[a], parts[b], boxes[a], boxes[b])
        if volume > volume_mm3:
            errors.append(f"overlap {a} / {b}: {volume:.8g} mm^3")
    for is_contact, items in ((True, contacts), (False, clearances)):
        for item in items:
            if is_contact:
                a, b = item
                limit = gap_mm
                touches += 1
            else:
                a, b, limit = item
                _nonnegative(limit)
                spaces += 1
            if a == b or a not in parts or b not in parts:
                raise ValueError(f"Invalid interface: {a} / {b}")
            search = limit + max(1.0, limit)
            gap = parts[a].min_gap(parts[b], search)
            if not isfinite(gap):
                raise ValueError(f"Invalid gap: {a} / {b}")
            if is_contact and gap > limit:
                errors.append(f"missing contact {a} / {b}: gap >= {gap:.8g} mm")
            if not is_contact and gap < limit:
                errors.append(f"clearance {a} / {b}: {gap:.8g} mm < {limit} mm")
    if errors:
        raise ValueError("\n".join(errors))
    return dict(solids=len(parts), pairs=pairs, contacts=touches, clearances=spaces,
                gap_mm=gap_mm, volume_mm3=volume_mm3)


def check_axis_fit(shaft, seat, *, min_overlap_mm, offset_mm=1e-5, sin_angle=1e-8):
    """Compare two straight centerline segments, in world mm, in either direction.

    Use the actual journal and seating intervals rather than full shaft length.
    Radial fit must be checked from dimensions or solids separately.
    """
    for value in (min_overlap_mm, offset_mm, sin_angle):
        _nonnegative(value)
    if min_overlap_mm == 0 or sin_angle >= 1:
        raise ValueError("Require positive overlap and sin_angle below 1")
    def vector(a, b):
        return tuple(y-x for x, y in zip(a, b))

    def axis(pair):
        a, b = pair
        if any(len(p) != 3 or not all(map(isfinite, p)) for p in pair):
            raise ValueError("Invalid 3D segment")
        length = dist(a, b)
        if not length:
            raise ValueError("Zero-length centerline")
        return tuple(x/length for x in vector(a, b)), length

    direction, length = axis(shaft)
    unit, _ = axis(seat)
    def radial(delta):
        t = _dot(direction, delta)
        return dist(delta, tuple(t*x for x in direction))

    if radial(unit) > sin_angle:
        raise ValueError("Nonparallel axes")
    ends = [vector(shaft[0], p) for p in seat]
    offset = max(radial(v) for v in ends)
    if offset > offset_mm:
        raise ValueError(f"Axis offset {offset:.8g} mm exceeds {offset_mm} mm")
    low, high = sorted(_dot(v, direction) for v in ends)
    overlap = max(0, min(length, high) - max(0, low))
    if overlap < min_overlap_mm:
        raise ValueError(f"Axial engagement {overlap:.8g} mm below {min_overlap_mm} mm")
    return dict(overlap_mm=overlap, offset_mm=offset)


def check_translation(moving, fixed, delta, *, volume_mm3=1e-5):
    """Conservative continuous straight sweep. Split concave movers into convex pieces."""
    from manifold3d import Manifold
    _nonnegative(volume_mm3)
    if len(delta) != 3 or not all(map(isfinite, delta)) or not any(delta):
        raise ValueError("Expected nonzero finite displacement in mm")
    if set(moving) & set(fixed):
        raise ValueError("Moving and fixed sets share IDs")
    _valid(moving)
    boxes = _valid(fixed)
    for a, m in moving.items():
        envelope = Manifold.batch_hull([m, m.translate(delta)])
        bounds = envelope.bounding_box()
        for b, other in fixed.items():
            volume = _intersection(envelope, other, bounds, boxes[b])
            if volume > volume_mm3:
                raise ValueError(f"sweep envelope {a} / {b}: {volume:.8g} mm^3, "
                                 "check concavity or path")
    return dict(moving=len(moving), fixed=len(fixed), translation_mm=tuple(delta))


def view_matrix(camera):
    """World to (screen right, screen down, depth toward viewer) in mm."""
    rows = (camera.R, tuple(-v for v in camera.U), camera.E)
    if not isfinite(camera.scale) or camera.scale <= 0:
        raise ValueError("Invalid view scale")
    for i, a in enumerate(rows):
        if len(a) != 3 or not all(map(isfinite, a)):
            raise ValueError("Expected finite 3D camera basis")
        for j, b in enumerate(rows):
            if abs(_dot(a, b) - int(i == j)) > 1e-7:
                raise ValueError("Camera basis must be orthonormal")
    return [list(row) + [0.0] for row in rows]


def section(parts, camera, depth_mm, require=()):
    """Return true nonempty CrossSections, keyed by part. Apply scale and cx,cy once."""
    _valid(parts)
    matrix = view_matrix(camera)
    if not isfinite(depth_mm):
        raise ValueError("Invalid section depth")
    cuts = {}
    for key, m in parts.items():
        cs = m.transform(matrix).slice(depth_mm)
        if not cs.is_empty():
            cuts[key] = cs
    missing = set(require) - cuts.keys()
    if not cuts or missing:
        raise ValueError(f"section at {depth_mm} mm misses {sorted(missing) or 'all parts'}")
    return cuts


def check_targets(svg_path, layer_id, parts, camera, *, expected=None):
    """Check emitted circle[data-part] centers in absolute SVG units against first hits.

    Pass only solids displayed in this view, with cuts already applied. Give
    expected as the ordered list of target IDs to catch missing tags or dots.
    """
    boxes = _valid(parts)
    rows = view_matrix(camera)
    root = ET.parse(svg_path).getroot()
    layers = [e for e in root if e.get("id") == layer_id]
    if len(layers) != 1:
        raise ValueError(f"Missing or ambiguous top-level layer: {layer_id}")
    rays = []

    def walk(e, transformed):
        transformed |= ("transform" in e.attrib or "transform" in e.get("style", "")
                        or e.tag.rsplit("}", 1)[-1] == "svg")
        part = e.get("data-part")
        if part is not None:
            if transformed or e.tag.rsplit("}", 1)[-1] != "circle":
                raise ValueError("Use absolute, untransformed circle[data-part] dots")
            rays.append((part, float(e.attrib["cx"]), float(e.attrib["cy"])))
        for child in e:
            walk(child, transformed)

    walk(layers[0], "transform" in root.attrib)
    actual = [r[0] for r in rays]
    if not actual or (expected is not None and actual != list(expected)):
        raise ValueError(f"Missing or unexpected dot targets in {layer_id}: {actual}")
    depths = [_dot(p, camera.E) for box in boxes.values()
              for p in product(*zip(box[:3], box[3:]))]
    for key, x, y in rays:
        if key not in parts or not all(map(isfinite, (x, y))):
            raise ValueError(f"Invalid dot {key} at {x},{y}")
        u, v = (x-camera.cx)/camera.scale, (y-camera.cy)/camera.scale
        def point(depth):
            return tuple(u*rows[0][i] + v*rows[1][i] + depth*rows[2][i] for i in range(3))
        start, stop = point(max(depths)+1), point(min(depths)-1)
        hits = sorted((h.distance, k) for k, m in parts.items()
                      for h in m.ray_cast(start, stop))
        if not hits or hits[0][1] != key:
            raise ValueError(f"{layer_id} at {x},{y}: expected {key}, "
                             f"hit {hits[0][1] if hits else 'empty space'}")
        if len(hits) > 1 and hits[1][1] != key and abs(hits[1][0]-hits[0][0]) < 1e-9:
            raise ValueError(f"Ambiguous shared edge at {x},{y}: move dot onto {key}")
    return len(rays)


def external_tangent(c1, r1, c2, r2, side=1):
    """Return 2D external tangent points and common normal. side selects either tangent."""
    if (len(c1) != 2 or len(c2) != 2 or side not in (-1, 1)
            or not all(map(isfinite, (*c1, *c2, r1, r2))) or min(r1, r2) <= 0):
        raise ValueError("Expected two finite centers, positive radii, side ±1")
    length = dist(c1, c2)
    if length <= abs(r1-r2):
        raise ValueError("No nondegenerate external tangent")
    x, y = ((b-a)/length for a, b in zip(c1, c2))
    t = (r1-r2)/length
    u = side*sqrt(max(0, 1-t*t))
    n = (x*t-y*u, y*t+x*u)
    def endpoint(c, radius):
        return tuple(a+radius*b for a, b in zip(c, n))
    return endpoint(c1, r1), endpoint(c2, r2), n
