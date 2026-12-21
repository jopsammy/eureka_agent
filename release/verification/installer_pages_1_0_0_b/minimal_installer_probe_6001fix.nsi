Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
Name "nsis-pages-installer-probe-6001fix"
OutFile "D:\eureka_agent\test_reports\installer_pages_1_0_0_b\minimal_installer_probe_6001fix.exe"
RequestExecutionLevel user
!insertmacro MUI_PAGE_WELCOME
; 欢迎页 / 内测提醒（electron-builder assistedInstaller.nsh 在最前插入 customWelcomePage）
; 2026-12-19 视觉排版优化：两页统一左右留白 + 分层字号/颜色 + 高亮提醒；原文逐字保留，仅按句/语义换行。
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
      CreateFont $EurekaUiFontHero "Microsoft YaHei" "14" "700"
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

    ; 顶部蓝色短条：首屏视觉锚点
    ${NSD_CreateLabel} 12u 4u 40u 3u ""
    Pop $0
    SetCtlColors $0 "" "2563EB"

    ; 主寄语（逐字原文：我们想做世界上最好用的Agent。愿您的事业在这个智能膨胀的时代永远坦途；仅按句换行）
    ${NSD_CreateLabel} 12u 12u 276u 32u "我们想做世界上最好用的Agent。$\r$\n愿您的事业在这个智能膨胀的时代永远坦途"
    Pop $0
    SetCtlColors $0 "111827" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontHero 1

    ; 分隔线
    ${NSD_CreateHLine} 12u 54u 276u 2u ""
    Pop $0

    ; 内测提醒（逐字原文：本次为内测运行安装包，没有任何更新能力。内测后建议彻底卸载旧版本后，再按新版本安装。；仅按句换行）
    ${NSD_CreateLabel} 12u 64u 3u 26u ""
    Pop $0
    SetCtlColors $0 "" "D97706"
    ${NSD_CreateLabel} 20u 65u 268u 24u "本次为内测运行安装包，没有任何更新能力。$\r$\n内测后建议彻底卸载旧版本后，再按新版本安装。"
    Pop $0
    SetCtlColors $0 "4B5563" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontNotice 1

    ; 页脚提示
    ${NSD_CreateLabel} 12u 112u 276u 13u "点击“下一步”继续安装。"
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

    ; 8GB 内存提醒高亮框（浅红底 + 左侧红色竖条 + 深红文字）
    ${NSD_CreateLabel} 10u 6u 280u 32u ""
    Pop $0
    SetCtlColors $0 "" "FEF2F2"
    ${NSD_CreateLabel} 10u 6u 4u 32u ""
    Pop $0
    SetCtlColors $0 "" "DC2626"
    ${NSD_CreateLabel} 20u 9u 262u 12u "内存要求"
    Pop $0
    SetCtlColors $0 "B91C1C" "FEF2F2"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontAlertTitle 1
    ${NSD_CreateLabel} 20u 22u 262u 13u "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。"
    Pop $0
    SetCtlColors $0 "7F1D1D" "FEF2F2"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontNotice 1

    ; 三条说明原文逐字保留（仅按语义重排换行）；9pt 深灰正文，分条留白
    ${NSD_CreateLabel} 12u 46u 276u 28u "1. 由于GPT之api内部有高度相似的Agent系统，若使用GPT系列模型时建议关闭相关工程能力；$\r$\n不关闭相关工程功能不会对交付质量有所下降，但会对成本与交付时间有较大的损耗。$\r$\n该问题将在未来版本调优。"
    Pop $0
    SetCtlColors $0 "1F2937" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontBody 1

    ${NSD_CreateLabel} 12u 79u 276u 12u "2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；"
    Pop $0
    SetCtlColors $0 "1F2937" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontBody 1

    ${NSD_CreateLabel} 12u 96u 276u 22u "3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，$\r$\n最佳实践建议思考链长度使用‘默认’。包括GPT系列"
    Pop $0
    SetCtlColors $0 "1F2937" "FFFFFF"
    SendMessage $0 ${WM_SETFONT} $EurekaUiFontBody 1

    nsDialogs::Show
  FunctionEnd
!macroend
!insertmacro customWelcomePage
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
Section
SectionEnd
