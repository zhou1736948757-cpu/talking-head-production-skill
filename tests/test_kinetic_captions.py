import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import kinetic_captions as kc
import production as prod


def sample_edit(mode="produce"):
    return {
        "edit_key": "edit-key-001",
        "fps": 30,
        "output_frames": 300,
        "media_info": {"width": 720, "height": 1280, "has_audio": True},
        "request": {"mode": mode},
        "tokens": [
            {"id": "w00001", "text": "很多人", "start": 0.0, "end": 0.6},
            {"id": "w00002", "text": "以为", "start": 0.6, "end": 1.1},
            {"id": "w00003", "text": "效率", "start": 1.1, "end": 1.8},
            {"id": "w00004", "text": "越高越好，", "start": 1.8, "end": 2.6},
            {"id": "w00005", "text": "结果", "start": 2.6, "end": 3.2},
            {"id": "w00006", "text": "直接", "start": 3.2, "end": 3.8},
            {"id": "w00007", "text": "裂开了。", "start": 3.8, "end": 5.0},
            {"id": "w00008", "text": "数据", "start": 5.2, "end": 6.0},
            {"id": "w00009", "text": "反降40%。", "start": 6.0, "end": 7.4},
        ],
    }


class KineticCaptionsTests(unittest.TestCase):
    def test_non_produce_mode_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            edit_p = t / "edit.json"
            prod.write(edit_p, sample_edit(mode="analysis"))
            with self.assertRaises(ValueError):
                kc.prepare_spec(edit_p, t / "spec.json")
            # Explicit allow_plan previews spec, but render still rejects non-produce
            spec = kc.prepare_spec(edit_p, t / "spec.json", allow_plan=True)
            self.assertEqual(spec["mode"], "analysis")
            with self.assertRaises(ValueError):
                kc.render_spec(t / "spec.json", t / "out.mov")

    def test_rejects_source_seconds_and_unknown_preset(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            edit_p = t / "edit.json"
            prod.write(edit_p, sample_edit())
            bad_time = t / "bad_time.json"
            prod.write(bad_time, {"overrides": [{"first": "w00005", "last": "w00007", "source_start": 1.0, "preset": "split-crack"}]})
            with self.assertRaises(ValueError):
                kc.prepare_spec(edit_p, t / "spec.json", plan_path=bad_time)

            bad_preset = t / "bad_preset.json"
            prod.write(bad_preset, {"overrides": [{"first": "w00005", "last": "w00007", "preset": "rainbow-boom"}]})
            with self.assertRaises(ValueError):
                kc.prepare_spec(edit_p, t / "spec.json", plan_path=bad_preset)

    def test_rejects_overlapping_token_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            edit_p = t / "edit.json"
            prod.write(edit_p, sample_edit())
            plan_p = t / "plan.json"
            prod.write(plan_p, {
                "overrides": [
                    {"first": "w00005", "last": "w00007", "preset": "split-crack"},
                    {"first": "w00006", "last": "w00008", "preset": "glitch-slice"},
                ]
            })
            with self.assertRaises(ValueError):
                kc.prepare_spec(edit_p, t / "spec.json", plan_path=plan_p)

    def test_token_range_override_preserves_surrounding_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            edit_p = t / "edit.json"
            prod.write(edit_p, sample_edit())
            plan_p = t / "plan.json"
            prod.write(plan_p, {
                "default_preset": "clean-base",
                "overrides": [
                    {
                        "id": "crack-1",
                        "first": "w00006",
                        "last": "w00007",
                        "preset": "split-crack",
                        "text": "直接裂开了",
                        "reveal_text": "真相藏在缝里",
                    },
                    {
                        "id": "slam-1",
                        "first": "w00008",
                        "last": "w00009",
                        "preset": "impact-slam",
                    },
                ],
            })
            spec = kc.prepare_spec(edit_p, t / "spec.json", plan_path=plan_p)
            presets = [c["preset"] for c in spec["cues"]]
            self.assertIn("clean-base", presets)
            self.assertIn("split-crack", presets)
            self.assertIn("impact-slam", presets)
            crack = next(c for c in spec["cues"] if c["preset"] == "split-crack")
            self.assertEqual(crack["start"], 3.2)
            self.assertEqual(crack["end"], 5.0)
            self.assertEqual(crack["reveal_text"], "真相藏在缝里")
            # Token w00005 ("结果") right before w00006 must not be dropped
            all_ids = [w["id"] for c in spec["cues"] for w in c["words"]]
            self.assertEqual(all_ids, [f"w{i:05d}" for i in range(1, 10)])

    def test_stale_edit_key_rejected_on_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            edit_p = t / "edit.json"
            prod.write(edit_p, sample_edit())
            spec_p = t / "spec.json"
            kc.prepare_spec(edit_p, spec_p)
            mutated = sample_edit()
            mutated["edit_key"] = "edit-key-changed"
            prod.write(edit_p, mutated)
            with self.assertRaises(ValueError):
                kc.render_spec(spec_p, t / "out.mov", edit_path=edit_p)


if __name__ == "__main__":
    unittest.main()
