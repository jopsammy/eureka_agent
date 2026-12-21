# f43 ui6 — Splash 读秒 / × / 无缝交接 活测证据

- verdict: **PASS**
- 读秒: early=0.1s late=2.2s（事件 elapsed_ms 恒 0 仍增长）
- × 正常色: #586e75（期望 #586e75）
- × 失败色: #dc322f（期望 #dc322f）
- crossfade: 370.40869999327697ms（期望 320–400）
- 主路径(有 window_visible): exit=0 timeline={'chatbox_ready_at': 77034.9291082, 'window_visible_at': 77034.9291082, 'fade_start_at': 77035.399598}
- fallback(无 window_visible): exit=0 timeline={'chatbox_ready_at': 77036.1864986, 'window_visible_at': None, 'fade_start_at': 77037.1242597}

## checks
- timer_grows_real: True
- timer_old_zero_would_fail: True
- close_normal_not_red: True
- close_failure_red: True
- fade_is_360_crossfade: True
- screenshot_present: True
- primary_auto_closed: True
- primary_timeline_ordered: True
- fallback_auto_closed_without_window_visible: True
