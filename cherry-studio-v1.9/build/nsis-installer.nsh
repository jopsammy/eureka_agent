;Inspired by:
; https://gist.github.com/bogdibota/062919938e1ed388b3db5ea31f52955c
; https://stackoverflow.com/questions/34177547/detect-if-visual-c-redistributable-for-visual-studio-2013-is-installed
; https://stackoverflow.com/a/54391388
; https://github.com/GitCommons/cpp-redist-nsis/blob/main/installer.nsh

;Find latests downloads here:
; https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

; 2026-12-15/16 打包配置与安装器准备（H6 修正）：
; - per-machine 安装（electron-builder.yml nsis.perMachine=true）+ allowToChangeInstallationDirectory=true
; - VC++ 随包离线安装（resources/runtime/bin/vc_redist.x64.exe，缺失 fail-loud，不联网下载）
; - 自定义缓存目录页（默认留空 = 系统默认 userData；仅旧自定义值预填），写入 <安装根目录>\eureka-cache-dir.txt
;   接口契约：纯文本单行；用户未修改/留空 → 字面量 `__DEFAULT__`
;   （主进程视为使用 Electron 默认 userData，避免 perMachine 下多用户串路径）；
;   用户显式选择自定义目录 → 写其绝对路径（ANSI/CP_ACP；NSIS FileWrite 语义），
;   主进程 trim 后兼容 UTF-8/UTF-16/GBK 解码并校验绝对非根路径，mkdir 成功才 app.setPath('userData', cacheDir)
; - 清理工具 EurekaBetaCleanup.exe 随安装器 File 到 $INSTDIR，公共桌面/开始菜单快捷方式，customUnInstall 删除

!include LogicLib.nsh
!include x64.nsh
!include FileFunc.nsh
!include nsDialogs.nsh

; electron-builder 在 installer.nsi（含 multiUser.nsh）之前 include 本自定义脚本；
; 提前按 multiUser.nsh 同值定义，避免 INSTALL_REGISTRY_KEY 在 makensis 解析期为未知警告（warning 6000=error）。
!ifndef INSTALL_REGISTRY_KEY
  !define INSTALL_REGISTRY_KEY "Software\${APP_GUID}"
!endif

; https://github.com/electron-userland/electron-builder/issues/1122
!ifndef BUILD_UNINSTALLER
  ; Check VC++ Redistributable based on architecture stored in $1
  Function checkVCRedist
    ${If} $1 == "arm64"
      ReadRegDWORD $0 HKLM "SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\ARM64" "Installed"
    ${Else}
      ReadRegDWORD $0 HKLM "SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64" "Installed"
    ${EndIf}
  FunctionEnd

  Function checkArchitectureCompatibility
    ; Initialize variables
    StrCpy $0 "0"  ; Default to incompatible
    StrCpy $1 ""   ; System architecture
    StrCpy $3 ""   ; App architecture

    ; Check system architecture using built-in NSIS functions
    ${If} ${RunningX64}
      ; Check if it's ARM64 by looking at processor architecture
      ReadEnvStr $2 "PROCESSOR_ARCHITECTURE"
      ReadEnvStr $4 "PROCESSOR_ARCHITEW6432"

      ${If} $2 == "ARM64"
      ${OrIf} $4 == "ARM64"
        StrCpy $1 "arm64"
      ${Else}
        StrCpy $1 "x64"
      ${EndIf}
    ${Else}
      StrCpy $1 "x86"
    ${EndIf}

    ; Determine app architecture based on build variables
    !ifdef APP_ARM64_NAME
      !ifndef APP_64_NAME
        StrCpy $3 "arm64"  ; App is ARM64 only
      !endif
    !endif
    !ifdef APP_64_NAME
      !ifndef APP_ARM64_NAME
        StrCpy $3 "x64"    ; App is x64 only
      !endif
    !endif
    !ifdef APP_64_NAME
      !ifdef APP_ARM64_NAME
        StrCpy $3 "universal"  ; Both architectures available
      !endif
    !endif

    ; If no architecture variables are defined, assume x64
    ${If} $3 == ""
      StrCpy $3 "x64"
    ${EndIf}

    ; Compare system and app architectures
    ${If} $3 == "universal"
      ; Universal build, compatible with all architectures
      StrCpy $0 "1"
    ${ElseIf} $1 == $3
      ; Architectures match
      StrCpy $0 "1"
    ${Else}
      ; Architectures don't match
      StrCpy $0 "0"
    ${EndIf}
  FunctionEnd

  ; ── 缓存目录变量 ────────────────────────────────────────────────────────────
  Var EurekaCacheDir        ; 页面输入值（已规范化）
  Var EurekaCacheDirty      ; "1" = 页面已预填旧自定义值或用户修改；否则未修改
  Var EurekaCacheFileValue  ; 最终写入值：__DEFAULT__ 或自定义绝对路径（空 = 尚未 finalize）
  Var EurekaCachePreserved  ; customInit 早期读取的旧自定义缓存目录（静默升级保留）
  Var EurekaCacheDialog
  Var EurekaCacheText
  Var EurekaCacheBrowse

  ; 规范化缓存目录输入（纯语法校验，不触碰磁盘）：
  ; 栈输入 raw → 栈输出：空/空白/__DEFAULT__ → "__DEFAULT__"；
  ; 合法绝对路径（X:\... 或 UNC \\server\share\sub...）→ 去尾斜杠规范路径；
  ; 相对路径 / 根目录（X:\、UNC 共享根）/ 非法 → ""。
  Function EurekaNormalizeCacheDir
    Exch $R0
    Push $R1
    Push $R2
    Push $R3
    Push $R4

    ; 去首部空白 / 换行
    trim_leading:
      StrLen $R1 $R0
      ${If} $R1 == 0
        Goto trim_done
      ${EndIf}
      StrCpy $R2 $R0 1 0
      ${If} $R2 == " "
      ${OrIf} $R2 == "$\t"
      ${OrIf} $R2 == "$\r"
      ${OrIf} $R2 == "$\n"
        StrCpy $R0 $R0 -1 1
        Goto trim_leading
      ${EndIf}
    ; 去尾部空白 / 换行
    trim_trailing:
      StrLen $R1 $R0
      ${If} $R1 == 0
        Goto trim_done
      ${EndIf}
      StrCpy $R2 $R0 1 -1
      ${If} $R2 == " "
      ${OrIf} $R2 == "$\t"
      ${OrIf} $R2 == "$\r"
      ${OrIf} $R2 == "$\n"
        StrCpy $R0 $R0 -1
        Goto trim_trailing
      ${EndIf}
    trim_done:
    StrCmp $R0 "" norm_default
    StrCmp $R0 "__DEFAULT__" norm_default

    StrLen $R1 $R0
    ${If} $R1 < 3
      Goto norm_invalid
    ${EndIf}

    ; 盘符绝对路径：X:\...
    StrCpy $R2 $R0 1 1
    StrCpy $R3 $R0 1 2
    ${If} $R2 == ":"
    ${AndIf} $R3 == "\"
      strip_drive_trailing:
        StrLen $R1 $R0
        ${If} $R1 <= 3
          Goto strip_drive_done
        ${EndIf}
        StrCpy $R2 $R0 1 -1
        ${If} $R2 == "\"
          StrCpy $R0 $R0 -1
          Goto strip_drive_trailing
        ${EndIf}
      strip_drive_done:
      StrLen $R1 $R0
      ${If} $R1 <= 3
        Goto norm_invalid
      ${EndIf}
      Goto norm_done
    ${EndIf}

    ; UNC 绝对路径：\\server\share\...
    StrCpy $R2 $R0 2 0
    ${If} $R2 == "\\"
      StrCpy $R3 $R0 1 2
      ${If} $R3 == "\"
        Goto norm_invalid
      ${EndIf}
      strip_unc_trailing:
        StrLen $R1 $R0
        ${If} $R1 <= 2
          Goto strip_unc_done
        ${EndIf}
        StrCpy $R2 $R0 1 -1
        ${If} $R2 == "\"
          StrCpy $R0 $R0 -1
          Goto strip_unc_trailing
        ${EndIf}
      strip_unc_done:
      StrLen $R1 $R0
      StrCpy $R2 0
      StrCpy $R3 0
      unc_count_loop:
        ${If} $R2 >= $R1
          Goto unc_count_done
        ${EndIf}
        StrCpy $R4 $R0 1 $R2
        ${If} $R4 == "\"
          IntOp $R3 $R3 + 1
        ${EndIf}
        IntOp $R2 $R2 + 1
        Goto unc_count_loop
      unc_count_done:
      ; 至少 4 个反斜杠：\\server\share\sub（共享根本身拒绝）
      ${If} $R3 < 4
        Goto norm_invalid
      ${EndIf}
      Goto norm_done
    ${EndIf}
    Goto norm_invalid

    norm_default:
      StrCpy $R0 "__DEFAULT__"
      Goto norm_done
    norm_invalid:
      StrCpy $R0 ""
    norm_done:
    Pop $R4
    Pop $R3
    Pop $R2
    Pop $R1
    Exch $R0
  FunctionEnd

  ; 缓存目录是否等于 $INSTDIR 或其子目录（栈输入规范路径 → 栈输出 "1"/"0"）
  Function EurekaIsCacheInsideInstallDir
    Exch $R0
    Push $R1
    Push $R2
    Push $R3
    StrCpy $R1 $INSTDIR
    strip_inst_trailing:
      StrLen $R2 $R1
      ${If} $R2 <= 3
        Goto strip_inst_done
      ${EndIf}
      StrCpy $R3 $R1 1 -1
      ${If} $R3 == "\"
        StrCpy $R1 $R1 -1
        Goto strip_inst_trailing
      ${EndIf}
    strip_inst_done:
    StrCmp $R0 $R1 inside_yes
    StrLen $R2 $R0
    StrLen $R3 $R1
    IntOp $R3 $R3 + 1
    ${If} $R2 >= $R3
      StrCpy $R2 $R0 $R3
      StrCpy $R3 "$R1\"
      StrCmp $R2 $R3 inside_yes
    ${EndIf}
    StrCpy $R0 "0"
    Goto inside_done
    inside_yes:
      StrCpy $R0 "1"
    inside_done:
    Pop $R3
    Pop $R2
    Pop $R1
    Exch $R0
  FunctionEnd

  ; 创建（如缺失）并验证目录可写：写探针文件后删除。
  ; 栈输入目录 → 栈输出 "1" 成功 / "0" 失败。
  Function EurekaEnsureCacheDirWritable
    Exch $R0
    Push $R1
    Push $R2
    Push $R3
    IfFileExists "$R0\*.*" writable_exists writable_create
    writable_create:
      ClearErrors
      CreateDirectory "$R0"
      IfErrors writable_fail
      IfFileExists "$R0\*.*" writable_exists writable_fail
    writable_exists:
      StrCpy $R1 "$R0\.eureka_write_probe.tmp"
      ClearErrors
      FileOpen $R2 "$R1" w
      ${If} $R2 == ""
        Goto writable_fail
      ${EndIf}
      FileWrite $R2 "probe"
      FileClose $R2
      Delete "$R1"
      StrCpy $R0 "1"
      Goto writable_done
    writable_fail:
      StrCpy $R0 "0"
    writable_done:
    Pop $R3
    Pop $R2
    Pop $R1
    Exch $R0
  FunctionEnd

  ; customInit 早期读取旧安装位置的 eureka-cache-dir.txt（静默升级不丢旧自定义值）：
  ; 旧卸载器在 install 段会删除旧目录文件，故必须在旧卸载器执行前读取并保存。
  Function EurekaReadPreservedCacheDir
    Push $R0
    Push $R1
    Push $R2
    Push $R3
    StrCpy $R0 ""
    ReadRegStr $R0 HKLM "${INSTALL_REGISTRY_KEY}" InstallLocation
    ${If} $R0 == ""
      StrCpy $R0 "$INSTDIR"
    ${EndIf}
    StrCpy $R1 "$R0\eureka-cache-dir.txt"
    ${IfNot} ${FileExists} "$R1"
      StrCpy $R1 "$R0\${APP_FILENAME}\eureka-cache-dir.txt"
    ${EndIf}
    ${If} ${FileExists} "$R1"
      FileOpen $R2 "$R1" r
      ${If} $R2 != ""
        FileRead $R2 $R3
        FileClose $R2
        Push $R3
        Call EurekaNormalizeCacheDir
        Pop $R3
        ${If} $R3 != ""
        ${AndIf} $R3 != "__DEFAULT__"
          Push $R3
          Call EurekaIsCacheInsideInstallDir
          Pop $R1
          ${If} $R1 != "1"
            StrCpy $EurekaCachePreserved $R3
          ${EndIf}
        ${EndIf}
      ${EndIf}
    ${EndIf}
    Pop $R3
    Pop $R2
    Pop $R1
    Pop $R0
  FunctionEnd

  ; 计算最终写入值（customInstall 调用；页面 leave 已显式设置时沿用）：
  ; 空页面/静默安装 → 早期保留的旧自定义值；无旧值/__DEFAULT__ → __DEFAULT__
  Function EurekaFinalizeCacheDir
    ${If} $EurekaCacheFileValue != ""
      Return
    ${EndIf}
    ${If} $EurekaCacheDir != ""
      Push $EurekaCacheDir
      Call EurekaNormalizeCacheDir
      Pop $EurekaCacheDir
      ${If} $EurekaCacheDir != ""
      ${AndIf} $EurekaCacheDir != "__DEFAULT__"
        StrCpy $EurekaCacheFileValue $EurekaCacheDir
        Return
      ${EndIf}
    ${EndIf}
    ${If} $EurekaCachePreserved != ""
      StrCpy $EurekaCacheFileValue $EurekaCachePreserved
    ${Else}
      StrCpy $EurekaCacheFileValue "__DEFAULT__"
    ${EndIf}
  FunctionEnd

  ; 原子写入 <安装根目录>\eureka-cache-dir.txt：
  ; 先写 .tmp，再替换；失败 fail-loud（不留下半文件）。
  Function EurekaWriteCacheDirFile
    Push $R0
    Push $R1
    Push $R2
    Call EurekaFinalizeCacheDir
    StrCpy $R0 "$INSTDIR\eureka-cache-dir.txt"
    StrCpy $R1 "$R0.tmp"
    ClearErrors
    FileOpen $R2 "$R1" w
    ${If} $R2 == ""
      MessageBox MB_ICONSTOP "Failed to write cache directory file:$\r$\n$R1$\r$\n$\r$\nThe installation cannot continue."
      Pop $R2
      Pop $R1
      Pop $R0
      Abort
    ${EndIf}
    FileWrite $R2 "$EurekaCacheFileValue"
    FileClose $R2
    ClearErrors
    Delete "$R0"
    ClearErrors
    Rename "$R1" "$R0"
    IfErrors 0 write_cache_ok
      MessageBox MB_ICONSTOP "Failed to replace cache directory file:$\r$\n$R0$\r$\n$\r$\nThe installation cannot continue."
      Delete "$R1"
      Pop $R2
      Pop $R1
      Pop $R0
      Abort
    write_cache_ok:
    DetailPrint "Eureka cache directory file value: $EurekaCacheFileValue"
    Pop $R2
    Pop $R1
    Pop $R0
  FunctionEnd

  ; VC++ 离线安装：registry 检查/已安装跳过；缺失或安装失败 fail-loud 中止（绝不联网下载）
  Function EurekaInstallVCRedistIfNeeded
    Push $0
    Push $1
    Push $2
    Push $3
    StrCpy $1 "x64"
    Call checkVCRedist
    ${If} $0 == "1"
      DetailPrint "Microsoft Visual C++ Redistributable already installed; skipping."
    ${Else}
      StrCpy $3 "$INSTDIR\resources\runtime\bin\vc_redist.x64.exe"
      ${IfNot} ${FileExists} "$3"
        MessageBox MB_ICONSTOP "Bundled Microsoft Visual C++ Redistributable is missing:$\r$\n$3$\r$\n$\r$\nThe installation of ${PRODUCT_NAME} cannot continue." /SD IDOK
        Pop $3
        Pop $2
        Pop $1
        Pop $0
        Abort
      ${EndIf}
      DetailPrint "Installing bundled Microsoft Visual C++ Redistributable..."
      ExecWait '"$3" /install /quiet /norestart' $2
      DetailPrint "vc_redist exit code: $2 (verifying via registry)"
      ClearErrors
      Call checkVCRedist
      ${If} $0 != "1"
        MessageBox MB_ICONSTOP "Microsoft Visual C++ Redistributable installation failed (exit code $2).$\r$\n$\r$\nThe installation of ${PRODUCT_NAME} cannot continue." /SD IDOK
        Pop $3
        Pop $2
        Pop $1
        Pop $0
        Abort
      ${EndIf}
      DetailPrint "Microsoft Visual C++ Redistributable installed (exit code $2)."
    ${EndIf}
    Pop $3
    Pop $2
    Pop $1
    Pop $0
  FunctionEnd
!endif

; 欢迎页 / 内测提醒（electron-builder assistedInstaller.nsh 在最前插入 customWelcomePage）
; 2026-12-19 二次视觉调优：白底 + 低饱和钢蓝单主色 + 深灰正文；去除蓝条/红底框/白底块，改原生克制向导页。
; 原文逐字保留，仅按语义换行；全部文本经 GDI 实测（96 DPI 虚拟坐标，1u=1.5px，内区 300u×140u）。
; 字体变量仅安装器分支声明（卸载器编译不展开 customWelcomePage 且 -WX，未使用 Var 会触发 warning 6001）。
!ifndef BUILD_UNINSTALLER
  Var EurekaUiFontHero
  Var EurekaUiFontAlertTitle
  Var EurekaUiFontNotice
  Var EurekaUiFontBody
!endif

!macro customWelcomePage
  Page custom EurekaWelcomePageCreate
  Page custom EurekaNoticePageCreate

  ; 中文 UI 字体只创建一次（同 MUI2 CreateFont 用法；进程退出由系统回收；反复进退页面不重复创建）
  Function EurekaUiEnsureFonts
    ${If} $EurekaUiFontHero == ""
      CreateFont $EurekaUiFontHero "Microsoft YaHei" "13" "700"
    ${EndIf}
    ${If} $EurekaUiFontAlertTitle == ""
      CreateFont $EurekaUiFontAlertTitle "Microsoft YaHei" "10" "700"
    ${EndIf}
    ${If} $EurekaUiFontNotice == ""
      CreateFont $EurekaUiFontNotice "Microsoft YaHei" "10" "400"
    ${EndIf}
    ${If} $EurekaUiFontBody == ""
      CreateFont $EurekaUiFontBody "Microsoft YaHei" "9" "400"
    ${EndIf}
  FunctionEnd

  Function EurekaWelcomePageCreate
    !insertmacro MUI_HEADER_TEXT "欢迎使用 Eureka Agent" "内测运行安装包提醒"
    nsDialogs::Create 1018
    Pop $0
    ${If} $0 == error
      Abort
    ${EndIf}
    Call EurekaUiEnsureFonts

    ; 白色画布：统一整页底色，避免各标签白底露出方块边缘
    ${NSD_CreateLabel} 0u 0u 300u 140u ""
    Pop $0
    SetCtlColors $0 "" "FFFFFF"

    ; 主寄语（逐字原文：我们想做世界上最好用的Agent。愿您的事业在这个智能膨胀的时代永远坦途；仅按句换行）
    ${NSD_CreateLabel} 16u 14u 268u 34u "我们想做世界上最好用的Agent。$\r$\n愿您的事业在这个智能膨胀的时代永远坦途"
    Pop $0
    SetCtlColors $0 "1F2937" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontHero 1

    ; 细分隔线（平直浅灰，不用蚀刻线或色块）
    ${NSD_CreateLabel} 16u 58u 268u 1u ""
    Pop $0
    SetCtlColors $0 "" "D1D5DB"

    ; 提醒小标题（唯一低饱和主色 #3F6E8C）
    ${NSD_CreateLabel} 16u 66u 268u 13u "内测提醒"
    Pop $0
    SetCtlColors $0 "3F6E8C" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontAlertTitle 1

    ; 内测提醒（逐字原文：本次为内测运行安装包，没有任何更新能力。内测后建议彻底卸载旧版本后，再按新版本安装。；仅按句换行）
    ${NSD_CreateLabel} 16u 80u 268u 29u "本次为内测运行安装包，没有任何更新能力。$\r$\n内测后建议彻底卸载旧版本后，再按新版本安装。"
    Pop $0
    SetCtlColors $0 "4B5563" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontNotice 1

    ; 页脚提示
    ${NSD_CreateLabel} 16u 121u 268u 13u "点击“下一步”继续安装。"
    Pop $0
    SetCtlColors $0 "6B7280" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontBody 1

    nsDialogs::Show
  FunctionEnd

  Function EurekaNoticePageCreate
    !insertmacro MUI_HEADER_TEXT "使用说明" "安装前请阅读"
    nsDialogs::Create 1018
    Pop $0
    ${If} $0 == error
      Abort
    ${EndIf}
    Call EurekaUiEnsureFonts

    ; 白色画布
    ${NSD_CreateLabel} 0u 0u 300u 140u ""
    Pop $0
    SetCtlColors $0 "" "FFFFFF"

    ; 8GB 内存提醒：低饱和主色小标题 + 深灰正文；不做红底框/竖条色块
    ${NSD_CreateLabel} 16u 6u 268u 13u "内存要求"
    Pop $0
    SetCtlColors $0 "3F6E8C" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontAlertTitle 1

    ${NSD_CreateLabel} 16u 20u 268u 13u "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。"
    Pop $0
    SetCtlColors $0 "1F2937" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontNotice 1

    ; 细分隔线
    ${NSD_CreateLabel} 16u 34u 268u 1u ""
    Pop $0
    SetCtlColors $0 "" "D1D5DB"

    ; 三条说明原文逐字保留（仅按语义重排换行，确保每行实测宽度 ≤ 268u 内宽）；9pt 深灰正文，分条留白
    ${NSD_CreateLabel} 16u 39u 268u 47u "1. 由于GPT之api内部有高度相似的Agent系统，$\r$\n若使用GPT系列模型时建议关闭相关工程能力；$\r$\n不关闭相关工程功能不会对交付质量有所下降，$\r$\n但会对成本与交付时间有较大的损耗。该问题将在未来版本调优。"
    Pop $0
    SetCtlColors $0 "374151" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontBody 1

    ${NSD_CreateLabel} 16u 90u 268u 13u "2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；"
    Pop $0
    SetCtlColors $0 "374151" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontBody 1

    ${NSD_CreateLabel} 16u 104u 268u 24u "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，$\r$\n最佳实践建议思考链长度使用‘默认’。包括GPT系列"
    Pop $0
    SetCtlColors $0 "374151" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontBody 1

    nsDialogs::Show
  FunctionEnd
!macroend

!macro customInit
  ; per-machine 安装由 electron-builder 模板生成 RequestExecutionLevel admin（安装开始请求 UAC 管理员）；
  ; 此处保留旧版 per-machine 在线升级时的管理员校验兜底。
  ReadRegStr $R0 HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${UNINSTALL_APP_KEY}" "QuietUninstallString"
  ${If} $R0 != ""
    UserInfo::GetAccountType
    Pop $R1
    ${If} $R1 != "admin"
      ${GetParameters} $R2
      ExecShell "runas" "$EXEPATH" "$R2"
      ${If} ${Errors}
        SetErrorLevel 1
      ${Else}
        SetErrorLevel 0
      ${EndIf}
      Quit
    ${EndIf}
  ${EndIf}

  Push $0
  Push $1
  Push $2
  Push $3
  Push $4

  ; Check architecture compatibility first
  Call checkArchitectureCompatibility
  ${If} $0 != "1"
    MessageBox MB_ICONEXCLAMATION|MB_ICONSTOP "\
      Architecture Mismatch$\r$\n$\r$\n\
      This installer is not compatible with your system architecture.$\r$\n\
      Your system: $1$\r$\n\
      App architecture: $3$\r$\n$\r$\n\
      Please obtain the Windows x64 installer for ${PRODUCT_NAME}."
    Abort
  ${EndIf}

  Pop $4
  Pop $3
  Pop $2
  Pop $1
  Pop $0

  ; 早期读取旧安装位置的 eureka-cache-dir.txt（在模板 uninstallOldVersion 删除旧目录之前）
  Call EurekaReadPreservedCacheDir
!macroend

; 自定义页：安装目录选择之后、实际安装之前（electron-builder assistedInstaller.nsh 钩子）
!ifndef BUILD_UNINSTALLER
  !macro customPageAfterChangeDir
    Page custom EurekaCacheDirPageCreate EurekaCacheDirPageLeave

    Function EurekaCacheDirPageCreate
      ; 默认留空（不使用提权安装者环境预填）；仅旧文件已有非 __DEFAULT__ 自定义值时预填
      ${If} $EurekaCacheDir == ""
      ${AndIf} $EurekaCachePreserved != ""
        StrCpy $EurekaCacheDir $EurekaCachePreserved
        StrCpy $EurekaCacheDirty "1"
      ${EndIf}
      !insertmacro MUI_HEADER_TEXT "选择缓存目录" "选择 Eureka Agent 缓存（用户数据）目录"
      nsDialogs::Create 1018
      Pop $EurekaCacheDialog
      ${If} $EurekaCacheDialog == error
        Abort
      ${EndIf}
      ${NSD_CreateLabel} 0 0 100% 38u "留空 = 系统默认（每个用户自身默认 userData）；自定义请输入所有用户可写的绝对路径。$\r$\n自定义目录将写入 <安装目录>\eureka-cache-dir.txt；安装目录本身或其子目录不可作为缓存目录。"
      Pop $0
      ${NSD_CreateText} 0 44u 74% 12u "$EurekaCacheDir"
      Pop $EurekaCacheText
      ${NSD_CreateBrowseButton} 76% 44u 24% 12u "浏览..."
      Pop $EurekaCacheBrowse
      ${NSD_OnChange} $EurekaCacheText EurekaCacheDirTextChanged
      ${NSD_OnClick} $EurekaCacheBrowse EurekaCacheDirBrowse
      nsDialogs::Show
    FunctionEnd

    Function EurekaCacheDirTextChanged
      Pop $0
      ${NSD_GetText} $EurekaCacheText $EurekaCacheDir
      StrCpy $EurekaCacheDirty "1"
    FunctionEnd

    Function EurekaCacheDirBrowse
      Pop $0
      ${NSD_GetText} $EurekaCacheText $EurekaCacheDir
      nsDialogs::SelectFolderDialog "选择 Eureka Agent 缓存目录" "$EurekaCacheDir"
      Pop $0
      ${If} $0 != "error"
        ${If} $0 != ""
          StrCpy $EurekaCacheDir $0
          StrCpy $EurekaCacheDirty "1"
          ${NSD_SetText} $EurekaCacheText "$EurekaCacheDir"
        ${EndIf}
      ${EndIf}
    FunctionEnd

    Function EurekaCacheDirPageLeave
      ${NSD_GetText} $EurekaCacheText $EurekaCacheDir
      Push $EurekaCacheDir
      Call EurekaNormalizeCacheDir
      Pop $EurekaCacheDir
      ${If} $EurekaCacheDir == ""
        MessageBox MB_ICONSTOP "缓存目录路径无效：请输入绝对路径（例如 D:\EurekaCache 或 \\server\share\EurekaCache），且不能是盘符根目录。"
        Abort
      ${EndIf}
      ${If} $EurekaCacheDir == "__DEFAULT__"
        StrCpy $EurekaCacheFileValue "__DEFAULT__"
        StrCpy $EurekaCacheDirty "0"
        Return
      ${EndIf}
      Push $EurekaCacheDir
      Call EurekaIsCacheInsideInstallDir
      Pop $0
      ${If} $0 == "1"
        MessageBox MB_ICONSTOP "缓存目录不能是安装目录本身或其子目录：$\r$\n$INSTDIR$\r$\n$\r$\n请选择其他绝对路径，或留空使用系统默认。"
        Abort
      ${EndIf}
      Push $EurekaCacheDir
      Call EurekaEnsureCacheDirWritable
      Pop $0
      ${If} $0 != "1"
        MessageBox MB_ICONSTOP "缓存目录不可创建或不可写：$\r$\n$EurekaCacheDir$\r$\n$\r$\n请选择一个所有用户可写的绝对路径，或留空使用系统默认。"
        Abort
      ${EndIf}
      StrCpy $EurekaCacheFileValue $EurekaCacheDir
      StrCpy $EurekaCacheDirty "1"
    FunctionEnd
  !macroend
!endif

; 安装阶段（文件已解压到 $INSTDIR 后）：VC++ 离线安装 + 清理工具安装 + 写缓存目录文件
!macro customInstall
  Call EurekaInstallVCRedistIfNeeded
  SetOutPath $INSTDIR
  File "/oname=EurekaBetaCleanup.exe" "${BUILD_RESOURCES_DIR}\beta-cleanup\EurekaBetaCleanup.exe"
  ; perMachine 安装：快捷方式落在公共桌面 / 公共开始菜单（SetShellVarContext all）
  SetShellVarContext all
  CreateShortCut "$DESKTOP\Eureka 内测版彻底清理.lnk" "$INSTDIR\EurekaBetaCleanup.exe"
  CreateShortCut "$SMPROGRAMS\Eureka 内测版彻底清理.lnk" "$INSTDIR\EurekaBetaCleanup.exe"
  Call EurekaWriteCacheDirFile
!macroend

; 卸载阶段（uninstaller.nsh 在删除文件/快捷方式前调用）：删除清理工具快捷方式
!macro customUnInstall
  SetShellVarContext all
  Delete "$DESKTOP\Eureka 内测版彻底清理.lnk"
  Delete "$SMPROGRAMS\Eureka 内测版彻底清理.lnk"
!macroend
