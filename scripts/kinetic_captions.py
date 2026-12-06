#!/usr/bin/env python3
"""Deterministic kinetic subtitle planner & renderer for write-edit-talking-head.

Bridges reviewed post-cut token timestamps from production.py to an offline
Chromium/Playwright RGBA renderer supporting split-crack, vox-paper-rip,
glitch-slice, impact-slam, karaoke-pop, and clean-base presets.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import production as prod

PRESETS = {
    "clean-base": {
        "label": "克制基础字幕",
        "use_when": "常规讲述段、信息铺垫；稳定清晰不抢真人画面",
        "sfx_hint": "无音效",
    },
    "split-crack": {
        "label": "文字裂开 / 锯齿劈裂（支持裂缝显影 reveal_text）",
        "use_when": "核心反转、打破常识、情绪爆点或“表象裂开露出真相”的金句",
        "sfx_hint": "极短裂响/撕裂脆声（<=0.35s，提前1–2帧）",
    },
    "vox-paper-rip": {
        "label": "Vox 纸媒撕纸拍屏 + 荧光笔划过",
        "use_when": "搭配 gbro-collage-broll 纸拼贴或引用观点/定义/数据出处",
        "sfx_hint": "实体拍纸声 / 荧光笔刷纸声",
    },
    "glitch-slice": {
        "label": "故障切片 + RGB 色散撕裂",
        "use_when": "痛点警示、反常识冲突、科技/AI 议题转折句",
        "sfx_hint": "极短电子静电切声（<=0.25s，-14至-18 dB）",
    },
    "impact-slam": {
        "label": "重磅砸屏 + 冲击波纹",
        "use_when": "巨额数字、百分比、强结论短句（建议 <=8 字，可配 reveal_text 副行）",
        "sfx_hint": "干脆低频闷击 / 盖章声",
    },
    "karaoke-pop": {
        "label": "逐词弹性跳动高亮",
        "use_when": "快节奏钩子开场或短平快金句收尾（基于真实词级时间戳）",
        "sfx_hint": "默认不逐词配音；仅句首/爆点词可选单次轻击",
    },
}

BROWSER_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


def detect_browser(explicit=None):
    candidates = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("KOUBO_BROWSER"):
        candidates.append(os.environ["KOUBO_BROWSER"])
    for cmd in ("msedge", "chrome", "google-chrome", "chromium"):
        found = shutil.which(cmd)
        if found:
            candidates.append(found)
    candidates.extend(BROWSER_CANDIDATES)
    for c in candidates:
        p = Path(c)
        if p.is_file():
            return str(p.resolve())
    raise FileNotFoundError(
        "未找到本地 Chrome / Edge 浏览器。请通过 --browser 指定绝对路径，或设置环境变量 KOUBO_BROWSER。"
    )


def detect_driver(package_root=None):
    """Locate an installed playwright-core, playwright, or puppeteer-core module."""
    roots = []
    if package_root:
        roots.append(Path(package_root))
    if os.environ.get("KOUBO_PLAYWRIGHT_DIR"):
        roots.append(Path(os.environ["KOUBO_PLAYWRIGHT_DIR"]))
    cwd = Path.cwd()
    skill_root = Path(__file__).resolve().parent.parent
    roots.extend([
        cwd / "node_modules",
        skill_root / "node_modules",
    ])
    for cfg in (skill_root / "engines" / "wallstreet" / "scripts" / "local.json", skill_root / "local.json"):
        if cfg.is_file():
            try:
                pw = json.loads(cfg.read_text(encoding="utf-8")).get("playwright_from")
                if pw:
                    p = Path(pw)
                    roots.append(p.parent if p.is_file() else p)
            except Exception:
                pass
    node_path = os.environ.get("NODE_PATH", "")
    for seg in node_path.split(os.pathsep):
        if seg.strip():
            roots.append(Path(seg.strip()))

    # Direct module check order: playwright-core -> playwright -> puppeteer-core
    pkg_specs = [
        ("playwright-core", "playwright"),
        ("playwright", "playwright"),
        ("puppeteer-core", "puppeteer"),
    ]
    for root in roots:
        for base in (root, root / "node_modules"):
            if not base.is_dir():
                continue
            for pkg_name, kind in pkg_specs:
                pkg_dir = base / pkg_name
                if (pkg_dir / "package.json").is_file():
                    return str(pkg_dir.resolve()), kind
    raise FileNotFoundError(
        "未找到 playwright-core / playwright / puppeteer-core。请通过 --package-root 指定含 node_modules 的目录（例如本机已有项目目录），或在当前工程运行 `npm install --no-save playwright-core`。"
    )


def build_base_cues(tokens, max_chars=12, max_seconds=5.5, default_preset="clean-base"):
    if not tokens:
        raise ValueError("edit.json 缺少剪后 tokens，无法构建字幕时间轴")
    boundaries = prod.chinese_cues(tokens, max_chars=max_chars, max_seconds=max_seconds)
    cues = []
    bucket = []
    for i, tok in enumerate(tokens):
        bucket.append(tok)
        if tok["id"] in boundaries or i == len(tokens) - 1:
            cues.append({
                "id": f"cue-{len(cues) + 1:03d}",
                "first": bucket[0]["id"],
                "last": bucket[-1]["id"],
                "start": round(bucket[0]["start"], 4),
                "end": round(bucket[-1]["end"], 4),
                "text": "".join(w["text"] for w in bucket),
                "preset": default_preset,
                "words": [
                    {"id": w["id"], "text": w["text"], "start": round(w["start"], 4), "end": round(w["end"], 4)}
                    for w in bucket
                ],
            })
            bucket = []
    return cues


def apply_plan(cues, tokens, plan):
    """Apply semantic token-range or cue-index style overrides cleanly without fake timestamps."""
    if not plan:
        return cues
    tok_index = {t["id"]: i for i, t in enumerate(tokens)}
    overrides = plan.get("overrides", []) if isinstance(plan, dict) else list(plan)

    # First handle cue_index overrides in place
    for ov in overrides:
        preset = ov.get("preset")
        if preset and preset not in PRESETS:
            raise ValueError(f"未知动态字幕预设：{preset}（可选：{', '.join(PRESETS)}）")
        if "source_start" in ov or "source_end" in ov:
            raise ValueError("禁止直接传原片秒数；请使用剪后 edit.json 的 token ID（first/last）或 cue_index")
        if "cue_index" in ov:
            idx = int(ov["cue_index"])
            if idx < 0 or idx >= len(cues):
                raise ValueError(f"cue_index 越界：{idx}（共 {len(cues)} 句）")
            for k in ("preset", "text", "reveal_text", "color", "accent", "glow", "stroke", "y", "scale", "emphasis"):
                if k in ov:
                    cues[idx][k] = ov[k]

    # Next handle token-range overrides (split/replace overlapping baseline cues cleanly)
    token_overrides = [ov for ov in overrides if "first" in ov and "last" in ov]
    if not token_overrides:
        return cues

    # Map each token index to an override spec if covered
    covered = {}
    resolved = []
    for oi, ov in enumerate(token_overrides):
        if ov["first"] not in tok_index or ov["last"] not in tok_index:
            raise ValueError(f"覆盖项 token 不存在于当前 edit：{ov['first']}..{ov['last']}")
        a, b = tok_index[ov["first"]], tok_index[ov["last"]]
        if a > b:
            raise ValueError(f"覆盖项起止倒置：{ov['first']} > {ov['last']}")
        for ti in range(a, b + 1):
            if ti in covered:
                raise ValueError(f"同一剪后 token 被多个动态字幕覆盖项重叠占用：{tokens[ti]['id']}")
            covered[ti] = oi
        resolved.append((a, b, ov))

    # Rebuild timeline preserving uncovered tokens in their original cues
    rebuilt = []
    emitted_ov = set()
    for cue in cues:
        chunk = []
        for w in cue["words"]:
            ti = tok_index[w["id"]]
            if ti in covered:
                if chunk:
                    rebuilt.append(_cue_from_words(chunk, cue))
                    chunk = []
                oi = covered[ti]
                if oi not in emitted_ov:
                    emitted_ov.add(oi)
                    a, b, ov = resolved[oi]
                    slice_toks = tokens[a:b + 1]
                    entry = {
                        "id": ov.get("id") or f"fx-{oi + 1:02d}",
                        "first": slice_toks[0]["id"],
                        "last": slice_toks[-1]["id"],
                        "start": round(slice_toks[0]["start"], 4),
                        "end": round(slice_toks[-1]["end"], 4),
                        "text": ov.get("text") or "".join(x["text"] for x in slice_toks),
                        "preset": ov.get("preset", "split-crack"),
                        "words": [
                            {"id": x["id"], "text": x["text"], "start": round(x["start"], 4), "end": round(x["end"], 4)}
                            for x in slice_toks
                        ],
                    }
                    for k in ("reveal_text", "color", "accent", "glow", "stroke", "y", "scale", "emphasis"):
                        if k in ov:
                            entry[k] = ov[k]
                    rebuilt.append(entry)
            else:
                chunk.append(w)
        if chunk:
            rebuilt.append(_cue_from_words(chunk, cue))
    rebuilt.sort(key=lambda c: c["start"])
    return rebuilt


def _cue_from_words(words, template):
    out = dict(template)
    out["first"] = words[0]["id"]
    out["last"] = words[-1]["id"]
    out["start"] = round(words[0]["start"], 4)
    out["end"] = round(words[-1]["end"], 4)
    out["text"] = "".join(w["text"] for w in words)
    out["words"] = words
    return out


def prepare_spec(edit_path, output_path, plan_path=None, default_preset="clean-base",
                 font=None, sub_font=None, max_chars=12, allow_plan=False):
    if default_preset not in PRESETS:
        raise ValueError(f"未知默认预设：{default_preset}")
    edit = prod.read(edit_path)
    mode = edit.get("request", {}).get("mode")
    if mode != "produce" and not allow_plan:
        raise ValueError("只分析/剪辑方案模式不准备渲染字幕；确认 produce 后再运行，或用 --allow-plan 仅预览 spec")
    plan = prod.read(plan_path) if plan_path else None
    if isinstance(plan, dict) and plan.get("default_preset"):
        default_preset = plan["default_preset"]
        if default_preset not in PRESETS:
            raise ValueError(f"plan 中的 default_preset 未知：{default_preset}")
    cues = build_base_cues(edit["tokens"], max_chars=max_chars, default_preset=default_preset)
    cues = apply_plan(cues, edit["tokens"], plan)

    font_path = str(Path(font).resolve()) if font else None
    if font_path and not Path(font_path).is_file():
        raise FileNotFoundError(f"主字体不存在：{font_path}")
    sub_font_path = str(Path(sub_font).resolve()) if sub_font else None
    if sub_font_path and not Path(sub_font_path).is_file():
        raise FileNotFoundError(f"副字体不存在：{sub_font_path}")

    media = edit["media_info"]
    fps = int(edit.get("fps", 30))
    duration = round(edit["output_frames"] / fps, 4)
    spec = {
        "format": "koubo-kinetic-caption-spec@1",
        "edit_key": edit["edit_key"],
        "mode": mode,
        "width": int(media["width"]),
        "height": int(media["height"]),
        "fps": fps,
        "duration": duration,
        "default_preset": default_preset,
        "font": font_path,
        "sub_font": sub_font_path,
        "cues": cues,
    }
    prod.write(output_path, spec)
    return spec


def render_spec(spec_path, output_path, edit_path=None, composite=None, browser=None,
                package_root=None, stills_dir=None, still_times=None):
    spec = prod.read(spec_path)
    if spec.get("mode") and spec["mode"] != "produce":
        raise ValueError("当前 spec 来自非 produce 模式，拒绝执行渲染")
    if edit_path:
        edit = prod.read(edit_path)
        if edit.get("edit_key") != spec.get("edit_key"):
            raise ValueError("edit.json 与字幕 spec 的 edit_key 不一致；粗剪或台词已变更，请先重新 prepare")
    if composite:
        comp = Path(composite).resolve()
        if not comp.is_file():
            raise FileNotFoundError(f"待叠合视频不存在：{comp}")
        receipt = Path(str(comp) + ".provenance.json")
        if receipt.is_file() and spec.get("edit_key"):
            rec = prod.read(receipt)
            if rec.get("edit_key") != spec["edit_key"]:
                raise ValueError("待叠合的粗剪视频与字幕 spec 的 edit_key 不一致；请重新粗剪或重新 prepare")

    browser_exe = detect_browser(browser)
    driver_mod, driver_kind = detect_driver(package_root)
    renderer = Path(__file__).resolve().parent / "kinetic_caption_render.mjs"
    cmd = [
        "node", str(renderer),
        "--spec", str(Path(spec_path).resolve()),
        "--out", str(Path(output_path).resolve()),
        "--browser", browser_exe,
        "--driver-module", driver_mod,
        "--driver-kind", driver_kind,
    ]
    if composite:
        cmd += ["--composite", str(Path(composite).resolve())]
    if stills_dir:
        cmd += ["--stills-dir", str(Path(stills_dir).resolve())]
    if still_times:
        cmd += ["--still-times", str(still_times)]

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"动态字幕渲染失败：\n{proc.stderr or proc.stdout}")
    return json.loads(proc.stdout.strip().splitlines()[-1])


def main():
    parser = argparse.ArgumentParser(description="口播炫酷动态字幕规划与离线透明渲染")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("presets", help="列出全部内置动态字幕预设")

    p_prep = sub.add_parser("prepare", help="基于剪后 edit.json 生成确定性动态字幕 spec")
    p_prep.add_argument("edit", help="production.py 生成的 edit.json")
    p_prep.add_argument("--plan", help="可选动态特效覆盖方案 JSON")
    p_prep.add_argument("--default-preset", default="clean-base", choices=sorted(PRESETS))
    p_prep.add_argument("--font", help="主中文字体文件路径（.ttf/.otf/.woff2）")
    p_prep.add_argument("--sub-font", help="可选副字体文件路径（如宋体用于 vox-paper-rip）")
    p_prep.add_argument("--max-chars", type=int, default=12)
    p_prep.add_argument("--allow-plan", action="store_true", help="允许对非 produce 模式的 edit 预览 spec")
    p_prep.add_argument("--output", required=True, help="输出 caption-spec.json 路径")

    p_ren = sub.add_parser("render", help="离线渲染透明动态字幕轨（.mov/.webm）或直接叠合 MP4")
    p_ren.add_argument("spec", help="prepare 生成的 caption-spec.json")
    p_ren.add_argument("--output", required=True, help="输出路径（.mov 透明 ProRes 4444 / .webm 透明 VP9 / .mp4 成片或预览）")
    p_ren.add_argument("--edit", help="可选：核验 edit_key 一致性")
    p_ren.add_argument("--composite", help="可选：直接叠合到此口播粗剪视频（保留原声 -c:a copy）")
    p_ren.add_argument("--browser", help="Chrome / Edge 可执行文件绝对路径（留空自动探测）")
    p_ren.add_argument("--package-root", help="含 playwright-core 或 puppeteer-core 的 node_modules 目录")
    p_ren.add_argument("--stills-dir", help="可选：同时导出指定时刻的高清透明检查帧目录")
    p_ren.add_argument("--still-times", help="逗号分隔的检查帧秒数，如 0.4,1.2,2.5")

    args = parser.parse_args()
    if args.cmd == "presets":
        print(json.dumps(PRESETS, ensure_ascii=False, indent=2))
    elif args.cmd == "prepare":
        res = prepare_spec(
            args.edit, args.output, plan_path=args.plan, default_preset=args.default_preset,
            font=args.font, sub_font=args.sub_font, max_chars=args.max_chars, allow_plan=args.allow_plan
        )
        print(json.dumps({"output": str(Path(args.output).resolve()), "cues": len(res["cues"]), "edit_key": res["edit_key"]}, ensure_ascii=False, indent=2))
    elif args.cmd == "render":
        res = render_spec(
            args.spec, args.output, edit_path=args.edit, composite=args.composite,
            browser=args.browser, package_root=args.package_root,
            stills_dir=args.stills_dir, still_times=args.still_times
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
