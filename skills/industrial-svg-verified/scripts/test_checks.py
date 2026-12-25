"""Offline regression tests. Run with manifold3d 4.x and NumPy installed."""
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from manifold3d import Manifold as M
from assembly_qa import (check_assembly, check_axis_fit, check_targets, check_translation,
                         external_tangent, section)
import render_and_validate as render
from svg_iso_kit import IsoCamera, STANDARD_DEFS, callout2d


class Assembly(unittest.TestCase):
    def setUp(self):
        self.box = M.cube((2, 2, 2), center=True)
        self.camera = IsoCamera(90, 0, 200, 200, 10)

    def test_touch_and_gap(self):
        parts = {"a": self.box, "b": self.box.translate((2, 0, 0)),
                 "c": self.box.translate((5, 0, 0))}
        report = check_assembly(parts, [("a", "b")], [("b", "c", .9)])
        self.assertEqual((report["pairs"], report["contacts"], report["clearances"]), (3, 1, 1))

    def test_declared_contact_still_rejects_clash(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            check_assembly({"disc": self.box, "jaw": self.box.translate((1, 0, 0))},
                           [("disc", "jaw")])

    def test_floating_mount(self):
        with self.assertRaisesRegex(ValueError, "missing contact"):
            check_assembly({"post": self.box, "mount": self.box.translate((26, 0, 0))},
                           [("mount", "post")])

    def test_required_clearance(self):
        with self.assertRaisesRegex(ValueError, "clearance"):
            check_assembly({"fixed": self.box, "moving": self.box.translate((2.5, 0, 0))},
                           clearances=[("fixed", "moving", 1)])

    def test_empty_or_invalid(self):
        for parts in ({}, {"empty": M()}, {"valid": self.box}):
            with self.subTest(parts=parts), self.assertRaises(ValueError):
                check_assembly(parts, [("valid", "missing")])

    def test_centerlines_and_axial_engagement(self):
        journal = ((409, 0, 0), (453, 0, 0))
        fit = check_axis_fit(journal, journal[::-1], min_overlap_mm=44)
        self.assertEqual(fit["overlap_mm"], 44)
        for seat, msg in [(((409, 0, 0), (453, 1, 0)), "Nonparallel"),
                          (((409, 1, 0), (453, 1, 0)), "offset"),
                          (((445, 0, 0), (480, 0, 0)), "engagement")]:
            with self.subTest(seat=seat), self.assertRaisesRegex(ValueError, msg):
                check_axis_fit(journal, seat, min_overlap_mm=25)

    def test_swept_path_between_clear_endpoints(self):
        moving = {"reel": self.box}
        fixed = {"beam": self.box.translate((0, 5, 0))}
        with self.assertRaisesRegex(ValueError, "sweep envelope"):
            check_translation(moving, fixed, (0, 10, 0))
        check_translation(moving, fixed, (10, 0, 0))

    def test_real_cut_retains_bore_and_checks_required_part(self):
        sleeve = (M.cylinder(10, 3, center=True) - M.cylinder(12, 2, center=True)).rotate((0, 90, 0))
        parts = {"sleeve": sleeve, "pin": self.box}
        cuts = section(parts, self.camera, 0, ["pin"])
        self.assertEqual(len(cuts["sleeve"].to_polygons()), 2)
        with self.assertRaisesRegex(ValueError, "pin"):
            section(parts, self.camera, 3, ["pin"])

    def test_web_tangent(self):
        for side in (-1, 1):
            p, q, n = external_tangent((0, 0), 252, (300, 530), 42, side)
            self.assertAlmostEqual(math.dist(p, (0, 0)), 252)
            self.assertAlmostEqual(math.dist(q, (300, 530)), 42)
            self.assertAlmostEqual(sum((b-a)*u for a, b, u in zip(p, q, n)), 0)
        with self.assertRaises(ValueError):
            external_tangent((0, 0), 10, (0, 3), 1)

    def test_saved_dot_first_hit(self):
        with TemporaryDirectory() as folder:
            file = Path(folder)/"targets.svg"
            dot = self.camera.leader3d((0, .3, .4), 12, 34, "A & B", part_id="shaft")
            file.write_text('<svg><g id="main">'+dot+'</g></svg>', encoding="utf-8")
            parts = {"shaft": self.box}
            self.assertEqual(check_targets(file, "main", parts, self.camera, expected=["shaft"]), 1)
            parts["shield"] = self.box.translate((5, 0, 0))
            with self.assertRaisesRegex(ValueError, "hit shield"):
                check_targets(file, "main", parts, self.camera)
            with self.assertRaisesRegex(ValueError, "unexpected"):
                check_targets(file, "main", parts, self.camera, expected=["shaft", "shaft"])

    def test_dot_in_hole(self):
        rim = (self.box - M.cube((3, 1, 1), center=True))
        dot = callout2d(200, 200, 50, 60, "rim", part_id="rim")
        with TemporaryDirectory() as folder:
            file = Path(folder)/"targets.svg"
            file.write_text('<svg><g id="B">'+dot+'</g></svg>', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "empty space"):
                check_targets(file, "B", {"rim": rim}, self.camera)


class Files(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.svg = Path(tmp.name)/"中文 diagram.svg"
        self.png = self.svg.with_suffix(".png")
        groups = "".join(f'<g id="{key}"><path d="M0 0L1 1"/></g>'
                         for key in sorted(render.LAYERS))
        self.data = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 900">'
                     f'<defs>{STANDARD_DEFS}</defs>{groups}</svg>')
        self.svg.write_text(self.data, encoding="utf-8")

    def test_suite(self):
        render.validate_svg(self.svg)

    def test_bad_file_rejected(self):
        for before, after in (("1200 900", "1210 900"), ("layer-section-aa", "absent"),
                              ("auto-start-reverse", "auto"), ("layer-main-iso", "blueArrow"),
                              ('d="M0', 'fill="url(#missing)" d="M0'),
                              ('d="M0', 'fill="url(https://invalid.example/x)" d="M0')):
            with self.subTest(change=after), self.assertRaises(ValueError):
                self.svg.write_text(self.data.replace(before, after), encoding="utf-8")
                render.validate_svg(self.svg)

    def test_browser_failure_preserves_prior_file(self):
        self.png.write_bytes(b"prior image")
        with patch.object(render, "find_browser", return_value="mock"), \
                patch.object(subprocess, "run") as run:
            for code in (0, 1):
                run.return_value = subprocess.CompletedProcess([], code, stderr=b"\xff")
                with self.assertRaises(RuntimeError):
                    render.render_png(self.svg, self.png, 1200, 900, 2)
                self.assertEqual(self.png.read_bytes(), b"prior image")


if __name__ == "__main__":
    unittest.main(verbosity=2)
