#!/usr/bin/env python3
"""Generate deterministic 4K warm recycled editorial paper stocks for Vox MG scenes.

Usage:
  python paper_prep.py [--out <assets/paper_dir>] [--photo <real_paper_scan.jpg>]
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def band(rng, width, height, spacing):
    field = rng.normal(0, 1, (height // spacing + 2, width // spacing + 2)).astype("float32")
    return np.asarray(Image.fromarray(field).resize((width, height), Image.Resampling.BICUBIC))


def procedural_paper(seed, width, height, base):
    rng = np.random.default_rng(seed)
    tone = rng.normal(0, 0.59, (height, width)).astype("float32")
    for spacing, strength in [(2, 1.75), (5, 1.60), (12, 1.34), (28, 1.04), (66, 0.82), (165, 0.68)]:
        tone += strength * band(rng, width, height, spacing)
    fibers = Image.new("L", (width, height), 128)
    draw = ImageDraw.Draw(fibers)
    for index in range(round(width * height / 264)):
        xx, yy = rng.uniform(0, width), rng.uniform(0, height)
        length, curve = min(51, 3 + rng.gamma(2, 4.8)), rng.normal(0, 1.7)
        angle = rng.uniform(0, np.pi) if index % 3 else rng.normal(0.23, 0.48)
        dx, dy = np.cos(angle), np.sin(angle)
        pts = [
            (xx + frac * length * dx - np.sin(np.pi * frac) * dy * curve,
             yy + frac * length * dy + np.sin(np.pi * frac) * dx * curve)
            for frac in (0, 0.24, 0.55, 0.81, 1)
        ]
        intensity = rng.uniform(4, 13) * (-1 if index % 5 < 3 else 1)
        for segment, strength in enumerate((0.37, 0.91, 0.77, 0.39)):
            draw.line(pts[segment:segment + 2], fill=round(128 + intensity * strength), width=2 if index % 11 == 0 else 1)
    tone += (np.asarray(fibers.filter(ImageFilter.GaussianBlur(0.45)), dtype="float32") - 128) * 0.95
    pulp = np.clip((band(rng, width, height, 17) - 1.05) * 0.8, 0, 3.8)
    tone -= 0.76 * pulp
    tone -= np.median(tone)
    tone = np.clip(tone, -8.7, 8.7)
    color = np.stack(
        [base[c] + tone * w - pulp * s for c, (w, s) in enumerate([(1.0, 0.04), (0.98, 0.16), (0.96, 0.48)])],
        axis=-1,
    )
    return Image.fromarray(np.uint8(np.clip(np.rint(color), 1, 254))), tone


def photo_paper(photo_path, width, height, base):
    """High-pass lighting removal from a real scanned/photographed paper sheet."""
    im = Image.open(photo_path).convert("L").resize((width, height), Image.Resampling.LANCZOS)
    low = im.filter(ImageFilter.GaussianBlur(80))
    hp = np.asarray(im, dtype="float32") - np.asarray(low, dtype="float32")
    scale = 8.5 / max(1.0, float(np.percentile(np.abs(hp), 98)))
    tone = np.clip(hp * scale, -10.0, 10.0)
    color = np.stack([base[c] + tone * w for c, w in enumerate([1.0, 0.98, 0.96])], axis=-1)
    return Image.fromarray(np.uint8(np.clip(np.rint(color), 1, 254))), tone


def save(image, out_dir, name):
    image.save(out_dir / name, quality=95, subsampling=0, optimize=True)


def main():
    parser = argparse.ArgumentParser(description="生成 4K 编辑部再生纸纹理与剪报纸片。")
    parser.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "assets" / "paper"))
    parser.add_argument("--photo", help="可选：真实俯拍/扫描纸张图片路径（高通去光照映射成 --paper）")
    parser.add_argument("--fast", action="store_true", help="快速模式：先以 1920x1080 生成并放大到 4K（测试用）")
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.photo:
        desk, texture = photo_paper(args.photo, 3840, 2160, (239, 232, 218))
    elif args.fast:
        small, small_tex = procedural_paper(1313151, 1920, 1080, (239, 232, 218))
        desk = small.resize((3840, 2160), Image.Resampling.BICUBIC)
        texture = np.asarray(Image.fromarray(small_tex).resize((3840, 2160), Image.Resampling.BICUBIC))
    else:
        desk, texture = procedural_paper(1313151, 3840, 2160, (239, 232, 218))

    save(desk, out_dir, "desk_4k.jpg")
    save(Image.fromarray(np.uint8(np.clip(np.rint(249 + texture * 0.88), 1, 254))), out_dir, "yellow_relief.jpg")
    stock, _ = procedural_paper(18711, 1376, 1008, (246, 241, 231))
    for name, crop in [("a", (17, 89, 785, 601)), ("b", (526, 416, 1294, 928)), ("c", (346, 153, 1114, 921))]:
        save(stock.crop(crop), out_dir, f"piece_{name}.jpg")
    print(f"Vox paper stocks written to {out_dir}")


if __name__ == "__main__":
    main()
