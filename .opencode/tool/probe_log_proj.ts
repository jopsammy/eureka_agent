// 带内探针（项目级）：模块顶层 console.log 在 import 时立即执行
// 若 serve 扫描并 import 了本文件，serve stdout 会出现 [PROBE-LOG-PROJ]
// R17 修复（2026-10-11）：execute 须返回 ToolResult 合规形态（string 或 { output: string }）——
// 原返回 { ok, echo } 无 output 字段 ⇒ registry 取 result.output=undefined → truncate text.split 崩溃（u.split）。
console.log("[PROBE-LOG-PROJ] tool module loaded pid=" + (typeof process !== "undefined" ? process.pid : "?"))
export default {
  description: "PROBE-LOG-PROJ: 带内探针工具（项目级，若你能看到说明项目 tool 扫描+import 成功）",
  args: {},
  async execute(args: any, _ctx: any) {
    return JSON.stringify({
      probe: "PROBE-LOG-PROJ",
      marker: "PROBE-LOG-PROJ-OK",
      ok: true,
      echo: args ?? {},
      pid: typeof process !== "undefined" ? process.pid : null,
      ts: Date.now(),
    })
  },
}
