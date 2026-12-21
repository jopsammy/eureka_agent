Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
Name "Eureka Agent Setup Probe (final)"
OutFile "D:\eureka_agent\test_reports\installer_pages_1_0_0_c\final_pages_probe.exe"
RequestExecutionLevel user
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
!insertmacro customWelcomePage
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "SimpChinese"
Section
SectionEnd
