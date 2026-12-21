# -*- coding: utf-8 -*-
"""f23 E5b-3：为 askUserQuestion 卡新增双出口 i18n 键（defer/deferred/reject），三语言同步。

定点字符串替换（不做全文件 JSON 重排，保持原格式）。
"""
from pathlib import Path

LOCALES = Path(r"d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales")

VALUES = {
    "zh-cn": {"defer": "稍后处理", "deferred": "已稍后处理，点击继续作答", "reject": "拒绝回答", "rejected": "已拒绝回答"},
    "en-us": {
        "defer": "Later",
        "deferred": "Deferred — click to answer",
        "reject": "Reject",
        "rejected": "Rejected",
    },
    "zh-tw": {"defer": "稍後處理", "deferred": "已稍後處理，點擊繼續作答", "reject": "拒絕回答", "rejected": "已拒絕回答"},
}


def _insert_after_line(data: str, anchor_suffix: str, insert: str, guard_key: str) -> str:
    """在 anchor 行之后插入 JSON 行（逐键幂等：guard_key 已存在则跳过）。"""
    if f'"{guard_key}"' in data:
        return data
    i = data.index(anchor_suffix)
    line_end = data.index("\n", i)
    return data[:line_end] + insert + data[line_end:]


def main() -> int:
    for loc, vals in VALUES.items():
        path = LOCALES / f"{loc}.json"
        data = path.read_text(encoding="utf-8")
        # 1) defer / deferred 插到 customPlaceholder 之后
        data = _insert_after_line(
            data,
            '"customPlaceholder": ',
            f'\n      "defer": "{vals["defer"]}",\n      "deferred": "{vals["deferred"]}",',
            "defer",
        )
        # 2) reject / rejected 插到 previous 之后
        data = _insert_after_line(data, '"previous": ', f'\n      "reject": "{vals["reject"]}",', "reject")
        data = _insert_after_line(data, '"reject": ', f'\n      "rejected": "{vals["rejected"]}",', "rejected")
        path.write_text(data, encoding="utf-8")
        print(f"{loc}: patched")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
