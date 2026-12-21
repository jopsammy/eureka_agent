# f43 ui5 — splash 单行 / 居中 / 柔和 证据

- verdict: **PASS**
- 窗口逻辑尺寸: 320×52（旧 380×200；面积比 0.2189）
- 屏幕: 1920×1200 · expected px: 480×78 · expected center: 720,561
- 首次 geometry: `480x78+720+561`（no_top_left_flash=True）
- ready rect(x,y,w,h): [720, 561, 480, 78]（centered=True）
- 入场: 156.96160000516102ms, 中间帧 3，Y 566.9235153426414→561.0033731674863
- 淡出: 183.4987999900477ms, 中间帧 4
- 单行无重叠/无越界: True
- hold 扩展第二行: True (h_logical=86.0)
- 红先证: old -> ['too_large', 'geometry_without_position_top_left', 'big_centred_ring', 'no_withdraw', 'instant']；new -> PASS

## checks
- red_old_fails: True
- green_new_passes: True
- compact_area_ratio: 0.2189
- much_smaller_than_380x200: True
- centered: True
- no_top_left_flash: True
- enter_eased_130_340ms: True
- enter_has_intermediate_frames: True
- enter_y_moves_down_to_center: True
- fade_eased_120_260ms: True
- fade_has_intermediate_frames: True
- single_line_no_overlap: True
- hold_expands_second_row: True
- screenshots_present: True

## frames
- fade: D:\eureka_agent\test_reports\f43\ui5\frames\fade.png
- enter1: D:\eureka_agent\test_reports\f43\ui5\frames\enter1.png
- enter3: D:\eureka_agent\test_reports\f43\ui5\frames\enter3.png
- breath: D:\eureka_agent\test_reports\f43\ui5\frames\breath.png
- ready: D:\eureka_agent\test_reports\f43\ui5\frames\ready.png
- enter2: D:\eureka_agent\test_reports\f43\ui5\frames\enter2.png
- hold: D:\eureka_agent\test_reports\f43\ui5\frames\hold.png

## real-app replay (真实事件)
- source: test_reports/instances/dev-default/runtime/main@20261204T042842Z-15868.jsonl (chatbox_ready @2088ms)
- window rect: 480×78 @ (720,561) on 1920×1200 (DPI 1.5；= 逻辑 320×52)
- centered=True, compact=True, auto_closed=True, exit=0, elapsed≈1.27s
- frame: test_reports/f43/ui5/frames/live_window.png（真实 app 的“就绪”）

## note
- 入场/淡出标称时长 220ms / 180ms；ease-out-quint 使 alpha 在 ~150–185ms 即达 0.999（真实 tick trace 采样），ease-in 淡出 ~180–200ms；均为非瞬变。
