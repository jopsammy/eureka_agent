import sys
sys.stdout.reconfigure(encoding='utf-8')
d = r"D:\eureka_agent\test_reports\f42\evidence\UI_SNAPSHOTS"
keys = ["eureka", "会话", "长程", "输入消息", "▎", "粗体", "diff", "bash", "贤者", "FOLLOW", "L30", "L31", "L32", "┌", "╭", "▵", "▣"]
for name in ["01_startup_140x40", "02_conversation_140x40", "02_conversation_80x24", "03_long_scrolled_80x24"]:
    print("=" * 25, name, "=" * 25)
    txt = open(d + "\\" + name + ".txt", encoding="utf-8").read().split("\n")
    for i, line in enumerate(txt):
        if any(k in line for k in keys):
            print(f"{i:02d}|{line}")
