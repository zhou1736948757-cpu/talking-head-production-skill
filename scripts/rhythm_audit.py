#!/usr/bin/env python3
"""Quantitative talking-head & Vox/Wallstreet rhythm auditor (zero external deps).

Audits director rhythm plans, Wallstreet check.json reports, or post-cut edit.json + scenes.json
against the quantitative pacing rules in references/rhythm-and-pacing.md.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def _read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _infer_host_mode(shot):
    if "host_mode" in shot and shot["host_mode"] is not None:
        return str(shot["host_mode"]).strip().lower()
    scene = str(shot.get("scene", "")).strip().lower()
    host = shot.get("host")
    if scene == "host":
        if shot.get("swap"):
            return "swap"
        if shot.get("items"):
            return "wall"
        return "full"
    if scene.startswith("v-host") or scene in ("vp-words", "vp-reject", "vp-ask", "vp-verdict", "vp-voices", "vp-number"):
        return "none" if host is False else "full"
    if host in ("pip", "window"):
        return host
    if host is True:
        return "full"
    if scene.startswith("vp-") and host is not False and shot.get("avatar", True) is not False:
        return "pip"
    return "none"


def _normalize_from_check_json(data):
    """Adapt Wallstreet render.mjs --check output (out/check.json) into unified shot list."""
    shots = []
    for s in data.get("shots", []):
        scene = str(s.get("scene", ""))
        mode = _infer_host_mode(s)
        is_evidence = bool(
            s.get("is_evidence")
            or scene in ("footage", "article", "desk", "frames", "popup", "device", "montage", "line", "chain",
                         "v-clip", "v-doc", "v-stack", "v-phone", "v-bars", "v-line", "v-chain",
                         "vp-newspile", "vp-paper", "vp-bars", "vp-versus", "vp-chain", "vp-line", "vp-photo")
        )
        weight = s.get("weight")
        if not weight:
            if s.get("hero") or scene in ("vp-verdict", "statement", "v-title") or s.get("swap"):
                weight = "heavy"
            elif mode == "full" and not s.get("items"):
                weight = "light"
            else:
                weight = "medium"
        shots.append({
            "id": str(s.get("id") or f"shot-{s.get('i', len(shots)) + 1:02d}"),
            "t0": float(s["t0"]),
            "t1": float(s["t1"]),
            "says": str(s.get("says") or ""),
            "scene": scene,
            "host_mode": mode,
            "enter": str(s.get("enter") or "cut"),
            "weight": weight,
            "hero": bool(s.get("hero")),
            "zoom": s.get("zoom"),
            "is_evidence": is_evidence,
            "beats": [float(b) for b in s.get("beats", [])],
            "big_actions": int(s.get("big_actions", 1 if s.get("swap") or s.get("hero") else 0)),
            "structural_jump": bool(s.get("structural_jump", True)),
            "quiet_hold": bool(s.get("quiet_hold", False)),
        })
    return {
        "style": data.get("style", "wallstreet"),
        "duration": shots[-1]["t1"] if shots else 0.0,
        "first_speech_at": data.get("first_speech_at"),
        "fps": data.get("fps"),
        "source_fps": data.get("source_fps"),
        "shots": shots,
        "upstream_warns": data.get("warns", []),
    }


def _normalize_from_edit_scenes(edit, scenes=None):
    """Build rhythm timeline directly from post-cut edit.json and optional scenes.json."""
    fps = float(edit["fps"])
    duration = round(edit["output_frames"] / fps, 3)
    tokens = edit.get("tokens", [])
    by_id = {t["id"]: t for t in tokens}
    first_speech = float(tokens[0]["start"]) if tokens else 0.0
    source_fps = (edit.get("media_info") or {}).get("fps")

    intervals = []
    for sc in scenes or []:
        if sc.get("first") not in by_id or sc.get("last") not in by_id:
            continue
        t0 = float(by_id[sc["first"]]["start"])
        t1 = float(by_id[sc["last"]]["end"])
        frame = sc.get("frame")
        is_full_cover = (
            frame is None and bool(sc.get("media"))
        ) or (
            isinstance(frame, list) and len(frame) == 4
            and (frame[2] - frame[0]) * (frame[3] - frame[1]) >= 0.85
        )
        mode = sc.get("host_mode") or ("none" if is_full_cover else "wall")
        intervals.append({
            "id": sc.get("id", f"scene-{len(intervals)+1}"),
            "t0": t0,
            "t1": t1,
            "says": sc.get("says") or sc.get("label") or sc.get("id", ""),
            "host_mode": mode,
            "enter": sc.get("enter", "cut"),
            "weight": sc.get("weight", "heavy" if sc.get("hero") else "medium"),
            "hero": bool(sc.get("hero", False)),
            "is_evidence": True,
            "beats": [float(b) for b in sc.get("beats", [])],
            "big_actions": int(sc.get("big_actions", 1 if is_full_cover else 0)),
            "structural_jump": True,
            "quiet_hold": False,
        })

    intervals.sort(key=lambda x: (x["t0"], x["t1"]))
    shots = []
    cursor = 0.0
    for iv in intervals:
        if iv["t0"] > cursor + 0.05:
            shots.append({
                "id": f"host-{len(shots)+1:02d}",
                "t0": round(cursor, 3),
                "t1": round(iv["t0"], 3),
                "says": "真人讲述段",
                "host_mode": "full",
                "enter": "cut",
                "weight": "light",
                "hero": False,
                "is_evidence": False,
                "beats": [],
                "big_actions": 0,
                "structural_jump": True,
                "quiet_hold": False,
            })
        shots.append(iv)
        cursor = max(cursor, iv["t1"])
    if duration > cursor + 0.05:
        shots.append({
            "id": f"host-{len(shots)+1:02d}",
            "t0": round(cursor, 3),
            "t1": round(duration, 3),
            "says": "真人讲述段",
            "host_mode": "full",
            "enter": "cut",
            "weight": "light",
            "hero": False,
            "is_evidence": False,
            "beats": [],
            "big_actions": 0,
            "structural_jump": True,
            "quiet_hold": False,
        })

    return {
        "style": "talking-head",
        "duration": duration,
        "first_speech_at": first_speech,
        "fps": edit["fps"],
        "source_fps": source_fps,
        "shots": shots,
        "upstream_warns": [],
    }


def _extract_numeric_zoom(zoom):
    if isinstance(zoom, (int, float)):
        return float(zoom)
    if isinstance(zoom, list) and zoom:
        first = zoom[0]
        if isinstance(first, dict) and isinstance(first.get("s"), (int, float)):
            return float(first["s"])
    return None


def audit_plan(plan, style="auto"):
    """Run quantitative pacing checks and return structured findings."""
    resolved_style = plan.get("style", "talking-head") if style == "auto" else style
    shots = sorted(plan.get("shots", []), key=lambda s: float(s["t0"]))
    duration = float(plan.get("duration") or (shots[-1]["t1"] if shots else 0.0))
    is_short = duration <= 45.0
    max_away = 3.0 if is_short else 4.5

    errors = []
    warnings = []

    def add(severity, code, message, shot_id=None, t=None):
        entry = {"severity": severity, "code": code, "message": message}
        if shot_id is not None:
            entry["shot"] = shot_id
        if t is not None:
            entry["t"] = round(float(t), 2)
        (errors if severity == "error" else warnings).append(entry)

    if not shots:
        add("error", "EMPTY_PLAN", "镜头列表为空，无法进行节奏审计。")
        return {"ok": False, "style": resolved_style, "duration": 0.0, "metrics": {}, "errors": errors, "warnings": warnings}

    # 1. Source framerate mismatch (24fps -> 30fps stutter guard)
    fps = plan.get("fps")
    source_fps = plan.get("source_fps")
    if fps and source_fps and abs(float(fps) - float(source_fps)) > 0.25:
        add("error", "FPS_MISMATCH",
            f"工程帧率 ({fps}fps) 与真人口播原片帧率 ({source_fps}fps) 不一致，会产生重复帧卡顿；请用 --fps source 重做粗剪/渲染。")

    # 2. Opening speech delay & first-4s overload
    first_speech = plan.get("first_speech_at")
    if first_speech is not None and float(first_speech) > 0.5:
        add("warning", "LATE_OPENING",
            f"第一句在 {float(first_speech):.2f}s 才开口（超过 0.50s 基准），建议裁剪开头空等。", t=first_speech)

    first4_actions = sum(int(s.get("big_actions", 0)) for s in shots if float(s["t0"]) < 4.0)
    first4_shots = [s for s in shots if float(s["t0"]) < 4.0]
    if first4_actions >= 3 or len(first4_shots) >= 4:
        add("warning", "OPENING_OVERLOAD",
            f"开头 4 秒内堆了 {len(first4_shots)} 镜 / {first4_actions} 个大动作，容易显得卡顿杂乱；开头 4 秒建议只做一件事。", t=0.0)

    # 3. Missing says / micro-shots / duplicate non-cut transitions / hero count
    heroes = [s for s in shots if s.get("hero")]
    if duration >= 15.0:
        if len(heroes) == 0:
            add("warning", "NO_HERO_SHOT", "未标注全片唯一最重一镜 (hero: true)，容易全片用力平均、缺少高潮记忆点。")
        elif len(heroes) > 1:
            add("warning", "MULTI_HERO_SHOT",
                f"标注了 {len(heroes)} 个 hero 镜（{[s['id'] for s in heroes]}）；全片建议只留 1 个最重一镜，其余为它铺路。")

    prev_enter = None
    prev_weight = None
    prev_host_zoom = None
    prev_was_full = False
    consec_evidence = 0
    has_any_host = any(_infer_host_mode(s) != "none" for s in shots)

    for s in shots:
        sid = s.get("id", "?")
        t0, t1 = float(s["t0"]), float(s["t1"])
        dur = t1 - t0
        mode = _infer_host_mode(s)
        enter = str(s.get("enter") or "cut").lower()
        weight = str(s.get("weight") or "medium").lower()
        says = str(s.get("says") or "").strip()

        if dur <= 0:
            add("error", "INVALID_DURATION", f"镜头 {sid} 时长 <= 0 ({t0:.2f}–{t1:.2f}s)。", sid, t0)
            continue
        if not says:
            add("warning", "MISSING_SAYS", f"镜头 {sid} 缺少 says（观众多懂了什么）。", sid, t0)
        if s.get("is_evidence") and dur < 1.5 and str(s.get("scene", "")) not in ("flash", "montage"):
            add("warning", "SHORT_EVIDENCE", f"证据镜头 {sid} 仅 {dur:.2f}s（<1.5s），观众难以读清，建议合并或删去。", sid, t0)
        if enter not in ("cut", "flip") and enter == prev_enter:
            add("warning", "DUPLICATE_TRANSITION", f"镜头 {sid} 连续重复使用同一转场 '{enter}'。", sid, t0)
        if weight == "heavy" and prev_weight == "heavy":
            add("warning", "CONSECUTIVE_HEAVY", f"镜头 {sid} 与上一镜连续为重镜，缺少轻镜呼吸缓冲。", sid, t0)

        # Adjacent host zoom jump check (>= 0.15)
        z = _extract_numeric_zoom(s.get("zoom"))
        if mode in ("full", "wall") and prev_was_full and z is not None and prev_host_zoom is not None:
            if 0 < abs(z - prev_host_zoom) < 0.15:
                add("warning", "SMALL_ZOOM_JUMP",
                    f"相邻真人镜 {sid} 景别变化仅 {abs(z - prev_host_zoom):.2f}（建议 ≥0.15，否则像误切/微跳）。", sid, t0)
        prev_was_full = mode in ("full", "wall")
        if prev_was_full:
            prev_host_zoom = z

        # Consecutive evidence shots without returning to full host
        if has_any_host:
            if s.get("is_evidence") and mode not in ("full", "wall", "swap"):
                consec_evidence += 1
                if consec_evidence > 3:
                    add("warning", "EVIDENCE_STREAK",
                        f"到镜头 {sid} 已连续 {consec_evidence} 镜纯证据未回到真人全屏（建议 ≤3 镜回真人喘气）。", sid, t0)
            elif mode in ("full", "wall", "swap"):
                consec_evidence = 0

        # Shot internal beat / state change density
        beats = sorted(b for b in (s.get("beats") or []) if t0 < float(b) < t1)
        points = [t0] + beats + [t1]
        max_gap = max(b - a for a, b in zip(points, points[1:]))
        if resolved_style == "vox":
            if dur > 7.0 and not s.get("quiet_hold"):
                add("warning", "VOX_LONG_STRUCTURE",
                    f"Vox 镜头 {sid} 结构持续 {dur:.2f}s（超过 7.0s 上限，目标 4–6s 一次结构跃迁）。", sid, t0)
            if max_gap > 2.5 and not s.get("quiet_hold"):
                add("warning", "VOX_STALE_STATE",
                    f"Vox 镜头 {sid} 出现 {max_gap:.2f}s 无状态变化（硬指标 ≤2.5s；若是刻意留白重句请标 quiet_hold:true 且 ≤4s）。", sid, t0)
            if s.get("quiet_hold") and dur > 4.0:
                add("warning", "VOX_QUIET_TOO_LONG",
                    f"Vox 留白静帧 {sid} 持续 {dur:.2f}s（超过 4.0s 上限）。", sid, t0)
        else:
            limit = 8.0 if mode in ("full", "wall") else 6.5
            if max_gap > limit:
                add("warning", "LONG_STATIC_SPAN",
                    f"镜头 {sid}（{mode}）有 {max_gap:.2f}s 无新落点（上限 {limit:.1f}s）；建议加景别硬切、挂墙物件或拆镜。", sid, t0)

        prev_enter = enter
        prev_weight = weight

    # 4. Host state runs (paragraph-door rhythm: >=3s dwell, <=5 switches / 30s, away <= max_away)
    mode_runs = []
    if has_any_host:
        for s in shots:
            m = _infer_host_mode(s)
            # wall & full are both "in room"; only structural window/swap/none changes count as mode switch
            group = "room" if m in ("full", "wall") else m
            if mode_runs and mode_runs[-1]["group"] == group:
                mode_runs[-1]["t1"] = float(s["t1"])
                mode_runs[-1]["shots"].append(s.get("id", "?"))
            else:
                mode_runs.append({"group": group, "t0": float(s["t0"]), "t1": float(s["t1"]), "shots": [s.get("id", "?")]})

        switches = max(0, len(mode_runs) - 1)
        switches_per_30s = (switches / duration * 30.0) if duration > 0 else 0.0
        if duration >= 15.0 and switches_per_30s > 5.0:
            add("warning", "TOO_MANY_MODE_SWITCHES",
                f"形态切换过勤：全片 {duration:.1f}s 切换 {switches} 次（{switches_per_30s:.1f} 次/30s，上限 ≤5 次/30s）；请只在段落门上换样子。")

        for idx, run in enumerate(mode_runs):
            rdur = run["t1"] - run["t0"]
            if run["group"] == "none":
                if rdur > max_away:
                    add("warning", "HOST_AWAY_TOO_LONG",
                        f"{run['t0']:.1f}–{run['t1']:.1f}s 完全离开真人 {rdur:.2f}s（超过 {max_away:.1f}s 上限），建议加固定圆窗或提早回真人。",
                        run["shots"][0], run["t0"])
            else:
                # Ignore tiny trailing/single-run piece
                if len(mode_runs) > 1 and rdur < 3.0 and idx < len(mode_runs) - 1:
                    add("warning", "SHORT_HOST_MODE",
                        f"{run['t0']:.1f}–{run['t1']:.1f}s 真人处于 '{run['group']}' 仅 {rdur:.2f}s（<3.0s），窗口来回挪动会显焦躁，请并入相邻段。",
                        run["shots"][0], run["t0"])

    # 5. Host presence ratio
    host_time = sum(float(s["t1"]) - float(s["t0"]) for s in shots if _infer_host_mode(s) != "none")
    host_ratio = (host_time / duration) if duration > 0 else 0.0
    if has_any_host and duration >= 20.0 and host_ratio < 0.30:
        add("warning", "LOW_HOST_RATIO", f"真人在画时间占比仅 {host_ratio:.0%}（短片建议 ≥30%，中长片建议 60–75%）。")

    shot_durs = sorted(float(s["t1"]) - float(s["t0"]) for s in shots if float(s["t1"]) > float(s["t0"]))
    p75 = shot_durs[min(len(shot_durs) - 1, int(math.ceil(0.75 * len(shot_durs))) - 1)] if shot_durs else 0.0

    metrics = {
        "shot_count": len(shots),
        "duration_s": round(duration, 2),
        "p75_shot_s": round(p75, 2),
        "host_ratio": round(host_ratio, 3) if has_any_host else None,
        "host_mode_runs": len(mode_runs),
        "mode_switches_per_30s": round((max(0, len(mode_runs) - 1) / duration * 30.0), 2) if has_any_host and duration > 0 else 0.0,
        "hero_count": len(heroes),
    }
    return {
        "ok": len(errors) == 0,
        "style": resolved_style,
        "duration": round(duration, 2),
        "metrics": metrics,
        "errors": errors,
        "warnings": warnings,
        "upstream_warns": plan.get("upstream_warns", []),
    }


def _print_report(report):
    m = report["metrics"]
    print(f"=== 口播节奏审计 [{report['style']}] | 时长 {report['duration']}s | {m.get('shot_count', 0)} 镜 | P75={m.get('p75_shot_s', 0)}s ===")
    if m.get("host_ratio") is not None:
        print(f"    真人在画占比: {m['host_ratio']:.0%} | 形态段数: {m['host_mode_runs']} | 换形态频率: {m['mode_switches_per_30s']}/30s | hero数: {m['hero_count']}")
    if report["errors"]:
        print(f"\n[必须修复 - {len(report['errors'])} 条]")
        for e in report["errors"]:
            loc = f" ({e.get('shot', '')}@{e['t']}s)" if "t" in e else ""
            print(f"  ✗ [{e['code']}]{loc} {e['message']}")
    if report["warnings"]:
        print(f"\n[节奏提醒 - {len(report['warnings'])} 条]")
        for w in report["warnings"]:
            loc = f" ({w.get('shot', '')}@{w['t']}s)" if "t" in w else ""
            print(f"  ! [{w['code']}]{loc} {w['message']}")
    if not report["errors"] and not report["warnings"]:
        print("\n✓ 量化节奏红线全部通过（请再结合联系表与实际听审把关）。")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="量化审计口播导演表 / check.json / edit+scenes 的剪辑节奏。")
    parser.add_argument("plan", nargs="?", help="rhythm-plan.json 或 Wallstreet out/check.json 路径")
    parser.add_argument("--edit", help="post-cut edit.json 路径（与 --scenes 搭配）")
    parser.add_argument("--scenes", help="scenes.json 路径（可选）")
    parser.add_argument("--style", choices=["auto", "talking-head", "wallstreet", "vox"], default="auto")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出完整报告")
    parser.add_argument("--strict", action="store_true", help="有 warning 也返回非零退出码")
    args = parser.parse_args()

    if args.edit:
        edit = _read_json(args.edit)
        scenes = _read_json(args.scenes) if args.scenes else []
        data = _normalize_from_edit_scenes(edit, scenes)
    elif args.plan:
        raw = _read_json(args.plan)
        if "warns" in raw and "shots" in raw and raw["shots"] and "i" in raw["shots"][0]:
            data = _normalize_from_check_json(raw)
        else:
            data = raw
    else:
        parser.error("请提供 plan JSON，或使用 --edit edit.json [--scenes scenes.json]")

    report = audit_plan(data, style=args.style)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        _print_report(report)

    if report["errors"] or (args.strict and report["warnings"]):
        sys.exit(2)


if __name__ == "__main__":
    main()
