# -*- coding: utf-8 -*-
import glob

paths = {
    "release": glob.glob(r"modules/*16_TUI*/target/release/eureka-tui.exe"),
    "debug": glob.glob(r"modules/*16_TUI*/target/debug/eureka-tui.exe"),
}
needles = [
    "/api/session", "/session",
    "list_sessions", "list_sessions: invalid json",
    "会话列表", "无会话", "尚无会话", "发送消息即可创建",
    "桥+本地索引", "桥拉取失败", "已保留本地索引", "会话拉取失败",
    "EUREKA_TUI_HYDRATE_SESSIONS", "--bridge",
]
for name, ps in paths.items():
    if not ps:
        print(name, "MISSING")
        continue
    p = ps[0]
    with open(p, "rb") as f:
        data = f.read()
    print("== %s (%d bytes) ==" % (name, len(data)))
    for s in needles:
        print("   %-28s %d" % (s, data.count(s.encode("utf-8"))))
