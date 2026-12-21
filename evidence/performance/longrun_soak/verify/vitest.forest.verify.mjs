// Verifier's own vitest config: pure logic, run the verifier's forest test only.
export default {
  test: {
    globals: true,
    environment: 'node',
    include: ['test_reports/longrun_soak/verify/forestAuditBound.verify.test.ts'],
  },
}
