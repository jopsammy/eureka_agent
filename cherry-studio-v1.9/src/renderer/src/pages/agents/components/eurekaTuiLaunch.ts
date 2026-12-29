/**
 * f42-BTN（2026-11-26 人类反馈「点击不好使 + 字太多，精简，直接拉起」）：
 * GUI 一键拉起 TUI 的**纯逻辑**（无 React/DOM 依赖——便于 node 环境单测/红先证）。
 *
 * 关键：`launchTui` 是按钮 onClick 的核心——点击路径**必须**调用 `api.spawn()`。
 * 语义：GUI「人点拉起」= 人类起源（主进程侧 `--surface-origin human:gui` → root_gui）。
 *
 * 变更档：.trae/documents/20261126_模块0_f42cherry深链与一键拉起.md
 */
export const TUI_TOAST_KEY = 'eureka-tui-spawn-status'
// 多开语义（2026-12-08 人类指令「每按一次就多开一个 tui」）：按钮=新建，每次点击新建一个窗口。
export const TUI_LABEL = '新建 TUI'
export const TUI_TOOLTIP = '新建一个 TUI 窗口（每点击一次多开一个；人类起源 · 可裁决）'

export type SpawnEnvelope =
  | { success: boolean; data?: { pid: number; bridgeUrl?: string; surfaceOrigin?: string; args?: string[] }; error?: string }
  | undefined

export interface TuiSpawnPayload {
  workspaceRoot?: string
  /** 当前会话模型绑定（`provider:modelId`）；TUI 新建会话沿用（否则落到 TUI 写死默认）。 */
  model?: string
}

export interface TuiApiLike {
  spawn: (payload?: TuiSpawnPayload) => Promise<SpawnEnvelope>
}
export interface ToastLike {
  info?: (o: unknown) => void
  success?: (o: unknown) => void
  error?: (o: unknown) => void
}

/** 失败原因压短（toast 保持精简）。 */
export function shorten(s: string, max = 20): string {
  return s.length > max ? `${s.slice(0, max)}…` : s
}

/** 初始工程仓载荷纯 helper：trim 后非空才产出 `{ workspaceRoot }`；空/空白/缺省 → undefined（不传参）。 */
export function resolveTuiSpawnPayload(
  workspaceRoot?: string | null,
  model?: string | null
): TuiSpawnPayload | undefined {
  const payload: TuiSpawnPayload = {}
  if (typeof workspaceRoot === 'string') {
    const root = workspaceRoot.trim()
    if (root) payload.workspaceRoot = root
  }
  // 模型绑定：仅非空 `provider:modelId` 才注入（单段/空白 → 不传，TUI 用其默认）。
  if (typeof model === 'string') {
    const raw = model.trim()
    const idx = raw.indexOf(':')
    if (idx > 0 && idx < raw.length - 1 && raw.slice(0, idx).trim() && raw.slice(idx + 1).trim()) {
      payload.model = raw
    }
  }
  return Object.keys(payload).length > 0 ? payload : undefined
}

/**
 * 单击拉起逻辑（纯函数）：成功返回 pid，失败返回短原因；不静默、不假成功。
 * 三段式 toast 保留但短：「拉起中…」→「已新建 TUI」（pid）／「拉起失败」（短原因）。
 * 多开（2026-12-08）：按钮=「新建 TUI」，每次点击新建一个独立 TUI 窗口。
 * 2026-12-17 BK：可选 `{ workspaceRoot }`——有非空根调 `api.spawn({ workspaceRoot })`，无则调 `api.spawn()`。
 */
export async function launchTui(
  api: TuiApiLike | undefined | null,
  toast: ToastLike | undefined,
  opts?: { workspaceRoot?: string; model?: string }
): Promise<{ ok: boolean; pid?: number; error?: string }> {
  if (!api) {
    toast?.error?.({ key: TUI_TOAST_KEY, title: '拉起失败', description: 'IPC 不可用' })
    return { ok: false, error: 'IPC 不可用' }
  }
  toast?.info?.({ key: TUI_TOAST_KEY, title: '拉起中…', timeout: 0 })
  try {
    const payload = resolveTuiSpawnPayload(opts?.workspaceRoot, opts?.model)
    const res = payload ? await api.spawn(payload) : await api.spawn()
    if (res?.success && res.data) {
      toast?.success?.({ key: TUI_TOAST_KEY, title: '已新建 TUI', description: `pid ${res.data.pid}` })
      return { ok: true, pid: res.data.pid }
    }
    const msg = res?.error ?? '未知原因'
    toast?.error?.({ key: TUI_TOAST_KEY, title: '拉起失败', description: shorten(msg) })
    return { ok: false, error: msg }
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e)
    toast?.error?.({ key: TUI_TOAST_KEY, title: '拉起失败', description: shorten(msg) })
    return { ok: false, error: msg }
  }
}
