"""Unit tests for jianying_to_resolve.py (stdlib unittest, no external deps)."""

from __future__ import annotations

import ast
import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, Dict

import jianying_to_resolve as jtr


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _sample_template(video_path: str, audio_path: str, missing_path: str) -> Dict[str, Any]:
    return {
        "fps": 24,
        "duration": 10_000_000,
        "canvas_config": {"width": 1080, "height": 1920},
        "materials": {
            "videos": [
                {"id": "v1", "material_name": "intro.mp4", "path": video_path},
                {"id": "v2", "material_name": "missing_broll.mov", "path": missing_path},
            ],
            "audios": [
                {"id": "a1", "material_name": "bgm.wav", "path": audio_path},
            ],
            "texts": [
                {
                    "id": "t1",
                    "content": json.dumps({"text": "Opening Title 繁體字幕"}, ensure_ascii=False),
                },
                {
                    "id": "t2",
                    "content": json.dumps({"text": "Second Line"}, ensure_ascii=False),
                },
            ],
            "speeds": [
                {"id": "sp1", "mode": 0, "speed": 1.5},
            ],
            "video_effects": [
                {"id": "fx1", "name": "Film Grain"},
            ],
        },
        "tracks": [
            {
                "id": "trk_v1",
                "type": "video",
                "segments": [
                    {
                        "id": "seg_v1_clean",
                        "material_id": "v1",
                        "source_timerange": {"start": 0, "duration": 3_000_000},
                        "target_timerange": {"start": 0, "duration": 3_000_000},
                    },
                    {
                        "id": "seg_v1_fx",
                        "material_id": "v1",
                        "extra_material_refs": ["sp1", "fx1"],
                        "speed": 1.5,
                        "source_timerange": {"start": 3_000_000, "duration": 3_000_000},
                        "target_timerange": {"start": 3_000_000, "duration": 2_000_000},
                    },
                    {
                        "id": "seg_v2_missing",
                        "material_id": "v2",
                        "source_timerange": {"start": 0, "duration": 2_000_000},
                        "target_timerange": {"start": 5_000_000, "duration": 2_000_000},
                    },
                ],
            },
            {
                "id": "trk_a1",
                "type": "audio",
                "segments": [
                    {
                        "id": "seg_a1",
                        "material_id": "a1",
                        "source_timerange": {"start": 0, "duration": 10_000_000},
                        "target_timerange": {"start": 0, "duration": 10_000_000},
                    },
                ],
            },
            {
                "id": "trk_t1",
                "type": "text",
                "segments": [
                    {
                        "id": "seg_t2",
                        "material_id": "t2",
                        "target_timerange": {"start": 3_500_000, "duration": 1_500_000},
                    },
                    {
                        "id": "seg_t1",
                        "material_id": "t1",
                        "target_timerange": {"start": 500_000, "duration": 2_000_000},
                    },
                ],
            },
        ],
    }


class TestCoreHelpers(unittest.TestCase):
    def test_conversion_support_always_returns_two_tuple(self) -> None:
        # Regression test for the clean-media 2-tuple unpack bug.
        support, note = jtr.conversion_support_for("video", {"resolved_path": "/tmp/a.mp4"}, "", [])
        self.assertEqual(support, "supported")
        self.assertTrue(note)

        support2, _ = jtr.conversion_support_for("video", {"resolved_path": "/tmp/a.mp4"}, "", ["speed=1.5"])
        self.assertEqual(support2, "supported_basic_media")

        support3, _ = jtr.conversion_support_for("audio", None, "", [])
        self.assertEqual(support3, "unsupported")

        support4, _ = jtr.conversion_support_for("text", None, "Hello", [])
        self.assertEqual(support4, "metadata_only")

    def test_get_timerange_preserves_zero_values(self) -> None:
        seg = {"target_timerange": {"start": 0, "duration": 0}}
        start, dur = jtr.get_timerange(seg, "target_timerange")
        self.assertEqual(start, 0)
        self.assertEqual(dur, 0)

    def test_extract_fps_and_canvas_resolution(self) -> None:
        fps, from_draft = jtr.extract_timeline_fps({"fps": 23.976})
        self.assertAlmostEqual(fps, 23.976)
        self.assertTrue(from_draft)

        fps_def, from_def = jtr.extract_timeline_fps({})
        self.assertEqual(fps_def, jtr.DEFAULT_FPS)
        self.assertFalse(from_def)

        w, h, res_ok = jtr.extract_canvas_resolution({"canvas_config": {"width": 1080, "height": 1920}})
        self.assertEqual((w, h, res_ok), (1080, 1920, True))

        w2, h2, res_def = jtr.extract_canvas_resolution({})
        self.assertEqual((w2, h2, res_def), (1920, 1080, False))

    def test_sec_to_srt_time(self) -> None:
        self.assertEqual(jtr.sec_to_srt_time(-1.0), "00:00:00,000")
        self.assertEqual(jtr.sec_to_srt_time(3661.25), "01:01:01,250")


class TestDiscoveryAndConversion(unittest.TestCase):
    def test_multi_timeline_active_hint_and_full_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "MyDraft"
            media = root / "Footage"
            out = root / "Out"
            media.mkdir()
            out.mkdir()

            # Create relinkable footage (exact match for video, case-variant for audio)
            (media / "intro.mp4").write_bytes(b"fake-mp4")
            (media / "BGM.WAV").write_bytes(b"fake-wav")

            _write_json(
                draft / "Timelines" / "project.json",
                {"timelines": [{"id": "tl_old", "name": "Rough Cut"}, {"id": "tl_main", "name": "Final Cut"}]},
            )
            _write_json(draft / "timeline_layout.json", {"active_timeline_id": "tl_main"})
            _write_json(draft / "Timelines" / "tl_old" / "template.json", {"tracks": [], "materials": {}})
            _write_json(
                draft / "Timelines" / "tl_main" / "template.json",
                _sample_template(
                    video_path="/old_machine/clips/intro.mp4",
                    audio_path="/old_machine/music/bgm.wav",
                    missing_path="/old_machine/clips/missing_broll.mov",
                ),
            )

            # 1. Verify --list-timelines discovers both and flags active_hint
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = jtr.main(["--draft-root", str(draft), "--list-timelines"])
            self.assertEqual(rc, 0)
            listing = json.loads(buf.getvalue())
            self.assertEqual(listing["discovered_timeline_count"], 2)
            active = [t for t in listing["timelines"] if t["active_hint"]]
            self.assertEqual(len(active), 1)
            self.assertEqual(active[0]["timeline_id"], "tl_main")
            self.assertEqual(active[0]["timeline_name"], "Final Cut")

            # 2. Run full offline conversion
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = jtr.main(
                    [
                        "--draft-root",
                        str(draft),
                        "--material-root",
                        str(media),
                        "--out",
                        str(out),
                        "--job-name",
                        "demo_cut",
                    ]
                )
            self.assertEqual(rc2, 0)
            summary = json.loads(buf2.getvalue())
            self.assertEqual(summary["status"], "converted_offline")
            self.assertEqual(summary["timeline"]["id"], "tl_main")
            self.assertEqual(summary["timeline"]["fps"], 24.0)
            self.assertEqual(summary["timeline"]["fps_source"], "draft")
            self.assertEqual(summary["timeline"]["width"], 1080)
            self.assertEqual(summary["timeline"]["height"], 1920)
            self.assertEqual(summary["timeline"]["resolution_source"], "draft")

            counts = summary["counts"]
            self.assertEqual(counts["tracks"], 3)
            self.assertEqual(counts["segments"], 6)
            self.assertEqual(counts["supported"], 2)  # seg_v1_clean + seg_a1
            self.assertEqual(counts["supported_basic_media"], 1)  # seg_v1_fx
            self.assertEqual(counts["metadata_only"], 2)  # seg_t1 + seg_t2
            self.assertEqual(counts["unsupported"], 1)  # seg_v2_missing
            self.assertEqual(counts["missing_media"], 1)
            self.assertEqual(counts["text_labels"], 2)

            # 3. Verify output artifacts exist and generated Resolve script parses cleanly
            packages = list(out.iterdir())
            self.assertEqual(len(packages), 1)
            pkg = packages[0]
            for filename in summary["files"].values():
                self.assertTrue((pkg / filename).exists(), f"Missing output file: {filename}")

            resolve_script = (pkg / summary["files"]["resolve_build_py"]).read_text(encoding="utf-8")
            ast.parse(resolve_script)
            self.assertIn('timelineResolutionWidth', resolve_script)
            self.assertIn('resolve_track_index', resolve_script)

            # 4. Verify SRT ordering (t1 at 0.5s before t2 at 3.5s) & CJK preservation
            srt_text = (pkg / summary["files"]["text_labels_srt"]).read_text(encoding="utf-8")
            self.assertLess(srt_text.index("Opening Title 繁體字幕"), srt_text.index("Second Line"))
            self.assertIn("00:00:00,500 --> 00:00:02,500", srt_text)

            # 5. Verify relink_map statuses include exact and case-insensitive (or exact on case-insensitive FS)
            with (pkg / summary["files"]["relink_map_csv"]).open("r", encoding="utf-8-sig", newline="") as fh:
                relink_rows = {r["material_id"]: r for r in csv.DictReader(fh)}
            self.assertTrue(relink_rows["v1"]["resolved_path"].endswith("intro.mp4"))
            self.assertTrue(relink_rows["a1"]["resolved_path"].lower().endswith("bgm.wav"))
            self.assertEqual(relink_rows["v2"]["status"], "missing")

            # 6. Verify second run in same second does not collide
            buf3 = io.StringIO()
            with redirect_stdout(buf3):
                rc3 = jtr.main(
                    [
                        "--draft-root",
                        str(draft),
                        "--material-root",
                        str(media),
                        "--out",
                        str(out),
                        "--job-name",
                        "demo_cut",
                    ]
                )
            self.assertEqual(rc3, 0)
            self.assertEqual(len(list(out.iterdir())), 2)

    def test_standard_draft_content_json_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "CapCutDraft"
            media = root / "Media"
            out = root / "Out"
            media.mkdir()
            out.mkdir()
            clip = media / "clip01.mp4"
            clip.write_bytes(b"mp4")

            _write_json(draft / "draft_meta_info.json", {"draft_name": "Vertical Reel"})
            _write_json(
                draft / "draft_content.json",
                {
                    "fps": 60,
                    "canvas_config": {"width": 2160, "height": 3840},
                    "duration": 4_000_000,
                    "materials": {"videos": [{"id": "v1", "path": str(clip)}]},
                    "tracks": [
                        {
                            "id": "t1",
                            "type": "video",
                            "segments": [
                                {
                                    "id": "s1",
                                    "material_id": "v1",
                                    "source_timerange": {"start": 0, "duration": 4_000_000},
                                    "target_timerange": {"start": 0, "duration": 4_000_000},
                                }
                            ],
                        }
                    ],
                },
            )

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = jtr.main(["--draft-root", str(draft), "--material-root", str(media), "--out", str(out)])
            self.assertEqual(rc, 0)
            summary = json.loads(buf.getvalue())
            self.assertEqual(summary["status"], "converted_offline")
            self.assertEqual(summary["timeline"]["id"], "draft_content")
            self.assertEqual(summary["timeline"]["name"], "Vertical Reel")
            self.assertEqual(summary["timeline"]["fps"], 60.0)
            self.assertEqual(summary["timeline"]["width"], 2160)
            self.assertEqual(summary["timeline"]["height"], 3840)
            self.assertEqual(summary["counts"]["supported"], 1)

    def test_empty_draft_root_produces_no_valid_draft_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            empty = root / "Empty"
            out = root / "Out"
            empty.mkdir()
            out.mkdir()

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = jtr.main(["--draft-root", str(empty), "--material-root", str(empty), "--out", str(out)])
            self.assertEqual(rc, 0)
            summary = json.loads(buf.getvalue())
            self.assertEqual(summary["status"], "no_valid_draft")
            self.assertEqual(summary["discovered_timeline_count"], 0)


if __name__ == "__main__":
    unittest.main()
