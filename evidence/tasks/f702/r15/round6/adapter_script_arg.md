# round6 · adapter --script 口径（逐字 + 行号）

源：	est_reports/_harness/test_entry_adapter.py

## resolve_argv（L1049-1067）
`
def resolve_argv(script, script_args, cwd):
    candidates = []
    sp = Path(script)
    if sp.is_absolute():
        candidates.append(sp)            # L1052-1053 绝对路径直接用
    else:
        if cwd: candidates.append(Path(cwd) / sp)   # L1055-1056 相对按 --cwd
        candidates.append(Path.cwd() / sp)          # L1057 否则按当前 cwd
    for cand in candidates:
        if cand.is_file() and cand.suffix.lower() == ".py":   # L1060 必须是存在 .py
            return ok python [sys.executable, cand.resolve()] + args   # L1061
    found = shutil.which(script)         # L1064 否则按 PATH 可执行
    if found: return ok exe
    return {"ok": False, "reason": "script_not_found"}   # L1067
`

## 结论
- --script 接受**绝对存在的 .py**（L1051-1061）；否则相对 --cwd/cwd；否则 PATH exe；否则 script_not_found（L1067）。
- 我上轮 script_not_found 的**真因**：隔离副本里 SRC 误写成**数据目录** 	est_reports/r15/w1/e14，而探针脚本在**脚本目录** 	est_reports/r15/_harness/e14 → 传给适配器的 --script 指向不存在的 .py → script_not_found。
- 修正：SRC=_harness/e14（脚本）、DATA_ORIG=w1/e14（数据/state/truth）；再叠加 fresh 证据目录（MY_RUN=round6_run）→ 适配器正常 spawn。
