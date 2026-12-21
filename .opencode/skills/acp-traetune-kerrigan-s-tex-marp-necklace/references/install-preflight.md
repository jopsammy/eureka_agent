# 环境预检与安装策略 / Install Preflight & Strategy

> 所属 Skill：`acp-traetune-kerrigan-s-tex-marp-necklace`
> 生成日期：2026-06-08
> 用途：定义 LaTeX / Marp 排版工程链路所需的最小环境依赖，以及"新写路径"与"增量修改路径"在环境预检上的分流规则。

---

## 一、触发条件：仅新写触发

### 1.1 硬性分流规则

环境预检**仅在新写路径下触发**，增量修改路径必须跳过。

| 路径 | 环境预检 | 说明 |
|------|---------|------|
| **路径 A：LaTeX 从零撰写** | **是（必须执行）** | Step 2 执行本文件全部预检流程 |
| **路径 E：Marp 从零撰写** | **是（必须执行）** | Step 2 执行本文件全部预检流程 |
| **路径 B：LaTeX 增量修改** | **否（跳过）** | Step 1 直接读取目标文件 + FAQ |
| **路径 C：LaTeX 格式问题修复** | **否（跳过）** | Step 1 直接查 FAQ + 能力披露链 |
| **路径 D：LaTeX 结构治理** | **否（跳过）** | Step 1 直接读 capability-map → AskUserQuestion |
| **路径 F：Marp 增量修改** | **否（跳过）** | Step 1 直接读取目标文件 + FAQ |
| **路径 G：Marp 格式问题修复** | **否（跳过）** | Step 1 直接查 FAQ + 能力披露链 |
| **路径 H：Marp 结构治理** | **否（跳过）** | Step 1 直接读 capability-map → AskUserQuestion |

### 1.2 增量修改路径显式声明

增量修改路径的第一步是"读取目标文件 + FAQ"。

> 当执行者进入增量修改路径（B/C/D/F/G/H）时，必须在 note 或诊断草稿中显式写入以下声明：
>
> ```
> 本路径为增量修改路径，已确认跳过环境预检。
> 如怀疑环境问题导致故障，请手动重新运行新写路径的预检流程。
> ```

---

## 二、预检三层模型

环境预检覆盖三个独立工具链，按依赖顺序自上而下检查：

```
Python 环境
  └── LaTeX 工具链（xelatex + biber）
  └── Marp 工具链（Node.js + npm + Marp CLI）
```

- **Python**：格式校验脚本 `format_guard.py` 的运行依赖，**零第三方库**（仅用标准库），任何 Python 3.6+ 即可。LaTeX 和 Marp 新写路径都需检查。
- **LaTeX 工具链**：仅 LaTeX 新写路径（路径 A）需检查。Marp 路径不检查。
- **Marp 工具链**：仅 Marp 新写路径（路径 E）需检查。LaTeX 路径不检查。

---

## 三、Python 环境检查

### 3.1 检查命令

```powershell
python --version
```

**预期输出：（任意 3.6+ 版本均通过）**

```
Python 3.12.4
```

或

```
Python 3.11.9
```

### 3.2 安装策略

Python 不存在时，通过 winget 安装。

#### 原生源（网络通畅时优先）

```powershell
winget install Python.Python.3.12
```

安装后重新打开 PowerShell，验证：

```powershell
python --version
```

**预期输出：**

```
Python 3.12.x
```

#### 清华源说明

Python 官方不推荐通过镜像源安装 Python 本体（pip 包可配镜像，但 Python 解释器建议走 winget 原生源）。如需加速 pip 包安装，可配置：

```powershell
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

> 本 skill 的 `format_guard.py` 脚本**零第三方依赖**，无需配置 pip 镜像源即可运行。

### 3.3 检查结果记录

| 检查项 | 通过条件 | 实际结果 | 状态 |
|--------|---------|---------|------|
| Python 版本 | ≥ 3.6 | （填写 `python --version` 输出） | 通过 / 未安装 |

---

## 四、LaTeX 工具链检查

> 本节仅 LaTeX 新写路径（路径 A）需执行。Marp 路径不检查。

### 4.1 检查命令

```powershell
xelatex --version
```

**预期输出（MiKTeX）：**

```
MiKTeX-XeTeX 4.16 (0.9999.7) (MiKTeX 24.4)
```

或（TeX Live）：

```
XeTeX 3.141592653-2.6-0.999995 (TeX Live 2024)
```

```powershell
biber --version
```

**预期输出：**

```
biber version: 2.20
```

### 4.2 安装策略

#### 原生源（网络通畅时优先）

**方式一：winget（推荐）**

```powershell
winget install MiKTeX.MiKTeX
```

**方式二：Chocolatey（备选）**

```powershell
choco install miktex
```

安装完成后，**关闭并重新打开 PowerShell**，验证：

```powershell
xelatex --version
biber --version
```

**预期输出：**

```
MiKTeX-XeTeX 4.x (...)
biber version: 2.x
```

> 注意：MiKTeX 首次编译时会自动弹出包安装对话框。如需静默模式，可在 MiKTeX Console 中将"自动安装缺失包"设为"是"。

#### 清华源（国内特殊网络环境）

MiKTeX 本体通过 winget/choco 安装（与原生源相同），但包管理器内的宏包仓库切换清华镜像：

1. 打开 MiKTeX Console
2. 进入 `Settings` → `Packages` → 点击 `Change...`
3. 选择 `Packages shall be installed from a remote package repository`
4. 在 `Connection Settings` 中点击 `Change...`
5. 选择中国大陆镜像：
   - 清华大学：`https://mirrors.tuna.tsinghua.edu.cn/CTAN/systems/win32/miktex/tm/packages/`
   - 或中科大：`https://mirrors.ustc.edu.cn/CTAN/systems/win32/miktex/tm/packages/`

> MiKTeX 宏包仓库切换后，编译时自动下载宏包将走清华源，大幅加速首次编译。

**手动添加镜像（命令行）**：

```powershell
mpm --set-repository=https://mirrors.tuna.tsinghua.edu.cn/CTAN/systems/win32/miktex/tm/packages/
```

验证镜像生效：

```powershell
mpm --list-repositories
```

**预期输出（含清华源地址）：**

```
https://mirrors.tuna.tsinghua.edu.cn/CTAN/systems/win32/miktex/tm/packages/ (active)
```

### 4.3 编译链完整性验证（安装后必查）

以下命令验证编译链可正常启动：

```powershell
xelatex --version
```

**预期输出：**

```
MiKTeX-XeTeX 4.x (...) 或 XeTeX 3.x (...)
```

> 仅验证可执行文件存在与基本启动，不执行实际编译。完整编译验证在骨架搭建完成后进行。

### 4.4 检查结果记录

| 检查项 | 通过条件 | 实际结果 | 状态 |
|--------|---------|---------|------|
| xelatex | `xelatex --version` 正常输出 | （填写输出） | 通过 / 未安装 |
| biber | `biber --version` 正常输出 | （填写输出） | 通过 / 未安装 |

---

## 五、Marp 工具链检查

> 本节仅 Marp 新写路径（路径 E）需执行。LaTeX 路径不检查。

### 5.1 检查命令

```powershell
node --version
```

**预期输出：**

```
v20.14.0
```

（v18 LTS 及以上均可）

```powershell
npm --version
```

**预期输出：**

```
10.8.1
```

```powershell
marp --version
```

**预期输出：**

```
@marp-team/marp-cli v4.0.0 (w/ @marp-team/marp-core v4.0.0)
```

### 5.2 安装策略

#### 原生源（网络通畅时优先）

**Step 1：安装 Node.js（含 npm）**

```powershell
winget install OpenJS.NodeJS.LTS
```

安装后**关闭并重新打开 PowerShell**，验证：

```powershell
node --version
npm --version
```

**预期输出：**

```
v22.x.x
10.x.x
```

**Step 2：安装 Marp CLI**

```powershell
npm install -g @marp-team/marp-cli
```

验证：

```powershell
marp --version
```

**预期输出：**

```
@marp-team/marp-cli v4.x.x (w/ @marp-team/marp-core v4.x.x)
```

#### 清华源（国内特殊网络环境）

**Step 1：安装 Node.js**

```powershell
winget install OpenJS.NodeJS.LTS
```

安装后**关闭并重新打开 PowerShell**。

**Step 2：配置 npm 清华镜像源**

```powershell
npm config set registry https://registry.npmmirror.com
```

验证镜像源配置：

```powershell
npm config get registry
```

**预期输出：**

```
https://registry.npmmirror.com
```

**Step 3：安装 Marp CLI（自动走清华镜像源）**

```powershell
npm install -g @marp-team/marp-cli
```

验证：

```powershell
marp --version
```

**预期输出：**

```
@marp-team/marp-cli v4.x.x (w/ @marp-team/marp-core v4.x.x)
```

> 一旦 npm registry 配置为清华源，所有 `npm install` 命令（包括 `-g` 全局安装）将自动走镜像，无需重复配置。

### 5.3 检查结果记录

| 检查项 | 通过条件 | 实际结果 | 状态 |
|--------|---------|---------|------|
| Node.js | `node --version` 输出 v18+ | （填写输出） | 通过 / 未安装 |
| npm | `npm --version` 随 Node.js 自带 | （填写输出） | 通过 / 未安装 |
| Marp CLI | `marp --version` 正常输出 | （填写输出） | 通过 / 未安装 |

---

## 六、源选择策略

### 6.1 选择条件

| 条件 | 推荐源 | 说明 |
|------|--------|------|
| 网络通畅（无 GFW 干扰） | **原生源** | winget / npm 默认 registry / MiKTeX 默认仓库 |
| 国内特殊网络环境（下载慢 / 超时 / 连接被重置） | **清华源** | npm 切 `npmmirror.com` / MiKTeX 切 tuna 镜像 |

### 6.2 源选择速查表

| 工具 | 原生源命令 / 地址 | 清华源命令 / 地址 |
|------|-----------------|-------------------|
| Python | `winget install Python.Python.3.12` | 不推荐镜像安装 Python 本体；pip 包可配 `https://pypi.tuna.tsinghua.edu.cn/simple` |
| LaTeX (MiKTeX) | `winget install MiKTeX.MiKTeX`（默认仓库） | `mpm --set-repository=https://mirrors.tuna.tsinghua.edu.cn/CTAN/systems/win32/miktex/tm/packages/` |
| Node.js | `winget install OpenJS.NodeJS.LTS` | 同原生源；npm 安装后切镜像 |
| npm registry | 默认 `https://registry.npmjs.org` | `npm config set registry https://registry.npmmirror.com` |
| Marp CLI | `npm install -g @marp-team/marp-cli`（走 npm 默认源） | `npm install -g @marp-team/marp-cli`（已切清华源后自动走镜像） |

---

## 七、新写路径预检清单（Checklist）

> 以下清单**仅在新写路径（路径 A / 路径 E）下执行**。增量修改路径执行者必须跳过本节。

### 7.1 通用（LaTeX 和 Marp 新写路径均需）

- [ ] **Python 版本**：`python --version` 输出 ≥ 3.6
  - 未安装：`winget install Python.Python.3.12`
- [ ] 确认 `format_guard.py` 脚本可访问：
  ```powershell
  python scripts/format_guard.py --help
  ```
  （仅验证脚本可启动，不执行校验）

### 7.2 LaTeX 新写路径（路径 A）专属

- [ ] **xelatex**：`xelatex --version` 正常输出
  - 未安装：`winget install MiKTeX.MiKTeX`（原生源）/ 安装后 `mpm --set-repository=...`（清华源）
- [ ] **biber**：`biber --version` 正常输出
  - 随 MiKTeX/TeX Live 自带，安装 LaTeX 发行版即可
- [ ] **编译链完整性**：`xelatex --version` 返回正常版本号
  - （不做实际编译，实际编译验证在骨架搭建后执行）

### 7.3 Marp 新写路径（路径 E）专属

- [ ] **Node.js**：`node --version` 输出 v18+
  - 未安装：`winget install OpenJS.NodeJS.LTS`
- [ ] **npm**：`npm --version` 正常输出
  - 随 Node.js 自带
- [ ] **[可选] npm 镜像源**：`npm config get registry`
  - 国内网络：`npm config set registry https://registry.npmmirror.com`
- [ ] **Marp CLI**：`marp --version` 正常输出
  - 未安装：`npm install -g @marp-team/marp-cli`

---

## 八、增量修改路径的跳过策略

### 8.1 跳过声明模板

当执行者进入增量修改路径时，必须在诊断草稿中写入：

```
本路径为增量修改路径（路径 B/C/D/F/G/H），已确认跳过环境预检。
如怀疑环境问题导致当前故障，请手动重新运行新写路径的预检流程（见 install-preflight.md §七）。
```

### 8.2 环境问题的降级处理

若增量修改路径下编译/校验异常，且异常现象无法通过 FAQ 或能力披露链解释，执行者应：

1. 在诊断草稿中标注"疑似环境问题，无法排除"
2. 通过 L2 NotifyUser 告知人类当前异常可能与环境相关
3. 建议人类重新运行新写路径预检（`install-preflight.md §七`）以排除环境因素
4. **不得**在增量修改路径下自行执行环境预检——违反分流规则会引入不必要的依赖等待

### 8.3 常见问题修复路径（同样跳过）

路径 C（LaTeX 格式修复）和路径 G（Marp 格式修复）的第一步是读 FAQ + 能力披露链，同样**不执行环境预检**。修复流程依赖格式校验脚本定位问题，而非重新检查解释器/编译器是否安装。

---

## 九、常见环境问题与处理

### 9.1 `xelatex` 未找到

```
xelatex : 无法将"xelatex"项识别为 cmdlet、函数、脚本文件或可运行程序的名称。
```

**处理**：

1. 检查是否已安装 MiKTeX 或 TeX Live
2. 检查 `PATH` 环境变量是否包含 LaTeX 安装目录（MiKTeX 默认 `C:\Program Files\MiKTeX\miktex\bin\x64\` 或用户目录下）
3. 如果已安装但 PATH 未生效，**关闭当前 PowerShell 并重新打开**
4. 如果未安装，按 §4.2 安装

### 9.2 `marp` 未找到

```
marp : 无法将"marp"项识别为 cmdlet、函数、脚本文件或可运行程序的名称。
```

**处理**：

1. 检查 Node.js 是否已安装：`node --version`
2. 检查全局 npm 包路径是否在 `PATH` 中：`npm list -g --depth=0`
3. 如果 Marp CLI 未安装：`npm install -g @marp-team/marp-cli`
4. 如果已安装但未找到，检查 npm 全局安装路径：
   ```powershell
   npm root -g
   ```
   确保该路径在 `PATH` 环境变量中

### 9.3 npm 安装超时（国内网络）

```
npm ERR! network timeout
```

**处理**：切换清华源（§5.2 清华源 Step 2），重试安装。

### 9.4 MiKTeX 首次编译弹窗

MiKTeX 首次编译时会弹出"Install missing packages"对话框。处理方式：

- **交互模式**：手动点击"Install"，或勾选"Always install missing packages on-the-fly"
- **静默模式**：在 MiKTeX Console → Settings → "Install missing packages on-the-fly" 选 "Yes"

---

## 十、预检闭合条件

新写路径的环境预检在以下条件全部满足时视为闭合：

1. 对应路径的预检清单（§7）全部打勾
2. 每个工具的 `--version` 输出已记录在检查结果表中
3. 缺失工具已按原生源或清华源完成安装并验证
4. 检查结果已写入 note 的诊断草稿分区（含时间戳）

增量修改路径的闭合条件：

1. 已在诊断草稿中写入跳过声明（§8.1）
2. 未触发任何环境预检步骤
