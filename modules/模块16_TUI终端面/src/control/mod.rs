//! f48「GUI 托盘感知与退出治理」· E2：module16 TUI 的本地控制端点客户端。
//!
//! 定位（`topology §九 E2`）：TUI 选「彻底关 eureka 系统」后，经本模块向拥有该实例的
//! Electron 控制端点（E3，`EurekaControlEndpoint.ts`）`POST /control/system-quit` 发起
//! 退出请求。**本模块只发请求，绝不做任何 kill**——kill 语义归 C2/C3；失败一律诚实返回，
//! 由上层（E1）仅关闭当前 TUI 并给出提示（FC12）。
//!
//! 契约来源：`cherry-studio-v1.9/src/main/services/EurekaControlEndpoint.ts`
//! - 端点只绑 `127.0.0.1`，路径 `/control/system-quit`；
//! - 鉴权：`Authorization: Bearer <token>`（或自定义头 `x-eureka-control-token`，本客户端用 Bearer）；
//! - descriptor schema `eureka-tui-control/v1`，字段 `{baseUrl, token, instanceTag, pid, schema}`；
//! - env 注入键 `EUREKA_CONTROL_BASE_URL` / `EUREKA_CONTROL_TOKEN` / `EUREKA_INSTANCE_TAG`。
//!
//! 证据：`test_reports/gui-tray-lifecycle/fc10/`、`.../fc12/`（E2 主承载 FC12）。

pub mod client;

pub use client::{
    auth_header_value, build_system_quit_request, from_descriptor_path, from_descriptor_str,
    from_process_env, join_system_quit_url, parse_descriptor, request_system_quit,
    resolve_from_env, ControlDescriptor, ControlError, SystemQuitRequest,
    CONTROL_DESCRIPTOR_SCHEMA, CONTROL_SYSTEM_QUIT_PATH, ENV_BASE_URL, ENV_INSTANCE_TAG, ENV_TOKEN,
};
