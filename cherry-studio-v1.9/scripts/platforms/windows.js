// Windows 平台 profile（已适配，supported:true）
//
// 契约正本见同目录 README.md。字段含义：
//   id               平台名（与 before-pack 传入的 platformName 同名）
//   supported        true = 可 staging / 打包
//   missing          未闭合缺口（supported:true 时必须为空）
//   manifestPlatform runtime/manifest.json 的 platform 字段
//   runtime          各组件布局（python / node / git / llama / tui / installer）
//   required         平台专属必检（[label, rel]，与 shared.required 合并去重后 = Windows 完整必检清单）
//   stage            null = 沿用 before-pack.js 内置 staging 流程（Windows 参考实现；行为零变更）
//
// Windows 的完整必检清单 = shared.required（13 条，跨平台） + 本文件 required（21 条，Windows 专属）
//                          = 34 条，与 before-pack.js 历史内联 required 数组逐条等价（selftest.js 钉死）。
module.exports = {
  id: 'windows',
  supported: true,
  missing: [],
  manifestPlatform: 'win32-x64',
  runtime: {
    python: {
      dir: 'python',
      // 注意：bin 是「相对 RUNTIME_ROOT」的真实落点（Windows embeddable 无 bin/ 子目录；
      // 见 src/main/services/runtime/runtimePaths.ts bundledToolPath：win = python/python.exe）。
      bin: 'python/python.exe',
      sitePackages: 'python/Lib/site-packages',
      nativeSuffix: '.cp313-win_amd64.pyd',
      pth: 'python/python313._pth'
    },
    node: { dir: 'node', bin: 'node/node.exe' },
    git: {
      dir: 'git',
      bin: 'git/cmd/git.exe',
      required: true, // 随包 MinGit：缺则 fail-loud（EUREKA_ALLOW_SYSTEM_GIT=1 仅显式绕过）
      extras: ['git/usr/bin/sh.exe', 'git/usr/bin/bash.exe', 'git/usr/bin/msys-2.0.dll', 'git/tmp']
    },
    llama: { backends: ['cpu', 'cuda', 'vulkan'], bin: 'llama-server.exe' },
    tui: { bin: 'eureka-tui.exe' },
    installer: {
      vcRedist: { path: 'bin/vc_redist.x64.exe', minBytes: 1048576 }
    }
  },
  required: [
    ['python', 'python/python.exe'],
    ['node', 'node/node.exe'],
    ['python yaml', 'python/Lib/site-packages/yaml/__init__.py'],
    ['python yaml native', 'python/Lib/site-packages/yaml/_yaml.cp313-win_amd64.pyd'],
    ['python _yaml', 'python/Lib/site-packages/_yaml/__init__.py'],
    ['python pydantic', 'python/Lib/site-packages/pydantic/__init__.py'],
    ['python pydantic_core', 'python/Lib/site-packages/pydantic_core/__init__.py'],
    ['python pydantic_core native', 'python/Lib/site-packages/pydantic_core/_pydantic_core.cp313-win_amd64.pyd'],
    ['python typing_inspection', 'python/Lib/site-packages/typing_inspection/__init__.py'],
    ['python annotated_types', 'python/Lib/site-packages/annotated_types/__init__.py'],
    ['python typing_extensions', 'python/Lib/site-packages/typing_extensions.py'],
    ['modules/模块14 native pyd', 'modules/模块14_崔判官系统/cui/native/_cui_native.cp313-win_amd64.pyd'],
    ['llama/cpu', 'llama/cpu/llama-server.exe'],
    ['llama/vulkan', 'llama/vulkan/llama-server.exe'],
    ['llama/cuda', 'llama/cuda/llama-server.exe'],
    ['vc_redist', 'bin/vc_redist.x64.exe'],
    // P-28 选 D：MinGit 自带 GNU bash（sh.exe 实为 bash）+ usr/bin + msys + tmp 必检
    ['git cmd', 'git/cmd/git.exe'],
    ['git sh', 'git/usr/bin/sh.exe'],
    ['git bash', 'git/usr/bin/bash.exe'],
    ['git msys', 'git/usr/bin/msys-2.0.dll'],
    ['git tmp', 'git/tmp']
  ],
  stage: null
}
