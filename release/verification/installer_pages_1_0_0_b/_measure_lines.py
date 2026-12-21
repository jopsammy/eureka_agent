import ctypes, ctypes.wintypes as w
user32 = ctypes.windll.user32; gdi32 = ctypes.windll.gdi32
base = user32.GetDialogBaseUnits(); bx = base & 0xFFFF; by = (base >> 16) & 0xFFFF
dc = user32.GetDC(0)
def measure(face, pt, weight, text):
    h = -int(round(pt * 96 / 72.0))
    hf = gdi32.CreateFontW(h, 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 0, 0, face)
    old = gdi32.SelectObject(dc, hf); sz = w.SIZE()
    gdi32.GetTextExtentPoint32W(dc, text, len(text), ctypes.byref(sz))
    gdi32.SelectObject(dc, old); gdi32.DeleteObject(hf)
    return round(sz.cx*4.0/bx,1), round(sz.cy*8.0/by,1), sz.cx, sz.cy
tests = [
 ("hero1",14,700,"我们想做世界上最好用的Agent。"),
 ("hero2",14,700,"愿您的事业在这个智能膨胀的时代永远坦途"),
 ("rem1",10,400,"本次为内测运行安装包，没有任何更新能力。"),
 ("rem2",10,400,"内测后建议彻底卸载旧版本后，再按新版本安装。"),
 ("remfull",10,400,"本次为内测运行安装包，没有任何更新能力。内测后建议彻底卸载旧版本后，再按新版本安装。"),
 ("foot",9,400,"点击“下一步”继续安装。"),
 ("alertTitle",10,700,"内存要求"),
 ("alertBody",10,400,"系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。"),
 ("i1l1",9,400,"1. 由于GPT之api内部有高度相似的Agent系统，若使用GPT系列模型时建议关闭相关工程能力；"),
 ("i1l2",9,400,"不关闭相关工程功能不会对交付质量有所下降，但会对成本与交付时间有较大的损耗。"),
 ("i1l3",9,400,"该问题将在未来版本调优。"),
 ("i2",9,400,"2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；"),
 ("i3l1",9,400,"3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，"),
 ("i3l2",9,400,"最佳实践建议思考链长度使用‘默认’。包括GPT系列"),
]
for name, pt, wt, t in tests:
    dx, dy, cx, cy = measure("Microsoft YaHei", pt, wt, t)
    print(f"{name:10s} {dx}x{dy} DLU ({cx}x{cy}px) len={len(t)}")
