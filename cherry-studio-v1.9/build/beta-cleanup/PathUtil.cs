using System;
using System.Collections.Generic;
using System.IO;

namespace EurekaBetaCleanup
{
    internal static class PathUtil
    {
        public const string DevRepo = @"D:\eureka_agent";

        public static string Norm(string p)
        {
            if (p == null) return "";
            string t = p.Trim().Trim('"').Trim();
            if (t.Length == 0) return "";
            t = Environment.ExpandEnvironmentVariables(t);
            string full = Path.GetFullPath(t);
            if (full.Length > 3) full = full.TrimEnd('\\', '/');
            return full;
        }

        public static string TryNorm(string p)
        {
            try
            {
                string n = Norm(p);
                return n.Length > 0 ? n : null;
            }
            catch
            {
                return null;
            }
        }

        public static bool Same(string a, string b)
        {
            string na = TryNorm(a);
            string nb = TryNorm(b);
            if (na == null || nb == null) return false;
            return string.Equals(na, nb, StringComparison.OrdinalIgnoreCase);
        }

        // child 等于 parent 或位于其下级
        public static bool IsSameOrUnder(string child, string parent)
        {
            string c = TryNorm(child);
            string p = TryNorm(parent);
            if (c == null || p == null) return false;
            if (string.Equals(c, p, StringComparison.OrdinalIgnoreCase)) return true;
            string prefix = p.EndsWith("\\", StringComparison.Ordinal) ? p : p + "\\";
            return c.StartsWith(prefix, StringComparison.OrdinalIgnoreCase);
        }

        private static List<string> _protected;

        private static void AddRoot(List<string> list, string p)
        {
            if (string.IsNullOrEmpty(p)) return;
            string n = TryNorm(p);
            if (n == null) return;
            foreach (string x in list)
            {
                if (string.Equals(x, n, StringComparison.OrdinalIgnoreCase)) return;
            }
            list.Add(n);
        }

        private static void AddSpecial(List<string> list, Environment.SpecialFolder f)
        {
            try
            {
                AddRoot(list, Environment.GetFolderPath(f));
            }
            catch
            {
            }
        }

        // 受保护根：盘根 / 用户主目录 / Windows / Program Files / Documents / AppData / TEMP / 开发仓 等
        public static List<string> ProtectedRoots()
        {
            if (_protected != null) return _protected;
            List<string> list = new List<string>();
            try
            {
                DriveInfo[] drives = DriveInfo.GetDrives();
                foreach (DriveInfo d in drives)
                {
                    try { AddRoot(list, d.RootDirectory.FullName); }
                    catch { }
                }
            }
            catch
            {
            }
            AddSpecial(list, Environment.SpecialFolder.Windows);
            string win = Environment.GetFolderPath(Environment.SpecialFolder.Windows);
            if (!string.IsNullOrEmpty(win))
            {
                AddRoot(list, Path.Combine(win, "System32"));
                AddRoot(list, Path.Combine(win, "SysWOW64"));
                AddRoot(list, Path.Combine(win, "Sysnative"));
            }
            AddSpecial(list, Environment.SpecialFolder.UserProfile);
            AddSpecial(list, Environment.SpecialFolder.DesktopDirectory);
            AddSpecial(list, Environment.SpecialFolder.CommonDesktopDirectory);
            AddSpecial(list, Environment.SpecialFolder.MyDocuments);
            AddSpecial(list, Environment.SpecialFolder.ApplicationData);
            AddSpecial(list, Environment.SpecialFolder.LocalApplicationData);
            AddSpecial(list, Environment.SpecialFolder.CommonApplicationData);
            AddSpecial(list, Environment.SpecialFolder.ProgramFiles);
            AddSpecial(list, Environment.SpecialFolder.ProgramFilesX86);
            AddSpecial(list, Environment.SpecialFolder.CommonProgramFiles);
            AddSpecial(list, Environment.SpecialFolder.CommonProgramFilesX86);
            string profile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            if (!string.IsNullOrEmpty(profile))
            {
                try
                {
                    DirectoryInfo parent = Directory.GetParent(profile);
                    if (parent != null) AddRoot(list, parent.FullName); // C:\Users
                }
                catch
                {
                }
            }
            string appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            if (!string.IsNullOrEmpty(appData))
            {
                try
                {
                    DirectoryInfo parent = Directory.GetParent(appData);
                    if (parent != null) AddRoot(list, parent.FullName); // ...\AppData
                }
                catch
                {
                }
            }
            string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (!string.IsNullOrEmpty(localAppData))
            {
                AddRoot(list, Path.Combine(localAppData, "Programs"));
            }
            try
            {
                AddRoot(list, Path.GetTempPath());
            }
            catch
            {
            }
            AddRoot(list, DevRepo);
            _protected = list;
            return _protected;
        }

        // path 等于某个受保护根，或位于受保护根之上（是受保护根的上级）
        public static bool IsProtectedOrAncestor(string path)
        {
            string t = TryNorm(path);
            if (t == null) return true;
            foreach (string p in ProtectedRoots())
            {
                if (IsSameOrUnder(p, t)) return true;
            }
            return false;
        }

        public static bool IsUnderWindows(string path)
        {
            string win = Environment.GetFolderPath(Environment.SpecialFolder.Windows);
            if (!string.IsNullOrEmpty(win) && IsSameOrUnder(path, win)) return true;
            return false;
        }

        public static void AddInfo(Plan plan, string line)
        {
            if (plan == null || string.IsNullOrEmpty(line)) return;
            if (!plan.InfoLines.Contains(line)) plan.InfoLines.Add(line);
        }
    }
}
