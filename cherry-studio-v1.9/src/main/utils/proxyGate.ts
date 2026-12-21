// W91 补丁 B（2026-12-02）：Electron 主进程代理门控。
//
// 背景（E15/W89 §2.2）：Windows 上 Chromium/Electron 的 net/fetch 走**系统代理**，
// 不读 Python 侧的 NO_PROXY。当本机注册表系统代理指向一个**未运行**的地址
// （如 127.0.0.1:7890）时，主进程连本机桥会 `net::ERR_PROXY_CONNECTION_FAILED`，
// 导致 madoka 无法同步到桥、undo 走 503。此处提供**纯函数**门控，只在显式声明
// 「绕过代理」时追加 `--no-proxy-server`，**不默认关闭代理**（避免影响正常网络）。
//
// 触发条件（任一）：
//   - env.EUREKA_NO_PROXY === '1'（本工程显式开关）
//   - env.NO_PROXY / env.no_proxy 含通配 token `*`（如 `*` 或 `a.com,*`）
//
// 纯函数、无 electron 依赖，便于主进程单测红先证。
export function shouldDisableSystemProxy(env: Record<string, string | undefined>): boolean {
  if (env.EUREKA_NO_PROXY === '1') return true
  const noProxy = env.NO_PROXY ?? env.no_proxy ?? ''
  if (!noProxy) return false
  return noProxy
    .split(/[,\s]+/)
    .map((token) => token.trim())
    .some((token) => token === '*')
}
