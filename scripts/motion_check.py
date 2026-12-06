# -*- coding: utf-8 -*-
"""镜头运动与死屏自检（移植并升级自 wallstreet-explainer）：
用 Farneback 光流实测画面是否呆滞、死屏超过 2 秒的段落、镜头运动占比与视差层次。

用法：
  python motion_check.py 片子.mp4 [另一版.mp4 ...] [--mode broll|vox|talking-head] [--top 0.8] [--from 0 --to 999] [--json]

相比原版升级：
- 用 ffprobe 自动读取真实视频帧率（不再写死 30fps，准确支持 24/25/30/60fps 口播）；
- 支持 --mode broll（默认，对标华尔街参考片 B-roll）、--mode vox（对标编辑部 12/30 混帧纸媒）、--mode talking-head（含真人口播全景）；
- 支持 --json 机器可读输出。
"""
import argparse
import json
import subprocess
import sys
import numpy as np
import cv2

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REF_MODES = {
    "broll": {
        "still": (0.149, 0.287, "画面完全不动的时间"),
        "hold2": (0.64, 1.0, "定住超过 2 秒（次/分）"),
        "cam": (0.213, 0.271, "镜头在动的时间"),
        "layer": (0.09, 0.123, "有前后层的镜头运动"),
        "nonuni": (0.52, 0.62, "镜头动时各处动得不一样"),
        "pushpull": (1.3, 2.9, "往里推 : 往外拉"),
        "zoom": (2.8, 3.6, "慢漂速度（缩放 %/秒）"),
        "p75": (2.37, 3.03, "一镜时长 75 分位（秒）"),
        "cutmin": (25.6, 32.3, "每分钟切点"),
    },
    "vox": {
        "still": (0.15, 0.45, "画面完全不动的时间（允许阅读停顿）"),
        "hold2": (0.0, 2.0, "定住超过 2 秒（次/分，目标≤2.5s变化）"),
        "cam": (0.12, 0.35, "翻拍台镜头在动的时间"),
        "layer": (0.0, 0.20, "局部动效/拍桌独立运动"),
        "nonuni": (0.25, 0.85, "手作与镜头运动差异度"),
        "pushpull": (1.0, 4.0, "往里推 : 往外拉"),
        "zoom": (0.0, 5.0, "镜头推拉速度（%/秒）"),
        "p75": (2.5, 6.0, "结构段时长 75 分位（秒）"),
        "cutmin": (8.0, 22.0, "每分钟结构切点"),
    },
    "talking-head": {
        "still": (0.10, 0.35, "画面完全不动的时间"),
        "hold2": (0.0, 1.5, "死屏超过 2 秒（次/分）"),
        "cam": (0.05, 0.30, "镜头运动/裁切占比"),
        "layer": (0.03, 0.25, "人物与图层相对运动"),
        "nonuni": (0.35, 0.85, "画面局部运动占比"),
        "pushpull": (1.0, 3.5, "往里推 : 往外拉"),
        "zoom": (0.0, 4.0, "缩放速度（%/秒）"),
        "p75": (2.4, 6.5, "单镜时长 75 分位（秒）"),
        "cutmin": (10.0, 32.0, "每分钟视觉切点"),
    },
}


def probe_fps(src):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=avg_frame_rate,r_frame_rate", "-of", "json", src],
            text=True,
        )
        stream = json.loads(out)["streams"][0]
        for key in ("avg_frame_rate", "r_frame_rate"):
            val = stream.get(key, "")
            if "/" in val:
                a, b = val.split("/", 1)
                if float(b) > 0 and float(a) > 0:
                    return float(a) / float(b)
    except Exception:
        pass
    return 30.0


def measure(src, top=0.8, t0=0.0, t1=1e9):
    fps = probe_fps(src)
    W, H = 320, 180
    h = int(H * top)
    cmd = ["ffmpeg", "-v", "error", "-ss", str(t0), "-i", src]
    if t1 < 1e8:
        cmd += ["-t", str(max(0.1, t1 - t0))]
    cmd += ["-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    ys, xs = np.mgrid[6:h - 6:8, 6:W - 6:8]
    X = (xs - W / 2).ravel().astype(np.float32)
    Y = (ys - h / 2).ravel().astype(np.float32)
    A = np.zeros((2 * len(X), 4), np.float32)
    A[0::2, 0] = X
    A[0::2, 1] = -Y
    A[0::2, 2] = 1
    A[1::2, 0] = Y
    A[1::2, 1] = X
    A[1::2, 3] = 1
    rows = []
    prev = None
    while True:
        b = p.stdout.read(W * H)
        if len(b) < W * H:
            break
        g = np.frombuffer(b, np.uint8).reshape(H, W)[:h]
        if prev is not None:
            diff = float(np.abs(g.astype(np.int16) - prev).mean())
            fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            u = fl[ys, xs, 0].ravel()
            v = fl[ys, xs, 1].ravel()
            tex = np.hypot(cv2.Sobel(prev, cv2.CV_32F, 1, 0), cv2.Sobel(prev, cv2.CV_32F, 0, 1))[ys, xs].ravel() > 20
            mag = float(np.hypot(u, v)[tex].mean()) if tex.sum() > 20 else 0.0
            if tex.sum() > 30:
                idx = np.where(tex)[0]
                Ai = A.reshape(-1, 2, 4)[idx].reshape(-1, 4)
                bi = np.stack([u[idx], v[idx]], 1).ravel()
                Af, bf = Ai, bi
                for _ in range(3):
                    sol, *_ = np.linalg.lstsq(Ai, bi, rcond=None)
                    rn = np.hypot(*(Ai @ sol - bi).reshape(-1, 2).T)
                    keep = rn < max(0.3, np.percentile(rn, 70) * 2)
                    if keep.all():
                        break
                    Ai = Ai.reshape(-1, 2, 4)[keep].reshape(-1, 4)
                    bi = bi.reshape(-1, 2)[keep].ravel()
                rn = np.hypot(*(Af @ sol - bf).reshape(-1, 2).T)
                res = float(rn.mean())
                fit = float((rn < 0.5).mean())
                z, _, tx, ty = sol
            else:
                z = tx = ty = res = 0.0
                fit = 1.0
            rows.append((diff, z, np.hypot(tx, ty) * 6, mag, res, fit))
        prev = g.copy()
    p.wait()
    if not rows:
        raise ValueError(f"无法从 {src} 读取视频帧")
    r = np.array(rows)
    n = len(r)
    diff, zoom, tr, mag, res, fit = r.T
    cut = np.zeros(n, bool)
    last = -9
    for i in range(n):
        nb = np.median(np.r_[diff[max(0, i - 6):i], diff[i + 1:i + 7]])
        if diff[i] > 6 and diff[i] > 3 * nb + 2 and fit[i] < 0.7 and i - last > 4:
            cut[i] = True
            last = i
    cam = (fit > 0.5) & ~cut & ((np.abs(zoom) > 0.0007) | (tr > 1.2))
    still = (mag < 0.04) & ~cut

    def runs_with_pos(m):
        out_runs = []
        s = None
        for i, x in enumerate(np.r_[m, False]):
            if x and s is None:
                s = i
            if not x and s is not None:
                out_runs.append((s / fps + t0, (i - s) / fps))
                s = None
        return out_runs

    b = np.r_[0, np.where(cut)[0], n]
    seg = np.diff(b) / fps
    seg = seg[seg > 0.1]
    hold_runs = runs_with_pos(still)
    holds = np.array([d for _, d in hold_runs]) if hold_runs else np.array([])
    mins = max(1e-6, n / fps / 60.0)
    zin = int(((zoom > 0.0007) & cam).sum())
    zout = int(((zoom < -0.0007) & cam).sum())
    long_holds = [{"at": round(float(pos), 2), "dur": round(float(d), 2)} for pos, d in hold_runs if d > 2.0]
    return {
        "fps": round(fps, 3),
        "duration_s": round(n / fps, 2),
        "still": float(still.mean()),
        "hold2": float((holds > 2.0).sum() / mins),
        "cam": float(cam.mean()),
        "layer": float((cam & (res > 0.25)).mean()),
        "nonuni": float(np.median(res[cam] / np.maximum(mag[cam], 1e-3))) if cam.any() else 0.0,
        "pushpull": float(zin / max(1, zout)),
        "zoom": float(np.median(np.abs(zoom[cam]))) * fps * 100.0 if cam.any() else 0.0,
        "p75": float(np.percentile(seg, 75)) if len(seg) else 0.0,
        "cutmin": float(cut.sum() / mins),
        "_holds": long_holds,
    }


def main():
    parser = argparse.ArgumentParser(description="镜头运动与死屏光流自检（自动识别真实 fps）。")
    parser.add_argument("videos", nargs="+", help="要检测的一个或多个视频路径")
    parser.add_argument("--mode", choices=list(REF_MODES.keys()), default="broll")
    parser.add_argument("--top", type=float, default=0.8, help="仅分析画面上方比例（默认 0.8 避开字幕）")
    parser.add_argument("--from", dest="t0", type=float, default=0.0)
    parser.add_argument("--to", dest="t1", type=float, default=1e9)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    ref = REF_MODES[args.mode]
    res = {v: measure(v, top=args.top, t0=args.t0, t1=args.t1) for v in args.videos}
    if args.json:
        print(json.dumps({"mode": args.mode, "results": res}, ensure_ascii=False, indent=2))
        return

    print(f"[mode={args.mode}]")
    print("指标".ljust(26), "参考区间".rjust(14), *[(v[-24:]).rjust(26) for v in args.videos])
    print("探测帧率 / 时长".ljust(24), "".rjust(14), *[f"{res[v]['fps']}fps / {res[v]['duration_s']}s".rjust(26) for v in args.videos])
    for k, (lo, hi, name) in ref.items():
        cells = []
        for v in args.videos:
            x = res[v][k]
            bad = (k in ("still", "hold2", "p75") and x > hi * 1.15) or (k in ("cam", "layer", "nonuni", "pushpull") and lo > 0 and x < lo * 0.85)
            cells.append((f"{x:.3f}" + (" ✗" if bad else "  ")).rjust(26))
        print(name.ljust(22), f"{lo:g}–{hi:g}".rjust(14), *cells)
    for v in args.videos:
        if res[v]["_holds"]:
            spans = ", ".join(f"@{h['at']}s({h['dur']}s)" for h in res[v]["_holds"])
            print(f"{v[-30:]} 定住超过 2 秒的段: {spans}")


if __name__ == "__main__":
    main()
