from startup_ui import phases


def test_labels_cover_all_real_phases():
    for pid in phases.PHASE_ORDER:
        assert pid in phases.PHASE_LABELS
        assert phases.PHASE_LABELS[pid]


def test_unknown_phase_is_marked_not_guessed():
    label = phases.phase_label("mystery_phase")
    assert "mystery_phase" in label
    assert "未知阶段" in label
    assert phases.is_known_phase("mystery_phase") is False


def test_error_hint_known_and_unknown():
    assert "apiKey" in phases.error_hint("provider_absent")
    assert "日志" in phases.error_hint("some_new_code")
    assert phases.error_hint(None) == ""


def test_model_provider_error_hints_present_and_not_degraded():
    for code in ("model_http_429", "model_generation_interrupted",
                 "model_content_filtered", "model_provider_error"):
        hint = phases.error_hint(code)
        assert hint and "未知错误码" not in hint, (code, hint)
        # 四码均为明确失败/瞬态耗尽，不归为「降级但可继续启动」。
        assert code not in phases.DEGRADED_ERROR_CODES, code


def test_say_uses_only_event_detail():
    ev = {
        "phase_id": "bridge",
        "status": "ok",
        "detail": "attach 共享桥 port=8770",
    }
    say = phases.say_for_event(ev)
    assert "接通事件桥" in say
    assert "attach 共享桥 port=8770" in say
    # nothing about progress/percentage is fabricated
    assert "%" not in say
