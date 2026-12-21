import ctypes, ctypes.wintypes as w
user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
base = user32.GetDialogBaseUnits()
print("GetDialogBaseUnits raw:", hex(base), "baseX:", base & 0xFFFF, "baseY:", (base >> 16) & 0xFFFF)
# also get system font metrics via SystemParametersInfo? let's compute dlu
dc = user32.GetDC(0)
def measure(face, pt, weight, text):
    h = -int(round(pt * 960 / 720.0))  # 96 dpi: pt*96/72
    hf = gdi32.CreateFontW(h, 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 0, 0, face)
    old = gdi32.SelectObject(dc, hf)
    sz = w.SIZE()
    gdi32.GetTextExtentPoint32W(dc, text, len(text), ctypes.byref(sz))
    gdi32.SelectObject(dc, old)
    gdi32.DeleteObject(hf)
    return sz.cx, sz.cy
texts = {
 "quote": "我们想做世界上最好用的Agent。",
 "quote2": "愿您的事业在这个智能膨胀的时代永远坦途",
 "reminder": "本次为内测运行安装包，没有任何更新能力。",
 "reminder2": "内测后建议彻底卸载旧版本后，再按新版本安装。",
 "memtitle": "内存要求",
 "mem": "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。",
 "item1": "1. 由于GPT之api内部有高度相似的Agent系统，若使用GPT系列模型时建议关闭相关工程能力；不关闭相关工程功能不会对交付质量有所下降，但会对成本与交付时间有较大的损耗。该问题将在未来版本调优。",
 "item1a": "1. 由于GPT之api内部有高度相似的Agent系统，",
 "item1b": "若使用GPT系列模型时建议关闭相关工程能力；",
 "item1c": "不关闭相关工程功能不会对交付质量有所下降，",
 "item1d": "但会对成本与交付时间有较大的损耗。该问题将在未来版本调优。",
 "item2": "2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；",
 "item3": "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，最佳实践建议思考链长度使用‘默认’。包括GPT系列",
 "item3a": "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，",
 "item3b": "最佳实践建议思考链长度使用‘默认’。包括GPT系列",
}
for label, pt, weight in [("quote",13,700),("quote",12,700),("reminder",9,400),("reminder",10,400),("memtitle",10,700),("mem",9,400),("mem",10,400),("item",9,400),("item",8,400),("item",9,700)]:
    if label=="item":
        keys=[k for k in texts if k.startswith("item")]
    else:
        keys=[label]
    for k in keys:
        cx, cy = measure("Microsoft YaHei", pt, weight, texts[k])
        # convert px to DLU using base units (1 DLU x = baseX/4 px, y = baseY/8 px)
        dlu_x = cx * 4.0 / (base & 0xFFFF)
        dlu_y = cy * 8.0 / ((base >> 16) & 0xFFFF)
        print(f"{k:10s} pt={pt} w={weight} px={cx}x{cy} dlu={dlu_x:.1f}x{dlu_y:.1f}")
