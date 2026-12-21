//! 控制端点客户端（f48 E2）——读 env / descriptor → `POST /control/system-quit`（Bearer 鉴权）。
//!
//! **不变量（FC12）**：端点不可达 / 非 2xx / 缺 token / 缺 baseUrl → 返回**结构化错误**；
//! **绝不 kill、绝不假成功**。上层据错误只关闭当前 TUI 并诚实提示。
//!
//! 纯函数拆分（`resolve_from_env` / `parse_descriptor` / `join_system_quit_url` / 请求构造）
//! 便于同 crate 单测，不触网、不读全局 env。

use std::time::Duration;

/// 控制路径（E3 契约面，见 `EurekaControlEndpoint.CONTROL_SYSTEM_QUIT_PATH`）。
pub const CONTROL_SYSTEM_QUIT_PATH: &str = "/control/system-quit";

/// descriptor schema 标识（E3 契约；载荷变更须上升版本）。
pub const CONTROL_DESCRIPTOR_SCHEMA: &str = "eureka-tui-control/v1";

/// env 注入键：控制端点 baseUrl。
pub const ENV_BASE_URL: &str = "EUREKA_CONTROL_BASE_URL";
/// env 注入键：控制端点 token。
pub const ENV_TOKEN: &str = "EUREKA_CONTROL_TOKEN";
/// env 注入键：实例标识。
pub const ENV_INSTANCE_TAG: &str = "EUREKA_INSTANCE_TAG";

/// 控制端点连接超时（短：不可达要快速诚实失败，不拖住 TUI）。
const CONTROL_CONNECT_TIMEOUT_MS: u64 = 800;
/// 控制端点读超时。
const CONTROL_READ_TIMEOUT_MS: u64 = 2000;

/// 控制端点 descriptor（E3 落盘载荷；E2 消费）。
///
/// schema = [`CONTROL_DESCRIPTOR_SCHEMA`]；`pid` / `instance_tag` 仅作诊断标识，
/// 不参与鉴权（缺省容忍），**安全关键字段 = `base_url` + `token`**。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ControlDescriptor {
    pub base_url: String,
    pub token: String,
    pub instance_tag: String,
    pub pid: u64,
    pub schema: String,
}

impl ControlDescriptor {
    /// 用已解析字段构造（schema 固定为本模块契约值）。
    pub fn new(base_url: &str, token: &str, instance_tag: &str, pid: u64) -> Self {
        ControlDescriptor {
            base_url: base_url.trim().to_string(),
            token: token.trim().to_string(),
            instance_tag: instance_tag.trim().to_string(),
            pid,
            schema: CONTROL_DESCRIPTOR_SCHEMA.to_string(),
        }
    }
}

/// 控制请求失败分类。**所有变体都是诚实失败**——调用方不得据此触发 kill，
/// 也不得把任何变体当作成功。
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ControlError {
    /// 缺 baseUrl / token 等必备参数（**未联网**即返回）。
    BadRequest(String),
    /// descriptor 非法（JSON 解析失败 / schema 不匹配 / 缺必备字段）。
    BadDescriptor(String),
    /// 401/403：token 缺失或错误。
    Unauthorized(u16, String),
    /// 404：端点/路径不存在（疑端点未起或版本不符）。
    NotFound(u16, String),
    /// 502/503/504：端点/目标不可用。
    Unavailable(u16, String),
    /// 其它非 2xx 状态。
    Status(u16, String),
    /// 网络层失败（连接拒绝 / 超时 / DNS 等）——端点不可达。
    Transport(String),
}

impl std::fmt::Display for ControlError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            ControlError::BadRequest(m) => write!(f, "控制请求参数无效: {m}"),
            ControlError::BadDescriptor(m) => write!(f, "控制端点描述符无效: {m}"),
            ControlError::Unauthorized(c, m) => write!(f, "控制端点鉴权失败 ({c}): {m}"),
            ControlError::NotFound(c, m) => write!(f, "控制端点不存在 ({c}): {m}"),
            ControlError::Unavailable(c, m) => write!(f, "控制端点不可用 ({c}): {m}"),
            ControlError::Status(c, m) => write!(f, "控制端点返回错误 ({c}): {m}"),
            ControlError::Transport(m) => write!(f, "控制端点不可达: {m}"),
        }
    }
}

impl std::error::Error for ControlError {}

/// 已构造、待发送的系统退出请求（纯构造，不联网；便于单测头值/URL）。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SystemQuitRequest {
    /// 完整 URL：`<base>/control/system-quit`。
    pub url: String,
    /// `Authorization` 头值：`Bearer <token>`。
    pub auth_header: String,
}

/// `Authorization` 头值构造：`Bearer <token>`（token 前已 trim；空 token 由调用方拒绝）。
pub fn auth_header_value(token: &str) -> String {
    format!("Bearer {}", token.trim())
}

/// 拼接系统退出 URL：`<base>/control/system-quit`。
///
/// 健壮性：trim 首尾空白、去掉尾部 `/`；base 为空 → `BadRequest`。
/// baseUrl 期望形如 `http://127.0.0.1:<port>`（不含路径）。
pub fn join_system_quit_url(base_url: &str) -> Result<String, ControlError> {
    let base = base_url.trim().trim_end_matches('/');
    if base.is_empty() {
        return Err(ControlError::BadRequest("baseUrl 为空".to_string()));
    }
    Ok(format!("{base}{CONTROL_SYSTEM_QUIT_PATH}"))
}

/// 构造系统退出请求（校验 baseUrl + token，生成 URL 与 Bearer 头）。
///
/// **缺 token / 缺 baseUrl → 直接 `BadRequest`，不构造请求、不联网**
/// （这正是 FC12 的核心防线：无 token 绝不允许 POST）。
pub fn build_system_quit_request(
    descriptor: &ControlDescriptor,
) -> Result<SystemQuitRequest, ControlError> {
    let url = join_system_quit_url(&descriptor.base_url)?;
    let token = descriptor.token.trim();
    if token.is_empty() {
        return Err(ControlError::BadRequest(
            "缺少控制端点 token（拒绝未鉴权请求）".to_string(),
        ));
    }
    Ok(SystemQuitRequest {
        url,
        auth_header: auth_header_value(token),
    })
}

fn build_control_agent() -> ureq::Agent {
    ureq::AgentBuilder::new()
        .timeout_connect(Duration::from_millis(CONTROL_CONNECT_TIMEOUT_MS))
        .timeout_read(Duration::from_millis(CONTROL_READ_TIMEOUT_MS))
        .build()
}

/// `POST /control/system-quit`（Bearer 鉴权）。
///
/// 成功 = 2xx（端点已受理退出请求的回调）；其余一律映射为 [`ControlError`]。
/// **本函数不做任何 kill**；退出编排由 Electron 侧 `onSystemQuit` → C2 承载。
pub fn request_system_quit(descriptor: &ControlDescriptor) -> Result<(), ControlError> {
    // 先做本地校验：缺 token/baseUrl 在此返回，绝不联网。
    let req = build_system_quit_request(descriptor)?;
    let agent = build_control_agent();
    match agent
        .post(&req.url)
        .set("Authorization", &req.auth_header)
        .call()
    {
        Ok(resp) => {
            let status = resp.status();
            if (200..300).contains(&status) {
                Ok(())
            } else {
                // ureq 2 通常把非 2xx 归入 Err::Status；此处保守兜底。
                let body = resp.into_string().unwrap_or_default();
                Err(ControlError::Status(status, body))
            }
        }
        Err(ureq::Error::Status(code, resp)) => {
            let body = resp.into_string().unwrap_or_default();
            Err(classify_status(code, body))
        }
        Err(ureq::Error::Transport(t)) => Err(ControlError::Transport(t.to_string())),
    }
}

/// HTTP 状态码 → [`ControlError`]（诚实分类，不静默吞错）。
fn classify_status(code: u16, body: String) -> ControlError {
    match code {
        401 | 403 => ControlError::Unauthorized(code, body),
        404 => ControlError::NotFound(code, body),
        502 | 503 | 504 => ControlError::Unavailable(code, body),
        _ => ControlError::Status(code, body),
    }
}

/// 从显式 env 值解析 descriptor（纯函数；不读进程全局 env，便于单测）。
///
/// 缺 baseUrl 或 token → `BadRequest`（诚实失败，不构造半残 descriptor）。
pub fn resolve_from_env(
    base_url: Option<&str>,
    token: Option<&str>,
    instance_tag: Option<&str>,
) -> Result<ControlDescriptor, ControlError> {
    let base = base_url.map(str::trim).unwrap_or_default();
    if base.is_empty() {
        return Err(ControlError::BadRequest(format!(
            "缺少 {ENV_BASE_URL}"
        )));
    }
    let tok = token.map(str::trim).unwrap_or_default();
    if tok.is_empty() {
        return Err(ControlError::BadRequest(format!(
            "缺少 {ENV_TOKEN}（拒绝未鉴权退出请求）"
        )));
    }
    let tag = instance_tag.map(str::trim).unwrap_or_default();
    Ok(ControlDescriptor::new(base, tok, tag, 0))
}

/// 从进程环境变量解析 descriptor（`EUREKA_CONTROL_BASE_URL` / `EUREKA_CONTROL_TOKEN` /
/// `EUREKA_INSTANCE_TAG`）。
pub fn from_process_env() -> Result<ControlDescriptor, ControlError> {
    let base = std::env::var(ENV_BASE_URL).ok();
    let token = std::env::var(ENV_TOKEN).ok();
    let tag = std::env::var(ENV_INSTANCE_TAG).ok();
    resolve_from_env(base.as_deref(), token.as_deref(), tag.as_deref())
}

/// 解析 descriptor 字符串（纯函数）。
///
/// 规格：`{baseUrl, token, instanceTag, pid, schema}`，`schema` 必须为
/// [`CONTROL_DESCRIPTOR_SCHEMA`]；`baseUrl` / `token` 必备且非空。
/// 非法 JSON / schema 不匹配 / 缺必备字段 → `BadDescriptor`。
pub fn parse_descriptor(raw: &str) -> Result<ControlDescriptor, ControlError> {
    let v: serde_json::Value = serde_json::from_str(raw)
        .map_err(|e| ControlError::BadDescriptor(format!("非法 JSON: {e}")))?;

    let schema = v
        .get("schema")
        .and_then(|s| s.as_str())
        .map(str::trim)
        .ok_or_else(|| ControlError::BadDescriptor("缺少 schema 字段".to_string()))?;
    if schema != CONTROL_DESCRIPTOR_SCHEMA {
        return Err(ControlError::BadDescriptor(format!(
            "schema 不匹配: 期望 {CONTROL_DESCRIPTOR_SCHEMA}, 实际 {schema:?}"
        )));
    }

    let base_url = v
        .get("baseUrl")
        .and_then(|s| s.as_str())
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .ok_or_else(|| ControlError::BadDescriptor("缺少 baseUrl 字段".to_string()))?;
    let token = v
        .get("token")
        .and_then(|s| s.as_str())
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .ok_or_else(|| ControlError::BadDescriptor("缺少 token 字段".to_string()))?;
    let instance_tag = v
        .get("instanceTag")
        .and_then(|s| s.as_str())
        .unwrap_or_default()
        .trim()
        .to_string();
    let pid = v.get("pid").and_then(|p| p.as_u64()).unwrap_or(0);

    Ok(ControlDescriptor {
        base_url: base_url.to_string(),
        token: token.to_string(),
        instance_tag,
        pid,
        schema: schema.to_string(),
    })
}

/// `parse_descriptor` 的别名（供调用方语义化读取 descriptor 字符串）。
pub fn from_descriptor_str(raw: &str) -> Result<ControlDescriptor, ControlError> {
    parse_descriptor(raw)
}

/// 从 descriptor 文件读取并解析（E3 落盘路径由上层传入）。
pub fn from_descriptor_path(
    path: &std::path::Path,
) -> Result<ControlDescriptor, ControlError> {
    let raw = std::fs::read_to_string(path).map_err(|e| {
        ControlError::BadDescriptor(format!("读取 descriptor 失败 ({}): {e}", path.display()))
    })?;
    parse_descriptor(&raw)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{Read, Write};
    use std::net::TcpListener;

    fn desc(base_url: &str, token: &str) -> ControlDescriptor {
        ControlDescriptor::new(base_url, token, "tag-test", 4321)
    }

    /// 反事实用例开关：设 `EUREKA_E2_RED=1` 时启动（用于红先证两跑制的 RED 跑）。
    fn red_mode() -> bool {
        std::env::var("EUREKA_E2_RED").as_deref() == Ok("1")
    }

    /// 取一个当前无监听的回环端口（绑定后立即释放 → 连接会被拒绝）。
    fn closed_loopback_port() -> u16 {
        let listener = TcpListener::bind("127.0.0.1:0").expect("bind ephemeral");
        let port = listener.local_addr().expect("local_addr").port();
        drop(listener);
        port
    }

    #[test]
    fn join_url_handles_trailing_slash_and_whitespace() {
        assert_eq!(
            join_system_quit_url("http://127.0.0.1:5555").unwrap(),
            "http://127.0.0.1:5555/control/system-quit"
        );
        assert_eq!(
            join_system_quit_url("http://127.0.0.1:5555/").unwrap(),
            "http://127.0.0.1:5555/control/system-quit"
        );
        assert_eq!(
            join_system_quit_url("  http://127.0.0.1:5555//  ").unwrap(),
            "http://127.0.0.1:5555/control/system-quit"
        );
    }

    #[test]
    fn join_url_empty_base_is_bad_request() {
        assert!(matches!(
            join_system_quit_url(""),
            Err(ControlError::BadRequest(_))
        ));
        assert!(matches!(
            join_system_quit_url("   /   "),
            Err(ControlError::BadRequest(_))
        ));
    }

    #[test]
    fn missing_base_url_errors_without_network() {
        let d = desc("", "some-token");
        assert!(matches!(
            build_system_quit_request(&d),
            Err(ControlError::BadRequest(_))
        ));
        assert!(matches!(
            request_system_quit(&d),
            Err(ControlError::BadRequest(_))
        ));
    }

    #[test]
    fn missing_token_errors_without_network() {
        // GREEN 靶：无 token 必须直接失败，绝不构造/发送请求。
        let d = desc("http://127.0.0.1:5555", "");
        assert!(matches!(
            build_system_quit_request(&d),
            Err(ControlError::BadRequest(_))
        ));
        assert!(matches!(
            request_system_quit(&d),
            Err(ControlError::BadRequest(_))
        ));
        // 全空白 token 同样拒绝。
        let d2 = desc("http://127.0.0.1:5555", "   ");
        assert!(matches!(
            build_system_quit_request(&d2),
            Err(ControlError::BadRequest(_))
        ));
    }

    #[test]
    fn bearer_header_construction() {
        assert_eq!(auth_header_value("abc123"), "Bearer abc123");
        assert_eq!(auth_header_value("  abc123  "), "Bearer abc123");
        let req = build_system_quit_request(&desc("http://127.0.0.1:5555/", "tok-x")).unwrap();
        assert_eq!(req.url, "http://127.0.0.1:5555/control/system-quit");
        assert_eq!(req.auth_header, "Bearer tok-x");
    }

    #[test]
    fn descriptor_parse_valid() {
        let raw = r#"{
            "baseUrl": "http://127.0.0.1:61234",
            "token": "secret-token",
            "instanceTag": "inst-7",
            "pid": 9876,
            "schema": "eureka-tui-control/v1"
        }"#;
        let d = parse_descriptor(raw).unwrap();
        assert_eq!(d.base_url, "http://127.0.0.1:61234");
        assert_eq!(d.token, "secret-token");
        assert_eq!(d.instance_tag, "inst-7");
        assert_eq!(d.pid, 9876);
        assert_eq!(d.schema, CONTROL_DESCRIPTOR_SCHEMA);
    }

    #[test]
    fn descriptor_parse_invalid_json_errors() {
        assert!(matches!(
            parse_descriptor("{ not json "),
            Err(ControlError::BadDescriptor(_))
        ));
    }

    #[test]
    fn descriptor_parse_missing_fields_errors() {
        // 缺 token
        let no_token = r#"{"baseUrl":"http://127.0.0.1:1","schema":"eureka-tui-control/v1"}"#;
        assert!(matches!(
            parse_descriptor(no_token),
            Err(ControlError::BadDescriptor(_))
        ));
        // 缺 baseUrl
        let no_base = r#"{"token":"t","schema":"eureka-tui-control/v1"}"#;
        assert!(matches!(
            parse_descriptor(no_base),
            Err(ControlError::BadDescriptor(_))
        ));
        // 缺 schema
        let no_schema = r#"{"baseUrl":"http://127.0.0.1:1","token":"t"}"#;
        assert!(matches!(
            parse_descriptor(no_schema),
            Err(ControlError::BadDescriptor(_))
        ));
    }

    #[test]
    fn descriptor_parse_wrong_schema_errors() {
        let raw = r#"{"baseUrl":"http://127.0.0.1:1","token":"t","schema":"other/v9"}"#;
        assert!(matches!(
            parse_descriptor(raw),
            Err(ControlError::BadDescriptor(_))
        ));
    }

    #[test]
    fn resolve_from_env_ok_and_missing() {
        let d = resolve_from_env(
            Some("http://127.0.0.1:6000/"),
            Some(" tok "),
            Some(" inst-a "),
        )
        .unwrap();
        assert_eq!(d.base_url, "http://127.0.0.1:6000/");
        assert_eq!(d.token, "tok");
        assert_eq!(d.instance_tag, "inst-a");

        assert!(matches!(
            resolve_from_env(None, Some("t"), None),
            Err(ControlError::BadRequest(_))
        ));
        assert!(matches!(
            resolve_from_env(Some("http://127.0.0.1:6000"), None, None),
            Err(ControlError::BadRequest(_))
        ));
        assert!(matches!(
            resolve_from_env(Some("http://127.0.0.1:6000"), Some("   "), None),
            Err(ControlError::BadRequest(_))
        ));
    }

    #[test]
    fn unreachable_endpoint_returns_transport_error() {
        // 端点不可达 → 诚实返回 Transport/Unavailable，绝不 panic、绝不假成功。
        let port = closed_loopback_port();
        let d = desc(&format!("http://127.0.0.1:{port}"), "tok");
        match request_system_quit(&d) {
            Err(ControlError::Transport(_)) | Err(ControlError::Unavailable(_, _)) => {}
            other => panic!("expected honest transport/unavailable error, got {other:?}"),
        }
    }

    #[test]
    fn unauthorized_status_is_classified() {
        // 本地起一个只回 401 的极小端点，验证鉴权失败被诚实分类（不 kill 语义）。
        let listener = TcpListener::bind("127.0.0.1:0").expect("bind");
        let port = listener.local_addr().expect("addr").port();
        let handle = std::thread::spawn(move || {
            if let Ok((mut stream, _)) = listener.accept() {
                let mut buf = [0u8; 1024];
                let _ = stream.read(&mut buf);
                let body = "{\"ok\":false,\"error\":\"unauthorized\"}";
                let resp = format!(
                    "HTTP/1.1 401 Unauthorized\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                    body.len(),
                    body
                );
                let _ = stream.write_all(resp.as_bytes());
                let _ = stream.flush();
            }
        });
        let d = desc(&format!("http://127.0.0.1:{port}"), "wrong-token");
        let result = request_system_quit(&d);
        let _ = handle.join();
        assert!(
            matches!(result, Err(ControlError::Unauthorized(401, _))),
            "expected Unauthorized(401), got {result:?}"
        );
    }

    /// 红先证 RED（反事实）：断言「无 token 应允许构造请求成功」——此断言必须失败，
    /// 用以证明 GREEN 的「无 token → BadRequest」非恒真。仅在 `EUREKA_E2_RED=1` 时启用。
    #[test]
    fn red_counterfactual_missing_token_should_be_allowed() {
        if !red_mode() {
            return;
        }
        let d = desc("http://127.0.0.1:5555", "");
        let built = build_system_quit_request(&d);
        assert!(
            built.is_ok(),
            "RED counterfactual: 无 token 竟被拒绝，反事实不成立（本行预期失败）: {built:?}"
        );
    }
}
