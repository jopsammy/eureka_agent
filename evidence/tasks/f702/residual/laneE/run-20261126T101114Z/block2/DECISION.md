# BLOCK-2 判定与修复（叶 laneE）

## 结论（谁错）

**测试期望陈旧（stale test）→ 产品行为正确。** 因此**只改测试**，产品零改动（sha256 已证）。

## 事实（双方原文与判据）

### 产品侧（正确，既有、非本轮引入）

1. 路由注册（`modules/模块0_核适配层/u0_http_bridge.py:6091`，`_BP2_NATIVE_ROUTES`）：
   ```
   (re.compile(r"^/api/session/(?P<sid>[^/]+)/children$"), "GET", "_handle_session_children")
   ```
   注释（`:6080-6083`）明示：GB2 Wave3（f24, 2026-11-18）追加「children 派生（不新增内核端点）」。

2. 处理函数（`u0_http_bridge.py:7251-7285` `_handle_session_children`）文档串：
   > prokaryon 无 `/session/:id/children`，故本桥**不新增内核端点**：逐页拉
   > `GET /session?limit<=200&cursor=`（prokaryon 方言 `{"sessions":[...], "next_cursor":...}`），
   > 按 `parentID == sid` 归约。

3. 枚举实现（`modules/模块0_核适配层/u0_gb2_endpoints.py:875-929` `fetch_children`）：
   - `CHILDREN_PAGE_LIMIT = 200`（`:62`）、`CHILDREN_MAX_PAGES = 5`（`:63`）；
   - 每页 `params={"limit": 200, ("cursor": ...)}` → `GET /session`；按 `parentID` 过滤（`:917-921`）。
   - **`limit=200` 是核分页上限契约（prokaryon 方言），非越界全局透传。**

4. 产品该行为**已有独立测试**：`test_u0_gb2_endpoints.py::TestGb2Children`（派生/404/分页/截断/形状 502/上游 503 共 6 例）。

### 测试侧（陈旧）

`modules/模块0_核适配层/test_u0_bridge_terminal_routes.py`（修复前）：

```python
def test_green_no_bridge_aggregation_or_aep(self):
    for path in ("/api/session", "/api/session/ses_x/children", "/aep/leases"):
        response = self.client.get(f"{self.bridge_url}{path}")
        self.assertEqual(404, response.status_code, ...)
    self.assertEqual(0, self._request_count("/session"))      # ← 实际 0 != 1
    self.assertEqual(0, self._request_count("/aep/leases"))

def test_red_list_children_must_not_be_bridge_aggregated(self):
    response = self.client.get(f"{self.bridge_url}/api/session/ses_x/children")
    self._red("...", lambda: self.assertEqual(200, response.status_code))
```

**实测失败**（a3 p2 回归 `test_reports/f702/a/a3/run-20261125T170325Z/p2_regression/.../stderr.log`）：
```
FAIL: test_green_no_bridge_aggregation_or_aep
  line 897, self.assertEqual(0, self._request_count("/session"))
AssertionError: 0 != 1
```
触发源：命中 `/api/session/ses_x/children` → 产品按设计枚举一次核 `/session` → 计数=1。

`test_red_list_children...` 修复前“通过”是**假绿**：fake 核未实现 `GET /session` 列表（返回 404），children 因而 404，`assertEqual(200, 404)` 抛错 → RED “通过”，与产品真实行为（有 `/session` 时应 200 派生）不符。

## 修复（仅测试；产品 0 改动）

文件：`modules/模块0_核适配层/test_u0_bridge_terminal_routes.py`
- 修复前 sha256：`3A8F318298075BE88448CCAA2EF3A46CBCC1451C71D2DC689C0DBC47905A9CA9`
- 修复后 sha256：`C00625DCD153EEBCE7A30FC3312DBD91D8B6A6E0F2F42CC92791BE88A81C1CE2`

变更点：
1. 模块 docstring 第 18 行口径更新：`/api/session` 全局列表不聚合、`/aep/leases` 不暴露；children 为桥按 parentID **派生**（GB2 Wave3，非全局透传）。
2. `_FakeKernel` 新增 `sessions` 类属性 + `GET /session` 方言处理（返回 `{"sessions":[...],"next_cursor":None}`）+ `setUp` 重置。
3. `test_green_no_bridge_aggregation_or_aep`：判据范围收敛为 **全局列表不聚合 + AEP 不暴露**（`/api/session`、`/aep/leases` 均 404，且 `_request_count("/session")==0`）；**移出 children**（children 是合法按父派生路由，非全局聚合）。
4. `test_red_list_children_must_not_be_bridge_aggregated`：反事实重定义为 **children 必须按 parentID 归约、不得把核全量会话当 children 透传**——构造 `ses_x`(父)、`ses_x_child`(子)、`ses_other`(他父)；断言 children == {`ses_x_child`}，并 `_red(assertIn("ses_other", children))`（若过滤器被移除，`ses_other` 泄漏 → 反事实失效；非恒真）。

## 判据达成

- 两例稳定通过：**3 连跑**（`block2/adapter_run1..3`）均 `PASS`（rc=0，4.2s/次）。
- 同套件不回归：全文件 **Ran 31 tests … OK**（`block2/adapter_run1/*/stderr.log`）。
- 红先证非恒真：`block2/exploratory/bp2_assertions.json` → `green_count=21, red_count=10, red_non_tautological=true`。

## 附注

- 测试文件在 git 中为 **untracked**（`git status` = `??`），故无 git diff；以 before/after sha256 + 上引 before/after 代码块为准。
- 产品文件（bridge/adapter/gb2/execution/router/http_api）sha256 前后全等（见 `../meta/sha256_before.txt` / `sha256_after.txt`）。
