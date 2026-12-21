# f24 · 通道 A · L4 器械自检（本层复核 · 观测动作发生性）

- 生成：2026-10-18T16:37:46 ｜ 结论：**3/3 成立（可判产品红/绿）**
- 规则：任一不成立 → 该层判「当前不可判定」（§4.13）；锚点命中 = 0 时禁报「渲染缺陷」

| 项 | 类 | 要求 | 结论 | 观测证据 |
|---|---|---|---|---|
| SC-3 | 实例/URL 类 | 页面 URL 含 vite 口 5184（offset-11 事实面锚定） | ✔ | {"page_url": "http://127.0.0.1:5184/#/agents", "cdp": 9344, "ports_file": "D:\\eureka_agent\\test_reports\\runtime_ports_dev-11.json"} |
| SC-2 | DOM 类 | DOM textarea 命中 >0（querySelector 直测） | ✔ | {"selector": "textarea", "hit_count": 2, "dom_url": "http://127.0.0.1:5184/#/agents", "timeOrigin": 1792307863445} |
| SC-1 | 注入类 | 注入 marker 核侧可检索 ≥1 | ✔ | {"case": "g3", "fallback_to_g1": false, "note": "", "sid": "ses_eb564517bffec2v01jFfXtA1Ev", "marker": "F24G3ECHO-riw1", "kernel_total_msgs": 55, "user_marker_hits": 1, "source": "GET :4096/session/{sid}/message（核只读直查）"} |

- 原始 JSON：[selfcheck.json](selfcheck.json)（本文件由 run_l4.py 生成）
