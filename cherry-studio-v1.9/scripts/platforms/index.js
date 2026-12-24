// 平台运行时适配查表（2026-12-23 新增）
// 目的：让 mac/linux 适配者各写各的文件（platforms/<os>.js），零冲突；
//       每个 adapter 形如 { id, supported, missing: string[], stage: (({platformName}) => void) | null }。
// 约定：stage 为 null 表示沿用 before-pack.js 内既有 Windows 实现（行为零变更）。
const map = {
  windows: './windows',
  darwin: './darwin',
  mac: './darwin',
  linux: './linux'
}

function get(platformName) {
  const key = String(platformName || '').toLowerCase()
  if (!Object.prototype.hasOwnProperty.call(map, key)) {
    return { id: platformName, supported: false, missing: ['no adapter file'], stage: null }
  }
  return require(map[key])
}

module.exports = { get, map }
