import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

SKILL_ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))
sys.path.insert(0, str(SKILL_ROOT / "engines" / "vox" / "tools"))

import production as prod
import rhythm_audit as ra
import timeline_bridge as tb
import kinetic_captions as kc
import doctor
import halftone


class RhythmAndBridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.media = Path(self.tmp.name) / "host_24fps.mp4"
        self.media.write_bytes(b"fake-24fps-talking-head-bytes")
        self.transcript = prod.import_transcript({"words": [
            {"id": "w00001", "text": "今天", "start": 0.2, "end": 0.6},
            {"id": "w00002", "text": "把这笔账", "start": 0.6, "end": 1.4},
            {"id": "w00003", "text": "彻底", "start": 1.4, "end": 1.9},
            {"id": "w00004", "text": "算清楚。", "start": 1.9, "end": 2.6},
            {"id": "w00005", "text": "重点在", "start": 4.0, "end": 4.7},
            {"id": "w00006", "text": "280倍", "start": 4.7, "end": 5.5},
            {"id": "w00007", "text": "暴跌。", "start": 5.5, "end": 6.2},
        ]}, self.media)
        self.request = {
            "mode": "produce",
            "pace": "紧凑但保留气口",
            "pause_policy": "保留句间呼吸",
            "must_keep": ["w00006"],
        }

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_fps_and_source_fps_preservation(self):
        self.assertEqual(prod.parse_fps("24/1"), 24)
        self.assertEqual(prod.parse_fps("24000/1001"), 23.976)
        self.assertEqual(prod.parse_fps("30/1"), 30)
        with patch("production.probe", return_value={"duration": 10.0, "width": 1920, "height": 1080, "fps": 24, "has_audio": True}):
            edit = prod.make_edit(self.media, self.transcript, self.request, fps="source")
            self.assertEqual(edit["fps"], 24)
            self.assertEqual(edit["output_frames"], 240)

    def test_rhythm_audit_passes_clean_talking_head_plan(self):
        plan = {
            "style": "talking-head",
            "fps": 24,
            "source_fps": 24,
            "first_speech_at": 0.25,
            "shots": [
                {"id": "s01", "t0": 0.0, "t1": 4.5, "says": "抛出核心反常识问题", "host_mode": "full", "weight": "light", "zoom": 1.18, "beats": [2.2], "big_actions": 1},
                {"id": "s02", "t0": 4.5, "t1": 8.0, "says": "展示第一条真实证据", "host_mode": "pip", "weight": "medium", "enter": "slap", "is_evidence": True, "beats": [6.2]},
                {"id": "s03", "t0": 8.0, "t1": 11.5, "says": "展示第二条对比证据", "host_mode": "pip", "weight": "light", "enter": "cut", "is_evidence": True, "beats": [9.6]},
                {"id": "s04", "t0": 11.5, "t1": 16.0, "says": "回到真人揭晓最重核心结论", "host_mode": "full", "weight": "heavy", "hero": True, "enter": "grow", "zoom": 1.0, "beats": [13.5], "big_actions": 1},
            ],
        }
        rep = ra.audit_plan(plan)
        self.assertTrue(rep["ok"])
        self.assertEqual(rep["errors"], [])
        self.assertEqual(rep["warnings"], [])

    def test_rhythm_audit_catches_bad_pacing_and_fps_mismatch(self):
        bad_plan = {
            "style": "talking-head",
            "fps": 30,
            "source_fps": 24,
            "first_speech_at": 1.1,
            "shots": [
                {"id": "s01", "t0": 0.0, "t1": 1.2, "says": "过短开场", "host_mode": "full", "weight": "heavy", "zoom": 1.10, "big_actions": 2},
                {"id": "s02", "t0": 1.2, "t1": 2.4, "says": "过短圆窗", "host_mode": "pip", "weight": "heavy", "enter": "blur", "is_evidence": True, "big_actions": 2},
                {"id": "s03", "t0": 2.4, "t1": 3.5, "says": "切回全屏又太短", "host_mode": "full", "weight": "light", "enter": "blur", "zoom": 1.15},
                {"id": "s04", "t0": 3.5, "t1": 9.0, "says": "离开真人太久", "host_mode": "none", "weight": "medium", "is_evidence": True},
                {"id": "s05", "t0": 9.0, "t1": 11.0, "says": "证据2", "host_mode": "pip", "weight": "medium", "is_evidence": True},
                {"id": "s06", "t0": 11.0, "t1": 13.0, "says": "证据3", "host_mode": "pip", "weight": "medium", "is_evidence": True},
                {"id": "s07", "t0": 13.0, "t1": 15.5, "says": "证据4超限", "host_mode": "pip", "weight": "medium", "is_evidence": True},
            ],
        }
        rep = ra.audit_plan(bad_plan)
        self.assertFalse(rep["ok"])
        err_codes = {e["code"] for e in rep["errors"]}
        warn_codes = {w["code"] for w in rep["warnings"]}
        self.assertIn("FPS_MISMATCH", err_codes)
        for expected in ("LATE_OPENING", "OPENING_OVERLOAD", "NO_HERO_SHOT", "CONSECUTIVE_HEAVY",
                         "DUPLICATE_TRANSITION", "SHORT_HOST_MODE", "HOST_AWAY_TOO_LONG", "EVIDENCE_STREAK"):
            self.assertIn(expected, warn_codes, f"Expected warning {expected} in {warn_codes}")

    def test_rhythm_audit_vox_rules(self):
        vox_plan = {
            "style": "vox",
            "shots": [
                {"id": "v1", "t0": 0.0, "t1": 8.2, "says": "结构太长且中间超2.5s无变化", "host_mode": "pip", "beats": [2.0, 5.5], "hero": True},
                {"id": "v2", "t0": 8.2, "t1": 13.0, "says": "留白静帧超时", "host_mode": "pip", "quiet_hold": True},
            ],
        }
        rep = ra.audit_plan(vox_plan, style="vox")
        warn_codes = {w["code"] for w in rep["warnings"]}
        self.assertIn("VOX_LONG_STRUCTURE", warn_codes)
        self.assertIn("VOX_STALE_STATE", warn_codes)
        self.assertIn("VOX_QUIET_TOO_LONG", warn_codes)

    def test_bidirectional_timeline_bridge_and_kinetic_captions_compat(self):
        with patch("production.probe", return_value={"duration": 7.0, "width": 1920, "height": 1080, "fps": 24, "has_audio": True}):
            edit = prod.make_edit(self.media, self.transcript, self.request, fps="source")

        script_doc, tl_doc = tb.edit_to_timeline(edit, roughcut=self.media, max_chars=14, project_dir=self.tmp.name)
        self.assertEqual(tl_doc["fps"], 24)
        self.assertEqual(tl_doc["provenance"]["edit_key"], edit["edit_key"])
        self.assertEqual(len(script_doc["lines"]), len(tl_doc["beats"]))
        self.assertGreaterEqual(len(tl_doc["beats"]), 2)
        for b in tl_doc["beats"]:
            self.assertEqual("".join(c[0] for c in b["chars"]), b["text"])
            times = [c[1] for c in b["chars"]]
            self.assertEqual(times, sorted(times))

        # Round-trip back into kinetic_captions-compatible edit.json and prepare a burst caption spec
        bridged_edit = tb.timeline_to_edit(tl_doc, width=1920, height=1080)
        self.assertEqual(bridged_edit["fps"], 24)
        self.assertGreater(len(bridged_edit["tokens"]), 5)
        first_id = bridged_edit["tokens"][0]["id"]
        third_id = bridged_edit["tokens"][2]["id"]
        plan = {
            "default_preset": "clean-base",
            "overrides": [
                {"id": "burst", "first": first_id, "last": third_id, "preset": "vox-paper-rip", "text": "算清楚"}
            ],
        }
        edit_p = Path(self.tmp.name) / "bridged_edit.json"
        plan_p = Path(self.tmp.name) / "caption_plan.json"
        spec_p = Path(self.tmp.name) / "caption_spec.json"
        prod.write(edit_p, bridged_edit)
        prod.write(plan_p, plan)
        spec = kc.prepare_spec(edit_p, spec_p, plan_path=plan_p)
        self.assertEqual(spec["edit_key"], bridged_edit["edit_key"])
        self.assertTrue(any(c["preset"] == "vox-paper-rip" for c in spec["cues"]))

    def test_halftone_generator_mono_and_duotone(self):
        src = Path(self.tmp.name) / "photo.png"
        im = Image.new("RGB", (120, 80), (40, 40, 40))
        for x in range(60, 120):
            for y in range(80):
                im.putpixel((x, y), (235, 235, 235))
        im.save(src)

        out_mono = Path(self.tmp.name) / "mono.png"
        out_duo = Path(self.tmp.name) / "duo.png"
        halftone.make_halftone(src, out_mono, pitch=8)
        halftone.make_halftone(src, out_duo, pitch=8, duotone="#5E7A86")

        for out in (out_mono, out_duo):
            res = Image.open(out)
            self.assertEqual(res.mode, "RGBA")
            self.assertEqual(res.size, (120, 80))
            alpha = list(res.getdata(3))
            self.assertGreater(max(alpha), 200)
            self.assertEqual(min(alpha), 0)

    def test_doctor_inspect(self):
        rep = doctor.inspect()
        self.assertIn("ready_tracks", rep)
        self.assertIn("vox_editorial_mg_engine", rep["ready_tracks"])
        self.assertIn("wallstreet_host_and_vpro_engine", rep["ready_tracks"])


if __name__ == "__main__":
    unittest.main()
