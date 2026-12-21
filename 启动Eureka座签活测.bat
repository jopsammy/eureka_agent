@echo off
setlocal EnableExtensions
title Eureka Agent - 座签活测一键启动

rem ============================================================
rem  Eureka Agent 人类座签活测 一键启动
rem  薄封装 start_dev.py：新核 23336 / 桥 8770 / Cherry 5173 / HSG 8779
rem  用法：
rem    双击                    = 启动整套
rem    本文件 --check          = 仅前置检查
rem    本文件 --status         = 只读查看本实例状态
rem    本文件 --stop           = 精确停止本实例（不杀共享核）
rem    本文件 --no-pause       = 启动后不等待按键（自动化验证用）
rem ============================================================

set "ROOT=%~dp0"
cd /d "%ROOT%"
set "PYTHONPATH=%ROOT%modules"

rem 固定到默认实例：清掉可能把实例指到别处/自迭代的历史环境变量
set "EUREKA_SPECTRUM_OFFSET="
set "EUREKA_INSTANCE_TAG="
set "EUREKA_SELF_ITERATION="

rem f43 Track S：人类 bat 默认 chatbox + 预构建(preview) 壳；dev/agent 保留 dev+HMR。
rem 需要完整一步全栈(HMR)：运行前设 EUREKA_TARGET=full 且 EUREKA_RENDERER=dev。
if not defined EUREKA_TARGET set "EUREKA_TARGET=chatbox"
if not defined EUREKA_RENDERER set "EUREKA_RENDERER=prebuilt"
rem f43 收口（2026-12-03）：人类 bat 的 chatbox 路径默认开启 lazy runtime + 预热
rem （自动 chatbox_ready 后预热；dev/agent 直接调用 start_dev.py 仍默认 0）。env 可覆盖。
if /i "%EUREKA_TARGET%"=="chatbox" if not defined EUREKA_LAZY_RUNTIME set "EUREKA_LAZY_RUNTIME=1"
if /i "%EUREKA_TARGET%"=="chatbox" if not defined EUREKA_PREWARM set "EUREKA_PREWARM=1"

set "MODE=start"
set "NOPAUSE=0"
if /i "%~1"=="--check"    set "MODE=check"
if /i "%~1"=="--status"   set "MODE=status"
if /i "%~1"=="--stop"     set "MODE=stop"
if /i "%~1"=="--no-pause" set "NOPAUSE=1"

echo ============================================================
echo    Eureka Agent  -  座签活测 一键启动
echo ============================================================
echo    工程目录: %ROOT%
echo.

rem ---------- 选择 Python ----------
set "PYTHON="
if exist "D:\miniconda3\python.exe" set "PYTHON=D:\miniconda3\python.exe"
if not defined PYTHON (
  for /f "delims=" %%P in ('where python 2^>nul') do if not defined PYTHON set "PYTHON=%%P"
)
if not defined PYTHON (
  echo [失败] 未找到 Python。请先安装 Python 3，或确认 python 已加入 PATH。
  goto :fail_pause
)

rem ---------- 前置检查 ----------
if not exist "C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe" (
  echo [失败] 未找到 Node.js: C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe
  goto :fail_pause
)
if not exist "%ROOT%cherry-studio-v1.9\node_modules\electron-vite\bin\electron-vite.js" (
  echo [失败] Cherry 依赖未安装：cherry-studio-v1.9\node_modules 缺失。
  echo        请先在 cherry-studio-v1.9 目录完成依赖安装后再双击本文件。
  goto :fail_pause
)
if not exist "%ROOT%start_dev.py" (
  echo [失败] 未找到 start_dev.py，请确认本 bat 位于工程根目录。
  goto :fail_pause
)
if not exist "%USERPROFILE%\.config\opencode\opencode.json" (
  echo [失败] 未找到模型 provider 配置：
  echo        %USERPROFILE%\.config\opencode\opencode.json
  echo        座签活测需要可用的模型密钥，请先补全该配置。
  goto :fail_pause
)

echo [前置检查] 检查模型 provider 密钥（只判断是否为空，不读取、不打印密钥）...
"%PYTHON%" -c "import json,os,sys;p=os.path.expanduser('~/.config/opencode/opencode.json');d=json.load(open(p,encoding='utf-8'));pr=d.get('provider',{});vals=pr.values() if isinstance(pr,dict) else (pr if isinstance(pr,list) else []);ok=any(isinstance(v,dict) and bool((v.get('options') or {}).get('apiKey')) for v in vals);print('provider_key_present=' + ('true' if ok else 'false'));sys.exit(0 if ok else 3)"
if errorlevel 1 (
  echo [失败] provider 密钥缺失、为空或配置无法解析（默认 fail-closed，不会启动）。
  echo        请在 %USERPROFILE%\.config\opencode\opencode.json 中补全 apiKey。
  goto :fail_pause
)
echo [前置检查] 通过。
echo.

rem ---------- 诊断模式 ----------
if /i "%MODE%"=="check" goto :done
if /i "%MODE%"=="status" (
  "%PYTHON%" "%ROOT%start_dev.py" --status
  goto :done
)
if /i "%MODE%"=="stop" (
  "%PYTHON%" "%ROOT%start_dev.py" --stop
  goto :done
)

rem ---------- 正式启动（默认 detached） ----------
rem ---------- f43 启动演出窗口（先起 UI，再起 start_dev；UI 只读 runtime 事件） ----------
set "ETAG=dev-default"
if defined EUREKA_INSTANCE_TAG set "ETAG=%EUREKA_INSTANCE_TAG%"
if not defined EUREKA_INSTANCE_TAG if defined EUREKA_SPECTRUM_OFFSET if not "%EUREKA_SPECTRUM_OFFSET%"=="0" set "ETAG=dev-%EUREKA_SPECTRUM_OFFSET%"
set "EUREKA_RUNTIME_DIR=%ROOT%test_reports\instances\%ETAG%\runtime"
if not exist "%EUREKA_RUNTIME_DIR%" mkdir "%EUREKA_RUNTIME_DIR%" >nul 2>nul
set "EUREKA_RUNTIME_EVENT_DIR=%EUREKA_RUNTIME_DIR%"
set "PYDIR="
for %%I in ("%PYTHON%") do set "PYDIR=%%~dpI"
set "PYTHONW="
if exist "%PYDIR%pythonw.exe" set "PYTHONW=%PYDIR%pythonw.exe"
if defined PYTHONW (
  start "" "%PYTHONW%" "%ROOT%modules\模块0_核适配层\startup_ui\run.py" --tag %ETAG% --runtime-dir "%EUREKA_RUNTIME_DIR%" --always-on-top
) else (
  start "" /b "%PYTHON%" "%ROOT%modules\模块0_核适配层\startup_ui\run.py" --tag %ETAG% --runtime-dir "%EUREKA_RUNTIME_DIR%" --always-on-top
)
echo [演出] 已拉起启动窗口（tag=%ETAG%，runtime 事件目录=%EUREKA_RUNTIME_DIR%）
echo.

echo [1/2] 正在启动 Eureka Agent（target=%EUREKA_TARGET% renderer=%EUREKA_RENDERER%）...
echo        prebuilt：从已构建 out/ 加载预构建壳，不现场转译 renderer（缺/旧会拒绝启动）。
echo        dev/agent 保留 HMR：设 EUREKA_TARGET=full 且 EUREKA_RENDERER=dev。
echo        启动过程中本窗口可能看起来没有反应，属正常现象。
echo.
"%PYTHON%" "%ROOT%start_dev.py" --target %EUREKA_TARGET% --renderer %EUREKA_RENDERER%
set "RC=%ERRORLEVEL%"

if not "%RC%"=="0" goto :fail_start

echo.
echo ============================================================
echo    启动成功，可以开始座签活测了
echo ============================================================
echo    - Cherry 桌面窗口应已打开（若看不见，请查看任务栏或最小化的窗口）
echo    - 进入 Cherry 后点「Eureka Agent」即可开始活测
echo    - 启动日志: test_reports\start_dev_latest.log
echo.
echo    本窗口可以关闭，关闭不影响后台运行。
echo.
if "%NOPAUSE%"=="1" goto :done

:ask
choice /c SN /n /m "按 S 停止全部后台服务；按 N 关闭本窗口并保持运行: "
if errorlevel 2 goto :done
if errorlevel 1 goto :stop

:stop
echo.
echo 正在停止本实例（dev / 自有桥 / HSG；不会杀共享核）...
"%PYTHON%" "%ROOT%start_dev.py" --stop
echo 已请求停止。
goto :done

:fail_start
echo.
echo ============================================================
echo    启动失败（退出码 %RC%）
echo ============================================================
echo    请把下面日志的最后一段发给我以便定位：
echo      %ROOT%test_reports\start_dev_latest.log
echo.
echo    常见原因：
echo      1. 端口被占用或上一轮进程未完全退出
echo      2. 模型 provider 密钥缺失或失效
echo      3. Cherry 依赖未安装或损坏
echo.
if "%NOPAUSE%"=="1" goto :done
choice /c RC /n /m "按 R 精确清理本实例后重启；按 C 关闭本窗口: "
if errorlevel 2 goto :done
if errorlevel 1 goto :replace

:replace
echo.
echo 正在精确清理本实例后重启（不会杀共享核）...
"%PYTHON%" "%ROOT%start_dev.py" --replace
if errorlevel 1 (
  echo.
  echo 仍然启动失败，请把日志最后一段发给我。
  pause
) else (
  echo.
  echo 重启成功。
  pause
)
goto :done

:fail_pause
echo.
if "%NOPAUSE%"=="1" goto :done
pause

:done
endlocal
exit /b 0
