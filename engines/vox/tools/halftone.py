#!/usr/bin/env python3
"""Editorial 45-degree halftone screen generator for photographs (Vox Spec §1.4.3).

Converts a photo into a transparent PNG printed in charcoal ink (#1F1D1A) halftone dots,
with optional 15-degree duotone spot plate (+1px misregistration) for faction collages.

Usage:
  python halftone.py input.jpg output.png [--pitch 7] [--ink #1F1D1A] [--duotone #D2462F] [--width 800]
"""
import argparse
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def _parse_hex(code):
    s = code.strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"颜色需为 6 位十六进制，收到: {code}")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def _render_plate(gray_im, pitch, angle_deg, rgb, alpha_scale=1.0, offset=(0, 0)):
    w, h = gray_im.size
    diag = int(math.ceil(math.hypot(w, h)))
    pad_x = (diag - w) // 2 + pitch * 2
    pad_y = (diag - h) // 2 + pitch * 2
    canvas_w, canvas_h = w + pad_x * 2, h + pad_y * 2

    padded = Image.new("L", (canvas_w, canvas_h), 255)
    padded.paste(gray_im, (pad_x, pad_y))
    rotated = padded.rotate(angle_deg, resample=Image.Resampling.BICUBIC, fillcolor=255)
    arr = np.asarray(rotated, dtype="float32") / 255.0

    # Render at 2x then downsample for crisp anti-aliased print dots
    scale = 2
    dot_canvas = Image.new("RGBA", (canvas_w * scale, canvas_h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(dot_canvas)
    fill = (*rgb, int(round(255 * alpha_scale)))

    for y in range(0, canvas_h, pitch):
        y1 = min(canvas_h, y + pitch)
        for x in range(0, canvas_w, pitch):
            x1 = min(canvas_w, x + pitch)
            lum = float(arr[y:y1, x:x1].mean())
            if lum >= 0.97:
                continue
            r = pitch * 0.72 * math.sqrt(max(0.0, 1.0 - lum))
            if r < 0.35:
                continue
            cx = (x + pitch * 0.5) * scale
            cy = (y + pitch * 0.5) * scale
            rr = r * scale
            draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=fill)

    unrot = dot_canvas.rotate(-angle_deg, resample=Image.Resampling.BICUBIC)
    down = unrot.resize((canvas_w, canvas_h), Image.Resampling.LANCZOS)
    ox, oy = offset
    return down.crop((pad_x - ox, pad_y - oy, pad_x - ox + w, pad_y - oy + h))


def make_halftone(src, dst, pitch=7, ink="#1F1D1A", duotone=None, width=None):
    im = Image.open(src).convert("RGB")
    if width and im.width != width:
        h = max(1, round(im.height * width / im.width))
        im = im.resize((width, h), Image.Resampling.LANCZOS)
    gray = im.convert("L")

    out = _render_plate(gray, pitch, 45.0, _parse_hex(ink), alpha_scale=1.0)
    if duotone:
        # 15-degree second spot plate with intentional +1px print misregistration
        spot_gray = Image.fromarray(np.uint8(np.clip(np.asarray(gray, dtype="float32") * 1.12, 0, 255)))
        spot = _render_plate(spot_gray, pitch, 15.0, _parse_hex(duotone), alpha_scale=0.68, offset=(1, 1))
        out = Image.alpha_composite(spot, out)

    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, "PNG")
    return dst


def main():
    parser = argparse.ArgumentParser(description="将照片转为 Vox 45° 半色调印刷网点透明 PNG（支持双色套印错版）。")
    parser.add_argument("input", help="原始照片路径（不要用于纯文字论文/财报截图）")
    parser.add_argument("output", help="输出透明 PNG 路径")
    parser.add_argument("--pitch", type=int, default=7, help="网点间距像素：常规 7px；2x 推镜图用 14px")
    parser.add_argument("--ink", default="#1F1D1A", help="主墨色（默认炭墨 #1F1D1A）")
    parser.add_argument("--duotone", help="可选专色（如 #5E7A86 青灰或 #D2462F 朱红），15° 网角 +1px 错位套印")
    parser.add_argument("--width", type=int, help="可选目标宽度像素（按最终上屏尺寸计算 pitch）")
    args = parser.parse_args()
    out = make_halftone(args.input, args.output, args.pitch, args.ink, args.duotone, args.width)
    print(f"Halftone PNG saved: {out}")


if __name__ == "__main__":
    main()
