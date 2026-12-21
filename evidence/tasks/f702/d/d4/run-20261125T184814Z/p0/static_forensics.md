# D4 P0 static forensics (read-only, doc-only)
file=EAS lines=10267 bytes=488578
EAS_sha256_pre=C882ED87E23D757818C6F0CB9419BE53125F61B8FBC44DE77CEA1668761C5C37

## STOP_BUSY_MIRROR_MAX_AGE_MS block
  4267: /** mirror 最大有效期（ms）：seed 之后超过此时长 ⇒ 视为不权威 ⇒ 回退 coalesced 并重播种。
  4268:  *  标定：confirm 循环 50ms×40 = 2000ms 预算（`STOP_CONFIRM_INTERVAL_MS`/`STOP_CONFIRM_ATTEMPTS`）；
  4269:  *  取 1200ms = 预算 ×0.6（留 ≥1 次回退余量，防「无 idle 事件」场景循环内始终命中旧态），
  4270:  *  且 1200ms ≫ ④b-2 实测 0.731s（b63k3）⇒ 正常停止周期内 mirror 保持权威（快路径生效）。 */
  4271: const STOP_BUSY_MIRROR_MAX_AGE_MS: number = parsePositiveMsEnv(
  4272:   process.env.EUREKA_STOP_BUSY_MIRROR_MAX_AGE_MS,
  4273:   1200
  4274: )

## value extraction
STOP_BUSY_MIRROR_MAX_AGE_MS.default_literal=1200
EXPECTED=1200  DIFF_ZERO=True

## consumer points (Date.now()-seededAt <= MAX_AGE)
  4582: Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS
  4721: Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS &&
  9660: Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS &&
  4582: Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS
  4721: Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS &&
  9660: Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS &&

## 1820ms worst-case staleness derivation
mirror_max_age_ms            = 1200  (STOP_BUSY_MIRROR_MAX_AGE_MS)
main_process_coalesce_ttl   = 120  (STOP_BUSY_COALESCE_MS, line 199-206)
bridge_micro_cache_ms       = 500  (comment: 'bypass 120ms 主进程 TTL + 桥 500ms 微缓存', e.g. 4602/4665/4874)
worst_case_staleness_ms     = 1200 + 120 + 500 = 1820
EXPECTED_1820=True

## 1200ms calibration (STOP_CONFIRM budget)
STOP_CONFIRM_INTERVAL_MS=50 STOP_CONFIRM_ATTEMPTS=40 budget_ms=2000
1200 == budget * 0.6 => True
semantic: 1200ms = mirror VALIDITY (staleness threshold), NOT a fixed wait/sleep.

## frozen-region sha256 (verbatim line ranges) — 4267-4274 lives inside mirror_4243_4540 => READ-ONLY
  mirror_4243_4540 [4243-4540] lines=298 sha256=E733A0B050DA10133AA5D1BBCCC7C7C6AEF080259D83607247E0005F603056B6
  stop_fresh_4573_4765 [4573-4765] lines=193 sha256=9D3F4C7013C74B98ACCB0E1C2EEAFEA57DB37A9A71BD6DFA38ED531452E7E199
  ttl_120ms_4942_4946 [4942-4946] lines=5 sha256=38736B688D0CA4314789529F320D0B3C4343F144EE141AD19AEA90E114499BAC
  stop_governance_6500_6700 [6500-6700] lines=201 sha256=BEAB2911E5F40665C36E37991A316D5089DD452A5EE8FF2D3CF2BB83FA344135

