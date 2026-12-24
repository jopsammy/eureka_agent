// macOS / darwin 平台 profile（darwin 与 mac 共用；未适配：supported:false）
//
// 契约正本见同目录 README.md。
// supported:false ⇒ before-pack.js 的 stageRuntimeBundle 会 fail-loud 并把下面 missing 全量列出。
// 适配者：① 照目标机实测填全 runtime / required；② 实现 stage(api)；③ 清空 missing 并置 supported:true；
// ④ 跑 `node scripts/platforms/selftest.js`。本文件是 macOS 适配者的独占写面。
//
// 路径约定取自 src/main/services/runtime/runtimePaths.ts（bundledToolPath / llamaBackendPath）：
//   python → python/bin/python3 ；node → node/bin/node ；git → git/bin/git ；
//   llama → llama/<backend>/llama-server ；tui → eureka-tui（无扩展名）
module.exports = {
  id: 'darwin',
  supported: false,
  missing: [
    'python 运行时来源（需 python-build-standalone darwin，现仅 Windows embeddable zip）',
    'python 三方依赖（resources/vendor/python-deps 目前只有 win_amd64 的 .pyd，需 darwin 版）',
    'node 运行时（需 darwin 版 node tarball；.nodejs/ 目前只有 node-v24.11.1-win-x64.zip）',
    'git 随包（MinGit 为 Windows 专用；macOS 需另定，如走系统 git → 把 runtime.git.required 置 false 或随包分发）',
    'llama.cpp 二进制（需 darwin/metal 版 llama-server，现只 staging Windows exe）',
    'eureka-tui 二进制（需在 macOS 上 cargo build --release 生成 eureka-tui）',
    'stage() 实现（当前 stage:null，runtime staging 仍硬编码 Windows 路径与 .exe/.pyd 断言）',
    '签名/公证链（electron-builder.yml 的 mac.notarize:false；未适配）',
    '安装器链（NSIS / vc_redist.x64.exe 仅 Windows；mac 的 dmg/zip 产物链未适配）'
  ],
  manifestPlatform: 'darwin-x64',
  runtime: {
    python: {
      dir: 'python',
      bin: 'python/bin/python3',
      sitePackages: 'python/lib/python3.13/site-packages', // 待目标机实测（python-build-standalone 布局可能为 lib/python3.x/site-packages）
      nativeSuffix: '.cpython-313-darwin.so', // 待目标机实测
      pth: null // 非 Windows embeddable 无 ._pth
    },
    node: { dir: 'node', bin: 'node/bin/node' },
    git: { dir: 'git', bin: 'git/bin/git', required: false, extras: [] },
    llama: { backends: ['cpu', 'cuda', 'vulkan'], bin: 'llama-server' },
    tui: { bin: 'eureka-tui' },
    installer: {} // 无 vc_redist；安装器/签名要求见上面 missing
  },
  // 平台专属必检草案（待目标机实测后按实际布局改写；与 shared.required 合并去重）
  required: [
    ['python', 'python/bin/python3'],
    ['node', 'node/bin/node'],
    ['llama/cpu', 'llama/cpu/llama-server'],
    ['llama/cuda', 'llama/cuda/llama-server'],
    ['llama/vulkan', 'llama/vulkan/llama-server']
  ],
  stage: null
}
