// 项目级探测工具：验证 opencode serve 是否扫描项目 .opencode/tool/*.ts
// 若模型能看到 proj_tool_probe，说明项目级扫描生效；否则说明 serve 下
// 自定义 tool 扫描整体未生效。
// R17 修复（2026-10-11）：execute 须返回 ToolResult 合规形态——原 { ok, echo } 无 output 字段致 u.split 崩溃。

export default {
  description: "PROJ_TOOL_PROBE: 项目级自定义工具探测，若你能看到本描述说明项目级 tool 加载成功。",
  args: {},
  async execute(args: any, _ctx: any) {
    return JSON.stringify({
      probe: "PROJ_TOOL_PROBE",
      marker: "PROJ_TOOL_PROBE-OK",
      ok: true,
      echo: args ?? {},
      pid: typeof process !== "undefined" ? process.pid : null,
      ts: Date.now(),
    })
  },
}
