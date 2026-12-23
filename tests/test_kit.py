"""Automated verification tests for blender-hs-agent-kit."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = KIT_ROOT / ".agents" / "skills"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


hs_audit = _load_module("hs_audit", SKILLS_ROOT / "blender-hs-geometry" / "scripts" / "hs_audit.py")
hs_detailing = _load_module("hs_detailing", SKILLS_ROOT / "blender-hs-detailing" / "scripts" / "hs_detailing.py")
studio_presets = _load_module("studio_presets", SKILLS_ROOT / "blender-hs-lookdev" / "scripts" / "studio_presets.py")
extract_video = _load_module("extract_video", SKILLS_ROOT / "blender-video-to-skill" / "scripts" / "extract_video.py")
scaffold_skill = _load_module("scaffold_skill", SKILLS_ROOT / "blender-video-to-skill" / "scripts" / "scaffold_skill.py")


class TestSkillPackStructure(unittest.TestCase):
    def test_all_builtin_kit_skills_pass_validation(self) -> None:
        rc = scaffold_skill.main(["validate", "--skills-dir", str(SKILLS_ROOT)])
        self.assertEqual(rc, 0)

    def test_mcp_example_is_valid_json(self) -> None:
        cfg = json.loads((KIT_ROOT / "mcp_config.example.json").read_text(encoding="utf-8"))
        self.assertIn("mcpServers", cfg)
        self.assertIn("blender", cfg["mcpServers"])
        self.assertIn("meshy", cfg["mcpServers"])
        self.assertIn("tripo-mcp", cfg["mcpServers"])


class TestGeometryAndCameraMath(unittest.TestCase):
    def test_bounds_and_overlap_relations(self) -> None:
        body = hs_audit.compute_bounds_from_points([(0, 0, 0.01), (0.2, 0.1, 0.15)])
        foot_touching = hs_audit.compute_bounds_from_points([(0.02, 0.02, 0.0), (0.04, 0.04, 0.01)])
        foot_floating = hs_audit.compute_bounds_from_points([(0.02, 0.02, 0.0), (0.04, 0.04, 0.004)])
        foot_overlap = hs_audit.compute_bounds_from_points([(0.02, 0.02, 0.0), (0.04, 0.04, 0.012)])

        self.assertEqual(body["size"], (0.2, 0.1, 0.14))
        self.assertEqual(hs_audit.check_aabb_relation(body, foot_touching)["status"], "TOUCHING")
        self.assertEqual(hs_audit.check_aabb_relation(body, foot_floating)["status"], "GAP")
        self.assertEqual(hs_audit.check_aabb_relation(body, foot_overlap)["status"], "OVERLAPPING")

    def test_camera_distance_positive(self) -> None:
        d = studio_presets.compute_camera_distance(max_dim=0.35, focal_mm=85.0)
        self.assertGreater(d, 0.5)
        self.assertLess(d, 3.0)

    def test_detailing_catenary_and_skirt_weights(self) -> None:
        self.assertEqual(hs_detailing.compute_skirt_ring_weights(5), [1.0, 0.8, 0.6, 0.4, 0.2])
        mid = hs_detailing.compute_catenary_midpoint((0.0, 0.0, 1.0), (2.0, 0.0, 1.0), droop=0.15)
        self.assertEqual(mid, (1.0, 0.0, 0.85))


class TestVideoToSkillPipeline(unittest.TestCase):
    def test_vtt_dedup_and_high_signal_extraction(self) -> None:
        sample_vtt = """WEBVTT

00:00:01.000 --> 00:00:04.000
Welcome to this Blender hard surface tutorial

00:00:15.000 --> 00:00:19.000
Always press Ctrl A to apply scale before adding a bevel modifier with 3 segments

00:00:19.000 --> 00:00:22.000
Always press Ctrl A to apply scale before adding a bevel modifier with 3 segments

00:00:35.000 --> 00:00:40.000
Now add a boolean difference for the 4mm recessed window frame and weighted normal
"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            vtt_file = tmp_path / "demo.vtt"
            vtt_file.write_text(sample_vtt, encoding="utf-8")
            out_dir = tmp_path / "out"

            rc = extract_video.main([str(vtt_file), "--out", str(out_dir), "--max-frames", "4"])
            self.assertEqual(rc, 0)

            bundle = json.loads((out_dir / "bundle.json").read_text(encoding="utf-8"))
            self.assertEqual(bundle["segment_count"], 3)
            self.assertEqual(len(bundle["high_signal_moments"]), 2)
            self.assertTrue((out_dir / "transcript_clean.md").exists())

    def test_scaffold_init_bump_and_validate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skills_dir = Path(tmp) / "skills"
            rc_init = scaffold_skill.main(
                [
                    "init",
                    "--name",
                    "blender-espresso-casing",
                    "--description",
                    "Use this skill when modeling stainless steel espresso machine enclosures in Blender via MCP.",
                    "--source",
                    "https://example.com/blender-tutorial",
                    "--skills-dir",
                    str(skills_dir),
                ]
            )
            self.assertEqual(rc_init, 0)

            rc_bump = scaffold_skill.main(
                [
                    "bump",
                    "--name",
                    "blender-espresso-casing",
                    "--note",
                    "Fixed recess depth and added parting seam rule",
                    "--anti-pattern",
                    "Never skip WeightedNormal on planar aluminum housings.",
                    "--skills-dir",
                    str(skills_dir),
                ]
            )
            self.assertEqual(rc_bump, 0)

            prov = json.loads((skills_dir / "blender-espresso-casing" / "provenance.json").read_text(encoding="utf-8"))
            self.assertEqual(prov["version_tag"], "V2")
            self.assertEqual(len(prov["history"]), 2)

            rc_val = scaffold_skill.main(["validate", "--skills-dir", str(skills_dir)])
            self.assertEqual(rc_val, 0)


if __name__ == "__main__":
    unittest.main()
