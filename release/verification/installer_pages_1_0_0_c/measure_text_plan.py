import ctypes
import ctypes.wintypes as wt

u = ctypes.WinDLL("user32")
g = ctypes.WinDLL("gdi32")
u.GetDC.argtypes = [wt.HWND]
u.GetDC.restype = wt.HDC
g.CreateCompatibleDC.argtypes = [wt.HDC]
g.CreateCompatibleDC.restype = wt.HDC
g.CreateFontW.argtypes = [ctypes.c_int] * 5 + [wt.DWORD] * 8 + [wt.LPCWSTR]
g.CreateFontW.restype = wt.HFONT
g.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
g.SelectObject.restype = wt.HGDIOBJ
g.GetTextExtentPoint32W.argtypes = [wt.HDC, wt.LPCWSTR, ctypes.c_int, ctypes.POINTER(wt.SIZE)]
g.DeleteObject.argtypes = [wt.HGDIOBJ]
u.DrawTextW.argtypes = [wt.HDC, wt.LPCWSTR, ctypes.c_int, ctypes.POINTER(wt.RECT), wt.UINT]
u.DrawTextW.restype = ctypes.c_int


def mkfont(pt, weight):
    h = -round(pt * 96 / 72)
    return g.CreateFontW(h, 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 0, 0, "Microsoft YaHei")


dc = g.CreateCompatibleDC(u.GetDC(0))


def measure(s, pt, weight):
    f = mkfont(pt, weight)
    old = g.SelectObject(dc, f)
    sz = wt.SIZE()
    g.GetTextExtentPoint32W(dc, s, len(s), ctypes.byref(sz))
    rect = wt.RECT(0, 0, 402, 0)
    user32 = u
    user32.DrawTextW(dc, s, len(s), ctypes.byref(rect), 0x0400 | 0x0010 | 0x0800)
    g.SelectObject(dc, old)
    g.DeleteObject(f)
    return sz.cx, sz.cy, rect.bottom - rect.top


lines = [
    ("hero12", "我们想做世界上最好用的Agent。", 12, 700),
    ("hero12b", "愿您的事业在这个智能膨胀的时代永远坦途", 12, 700),
    ("hero13", "我们想做世界上最好用的Agent。", 13, 700),
    ("hero13b", "愿您的事业在这个智能膨胀的时代永远坦途", 13, 700),
    ("hero14", "我们想做世界上最好用的Agent。", 14, 700),
    ("hero14b", "愿您的事业在这个智能膨胀的时代永远坦途", 14, 700),
    ("rem10a", "本次为内测运行安装包，没有任何更新能力。", 10, 400),
    ("rem10b", "内测后建议彻底卸载旧版本后，再按新版本安装。", 10, 400),
    ("mem10", "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。", 10, 400),
    ("mem9", "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。", 9, 400),
    ("item1A", "1. 由于GPT之api内部有高度相似的Agent系统，", 9, 400),
    ("item1B", "若使用GPT系列模型时建议关闭相关工程能力；", 9, 400),
    ("item1C", "不关闭相关工程功能不会对交付质量有所下降，", 9, 400),
    ("item1D", "但会对成本与交付时间有较大的损耗。", 9, 400),
    ("item1E", "该问题将在未来版本调优。", 9, 400),
    ("item1DE", "但会对成本与交付时间有较大的损耗。该问题将在未来版本调优。", 9, 400),
    ("item1AB", "1. 由于GPT之api内部有高度相似的Agent系统，若使用GPT系列模型时建议关闭相关工程能力；", 9, 400),
    ("item2", "2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；", 9, 400),
    ("item3A", "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，", 9, 400),
    ("item3B", "最佳实践建议思考链长度使用‘默认’。包括GPT系列", 9, 400),
    ("item3AB", "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，最佳实践建议思考链长度使用‘默认’。包括GPT系列", 9, 400),
    ("footer9", "点击“下一步”继续安装。", 9, 400),
    ("labelrem10", "内测提醒", 10, 700),
    ("labelmem10", "内存要求", 10, 700),
]
for name, s, pt, weight in lines:
    cx, cy, wrapped = measure(s, pt, weight)
    print(f"{name:10s} pt={pt} wt={weight} => {cx}x{cy} (wrapped_h@402={wrapped})")
