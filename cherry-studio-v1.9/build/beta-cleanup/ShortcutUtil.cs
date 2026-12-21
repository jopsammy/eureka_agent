using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;

namespace EurekaBetaCleanup
{
    internal static class ShortcutUtil
    {
        private static void AddRootFolder(List<string> roots, Environment.SpecialFolder f)
        {
            try
            {
                string p = Environment.GetFolderPath(f);
                if (string.IsNullOrEmpty(p)) return;
                string n = PathUtil.TryNorm(p);
                if (n == null || !Directory.Exists(n)) return;
                foreach (string x in roots)
                {
                    if (string.Equals(x, n, StringComparison.OrdinalIgnoreCase)) return;
                }
                roots.Add(n);
            }
            catch
            {
            }
        }

        private static void CollectLnks(string dir, List<string> list, int depth)
        {
            if (depth > 12 || list.Count > 5000) return;
            try
            {
                string[] files = Directory.GetFiles(dir, "*.lnk");
                foreach (string f in files) list.Add(f);
            }
            catch
            {
            }
            try
            {
                string[] subs = Directory.GetDirectories(dir);
                foreach (string s in subs) CollectLnks(s, list, depth + 1);
            }
            catch
            {
            }
        }

        private static string GetShortcutTarget(string lnkPath)
        {
            object shell = null;
            object sc = null;
            try
            {
                Type t = Type.GetTypeFromProgID("WScript.Shell");
                if (t == null) return "";
                shell = Activator.CreateInstance(t);
                sc = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnkPath });
                if (sc == null) return "";
                object target = sc.GetType().InvokeMember("TargetPath", BindingFlags.GetProperty, null, sc, null);
                string s = target as string;
                return s ?? "";
            }
            catch
            {
                return "";
            }
            finally
            {
                try { if (sc != null) Marshal.FinalReleaseComObject(sc); }
                catch { }
                try { if (shell != null) Marshal.FinalReleaseComObject(shell); }
                catch { }
            }
        }

        private static bool IsEurekaShortcutName(string baseName)
        {
            if (string.IsNullOrEmpty(baseName)) return false;
            string n = baseName.Trim();
            if (n.Equals("Eureka 内测版彻底清理", StringComparison.OrdinalIgnoreCase)) return true;
            if (n.Equals("Eureka Agent", StringComparison.OrdinalIgnoreCase)) return true;
            if (n.Equals("EurekaAgent", StringComparison.OrdinalIgnoreCase)) return true;
            if (n.Equals("Uninstall Eureka Agent", StringComparison.OrdinalIgnoreCase)) return true;
            if (n.StartsWith("Eureka Agent ", StringComparison.OrdinalIgnoreCase)) return true;
            if (n.StartsWith("Eureka Agent(", StringComparison.OrdinalIgnoreCase)) return true;
            if (n.StartsWith("Eureka Agent（", StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }

        public static void FindShortcuts(Plan plan, string installDir)
        {
            List<string> roots = new List<string>();
            AddRootFolder(roots, Environment.SpecialFolder.CommonDesktopDirectory);
            AddRootFolder(roots, Environment.SpecialFolder.DesktopDirectory);
            AddRootFolder(roots, Environment.SpecialFolder.CommonStartMenu);
            AddRootFolder(roots, Environment.SpecialFolder.StartMenu);
            HashSet<string> seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string root in roots)
            {
                List<string> lnks = new List<string>();
                CollectLnks(root, lnks, 0);
                foreach (string lnk in lnks)
                {
                    string key = PathUtil.TryNorm(lnk);
                    if (key == null) key = lnk;
                    if (!seen.Add(key)) continue;
                    string target = GetShortcutTarget(lnk);
                    string targetNorm = PathUtil.TryNorm(target);
                    if (targetNorm == null) targetNorm = "";
                    bool inInstall = targetNorm.Length > 0 && PathUtil.IsSameOrUnder(targetNorm, installDir);
                    string baseName = Path.GetFileNameWithoutExtension(lnk);
                    bool nameMatch = IsEurekaShortcutName(baseName);
                    bool targetMissing = targetNorm.Length == 0 || (!File.Exists(targetNorm) && !Directory.Exists(targetNorm));
                    if (inInstall || (nameMatch && targetMissing))
                    {
                        plan.Shortcuts.Add(new ShortcutTarget
                        {
                            Path = key,
                            Target = targetNorm.Length > 0 ? targetNorm : "(空/无法解析)"
                        });
                    }
                }
            }
        }
    }
}
