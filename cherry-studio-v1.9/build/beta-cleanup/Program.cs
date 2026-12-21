using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Principal;
using System.Text;
using System.Threading;

namespace EurekaBetaCleanup
{
    internal static class Program
    {
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern IntPtr GetStdHandle(int nStdHandle);

        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool GetConsoleMode(IntPtr hConsoleHandle, out uint lpMode);

        public static bool IsConsoleInteractive()
        {
            try
            {
                uint mode;
                IntPtr hIn = GetStdHandle(-10);
                IntPtr hOut = GetStdHandle(-11);
                return GetConsoleMode(hIn, out mode) && GetConsoleMode(hOut, out mode);
            }
            catch
            {
                return false;
            }
        }

        private static string GetSelfExePath()
        {
            try
            {
                return PathUtil.TryNorm(Process.GetCurrentProcess().MainModule.FileName) ?? "";
            }
            catch
            {
                try { return PathUtil.TryNorm(Assembly.GetExecutingAssembly().Location) ?? ""; }
                catch { return ""; }
            }
        }

        private static bool IsAdmin()
        {
            try
            {
                using (WindowsIdentity id = WindowsIdentity.GetCurrent())
                {
                    WindowsPrincipal principal = new WindowsPrincipal(id);
                    return principal.IsInRole(WindowsBuiltInRole.Administrator);
                }
            }
            catch
            {
                return false;
            }
        }

        private static string BuildQuotedArgs(string[] argv, int start)
        {
            StringBuilder sb = new StringBuilder();
            for (int i = start; i < argv.Length; i++)
            {
                if (sb.Length > 0) sb.Append(' ');
                sb.Append('"');
                sb.Append(argv[i].Replace("\"", "\\\""));
                sb.Append('"');
            }
            return sb.ToString();
        }

        private static void PrintUsage()
        {
            Console.WriteLine("Eureka 内测版彻底清理程序 (EurekaBetaCleanup.exe)");
            Console.WriteLine();
            Console.WriteLine("用途：彻底清理 Eureka 内测版产生的安装目录、缓存/用户数据、工程数据、快捷方式、");
            Console.WriteLine("      注册表卸载项/协议与 %TEMP% 临时残留，便于开发期反复安装试验。");
            Console.WriteLine("      注意：本程序为破坏性彻底清理，与正常 NSIS 卸载器（保留用户数据）不同。");
            Console.WriteLine();
            Console.WriteLine("用法：");
            Console.WriteLine("  EurekaBetaCleanup.exe [--dry-run] [--yes] [--keep-projects] [--install-dir <dir>]");
            Console.WriteLine();
            Console.WriteLine("参数：");
            Console.WriteLine("  --dry-run              仅打印将要清理的清单（不删除、不杀进程、不写注册表），无需管理员权限");
            Console.WriteLine("  --yes                  跳过 Y 确认（用于自动化；不会跳过 UAC 提权）");
            Console.WriteLine("  --keep-projects        保留工程数据（Documents\\EurekaProjects 与 EUREKA_PROJECT_ROOT）");
            Console.WriteLine("  --install-dir <dir>    显式指定 Eureka 安装根目录（需含安装标记，经安全护栏校验）");
            Console.WriteLine("  --help                 显示本帮助");
            Console.WriteLine("  （内部参数 --worker / --parent-pid 由程序自身在复制到 %TEMP% 后使用）");
            Console.WriteLine();
            Console.WriteLine("安装根发现顺序：");
            Console.WriteLine("  1) --install-dir 显式指定；2) 自身所在目录（含安装标记时）；");
            Console.WriteLine("  3) 注册表卸载项（HKLM/HKCU，64/32 视图）DisplayName/InstallLocation 匹配；");
            Console.WriteLine("  4) %ProgramFiles%\\Eureka Agent（仅存在安装标记时）。");
            Console.WriteLine();
            Console.WriteLine("清理范围：");
            Console.WriteLine("  - 安装根内进程（仅可执行文件路径位于安装根下的进程，不按进程名泛杀）");
            Console.WriteLine("  - 桌面/开始菜单快捷方式（目标位于安装根内，或名称匹配且目标已不存在）");
            Console.WriteLine("  - 注册表卸载项与 eurekaagent 协议键（协议仅当命令指向本安装根）");
            Console.WriteLine("  - eureka-cache-dir.txt 自定义缓存目录（相对路径忽略并报告；受保护根降级）");
            Console.WriteLine("  - 默认用户数据 %APPDATA%\\EurekaAgent、%APPDATA%\\Eureka Agent、~/.eureka-cherry、%LOCALAPPDATA%\\eureka-cherry");
            Console.WriteLine("  - 工程数据 Documents\\EurekaProjects 与 EUREKA_PROJECT_ROOT（--keep-projects 保留）");
            Console.WriteLine("  - %TEMP% 下 eureka* 前缀残留；最后删除安装根目录（自身位于安装根时自动复制到临时副本执行）");
            Console.WriteLine();
            Console.WriteLine("安全护栏：拒绝盘根、Windows/System32、用户主目录、Program Files 根、Documents 根、");
            Console.WriteLine("          开发仓 D:\\eureka_agent 及含 .git 的源码目录作为安装根；不卸载共享 VC++ 运行库；");
            Console.WriteLine("          不删除无关 Cherry Studio 数据；不联网。");
            Console.WriteLine();
            Console.WriteLine("退出码：0=成功/预览；1=用户取消；2=参数或安装根发现/安全校验失败（未删除）；3=完成但有残留。");
        }

        private static void PrintPlan(Plan plan, Options opt)
        {
            Console.WriteLine();
            Console.WriteLine("============================================================");
            Console.WriteLine("  Eureka 内测版彻底清理程序");
            Console.WriteLine("============================================================");
            Console.WriteLine("安装根目录: " + plan.InstallDir);
            if (opt.DryRun)
            {
                Console.WriteLine("模式: 预览（--dry-run）—— 仅打印计划，不删除文件、不终止进程、不修改注册表");
            }
            else if (opt.Yes)
            {
                Console.WriteLine("模式: 执行（--yes 自动确认；非管理员时会请求 UAC 提权）");
            }
            else
            {
                Console.WriteLine("模式: 执行（列出清单后要求输入 Y 确认；非管理员时会请求 UAC 提权）");
            }
            Console.WriteLine();
            Console.WriteLine("【将终止的进程（仅可执行文件位于安装根下）】");
            if (plan.Processes.Count == 0)
            {
                Console.WriteLine("  （无匹配进程）");
            }
            else
            {
                foreach (ProcessTarget pt in plan.Processes)
                {
                    Console.WriteLine("  - PID=" + pt.Pid + " " + pt.Name + " -> " + pt.ExePath);
                }
            }
            Console.WriteLine();
            Console.WriteLine("【将删除的快捷方式】");
            if (plan.Shortcuts.Count == 0)
            {
                Console.WriteLine("  （无匹配快捷方式）");
            }
            else
            {
                foreach (ShortcutTarget st in plan.Shortcuts)
                {
                    Console.WriteLine("  - " + st.Path + " -> " + st.Target);
                }
            }
            Console.WriteLine();
            Console.WriteLine("【将删除的注册表项】");
            if (plan.RegistryTargets.Count == 0)
            {
                Console.WriteLine("  （无匹配注册表项）");
            }
            else
            {
                foreach (RegTarget rt in plan.RegistryTargets)
                {
                    Console.WriteLine("  - " + RegistryUtil.HiveName(rt.Hive) + "\\" + rt.ParentPath + "\\" + rt.LeafName + "  (" + rt.Display + ")");
                }
            }
            Console.WriteLine();
            Console.WriteLine("【将删除的目录 / 文件】");
            bool any = false;
            foreach (DirTarget d in plan.Dirs)
            {
                any = true;
                if (d.Category == "安装根目录")
                {
                    Console.WriteLine("  - [安装根目录] " + d.Path + "  ← 整目录删除（程序文件、resources、卸载器、eureka-cache-dir.txt 等）");
                }
                else if (d.Category == "工程数据")
                {
                    Console.WriteLine("  - [工程数据] " + d.Path + "  ← 整目录删除（包含全部 Eureka 工程数据！）" + (string.IsNullOrEmpty(d.Note) ? "" : " " + d.Note));
                }
                else
                {
                    Console.WriteLine("  - [" + d.Category + "] " + d.Path + (string.IsNullOrEmpty(d.Note) ? "" : "  (" + d.Note + ")"));
                }
            }
            if (!any) Console.WriteLine("  （无）");
            if (plan.InfoLines.Count > 0)
            {
                Console.WriteLine();
                Console.WriteLine("【检查与说明】");
                foreach (string s in plan.InfoLines)
                {
                    Console.WriteLine("  - " + s);
                }
            }
            Console.WriteLine();
            if (!opt.DryRun)
            {
                Console.WriteLine("注意：以上操作不可逆！将处理 " + plan.Dirs.Count + " 个目录/文件目标、"
                    + plan.Shortcuts.Count + " 个快捷方式、" + plan.RegistryTargets.Count + " 个注册表项，并终止匹配进程。");
                Console.WriteLine();
            }
        }

        private static bool Confirm()
        {
            Console.Write("确认执行彻底清理？输入 Y 继续，其他任意输入取消: ");
            string line = Console.ReadLine();
            if (line == null) return false;
            string t = line.Trim();
            return t.Equals("Y", StringComparison.OrdinalIgnoreCase) || t.Equals("yes", StringComparison.OrdinalIgnoreCase);
        }

        private static void PauseIfNeeded(Options opt)
        {
            if (opt.DryRun || opt.Yes) return;
            if (!IsConsoleInteractive()) return;
            try
            {
                Console.WriteLine();
                Console.WriteLine("按任意键退出...");
                Console.ReadKey(true);
            }
            catch
            {
            }
        }

        private static int ElevateSelf(Options opt)
        {
            string exe = GetSelfExePath();
            string args = BuildQuotedArgs(Environment.GetCommandLineArgs(), 1);
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(exe, args);
                psi.UseShellExecute = true;
                psi.Verb = "runas";
                Process.Start(psi);
                return 0;
            }
            catch (System.ComponentModel.Win32Exception ex)
            {
                Console.WriteLine("管理员提权被取消或失败（" + ex.NativeErrorCode + "），未做任何更改。");
                PauseIfNeeded(opt);
                return 2;
            }
            catch (Exception ex)
            {
                Console.WriteLine("管理员提权失败: " + ex.Message);
                PauseIfNeeded(opt);
                return 2;
            }
        }

        private static int RelocateAndRunWorker(Options opt, string installDir)
        {
            string selfExe = GetSelfExePath();
            string tempDir = PathUtil.TryNorm(Path.GetTempPath()) ?? Path.GetTempPath();
            int pid = Process.GetCurrentProcess().Id;
            string guid = Guid.NewGuid().ToString("N").Substring(0, 8);
            string workerPath = Path.Combine(tempDir, "eureka-beta-cleanup-worker-" + pid + "-" + guid + ".exe");
            try
            {
                File.Copy(selfExe, workerPath, true);
            }
            catch (Exception ex)
            {
                Console.WriteLine("无法复制自身到临时目录，未执行清理: " + ex.Message);
                PauseIfNeeded(opt);
                return 3;
            }
            string baseArgs = BuildQuotedArgs(Environment.GetCommandLineArgs(), 1);
            string extra = " --install-dir \"" + installDir + "\" --worker --parent-pid " + pid;
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(workerPath, baseArgs + extra);
                psi.UseShellExecute = false;
                psi.CreateNoWindow = false;
                psi.WorkingDirectory = Environment.CurrentDirectory;
                Process.Start(psi);
                Console.WriteLine("清理程序位于安装根内：已复制到临时副本并由其继续执行（原进程退出以解除占用）:");
                Console.WriteLine("  " + workerPath);
                return 0;
            }
            catch (Exception ex)
            {
                Console.WriteLine("启动临时副本失败，未执行清理: " + ex.Message);
                try { File.Delete(workerPath); }
                catch { }
                PauseIfNeeded(opt);
                return 3;
            }
        }

        private static void DeleteOneDir(DirTarget dt, List<string> residuals, ref int processed)
        {
            try
            {
                if (!Directory.Exists(dt.Path) && !File.Exists(dt.Path))
                {
                    Console.WriteLine("  [跳过] 已不存在: " + dt.Path);
                    processed++;
                    return;
                }
                string err;
                if (DeleteUtil.DeleteTree(dt.Path, out err))
                {
                    processed++;
                    Console.WriteLine("  [删除] [" + dt.Category + "] " + dt.Path);
                }
                else
                {
                    string msg = "目录删除失败: " + dt.Path + " (" + err + ")";
                    residuals.Add(msg);
                    Console.WriteLine("  [失败] " + msg);
                }
            }
            catch (Exception ex)
            {
                string msg = "目录删除异常: " + dt.Path + " (" + ex.Message + ")";
                residuals.Add(msg);
                Console.WriteLine("  [失败] " + msg);
            }
        }

        private static int ExecutePlan(Plan plan, Options opt, string selfExe)
        {
            List<string> residuals = new List<string>();
            Console.WriteLine();
            Console.WriteLine("---------------- 开始执行清理 ----------------");
            Console.WriteLine("[1/5] 终止占用安装根的进程...");
            List<ProcessTarget> procs = ProcessUtil.FindProcesses(plan.InstallDir);
            if (procs.Count == 0) Console.WriteLine("  （无匹配进程）");
            int killedCount = ProcessUtil.StopProcesses(plan.InstallDir, residuals);
            if (procs.Count > 0)
            {
                Console.WriteLine("  已终止 " + killedCount + " 个进程。");
            }

            Console.WriteLine("[2/5] 删除快捷方式...");
            int scDeleted = 0;
            if (plan.Shortcuts.Count == 0) Console.WriteLine("  （无匹配快捷方式）");
            foreach (ShortcutTarget st in plan.Shortcuts)
            {
                if (!File.Exists(st.Path))
                {
                    Console.WriteLine("  [跳过] 已不存在: " + st.Path);
                    continue;
                }
                string err;
                if (DeleteUtil.DeleteFileWithRetry(st.Path, out err))
                {
                    scDeleted++;
                    Console.WriteLine("  [删除] " + st.Path + " -> " + st.Target);
                }
                else
                {
                    string msg = "快捷方式删除失败: " + st.Path + " (" + err + ")";
                    residuals.Add(msg);
                    Console.WriteLine("  [失败] " + msg);
                }
            }

            Console.WriteLine("[3/5] 清理注册表项...");
            int regDeleted = 0;
            if (plan.RegistryTargets.Count == 0) Console.WriteLine("  （无匹配注册表项）");
            foreach (RegTarget rt in plan.RegistryTargets)
            {
                string err;
                if (RegistryUtil.DeleteRegistryTarget(rt, out err))
                {
                    regDeleted++;
                    Console.WriteLine("  [删除] " + RegistryUtil.HiveName(rt.Hive) + "\\" + rt.ParentPath + "\\" + rt.LeafName + " (" + rt.Display + ")");
                }
                else
                {
                    string msg = "注册表项删除失败: " + RegistryUtil.HiveName(rt.Hive) + "\\" + rt.ParentPath + "\\" + rt.LeafName + " (" + err + ")";
                    residuals.Add(msg);
                    Console.WriteLine("  [失败] " + msg);
                }
            }
            Console.WriteLine("  （仅删除匹配项，不删除空父键）");

            Console.WriteLine("[4/5] 删除缓存/用户数据/工程数据/临时残留...");
            int dirsProcessed = 0;
            DirTarget installTarget = null;
            foreach (DirTarget dt in plan.Dirs)
            {
                if (dt.Category == "安装根目录")
                {
                    installTarget = dt;
                    continue;
                }
                DeleteOneDir(dt, residuals, ref dirsProcessed);
            }

            Console.WriteLine("[5/5] 删除安装根目录...");
            if (installTarget != null)
            {
                DeleteOneDir(installTarget, residuals, ref dirsProcessed);
                if (Directory.Exists(installTarget.Path))
                {
                    string msg = "安装根目录仍存在: " + installTarget.Path;
                    if (!residuals.Contains(msg)) residuals.Add(msg);
                }
            }

            Console.WriteLine();
            Console.WriteLine("---------------- 清理结果 ----------------");
            Console.WriteLine("终止进程: " + killedCount);
            Console.WriteLine("删除快捷方式: " + scDeleted + " / " + plan.Shortcuts.Count);
            Console.WriteLine("删除注册表项: " + regDeleted + " / " + plan.RegistryTargets.Count);
            Console.WriteLine("目录/文件目标处理完成: " + dirsProcessed + " / " + plan.Dirs.Count);
            if (opt.KeepProjects) Console.WriteLine("工程数据: 已按 --keep-projects 保留");
            if (residuals.Count == 0)
            {
                if (plan.Dirs.Count > 0 && !Directory.Exists(plan.InstallDir))
                {
                    Console.WriteLine("安装根已彻底删除: " + plan.InstallDir);
                }
                Console.WriteLine("清理完成：未发现残留。");
                return 0;
            }
            Console.WriteLine("存在 " + residuals.Count + " 项残留/失败:");
            foreach (string r in residuals) Console.WriteLine("  - " + r);
            Console.WriteLine("清理结束（部分失败），请查看以上残留项。");
            return 3;
        }

        private static int Main(string[] args)
        {
            try { Console.OutputEncoding = new UTF8Encoding(false); }
            catch { }
            Options opt;
            string parseErr;
            if (!Options.TryParse(args, out opt, out parseErr))
            {
                Console.WriteLine("参数错误: " + parseErr);
                PrintUsage();
                return 2;
            }
            if (opt.Help)
            {
                PrintUsage();
                return 0;
            }
            if (opt.Worker && opt.ParentPid > 0)
            {
                try
                {
                    using (Process parent = Process.GetProcessById(opt.ParentPid))
                    {
                        parent.WaitForExit(10000);
                    }
                }
                catch
                {
                }
                Thread.Sleep(200);
            }
            string selfExe = GetSelfExePath();
            Plan plan;
            int planCode = Discovery.BuildPlan(opt, selfExe, out plan);
            if (plan == null)
            {
                PauseIfNeeded(opt);
                return planCode;
            }
            if (opt.DryRun)
            {
                if (!opt.Worker) PrintPlan(plan, opt);
                Console.WriteLine("预览结束：未做任何更改。");
                return 0;
            }
            if (!IsAdmin())
            {
                if (opt.Worker)
                {
                    Console.WriteLine("内部错误：临时副本未获得管理员权限，未执行清理。");
                    return 2;
                }
                Console.WriteLine("需要管理员权限，正在请求 UAC 提权...");
                return ElevateSelf(opt);
            }
            if (opt.Worker)
            {
                Console.WriteLine();
                Console.WriteLine("[继续] 已从临时副本执行清理: " + selfExe);
            }
            else
            {
                PrintPlan(plan, opt);
            }
            if (!opt.Worker && !opt.Yes)
            {
                if (!Confirm())
                {
                    Console.WriteLine("已取消，未做任何更改。");
                    PauseIfNeeded(opt);
                    return 1;
                }
            }
            bool selfInsideInstall = selfExe.Length > 0 && PathUtil.IsSameOrUnder(selfExe, plan.InstallDir);
            if (selfInsideInstall && !opt.Worker)
            {
                return RelocateAndRunWorker(opt, plan.InstallDir);
            }
            int rc = ExecutePlan(plan, opt, selfExe);
            PauseIfNeeded(opt);
            if (opt.Worker)
            {
                Console.WriteLine("已安排删除临时副本（延迟删除）: " + selfExe);
                DeleteUtil.ScheduleSelfDelete(selfExe);
            }
            return rc;
        }
    }
}
