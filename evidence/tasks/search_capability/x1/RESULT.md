# x1 RESULT — R2a/R2b 阻断缺陷修复（叶）

时间：2026-11-30
角色：叶（≤25min / ≤60 calls 预算内）
写面：`http_api.py`（`_opencode_prompt_payload` 区段）、`builtin_tools.py`（仅知评估，未改）、`test_attachments.py` / `test_web_tools.py`（追加用例）、本文件。

## 必修 1（R2a）：prompt_async 丢弃 attachments

**根因**：`http_api.py:112` 的 `_opencode_prompt_payload` 只取 `parts/agent`，丢弃 `attachments`；而 `/prompt`（`:671-677`）会先 `_validate_attachments`。桥 `u0_http_bridge.py:6387` 走 `/prompt_async`，故附件在核侧被静默丢弃、且无 400。

**修法**：`_opencode_prompt_payload` 对 `attachments` **原样透传**（不在此归一化）：
- `http_api.py:139-142`：`if "attachments" in body: mapped["attachments"] = body["attachments"]`
- 校验统一由 `execution.prompt` → `_canonical_attachments`（`execution.py:174-220`）执行：合法 → 传 execution；非法 → `EUREKA_BAD_REQUEST` 400（与 `/prompt` 同一执行侧校验，无重复/无漂移）。

**测试**（`test_attachments.py`，+4 例）：
- `:160` `test_opencode_prompt_payload_passes_attachments_through`（直接断言含 attachments）
- `:164` `test_opencode_prompt_payload_omits_attachments_when_absent`
- `:177` `test_prompt_async_passes_valid_attachments_through`（204 + user 事件 `data.attachments` 命中）
- `:190` `test_prompt_async_rejects_invalid_attachments`（400 + 无 user 事件）

## 必修 2（R2b）：配置文件半写/非法 JSON

**核查结论**：读侧 `_load_search_and_files_config`（`builtin_tools.py:2153-2164`）已是整体 `json.load`，任何解析/解码/IO 异常 → `{}`（= 全默认）；顶层非 dict → `{}`；各字段由 `_section_bool/_section_int/_section_provider` 逐字段回落，**不存在部分解析导致的字段错位**（`json.load` 全有或全无）。`enabled` 缺失/非法回落 True 属允许默认。**读侧无需改码**（R2b 建议的原子写属 UI 写侧，不在本叶写面，登记残余）。

**测试**（`test_web_tools.py`，+1 例）：`:219` `test_config_invalid_json_falls_back_to_full_defaults` —— 文件内容 `"{bad json"` → `_load_search_and_files_config() == {}`，且 `websearch` 正常（enabled True / provider auto→deepseek / count 8），无 internal error。

## 测试数字

`python -m pytest .../test_attachments.py .../test_web_tools.py .../test_execution.py -q`

**78 passed in 5.37s**（attachments 17 / web_tools 41 / execution 20）。

## 残余

1. **原子写（写侧）**：`EurekaConfigSettings.tsx` 写 `search_and_files.json` 非原子（半写窗口存在）；读侧已 fail-safe 至全默认，但窗口期内 `enabled` 暂为 True。归 UI 写侧支线（临时文件 + rename + 写时校验），本叶未改。
2. **错误体形状差异**：`/prompt` 的 400 附 `{type,param,code}`（HTTP 面预校验），`/prompt_async` 的 400 走 execution → `{field}`。状态码与合法性判定一致；若要求错误体逐字一致，可在 `prompt_async` 路由前置同一 `_validate_attachments`（未做，遵循“由 service.prompt 统一校验”指令）。
3. **红先证**：新增 prompt_async 用例在旧实现（丢弃 attachments）下自明恒红（`mapped` 无 attachments / user 事件无 attachments）；未单独落 RED 日志，以用例本身反事实断言为准。
