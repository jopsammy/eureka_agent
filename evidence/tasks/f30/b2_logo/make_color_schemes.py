# -*- coding: utf-8 -*-
"""f30 B2 · r2 配色方案生成器（D4-r2）。

机制（保证“几何与 A 逐 path 一致，仅换色”）：
  以 r1 已裁 A（Sliced E）三件套为基座，逐文件做颜色 token 替换后写出：
    #2C4A7C (ink)    -> primary
    #2FBFB3 (accent) -> accent
    #20242E (lockup wordmark main) -> primary
    "candidate A"    -> "color scheme <id>"
  产出：color_schemes/<id>/{mark.svg, mono.svg, lockup.svg, tokens.json}

重跑 = 覆盖输出（真相源 = 本脚本 + r1 基座文件；所有几何坐标均不进入本脚本）。
用法：python make_color_schemes.py
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent
SRC = BASE / "candidates" / "A-sliced-e"
OUT = BASE / "color_schemes"

SCHEMES = [
    dict(id="01-blueprint", name="Blueprint · 工程蓝",
         tagline="图纸蓝 + 标注橙——工具、可信、工业标准。",
         primary="#1E4FA3", accent="#FF8A3D"),
    dict(id="02-graphite",  name="Graphite · 石墨黑",
         tagline="石墨灰阶——无情绪的极简专业。",
         primary="#22262C", accent="#6E7681"),
    dict(id="03-ember",     name="Ember · 暖橙",
         tagline="余烬橙 + 火花金——行动、温度、不熄的探索。",
         primary="#C2410C", accent="#F5A623"),
    dict(id="04-paper",     name="Paper · 墨纸",
         tagline="暖墨 + 朱砂——纸感、克制、落款之印。",
         primary="#2E2C28", accent="#B85C38"),
    dict(id="05-teal",      name="Teal · 深青",
         tagline="深水青 + 反光——冷静与生机之间的长程色。",
         primary="#0F766E", accent="#3DDBC8"),
    dict(id="06-violet",    name="Violet · 紫罗兰",
         tagline="暮紫 + 星屑——灵光与洞察的过渡时刻。",
         primary="#5B45D6", accent="#B9A5FF"),
]

FILES = [("logo-mark.svg", "mark.svg"), ("logo-mono.svg", "mono.svg"), ("lockup.svg", "lockup.svg")]


def transform(text: str, primary: str, accent: str, ref: str) -> str:
    t = (
        text.replace("#2C4A7C", primary)
        .replace("#2FBFB3", accent)
        .replace("#20242E", primary)
        .replace("candidate A", ref)
    )
    # 保真断言：替换后不得残留基座色值
    for old in ("#2C4A7C", "#2FBFB3", "#20242E"):
        assert old not in t, f"residual base colour {old} after transform"
    return t


def main() -> int:
    assert SRC.exists(), f"base source dir missing: {SRC}"
    for s in SCHEMES:
        d = OUT / s["id"]
        d.mkdir(parents=True, exist_ok=True)
        ref = f"color scheme {s['id']}"
        for src_name, dst_name in FILES:
            text = (SRC / src_name).read_text(encoding="utf-8")
            (d / dst_name).write_text(transform(text, s["primary"], s["accent"], ref), encoding="utf-8")
        tokens = {
            "scheme": s["id"],
            "name": s["name"],
            "tagline": s["tagline"],
            "primary": s["primary"],
            "accent": s["accent"],
            "wordmark_main": s["primary"],
            "wordmark_sub": "#5C6472",
            "mono_default": "#000000",
        }
        (d / "tokens.json").write_text(
            json.dumps(tokens, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"[OK] {s['id']}: {s['name']} | primary={s['primary']} accent={s['accent']}")
    print(f"done: {len(SCHEMES)} schemes x {len(FILES)} svg + tokens.json -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
