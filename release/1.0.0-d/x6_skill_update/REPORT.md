# X6 packaging skill 1.0.0-d update evidence

- Date: 2026-12-19
- Target: `.opencode/skills/X6-eureka-packaging-intent/SKILL.md`
- Change doc: `.trae/documents/20261215_模块0_打包意图skill.md`
- Scope: §1 I-21 / §2 A35 / §3 1.0.0-d fact / §4.4 item 15 / §5 P-49 / §6.2 changelog (old facts preserved)

## Line count gate

Command:
```powershell
$p='.opencode/skills/X6-eureka-packaging-intent/SKILL.md'
$t=[IO.File]::ReadAllText($p)
([regex]::Matches($t,"`n")).Count
```

Result: `497` (gate: <=500)

## Required self-proof grep

Command:
```powershell
$p='.opencode/skills/X6-eureka-packaging-intent/SKILL.md'
$t=[IO.File]::ReadAllText($p)
foreach($k in '1.0.0-d','3072','RESOURCE_POLICY_VERSION','--replace-stale-policy','spawn_gate_denied'){
  "$k=$(([regex]::Matches($t,[regex]::Escape($k))).Count)"
}
```

Result (see captured output in final report): all five tokens present.

## Facts recorded

- 1.0.0-d setup: `cherry-studio-v1.9/dist/Eureka-Agent-1.0.0-d-x64-setup.exe` 806,530,825B mtime 18:40:26 sha256 `dcd788b8a23dab1e901b666f92c066e5fe1c412f54821cbb25a0f61b0b586076` VersionInfo 1.0.0-d; preflight 332/0/0; pack rc=0 373.19s; dist top 3; old c archive `release_1_0_0_d/dist_1.0.0-c_archive`.
- Runtime gate alignment: kernel_guardian MIN_AVAIL_MB/MIN_SPAWN_AVAIL_MB=3072, RESOURCE_WARN_MB=6144, RESOURCE_POLICY_VERSION=2; guard record/status add resourcePolicyVersion/spawnGateMb/warnBelowMb; F34-hang/standalone/eureka-standalone/aux default 3072; AEP pool/autoscaler + search_manifest 6144 kept for scaling/search throttle.
- Stale detached guardian replacement: cold start appends `--replace-stale-policy` via `KernelRuntimeProvider.buildColdStartArgs`; `u0_kernel_standalone --replace-stale-policy` exact-PID stop_flow old policy<2 guard, failure -> `legacy_guard_stop_failed` (no double spawn); E2E must include dummy cmdline `kernel_guardian` + legacy record and clean its own PID.
- Post-pack check: do not look only at UI resource gate; import constants through win-unpacked Python and grep `--replace-stale-policy` text; preflight != runtime threshold consistency.
- Diagnostics zip loop: kernel guardian events + guard record + `_pth` + deploy diagnostics locate "桥 ok/kernel warming"; AEP/search 6144 must not be misread as startup gate.
- Residuals: install/first-launch/clean-machine/signing unverified; AEP settings can override; NSIS raw does not hit compressed 8GB text.
