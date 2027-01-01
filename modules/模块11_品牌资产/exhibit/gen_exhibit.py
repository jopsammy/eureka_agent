"""
Eureka Agent 展架物料生成脚本（留档）

生成：2026-11-02
用途：从品牌正本资产生成 80 × 200 cm 展架版式稿与配套二维码。
输入：
    ../brand_assets/   （logo 几何取自 logo-mark-ember.svg 的 96-unit 坐标系）
    ../fonts/          （Inter-Bold.ttf / Inter-Light.ttf，SIL OFL-1.1）
    系统字体            （微软雅黑 Bold/Regular，仅用于中文，不随产物分发）
输出（与本脚本同目录）：
    eureka_exhibit_80x200.png        2400 × 6000   （约 76 dpi @ 80 cm 宽）
    eureka_exhibit_80x200@2x.png     4800 × 12000  （约 152 dpi @ 80 cm 宽）
    eureka_qr_home.png               1980 × 1980   （纠错等级 H，印刷首选）
    eureka_qr_home_branded.png       1980 × 1980   （中心品牌标记，数字物料用）
二维码目标：https://home.eukaryonproject.space/
依赖：Pillow、qrcode；验证另需 zxing-cpp
复现：python gen_exhibit.py

留档说明：模块 11 `AGENTS.md` §4.1 约定「生成脚本与验证证据不归档在本模块」；
本文件依 2026-11-02 人类显式指令留档于 `exhibit/`，属一次性例外，不改该约定。

预期 SHA256（生成后与 MANIFEST.md 比对）：
    eureka_exhibit_80x200.png       3F222BB126CBB6176A6F385993FC8C02CB9952E5DF797E7F38ECC2A7F339B178
    eureka_exhibit_80x200@2x.png    5C547842A5280CDD7A39109CF92AD6D9F507AE351CC9A6AF2441DF4E3935FEC9
    eureka_qr_home.png              F1630E8C97BAEA9D5318FC653985309B3915C5EFACDC5CAE4962D0C494B41BE0
    eureka_qr_home_branded.png      0C00F21443ED3C7A613FA65F68AE14365991CFCD13F21FD8D35BB140AD6F13C0
"""

import os

import qrcode
from qrcode.constants import ERROR_CORRECT_H
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND = os.path.dirname(HERE)
OUT = HERE
URL = "https://home.eukaryonproject.space/"

INK = (36, 28, 24)
INK_SOFT = (92, 100, 114)
EMBER = (194, 65, 12)
ACCENT = (245, 166, 35)
PAPER = (251, 248, 243)
RULE = (233, 225, 214)
MUTE = (154, 143, 132)
QR_INK = (20, 18, 16)

def _first_existing(paths, kind="font"):
    for p in paths:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(
        f"未找到可用的{kind}，已尝试的候选：\n  " + "\n  ".join(paths)
    )


BOLD = _first_existing([
    r"C:\Windows\Fonts\msyhbd.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
], kind="中文粗体字体")
REG = _first_existing([
    r"C:\Windows\Fonts\msyh.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
], kind="中文常规字体")
INTER_BOLD = os.path.join(BRAND, "fonts", "Inter-Bold.ttf")
INTER_LIGHT = os.path.join(BRAND, "fonts", "Inter-Light.ttf")


def F(path, size, index=0):
    return ImageFont.truetype(path, int(round(size)), index=index)


def text_w(draw, s, font, tracking=0):
    if not s:
        return 0
    w = sum(draw.textlength(ch, font=font) + tracking for ch in s)
    return w - tracking if tracking else w


def draw_tracked(draw, xy, s, font, fill, tracking=0):
    x, y = xy
    for ch in s:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return x


def mark(size, ink=EMBER, dot=ACCENT):
    """Sliced-E mark, geometry from logo-mark-ember.svg (96x96 viewBox).

    先 8 倍超采样绘制，再 LANCZOS 降采样，保证边缘抗锯齿且尺寸精确。
    """
    ss = 8
    W = size * ss
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = W / 96.0
    r = max(1, int(round(3 * k)))
    for (x, y, w, h) in [(14, 14, 16, 68), (38, 14, 44, 16), (38, 40, 26, 16), (38, 66, 44, 16)]:
        d.rounded_rectangle([x * k, y * k, (x + w) * k, (y + h) * k], radius=r, fill=ink)
    cx, cy, rad = 75.5 * k, 48 * k, 6.5 * k
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=dot)
    return img.resize((size, size), Image.LANCZOS)


def make_qr(target, box, border=4, fg=QR_INK):
    """按 1:1 矩阵绘制后 NEAREST 整数倍放大：模块保持硬边纯色，避免灰阶过渡。"""
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_H, box_size=1, border=border)
    qr.add_data(target)
    qr.make(fit=True)
    m = qr.get_matrix()
    n = len(m)
    img = Image.new("RGB", (n, n), (255, 255, 255))
    d = ImageDraw.Draw(img)
    for y, row in enumerate(m):
        for x, v in enumerate(row):
            if v:
                d.point((x, y), fill=fg)
    return img.resize((n * box, n * box), Image.NEAREST)


def qr_branded(base, mark_ratio=0.15):
    """中心白色底板 + 品牌标记；面积约占 2.5%，远低于 H 级 30% 容错。"""
    img = base.convert("RGB").copy()
    w, h = img.size
    s = int(w * mark_ratio)
    plate = Image.new("RGB", (s, s), (255, 255, 255))
    m = mark(int(s * 0.72))
    plate.paste(m, ((s - m.size[0]) // 2, (s - m.size[1]) // 2), m)
    img.paste(plate, ((w - s) // 2, (h - s) // 2))
    return img


def render_poster(qr_img, scale, out_path):
    """80x200cm 展架版式稿：2400 x 6000 * scale（scale 为独立重绘，非放大）。"""
    def s(v):
        return int(round(v * scale))

    W, H = s(2400), s(6000)
    M = s(240)
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # brand lockup
    mk = mark(s(150))
    img.paste(mk, (M, s(300)), mk)
    fb = F(INTER_BOLD, s(100))
    fl = F(INTER_LIGHT, s(100))
    x = M + s(150) + s(44)
    y_w = s(300) + (s(150) - s(128)) // 2
    x = draw_tracked(d, (x, y_w), "Eureka", fb, EMBER, tracking=s(1))
    x += s(26)
    draw_tracked(d, (x, y_w + s(2)), "Agent", fl, INK_SOFT, tracking=s(2))

    d.line([M, s(585), W - M, s(585)], fill=RULE, width=max(1, s(2)))

    # subhead
    d.text((M, s(740)), "一个能陪你走很远的 AI 助手", font=F(REG, s(70)), fill=INK_SOFT)

    # golden line（双色分段：先量宽再续接，避免跳字/叠字）
    f_g1 = F(BOLD, s(196))
    d.text((M, s(900)), "聪明是起点，", font=f_g1, fill=INK)
    y2 = s(1150)
    d.text((M, y2), "靠得住", font=f_g1, fill=EMBER)
    x2 = M + d.textlength("靠得住", font=f_g1)
    d.text((x2, y2), "，才是本事。", font=f_g1, fill=INK)

    d.line([M, s(1560), W - M, s(1560)], fill=RULE, width=max(1, s(2)))

    # three points
    points = [
        ("01", "记得住", "聊了很久，它还记得你交代过什么"),
        ("02", "拦得住", "想改不该改的，会被当场拦下"),
        ("03", "审得出", "它说“做完了”不算数，有独立一方替你把关"),
    ]
    f_num = F(INTER_BOLD, s(48))
    f_title = F(BOLD, s(118))
    f_desc = F(REG, s(64))
    y = s(1760)
    for num, title, desc in points:
        draw_tracked(d, (M, y), num, f_num, EMBER, tracking=s(3))
        d.text((M, y + s(66)), title, font=f_title, fill=INK)
        d.text((M, y + s(236)), desc, font=f_desc, fill=INK_SOFT)
        y += s(700)

    d.line([M, y - s(80), W - M, y - s(80)], fill=RULE, width=max(1, s(2)))

    # QR block（左码右文）
    qz = s(1000)
    q = qr_img.resize((qz, qz), Image.LANCZOS)
    qy = y + s(180)
    img.paste(q, (M, qy))

    f_cap = F(BOLD, s(66))
    tx = M + qz + s(96)
    d.text((tx, qy + s(300)), "扫码，认识", font=f_cap, fill=INK)
    d.text((tx, qy + s(396)), "一个靠得住的 AI 助手", font=f_cap, fill=INK)

    f_url = F(INTER_LIGHT, s(42))
    draw_tracked(d, (tx, qy + s(540)), URL, f_url, INK_SOFT, tracking=s(2))

    # footer
    d.line([M, s(5760), W - M, s(5760)], fill=RULE, width=max(1, s(2)))
    f_foot = F(INTER_LIGHT, s(40))
    fw = text_w(d, "EUREKA  AGENT", f_foot, s(8))
    draw_tracked(d, ((W - fw) / 2, s(5840)), "EUREKA  AGENT", f_foot, MUTE, tracking=s(8))

    img.save(out_path, optimize=True)
    return img.size


def main():
    for p in (INTER_BOLD, INTER_LIGHT, BOLD, REG):
        if not os.path.exists(p):
            raise FileNotFoundError(p)

    qr = make_qr(URL, box=44)
    qr.save(os.path.join(OUT, "eureka_qr_home.png"))
    qr_b = qr_branded(qr, 0.15)
    qr_b.save(os.path.join(OUT, "eureka_qr_home_branded.png"))

    print("1x", render_poster(qr_b, 1, os.path.join(OUT, "eureka_exhibit_80x200.png")))
    print("2x", render_poster(qr_b, 2, os.path.join(OUT, "eureka_exhibit_80x200@2x.png")))
    print("qr", qr.size, qr_b.size)


if __name__ == "__main__":
    main()
