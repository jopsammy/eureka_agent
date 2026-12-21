# 意图边界提示（MCP v2 Wave A §1-6 / B9）· 叶 D 证据

日期：2026-12-10
角色：叶 D（意图边界提示叶）

## 改动

- `modules/模块i_EurekaProkaryon/session/prompt_assembly.py`
  - 新增常量 `INTENT_BOUNDARY_HINT`（静态文本，不进缓存指纹）。
  - `_build_system_text_uncached` 的 `agent == "eureka"` 分支新增一行 `_append_unique(parts, INTENT_BOUNDARY_HINT, strip=True)`。
  - local-chat 旁路、其它 agent、文件指纹结构均未改动。
- 新增测试 `modules/模块i_EurekaProkaryon/session/test_prompt_assembly_intent_boundary.py`。

## 提示文本（≤120 字，含四类禁止 + 需要行动先确认）

> 请求意图边界：当人类要求‘观察/查看/只读/只看现象’时，只返回观察结果；不修改文件、不补测试、不改文档、不启停进程；若判断需要行动，先向人类确认。

## 测试命令

```
python -m pytest ^
  "modules\模块i_EurekaProkaryon\session\test_prompt_assembly_intent_boundary.py" ^
  "modules\模块i_EurekaProkaryon\session\test_prompt_assembly_suffix.py" ^
  "modules\模块i_EurekaProkaryon\session\test_prompt_assembly_system_hint.py" ^
  "modules\模块i_EurekaProkaryon\session\test_prompt_assembly_project_doc.py" ^
  "modules\模块i_EurekaProkaryon\session\test_prompt_assembly_cache.py" -q
```

工作目录：`D:\eureka_agent`

## 结果

- `56 passed in 1.32s`（完整输出见 `pytest_prompt_assembly.txt`）。
- 覆盖：eureka 注入含四类禁止与「先向人类确认」；local-chat 返回 `None`；Geass / general 不含；缓存命中 / 关闭 / 源文件失效重算均不影响提示存在与一致。

## 残余

- 仅程序侧单测（通道 A 子集）；判据 B9 的产品级活测（真实 system prompt 下发）未在本叶执行，交由主线程 / 后续活测。
- 本叶不宣称全局闭合。
