#!/usr/bin/env python3
"""Environment & capability doctor for write-edit-talking-head (including Vox & Wallstreet engines)."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SKILL_ROOT = Path(__file__).resolve().parent.parent


def _cmd_ver(cmd, args=("--version",)):
    exe = shutil.which(cmd)
    if not exe:
        return None, None
    try:
        out = subprocess.check_output([exe, *args], stderr=subprocess.STDOUT, text=True, errors="replace").splitlines()
        return exe, (out[0].strip() if out else "ok")
    except Exception:
        return exe, "found"


def _py_mod(name):
    return importlib.util.find_spec(name) is not None


def _load_local():
    for p in (SKILL_ROOT / "engines" / "wallstreet" / "scripts" / "local.json", SKILL_ROOT / "local.json"):
        if p.is_file():
            try:
                return json.loads(p.read_text(encoding="utf-8")), str(p)
            except Exception:
                pass
    return {}, None


def inspect():
    local, local_path = _load_local()
    ff, ff_ver = _cmd_ver("ffmpeg", ("-version",))
    fp, _ = _cmd_ver("ffprobe", ("-version",))
    nd, nd_ver = _cmd_ver("node", ("-v",))
    yt, _ = _cmd_ver("yt-dlp", ("--version",))

    browser = None
    for cand in (
        os.environ.get("KOUBO_BROWSER"),
        shutil.which("msedge"),
        shutil.which("chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ):
        if cand and Path(cand).is_file():
            browser = cand
            break

    pw_from = local.get("playwright_from")
    pw_ok = False
    if pw_from:
        base = Path(pw_from).parent if Path(pw_from).is_file() else Path(pw_from)
        pw_ok = (base / "node_modules" / "playwright" / "package.json").is_file() or (base / "node_modules" / "playwright-core" / "package.json").is_file()

    ws_fonts = local.get("fonts_dir")
    vox_fonts = local.get("vox_fonts_dir")
    ws_fonts_ok = bool(ws_fonts and Path(ws_fonts).is_dir() and any(Path(ws_fonts).glob("*.ttf")))
    vox_fonts_ok = bool(vox_fonts and Path(vox_fonts).is_dir() and any(Path(vox_fonts).glob("*.ttf")))

    home_skills = Path.home() / ".gemini" / "config" / "skills"
    agents_skills = Path.home() / ".agents" / "skills"
    def has_skill(name):
        return (home_skills / name / "SKILL.md").is_file() or (agents_skills / name / "SKILL.md").is_file()

    py_pkgs = {m: _py_mod(m) for m in ("numpy", "cv2", "PIL", "faster_whisper", "edge_tts", "rembg", "onnxruntime")}
    report = {
        "skill_root": str(SKILL_ROOT),
        "local_config": local_path,
        "core_tools": {"ffmpeg": ff_ver, "ffprobe": bool(fp), "node": nd_ver, "browser": browser, "playwright": pw_ok},
        "fonts": {"wallstreet_fonts": ws_fonts if ws_fonts_ok else None, "vox_fonts": vox_fonts if vox_fonts_ok else None},
        "python_packages": py_pkgs,
        "optional_tools": {"yt_dlp": bool(yt)},
        "companion_skills": {s: has_skill(s) for s in ("gbro-collage-broll", "sfx-sources", "procedural-audio", "audio-mixing", "reelcue", "hypit")},
        "ready_tracks": {
            "roughcut_and_rhythm_audit": bool(ff and fp),
            "motion_check_optical_flow": bool(ff and py_pkgs["cv2"] and py_pkgs["numpy"]),
            "vox_editorial_mg_engine": bool(nd and pw_ok and browser and py_pkgs["PIL"] and py_pkgs["numpy"]),
            "wallstreet_host_and_vpro_engine": bool(nd and pw_ok and browser and ff),
            "kinetic_captions": bool(nd and pw_ok and browser and ff),
            "local_offline_asr": bool(py_pkgs["faster_whisper"]),
            "host_frame_matting": bool(py_pkgs["rembg"] or py_pkgs["onnxruntime"]),
        },
    }
    return report


def main():
    report = inspect()
    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    print("=== write-edit-talking-head 环境与轨道就绪检查 ===")
    print(f"Skill 根目录: {report['skill_root']}")
    print(f"本机配置:     {report['local_config'] or '未配置 local.json'}")
    print("\n[核心工具]")
    for k, v in report["core_tools"].items():
        print(f"  {'✓' if v else '✗'} {k}: {v or '缺失'}")
    print("\n[字体目录]")
    for k, v in report["fonts"].items():
        print(f"  {'✓' if v else '!'} {k}: {v or '未配置'}")
    print("\n[轨道就绪状态]")
    for k, v in report["ready_tracks"].items():
        print(f"  {'✓' if v else '!'} {k}")
    print("\n[协同 Skill]")
    for k, v in report["companion_skills"].items():
        print(f"  {'✓' if v else '-'} {k}")


if __name__ == "__main__":
    main()
