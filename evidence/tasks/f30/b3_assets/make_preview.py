# -*- coding: utf-8 -*-
"""f30 B3 · 生成 evidence/tray_preview.png —— 置换后 tray/小尺寸渲染的人工复查图。

面板（从左到右）：
  1) tray_icon_dark（63×66, 黑）放大 4× on 浅色条（模拟 mac 浅色菜单栏）
  2) tray_icon_light（63×66, 白）放大 4× on 深色条（模拟 mac 深色菜单栏）
  3) tray_icon（66×66, 彩色）放大 4× on 中性条（win/linux）
  4) icon_16 放大 8×（NEAREST，真实像素形态）on 浅色 + 深色双底
  5) icon_24 放大 6× on 浅色
  6) icons/1024 缩到 96 显示 on 浅色

用途：人工复查（非自动断言）；自动断言见 verify_b3.py。
用法：python make_preview.py
"""
import sys
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent
CHERRY = BASE.parent.parent.parent / "cherry-studio-v1.9"
OUT = BASE / "evidence" / "tray_preview.png"


def up(img: Image.Image, f: int, bg=None, nearest=True) -> Image.Image:
    im = img.convert("RGBA")
    res = Image.NEAREST if nearest else Image.LANCZOS
    big = im.resize((im.width * f, im.height * f), res)
    if bg is not None:
        canvas = Image.new("RGBA", big.size, bg)
        canvas.alpha_composite(big)
        return canvas
    return big


def band(img: Image.Image, pad: int = 10, bg=(255, 255, 255, 255)) -> Image.Image:
    canvas = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), bg)
    canvas.alpha_composite(img, (pad, pad))
    return canvas


def main() -> int:
    tray_dark = Image.open(CHERRY / "build" / "tray_icon_dark.png")
    tray_light = Image.open(CHERRY / "build" / "tray_icon_light.png")
    tray_color = Image.open(CHERRY / "build" / "tray_icon.png")
    icon16 = Image.open(CHERRY / "build" / "icons" / "16x16.png")
    icon24 = Image.open(CHERRY / "build" / "icons" / "24x24.png")
    icon1024 = Image.open(CHERRY / "build" / "icons" / "1024x1024.png")

    panels = [
        band(up(tray_dark, 4), bg=(244, 244, 246, 255)),      # 黑 on 浅
        band(up(tray_light, 4), bg=(30, 30, 32, 255)),        # 白 on 深
        band(up(tray_color, 4), bg=(128, 128, 130, 255)),     # 彩 on 中性
        band(up(icon16, 8), bg=(255, 255, 255, 255)),         # icon16 on 浅
        band(up(icon16, 8), bg=(24, 24, 26, 255)),            # icon16 on 深
        band(up(icon24, 6), bg=(255, 255, 255, 255)),         # icon24 on 浅
        band(up(icon1024.resize((96, 96), Image.LANCZOS), 1, nearest=False), bg=(255, 255, 255, 255)),
    ]
    H = max(p.height for p in panels)
    W = sum(p.width for p in panels) + 10 * (len(panels) + 1)
    canvas = Image.new("RGBA", (W, H + 20), (210, 210, 214, 255))
    x = 10
    for p in panels:
        canvas.alpha_composite(p, (x, 10))
        x += p.width + 10
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT, "PNG")
    print(f"[OK] {OUT} ({canvas.width}x{canvas.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
