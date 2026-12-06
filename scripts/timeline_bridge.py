#!/usr/bin/env python3
"""Bidirectional timeline bridge between talking-head edit.json and Vox/Wallstreet timeline.json.

Directions:
  1. edit-to-timeline:
     Converts reversible post-cut edit.json (+ roughcut.mp4) directly into script.json + timeline.json
     consumed by engines/vox/ and engines/wallstreet/ without re-running ASR. Preserves source FPS
     and edit_key provenance, and optionally extracts host frames into assets/clips/host/.
  2. timeline-to-edit:
     Converts a Vox/Wallstreet timeline.json (from host_timeline.py / temp_voice.py / timeline_stub.mjs)
     into an edit.json compatible with scripts/kinetic_captions.py so burst kinetic subtitles
     (split-crack, vox-paper-rip, impact-slam, etc.) can overlay cleanly onto rendered films.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import production as prod

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def _clean_join(tokens):
    parts = []
    for i, tok in enumerate(tokens):
        txt = tok["text"]
        if i and re.search(r"[a-zA-Z0-9]$", tokens[i - 1]["text"]) and re.match(r"^[a-zA-Z0-9]", txt):
            parts.append(" ")
        parts.append(txt)
    return "".join(parts)


def _token_char_times(tokens):
    """Map every character inside joined cue text to a monotonic timestamp from reviewed tokens."""
    chars = []
    for i, tok in enumerate(tokens):
        if i and re.search(r"[a-zA-Z0-9]$", tokens[i - 1]["text"]) and re.match(r"^[a-zA-Z0-9]", tok["text"]):
            prev_end = chars[-1][1] if chars else float(tok["start"])
            chars.append([" ", round(prev_end, 3)])
        txt = tok["text"]
        t0, t1 = float(tok["start"]), float(tok["end"])
        n = max(1, len(txt))
        step = (t1 - t0) / n
        for idx, ch in enumerate(txt):
            chars.append([ch, round(t0 + idx * step, 3)])
    # Ensure strict monotonicity for non-zero length tokens where rounding may collide
    for i in range(1, len(chars)):
        if chars[i][1] < chars[i - 1][1]:
            chars[i][1] = chars[i - 1][1]
    return chars


def edit_to_timeline(edit, roughcut=None, max_chars=18, max_seconds=6.0, id_prefix="b", tail=0.5, project_dir=None):
    """Convert post-cut edit.json into (script_dict, timeline_dict)."""
    tokens = edit.get("tokens") or []
    if not tokens:
        raise ValueError("edit.json 缺少剪后 tokens，无法桥接为 timeline.json")
    fps = edit["fps"]
    duration = round(edit["output_frames"] / float(fps), 3)
    cues = prod.chinese_cues(tokens, max_chars=max_chars, max_seconds=max_seconds)

    lines = []
    beats = []
    for idx, group in enumerate(cues, 1):
        bid = f"{id_prefix}{idx:02d}"
        text = _clean_join(group)
        chars = _token_char_times(group)
        start = round(float(group[0]["start"]), 3)
        end = round(float(group[-1]["end"]), 3)
        lines.append({"id": bid, "text": text})
        beats.append({
            "id": bid,
            "text": text,
            "start": start,
            "end": end,
            "wav": None,
            "chars": chars,
            "token_ids": [t["id"] for t in group],
        })

    host_entry = None
    if roughcut:
        rough_path = Path(roughcut).resolve()
        if project_dir:
            try:
                host_src = os.path.relpath(rough_path, Path(project_dir).resolve()).replace("\\", "/")
            except ValueError:
                host_src = str(rough_path).replace("\\", "/")
        else:
            host_src = str(rough_path).replace("\\", "/")
        host_entry = {"src": host_src, "offset": 0}

    total_dur = round(max(duration, beats[-1]["end"] + max(0.0, float(tail))), 3)
    script_doc = {
        "pre": 0,
        "lines": lines,
        "provenance": {
            "bridge": "timeline_bridge@1",
            "edit_key": edit["edit_key"],
            "timing_basis": edit.get("timing_basis"),
        },
    }
    timeline_doc = {
        "fps": fps,
        "duration": total_dur,
        "pre": 0,
        "title": None,
        "beats": beats,
        "inserts": [],
        "host": host_entry,
        "provenance": {
            "bridge": "timeline_bridge@1",
            "edit_key": edit["edit_key"],
            "source_sha256": edit.get("source_sha256"),
        },
    }
    return script_doc, timeline_doc


def extract_host_frames(roughcut, out_dir, width=1920, height=1080, host_name="host"):
    """Extract host frames at native roughcut FPS (never resampling 24fps->30fps) and update counts.json."""
    out_dir = Path(out_dir).resolve()
    clips_dir = out_dir / "assets" / "clips" / host_name
    clips_dir.mkdir(parents=True, exist_ok=True)
    for old in clips_dir.glob("*.jpg"):
        old.unlink()
    vf = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(roughcut), "-vsync", "0", "-vf", vf,
         "-q:v", "3", str(clips_dir / "%04d.jpg")],
        check=True,
    )
    count = len(list(clips_dir.glob("*.jpg")))
    counts_path = out_dir / "assets" / "clips" / "counts.json"
    counts = json.loads(counts_path.read_text(encoding="utf-8")) if counts_path.is_file() else {}
    counts[host_name] = count
    counts_path.write_text(json.dumps(counts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return count


def timeline_to_edit(timeline, media_path=None, width=1920, height=1080, mode="produce"):
    """Convert Vox/Wallstreet timeline.json into a kinetic_captions-compatible edit.json view."""
    beats = timeline.get("beats") or []
    if not beats:
        raise ValueError("timeline.json 缺少 beats，无法转为 edit.json")
    fps = timeline.get("fps", 30)
    duration = float(timeline.get("duration") or beats[-1]["end"])
    frames = max(1, int(round(duration * float(fps))))

    tokens = []
    seq = 0
    for beat in beats:
        chars = beat.get("chars") or []
        if not chars:
            seq += 1
            tokens.append({
                "id": f"w{seq:05d}",
                "text": beat["text"],
                "start": round(float(beat["start"]), 4),
                "end": round(float(beat["end"]), 4),
                "beat_id": beat["id"],
            })
            continue
        # Group Latin/numeric runs as a single word token; keep each CJK char/punctuation attached cleanly
        i = 0
        while i < len(chars):
            ch, ts = chars[i][0], float(chars[i][1])
            j = i + 1
            if re.match(r"[A-Za-z0-9]", ch):
                while j < len(chars) and re.match(r"[A-Za-z0-9.%+-]", chars[j][0]):
                    j += 1
            # Attach trailing punctuation to the token so text stays readable
            while j < len(chars) and chars[j][0] in "，。？！：；、,.?!:;…—”’）)":
                j += 1
            piece = "".join(c[0] for c in chars[i:j]).strip()
            if piece:
                next_t = float(chars[j][1]) if j < len(chars) else float(beat["end"])
                t_end = max(ts + 0.04, next_t)
                seq += 1
                tokens.append({
                    "id": f"w{seq:05d}",
                    "text": piece,
                    "start": round(ts, 4),
                    "end": round(t_end, 4),
                    "beat_id": beat["id"],
                })
            i = j

    src = str(Path(media_path).resolve()) if media_path else str((timeline.get("host") or {}).get("src") or "timeline-source")
    src_sha = prod.fingerprint(media_path) if (media_path and Path(media_path).is_file()) else hashlib.sha256(
        json.dumps(timeline, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()

    if media_path and Path(media_path).is_file():
        try:
            info = prod.probe(media_path)
            width, height = info["width"], info["height"]
        except Exception:
            pass

    edit_key = prod.digest({"bridge": "timeline-to-edit@1", "source_sha": src_sha, "fps": fps, "tokens": tokens})
    return {
        "format": prod.VERSION,
        "source": src,
        "source_sha256": src_sha,
        "transcript_key": edit_key,
        "request": {
            "mode": mode,
            "pace": "bridged-from-timeline",
            "pause_policy": "preserved-timeline",
            "must_keep": [],
        },
        "fps": fps,
        "source_frames": frames,
        "output_frames": frames,
        "media_info": {"duration": duration, "width": width, "height": height, "fps": fps, "has_audio": True},
        "time_map": [{"source_start_frame": 0, "source_end_frame": frames, "output_start_frame": 0, "output_end_frame": frames, "reason": "bridged from timeline.json"}],
        "decisions": [],
        "tokens": tokens,
        "timing_basis": "bridged-from-wallstreet-or-vox-timeline",
        "edit_key": edit_key,
    }


def main():
    parser = argparse.ArgumentParser(description="edit.json 与 Vox/Wallstreet timeline.json 双向桥接工具。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("edit-to-timeline", help="将粗剪 edit.json 转为 script.json + timeline.json")
    p1.add_argument("edit", help="post-cut edit.json 路径")
    p1.add_argument("--out-dir", required=True, help="目标 Vox 或 Wallstreet 片子目录")
    p1.add_argument("--roughcut", help="粗剪视频 roughcut.mp4 路径（写入 timeline.host.src）")
    p1.add_argument("--vertical", action="store_true", help="竖屏模式：默认每句 ≤14 字，抽帧 1080x1920")
    p1.add_argument("--max-chars", type=int, help="覆盖每句最大字数（默认横屏 18 / 竖屏 14）")
    p1.add_argument("--tail", type=float, default=0.5, help="片尾多留秒数（默认 0.5s）")
    p1.add_argument("--extract-host", action="store_true", help="按原片帧率抽帧到 assets/clips/host/ 并登记 counts.json")

    p2 = sub.add_parser("timeline-to-edit", help="将 timeline.json 转为 kinetic_captions 兼容的 edit.json")
    p2.add_argument("timeline", help="Vox/Wallstreet timeline.json 路径")
    p2.add_argument("--output", required=True, help="输出 edit.json 路径")
    p2.add_argument("--media", help="可选：对应成片/粗剪视频路径（自动探测分辨率与指纹）")
    p2.add_argument("--width", type=int, default=1920)
    p2.add_argument("--height", type=int, default=1080)

    args = parser.parse_args()
    if args.cmd == "edit-to-timeline":
        out_dir = Path(args.out_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        edit = prod.read(args.edit)
        max_chars = args.max_chars or (14 if args.vertical else 18)
        script_doc, tl_doc = edit_to_timeline(
            edit, roughcut=args.roughcut, max_chars=max_chars, tail=args.tail, project_dir=out_dir
        )
        prod.write(out_dir / "script.json", script_doc)
        prod.write(out_dir / "timeline.json", tl_doc)
        print(f"已写入 {out_dir / 'script.json'} 与 {out_dir / 'timeline.json'} ({len(tl_doc['beats'])} 句, {tl_doc['fps']}fps, {tl_doc['duration']}s)")
        if args.extract_host:
            if not args.roughcut:
                parser.error("--extract-host 需要同时提供 --roughcut")
            w, h = (1080, 1920) if args.vertical else (1920, 1080)
            n = extract_host_frames(args.roughcut, out_dir, width=w, height=h)
            print(f"已按原片帧率抽帧 {n} 张到 {out_dir / 'assets' / 'clips' / 'host'} 并更新 counts.json")
    elif args.cmd == "timeline-to-edit":
        tl = prod.read(args.timeline)
        ed = timeline_to_edit(tl, media_path=args.media, width=args.width, height=args.height)
        prod.write(args.output, ed)
        print(f"已写入 {args.output} ({len(ed['tokens'])} tokens, {ed['fps']}fps, edit_key={ed['edit_key'][:12]}...)")


if __name__ == "__main__":
    main()
