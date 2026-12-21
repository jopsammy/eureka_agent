/* Eureka Prokaryon 设置页（零依赖 / 无框架 / 无 CDN）。
 *
 * 数据面（全部为既有路由，不改后端）：
 *   GET  /settings   读取 mode + config + readonly_fields
 *   GET  /telemetry  3s 轮询只读遥测
 *   PUT  /settings   提交 {mode, config:{...}}
 *
 * 安全边界：不使用浏览器端存储或 cookie，不缓存任何密钥；
 * 后端错误统一显示闭集错误码（如 EUREKA_BAD_CONFIG）。
 */
(function () {
  "use strict";

  /* 嵌入契约：外壳以 ?embed=1&theme=light|dark 传入，内页据此隐藏重复标题并套用主题。 */
  var params = new URLSearchParams(location.search);
  var embed = params.get("embed") === "1";
  var theme = params.get("theme") === "dark" ? "dark" : "light";

  document.documentElement.setAttribute("data-theme", theme);

  function applyShell() {
    if (document.body) {
      document.body.classList.toggle("embed", embed);
    }
  }

  applyShell();

  var POLL_MS = 3000;
  var ADAPTIVE_FIELDS = [
    "min_shards",
    "max_shards",
    "target_sessions_per_shard",
    "high_watermark",
    "low_watermark",
    "cooldown_ms"
  ];
  var FIELD_IDS = {
    min_shards: "min-shards",
    max_shards: "max-shards",
    target_sessions_per_shard: "target-sessions",
    high_watermark: "high-watermark",
    low_watermark: "low-watermark",
    cooldown_ms: "cooldown-ms"
  };
  var mode = "adaptive";
  var pollTimer = null;

  function q(id) {
    return document.getElementById(id);
  }

  function text(id, value) {
    var el = q(id);
    if (!el) {
      return;
    }
    el.textContent = (value === null || value === undefined || value === "") ? "–" : String(value);
  }

  function setStatus(message) {
    var el = q("status");
    if (el) {
      el.textContent = message || "";
    }
  }

  function showError(err) {
    var el = q("error");
    if (!el) {
      return;
    }
    var code = (err && err.code) ? String(err.code) : "EUREKA_UI_ERROR";
    var detail = (err && err.message) ? String(err.message) : String(err || "");
    el.textContent = code + (detail ? " · " + detail : "");
    el.hidden = false;
  }

  function clearError() {
    var el = q("error");
    if (el) {
      el.textContent = "";
      el.hidden = true;
    }
  }

  function requestJson(path, options) {
    var opts = options || {};
    opts.headers = { "Accept": "application/json" };
    opts.cache = "no-store";
    if (opts.body) {
      opts.headers["Content-Type"] = "application/json";
    }
    return fetch(path, opts).then(function (response) {
      return response.text().then(function (raw) {
        var body = null;
        if (raw) {
          try {
            body = JSON.parse(raw);
          } catch (parseError) {
            body = { code: "EUREKA_UI_BAD_JSON", message: raw.slice(0, 200) };
          }
        }
        if (!response.ok) {
          var err = body || {};
          err.status = response.status;
          err.code = err.code || ("HTTP_" + response.status);
          throw err;
        }
        return body || {};
      });
    });
  }

  function formatBytes(value) {
    var bytes = Number(value);
    if (!isFinite(bytes) || bytes <= 0) {
      return "0";
    }
    var units = ["B", "KiB", "MiB", "GiB"];
    var index = 0;
    while (bytes >= 1024 && index < units.length - 1) {
      bytes = bytes / 1024;
      index += 1;
    }
    return bytes.toFixed(index === 0 ? 0 : 1) + " " + units[index];
  }

  function applyMode(nextMode, readonlyFields) {
    mode = (nextMode === "manual") ? "manual" : "adaptive";
    var adaptive = q("mode-adaptive");
    var manual = q("mode-manual");
    if (adaptive) {
      adaptive.checked = mode === "adaptive";
    }
    if (manual) {
      manual.checked = mode === "manual";
    }
    var adaptivePanel = q("adaptive-panel");
    var manualPanel = q("manual-panel");
    if (adaptivePanel) {
      adaptivePanel.classList.toggle("is-active", mode === "adaptive");
    }
    if (manualPanel) {
      manualPanel.classList.toggle("is-active", mode === "manual");
    }
    var readonly = (readonlyFields || []).slice ? readonlyFields.slice() : [];
    ADAPTIVE_FIELDS.forEach(function (field) {
      var el = q(FIELD_IDS[field]);
      if (!el) {
        return;
      }
      var locked = mode !== "adaptive" || readonly.indexOf(field) !== -1;
      el.disabled = locked;
      el.setAttribute("aria-readonly", locked ? "true" : "false");
    });
    var nShards = q("n-shards");
    if (nShards) {
      var nLocked = mode !== "manual";
      nShards.disabled = nLocked;
      nShards.setAttribute("aria-readonly", nLocked ? "true" : "false");
    }
  }

  function renderConfig(config) {
    config = config || {};
    ADAPTIVE_FIELDS.forEach(function (field) {
      var el = q(FIELD_IDS[field]);
      if (el && config[field] !== undefined && config[field] !== null) {
        el.value = String(config[field]);
      }
    });
    var nShards = q("n-shards");
    if (nShards && config.n_shards !== undefined && config.n_shards !== null) {
      nShards.value = String(config.n_shards);
    }
  }

  function renderTelemetry(telemetry) {
    telemetry = telemetry || {};
    var shards = telemetry.shards || {};
    text("ro-N", telemetry.N);
    text("ro-sessions-per-process", telemetry.sessions_per_process);
    text("ro-rss", formatBytes(telemetry.rss_bytes));
    text("ro-shards-current", shards.current);
    text("ro-shards-min", shards.min);
    text("ro-shards-max", shards.max);
    text("ro-shards-target", shards.target);
    text("ro-scale-count", telemetry.scale_count);
    text("ro-migration-count", telemetry.migration_count);
  }

  function loadSettings() {
    return requestJson("/settings").then(function (payload) {
      clearError();
      renderConfig(payload.config || {});
      applyMode(payload.mode, payload.readonly_fields || []);
      if (payload.telemetry) {
        renderTelemetry(payload.telemetry);
      }
      setStatus("已加载 · mode=" + mode);
      return payload;
    }).catch(function (err) {
      showError(err);
      setStatus("加载失败");
    });
  }

  function loadTelemetry() {
    return requestJson("/telemetry").then(function (payload) {
      renderTelemetry(payload);
      return payload;
    }).catch(function (err) {
      showError(err);
    });
  }

  function numberValue(id) {
    var el = q(id);
    if (!el) {
      return null;
    }
    var raw = String(el.value).trim();
    if (raw === "") {
      return null;
    }
    var value = Number(raw);
    return isFinite(value) ? value : null;
  }

  function buildPayload() {
    var config = {};
    if (mode === "manual") {
      var n = numberValue("n-shards");
      if (n === null) {
        throw { code: "EUREKA_BAD_CONFIG", message: "n_shards 必须是整数" };
      }
      config.n_shards = n;
    } else {
      ADAPTIVE_FIELDS.forEach(function (field) {
        var value = numberValue(FIELD_IDS[field]);
        if (value === null) {
          throw { code: "EUREKA_BAD_CONFIG", message: field + " 必须是数值" };
        }
        config[field] = value;
      });
    }
    return { mode: mode, config: config };
  }

  function save() {
    clearError();
    var payload;
    try {
      payload = buildPayload();
    } catch (bad) {
      showError(bad);
      setStatus("未提交：本地校验失败");
      return Promise.resolve(false);
    }
    setStatus("提交中…");
    return requestJson("/settings", {
      method: "PUT",
      body: JSON.stringify(payload)
    }).then(function (result) {
      renderConfig((result && result.config) || {});
      applyMode((result && result.mode) || mode, (result && result.readonly_fields) || []);
      setStatus("已保存 · mode=" + mode);
      return loadTelemetry().then(function () { return true; });
    }).catch(function (err) {
      showError(err);
      setStatus("保存失败");
      return false;
    });
  }

  function bind() {
    var adaptive = q("mode-adaptive");
    var manual = q("mode-manual");
    if (adaptive) {
      adaptive.addEventListener("change", function () {
        if (adaptive.checked) {
          applyMode("adaptive", []);
        }
      });
    }
    if (manual) {
      manual.addEventListener("change", function () {
        if (manual.checked) {
          applyMode("manual", ADAPTIVE_FIELDS);
        }
      });
    }
    var saveButton = q("save");
    if (saveButton) {
      saveButton.addEventListener("click", function () { save(); });
    }
    var reloadButton = q("reload");
    if (reloadButton) {
      reloadButton.addEventListener("click", function () {
        loadSettings();
        loadTelemetry();
      });
    }
  }

  function startPolling() {
    if (pollTimer !== null) {
      clearInterval(pollTimer);
    }
    pollTimer = setInterval(function () {
      loadTelemetry();
    }, POLL_MS);
  }

  document.addEventListener("DOMContentLoaded", function () {
    applyShell();
    bind();
    loadSettings();
    startPolling();
  });
})();
