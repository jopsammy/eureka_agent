using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace EurekaBetaCleanup
{
    internal static class Discovery
    {
        public static bool HasInstallMarkers(string dir)
        {
            if (string.IsNullOrEmpty(dir)) return false;
            try
            {
                if (File.Exists(Path.Combine(dir, "Eureka Agent.exe"))) return true;
                if (File.Exists(Path.Combine(dir, "EurekaAgent.exe"))) return true;
                if (File.Exists(Path.Combine(dir, "resources\\app.asar"))) return true;
                if (Directory.Exists(Path.Combine(dir, "resources\\runtime"))) return true;
                if (Directory.Exists(Path.Combine(dir, "resources\\eureka-tui"))) return true;
            }
            catch
            {
            }
            return false;
        }

        public static bool IsForbiddenInstallRoot(string full, out string reason)
        {
            reason = "";
            string f = PathUtil.TryNorm(full);
            if (f == null || f.Length == 0)
            {
                reason = "路径无效";
                return true;
            }
            if (f.Length <= 3 || PathUtil.Same(f, Path.GetPathRoot(f)))
            {
                reason = "禁止使用盘根目录";
                return true;
            }
            foreach (string p in PathUtil.ProtectedRoots())
            {
                if (PathUtil.IsSameOrUnder(p, f))
                {
                    reason = "受保护目录（或为受保护目录之上级）: " + f;
                    return true;
                }
            }
            if (PathUtil.IsSameOrUnder(f, PathUtil.DevRepo))
            {
                reason = "位于开发仓内: " + f;
                return true;
            }
            if (PathUtil.IsUnderWindows(f))
            {
                reason = "位于 Windows/System32 内: " + f;
                return true;
            }
            try
            {
                if (Directory.Exists(Path.Combine(f, ".git")))
                {
                    reason = "目录含 .git（源码仓），拒绝作为安装根: " + f;
                    return true;
                }
            }
            catch
            {
            }
            return false;
        }

        public static bool ValidateInstallRoot(string dir, out string reason)
        {
            reason = "";
            string full = PathUtil.TryNorm(dir);
            if (full == null)
            {
                reason = "路径无效";
                return false;
            }
            if (!Directory.Exists(full))
            {
                reason = "目录不存在";
                return false;
            }
            if (IsForbiddenInstallRoot(full, out reason)) return false;
            if (!HasInstallMarkers(full))
            {
                reason = "缺少安装标记（Eureka Agent.exe / resources\\app.asar / resources\\runtime 等）";
                return false;
            }
            return true;
        }

        public static int DiscoverInstallDir(Options opt, string selfExe, out string installDir, out string message)
        {
            installDir = null;
            message = null;
            if (opt.InstallDirArg != null)
            {
                string full = PathUtil.TryNorm(opt.InstallDirArg);
                if (full == null)
                {
                    message = "无效的 --install-dir 路径: " + opt.InstallDirArg;
                    return 2;
                }
                string reason;
                if (!ValidateInstallRoot(full, out reason))
                {
                    message = "拒绝 --install-dir（" + reason + "）: " + full;
                    return 2;
                }
                installDir = full;
                return 0;
            }
            string exeDir = PathUtil.TryNorm(Path.GetDirectoryName(selfExe));
            string exeReason;
            if (exeDir != null && ValidateInstallRoot(exeDir, out exeReason))
            {
                installDir = exeDir;
                return 0;
            }

            List<string> candidates = new List<string>();
            List<string> regLocs = RegistryUtil.FindInstallLocationsFromRegistry();
            foreach (string loc in regLocs)
            {
                string reason;
                if (ValidateInstallRoot(loc, out reason)) AddCandidate(candidates, loc);
            }
            string pf = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            if (!string.IsNullOrEmpty(pf))
            {
                string cand = PathUtil.TryNorm(Path.Combine(pf, "Eureka Agent"));
                if (cand != null)
                {
                    string reason;
                    if (ValidateInstallRoot(cand, out reason)) AddCandidate(candidates, cand);
                }
            }

            if (candidates.Count == 0)
            {
                message = "未发现可验证的 Eureka Agent 安装根（自身目录无安装标记；注册表无匹配卸载项；%ProgramFiles%\\Eureka Agent 不存在）。未执行任何删除。";
                return 2;
            }
            if (candidates.Count == 1)
            {
                installDir = candidates[0];
                return 0;
            }
            StringBuilder sb = new StringBuilder();
            sb.AppendLine("发现多个可能的 Eureka Agent 安装根:");
            for (int i = 0; i < candidates.Count; i++)
            {
                sb.AppendLine("  [" + (i + 1) + "] " + candidates[i]);
            }
            if (Program.IsConsoleInteractive())
            {
                Console.Write(sb.ToString());
                Console.Write("请选择安装根编号（直接回车取消）: ");
                string line = Console.ReadLine();
                int idx;
                if (line != null && int.TryParse(line.Trim(), out idx) && idx >= 1 && idx <= candidates.Count)
                {
                    installDir = candidates[idx - 1];
                    return 0;
                }
                message = "未选择安装根，已取消，未做任何更改。";
                return 2;
            }
            message = sb.ToString() + "请使用 --install-dir <path> 明确指定。未执行任何删除。";
            return 2;
        }

        private static void AddCandidate(List<string> list, string path)
        {
            string n = PathUtil.TryNorm(path);
            if (n == null) return;
            foreach (string x in list)
            {
                if (string.Equals(x, n, StringComparison.OrdinalIgnoreCase)) return;
            }
            list.Add(n);
        }

        private static string DecodeText(byte[] bytes)
        {
            if (bytes == null || bytes.Length == 0) return "";
            if (bytes.Length >= 3 && bytes[0] == 0xEF && bytes[1] == 0xBB && bytes[2] == 0xBF)
            {
                return Encoding.UTF8.GetString(bytes, 3, bytes.Length - 3);
            }
            if (bytes.Length >= 2 && bytes[0] == 0xFF && bytes[1] == 0xFE)
            {
                return Encoding.Unicode.GetString(bytes, 2, bytes.Length - 2);
            }
            if (bytes.Length >= 2 && bytes[0] == 0xFE && bytes[1] == 0xFF)
            {
                return Encoding.BigEndianUnicode.GetString(bytes, 2, bytes.Length - 2);
            }
            try
            {
                UTF8Encoding strict = new UTF8Encoding(false, true);
                return strict.GetString(bytes);
            }
            catch
            {
            }
            try
            {
                return Encoding.GetEncoding(936).GetString(bytes);
            }
            catch
            {
            }
            return Encoding.Default.GetString(bytes);
        }

        private static string ReadCacheConfig(string installDir, Plan plan)
        {
            string file = Path.Combine(installDir, "eureka-cache-dir.txt");
            if (!File.Exists(file))
            {
                PathUtil.AddInfo(plan, "未发现 eureka-cache-dir.txt（按默认 userData 候选清理）");
                return null;
            }
            string text;
            try
            {
                byte[] bytes = File.ReadAllBytes(file);
                text = DecodeText(bytes);
            }
            catch (Exception ex)
            {
                PathUtil.AddInfo(plan, "读取 eureka-cache-dir.txt 失败（按默认 userData 候选清理）: " + ex.Message);
                return null;
            }
            string val = text.Trim().Trim('\uFEFF', ' ', '\t', '\r', '\n', '\0').Trim('"').Trim();
            if (val.Length == 0 || string.Equals(val, "__DEFAULT__", StringComparison.OrdinalIgnoreCase))
            {
                PathUtil.AddInfo(plan, "eureka-cache-dir.txt = " + (val.Length == 0 ? "(空)" : "__DEFAULT__") + "（使用默认 userData）");
                return null;
            }
            if (!Path.IsPathRooted(val))
            {
                PathUtil.AddInfo(plan, "eureka-cache-dir.txt 为相对路径，已忽略并报告: " + val);
                return null;
            }
            string full = PathUtil.TryNorm(val);
            if (full == null)
            {
                PathUtil.AddInfo(plan, "eureka-cache-dir.txt 路径无效，已忽略: " + val);
                return null;
            }
            PathUtil.AddInfo(plan, "读取自定义缓存目录（eureka-cache-dir.txt）: " + full);
            return full;
        }

        private static void AddCacheTarget(Plan plan, string rawPath, string label, string installDir, bool announceAbsent)
        {
            string full = PathUtil.TryNorm(rawPath);
            if (full == null)
            {
                return;
            }
            if (PathUtil.Same(full, installDir))
            {
                PathUtil.AddInfo(plan, label + " 与安装根相同，随安装根删除: " + full);
                return;
            }
            if (PathUtil.IsUnderWindows(full))
            {
                PathUtil.AddInfo(plan, label + " 位于 Windows/System32 内，拒绝清理: " + full);
                return;
            }
            if (PathUtil.IsSameOrUnder(full, PathUtil.DevRepo) || PathUtil.IsSameOrUnder(PathUtil.DevRepo, full))
            {
                PathUtil.AddInfo(plan, label + " 涉及开发仓，拒绝清理: " + full);
                return;
            }
            bool hasGit = false;
            try { hasGit = Directory.Exists(Path.Combine(full, ".git")); }
            catch { }
            if (hasGit)
            {
                PathUtil.AddInfo(plan, label + " 含 .git（源码仓），拒绝清理: " + full);
                return;
            }
            if (PathUtil.IsSameOrUnder(installDir, full))
            {
                PathUtil.AddInfo(plan, label + " 是安装根的上级目录，拒绝整目录删除: " + full);
                return;
            }
            bool isDir = false;
            bool isFile = false;
            try
            {
                isDir = Directory.Exists(full);
                isFile = File.Exists(full);
            }
            catch
            {
            }
            if (!isDir && !isFile)
            {
                if (announceAbsent) PathUtil.AddInfo(plan, label + "（不存在，跳过）: " + full);
                return;
            }
            if (!isDir)
            {
                PathUtil.AddInfo(plan, label + " 不是目录，跳过: " + full);
                return;
            }
            if (PathUtil.IsSameOrUnder(full, installDir))
            {
                PathUtil.AddInfo(plan, label + " 位于安装根内，随安装根删除: " + full);
                return;
            }
            if (PathUtil.IsProtectedOrAncestor(full))
            {
                PathUtil.AddInfo(plan, "受保护根降级（仅清理 eureka 子目录与已知文件）: " + full);
                string eurekaSub = PathUtil.TryNorm(Path.Combine(full, "eureka"));
                if (eurekaSub != null && Directory.Exists(eurekaSub))
                {
                    plan.Dirs.Add(new DirTarget
                    {
                        Path = eurekaSub,
                        Category = label + "（受保护根降级）",
                        Note = "命中受保护根，仅清理 eureka 子目录"
                    });
                }
                string[] knownFiles = new string[] { "eureka-project-init-decisions.json", "eureka-cache-dir.txt" };
                foreach (string kf in knownFiles)
                {
                    string kp = PathUtil.TryNorm(Path.Combine(full, kf));
                    if (kp != null && File.Exists(kp))
                    {
                        plan.Dirs.Add(new DirTarget
                        {
                            Path = kp,
                            Category = label + "（受保护根降级）",
                            Note = "命中受保护根，仅清理已知文件"
                        });
                    }
                }
                return;
            }
            plan.Dirs.Add(new DirTarget { Path = full, Category = label, Note = "" });
        }

        private static void AddProjectTarget(Plan plan, string rawPath, string label, string installDir, bool envSource)
        {
            string full = PathUtil.TryNorm(rawPath);
            if (full == null)
            {
                PathUtil.AddInfo(plan, label + " 路径无效，已忽略: " + rawPath);
                return;
            }
            if (PathUtil.IsSameOrUnder(full, PathUtil.DevRepo) || PathUtil.IsSameOrUnder(PathUtil.DevRepo, full))
            {
                PathUtil.AddInfo(plan, "拒绝删除开发仓或其上级目录（" + label + "）: " + full);
                return;
            }
            bool hasGit = false;
            try { hasGit = Directory.Exists(Path.Combine(full, ".git")); }
            catch { }
            if (hasGit)
            {
                PathUtil.AddInfo(plan, "拒绝删除含 .git 的源码目录（" + label + "）: " + full);
                return;
            }
            if (PathUtil.IsUnderWindows(full))
            {
                PathUtil.AddInfo(plan, "拒绝删除 Windows/System32 内目录（" + label + "）: " + full);
                return;
            }
            if (PathUtil.IsProtectedOrAncestor(full))
            {
                PathUtil.AddInfo(plan, "拒绝删除受保护目录或其上级（" + label + "）: " + full);
                return;
            }
            if (PathUtil.IsSameOrUnder(full, installDir) || PathUtil.IsSameOrUnder(installDir, full))
            {
                PathUtil.AddInfo(plan, "工程数据路径与安装根重叠，跳过（" + label + "）: " + full);
                return;
            }
            if (envSource)
            {
                bool looksRepo = false;
                try
                {
                    looksRepo = Directory.Exists(Path.Combine(full, "modules"))
                        && Directory.Exists(Path.Combine(full, ".opencode"));
                }
                catch
                {
                }
                if (looksRepo)
                {
                    PathUtil.AddInfo(plan, "拒绝删除疑似源码仓（" + label + "）: " + full);
                    return;
                }
            }
            if (!Directory.Exists(full))
            {
                PathUtil.AddInfo(plan, label + "（不存在，跳过）: " + full);
                return;
            }
            plan.Dirs.Add(new DirTarget
            {
                Path = full,
                Category = "工程数据",
                Note = label + "（整目录删除，包含全部 Eureka 工程数据）"
            });
        }

        public static int BuildPlan(Options opt, string selfExe, out Plan plan)
        {
            plan = null;
            string installDir;
            string message;
            int code = DiscoverInstallDir(opt, selfExe, out installDir, out message);
            if (installDir == null)
            {
                if (!string.IsNullOrEmpty(message)) Console.WriteLine(message);
                return code;
            }
            Plan p = new Plan();
            p.InstallDir = installDir;
            Console.WriteLine("发现并验证安装根: " + installDir);

            p.Processes = ProcessUtil.FindProcesses(installDir);

            string customCache = ReadCacheConfig(installDir, p);
            if (customCache != null)
            {
                AddCacheTarget(p, customCache, "自定义缓存目录（eureka-cache-dir.txt）", installDir, false);
            }

            string appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            if (string.IsNullOrEmpty(appData)) appData = Environment.GetEnvironmentVariable("APPDATA");
            if (!string.IsNullOrEmpty(appData))
            {
                AddCacheTarget(p, Path.Combine(appData, "EurekaAgent"), "默认用户数据候选（%APPDATA%\\EurekaAgent；package.json name=EurekaAgent）", installDir, true);
                AddCacheTarget(p, Path.Combine(appData, "Eureka Agent"), "默认用户数据候选（%APPDATA%\\Eureka Agent；productName/显示名）", installDir, true);
            }
            string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (string.IsNullOrEmpty(localAppData)) localAppData = Environment.GetEnvironmentVariable("LOCALAPPDATA");
            if (!string.IsNullOrEmpty(localAppData))
            {
                AddCacheTarget(p, Path.Combine(localAppData, "eureka-cherry"), "Eureka 辅助数据候选（%LOCALAPPDATA%\\eureka-cherry，名字限定）", installDir, true);
            }
            string userProfile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            if (!string.IsNullOrEmpty(userProfile))
            {
                AddCacheTarget(p, Path.Combine(userProfile, ".eureka-cherry"), "Eureka 辅助数据（代码 fallback ~/.eureka-cherry）", installDir, true);
            }

            if (opt.KeepProjects)
            {
                PathUtil.AddInfo(p, "已按 --keep-projects 保留工程数据（不删除默认 Documents\\EurekaProjects 与 EUREKA_PROJECT_ROOT）");
            }
            else
            {
                string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
                if (!string.IsNullOrEmpty(docs))
                {
                    AddProjectTarget(p, Path.Combine(docs, "EurekaProjects"), "默认工程数据目录（Documents\\EurekaProjects）", installDir, false);
                }
                string envProj = Environment.GetEnvironmentVariable("EUREKA_PROJECT_ROOT");
                if (!string.IsNullOrEmpty(envProj))
                {
                    if (PathUtil.TryNorm(envProj) == null)
                    {
                        PathUtil.AddInfo(p, "环境变量 EUREKA_PROJECT_ROOT 无效或为相对路径，已忽略: " + envProj);
                    }
                    else
                    {
                        AddProjectTarget(p, envProj, "环境变量 EUREKA_PROJECT_ROOT 工程数据", installDir, true);
                    }
                }
            }

            string tempDir = PathUtil.TryNorm(Path.GetTempPath());
            if (tempDir != null)
            {
                try
                {
                    string[] entries = Directory.GetFileSystemEntries(tempDir);
                    foreach (string entry in entries)
                    {
                        string name = Path.GetFileName(entry);
                        if (!name.StartsWith("eureka", StringComparison.OrdinalIgnoreCase)) continue;
                        string en = PathUtil.TryNorm(entry);
                        if (en == null) continue;
                        if (selfExe.Length > 0 && PathUtil.IsSameOrUnder(selfExe, en)) continue;
                        if (PathUtil.IsSameOrUnder(installDir, en)) continue;
                        if (PathUtil.IsSameOrUnder(PathUtil.DevRepo, en) || PathUtil.IsSameOrUnder(en, PathUtil.DevRepo)) continue;
                        if (PathUtil.IsProtectedOrAncestor(en)) continue;
                        bool isDir = false;
                        bool isFile = false;
                        try { isDir = Directory.Exists(en); isFile = File.Exists(en); }
                        catch { }
                        if (!isDir && !isFile) continue;
                        p.Dirs.Add(new DirTarget
                        {
                            Path = en,
                            Category = "临时残留（%TEMP% 下 eureka* 前缀）",
                            Note = ""
                        });
                    }
                }
                catch (Exception ex)
                {
                    PathUtil.AddInfo(p, "扫描 TEMP 失败: " + ex.Message);
                }
            }

            ShortcutUtil.FindShortcuts(p, installDir);
            RegistryUtil.EnumerateRegistryMatches(p, installDir);
            DedupeDirs(p, installDir);

            plan = p;
            return 0;
        }

        private static void DedupeDirs(Plan plan, string installDir)
        {
            List<DirTarget> kept = new List<DirTarget>();
            foreach (DirTarget t in plan.Dirs)
            {
                if (string.IsNullOrEmpty(t.Path)) continue;
                if (PathUtil.IsSameOrUnder(t.Path, installDir))
                {
                    PathUtil.AddInfo(plan, "目标位于安装根内，随安装根删除: " + t.Path);
                    continue;
                }
                bool skip = false;
                for (int i = kept.Count - 1; i >= 0; i--)
                {
                    if (PathUtil.Same(kept[i].Path, t.Path))
                    {
                        skip = true;
                        break;
                    }
                    if (PathUtil.IsSameOrUnder(t.Path, kept[i].Path))
                    {
                        skip = true;
                        break;
                    }
                    if (PathUtil.IsSameOrUnder(kept[i].Path, t.Path))
                    {
                        kept.RemoveAt(i);
                    }
                }
                if (!skip) kept.Add(t);
            }
            kept.Add(new DirTarget
            {
                Path = installDir,
                Category = "安装根目录",
                Note = "整目录删除（程序文件、resources、卸载器、eureka-cache-dir.txt 等；由临时副本执行避免自锁）"
            });
            plan.Dirs = kept;
        }
    }
}
