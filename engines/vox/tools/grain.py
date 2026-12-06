#!/usr/bin/env python3
"""Generate 24 deterministic 1024x1024 film grain tiles for 30fps Vox editorial overlay."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter


def main():
    parser = argparse.ArgumentParser(description="生成 24 张 1024x1024 确定性胶片颗粒 tile。")
    parser.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "assets" / "grain"))
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for index in range(24):
        rng = np.random.default_rng(351301 + index * 97)
        noise = rng.normal(127.5, 48, (1024, 1024))
        image = Image.fromarray(np.clip(np.rint(noise), 1, 254).astype("uint8"))
        image.filter(ImageFilter.GaussianBlur(0.6)).save(out_dir / f"g{index:02}.png", compress_level=6)
    print(f"24 grain tiles written to {out_dir}")


if __name__ == "__main__":
    main()
