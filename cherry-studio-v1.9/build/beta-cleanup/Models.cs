using System.Collections.Generic;
using Microsoft.Win32;

namespace EurekaBetaCleanup
{
    internal sealed class Options
    {
        public bool Help;
        public bool DryRun;
        public bool Yes;
        public bool KeepProjects;
        public bool Worker;
        public int ParentPid;
        public string InstallDirArg;

        public static bool TryParse(string[] args, out Options opt, out string error)
        {
            opt = new Options();
            error = null;
            int i = 0;
            while (i < args.Length)
            {
                string a = args[i];
                if (a == "--help" || a == "-h" || a == "/?")
                {
                    opt.Help = true;
                    i++;
                }
                else if (a == "--dry-run")
                {
                    opt.DryRun = true;
                    i++;
                }
                else if (a == "--yes" || a == "-y")
                {
                    opt.Yes = true;
                    i++;
                }
                else if (a == "--keep-projects")
                {
                    opt.KeepProjects = true;
                    i++;
                }
                else if (a == "--worker")
                {
                    // 内部参数：复制到 %TEMP% 后由临时副本继续执行，避免删除自身所在安装根时自锁
                    opt.Worker = true;
                    i++;
                }
                else if (a == "--parent-pid")
                {
                    if (i + 1 >= args.Length)
                    {
                        error = "--parent-pid 缺少参数";
                        return false;
                    }
                    int pid;
                    if (!int.TryParse(args[i + 1], out pid) || pid <= 0)
                    {
                        error = "--parent-pid 参数无效: " + args[i + 1];
                        return false;
                    }
                    opt.ParentPid = pid;
                    i += 2;
                }
                else if (a == "--install-dir")
                {
                    if (i + 1 >= args.Length)
                    {
                        error = "--install-dir 缺少参数";
                        return false;
                    }
                    opt.InstallDirArg = args[i + 1];
                    i += 2;
                }
                else if (a.StartsWith("--install-dir=", System.StringComparison.Ordinal))
                {
                    opt.InstallDirArg = a.Substring("--install-dir=".Length);
                    i++;
                }
                else
                {
                    error = "未知参数: " + a;
                    return false;
                }
            }
            return true;
        }
    }

    internal sealed class DirTarget
    {
        public string Path;
        public string Category;
        public string Note;
    }

    internal sealed class RegTarget
    {
        public RegistryHive Hive;
        public RegistryView View;
        public string ParentPath;
        public string LeafName;
        public string Display;
    }

    internal sealed class ShortcutTarget
    {
        public string Path;
        public string Target;
    }

    internal sealed class ProcessTarget
    {
        public int Pid;
        public string Name;
        public string ExePath;
    }

    internal sealed class Plan
    {
        public string InstallDir;
        public List<ProcessTarget> Processes = new List<ProcessTarget>();
        public List<ShortcutTarget> Shortcuts = new List<ShortcutTarget>();
        public List<RegTarget> RegistryTargets = new List<RegTarget>();
        public List<DirTarget> Dirs = new List<DirTarget>();
        public List<string> InfoLines = new List<string>();
    }
}
