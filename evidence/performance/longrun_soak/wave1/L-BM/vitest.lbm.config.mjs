// soak Wave2a L-BM：极简 vitest 配置（纯逻辑，node 环境，仅跑 L-BM 定向测试）。
// 不 import 'vitest/config'，避免 L-BM 目录无 node_modules 时裸包解析失败。
export default {
  test: {
    globals: true,
    environment: 'node',
    include: ['test_reports/longrun_soak/wave1/L-BM/forestAuditBound.test.ts'],
  },
}
