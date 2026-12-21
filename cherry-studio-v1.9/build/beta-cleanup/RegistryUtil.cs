using System;
using System.Collections.Generic;
using Microsoft.Win32;

namespace EurekaBetaCleanup
{
    internal static class RegistryUtil
    {
        private const string UninstallBase = @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall";
        private const string ProtoClasses = @"SOFTWARE\Classes";
        private const string ProtoLeaf = "eurekaagent";

        public static string HiveName(RegistryHive hive)
        {
            if (hive == RegistryHive.LocalMachine) return "HKLM";
            if (hive == RegistryHive.CurrentUser) return "HKCU";
            return hive.ToString();
        }

        private static string ViewName(RegistryView view)
        {
            return view == RegistryView.Registry64 ? "64位视图" : "32位视图";
        }

        private static string Truncate(string s, int max)
        {
            if (s == null) return "";
            if (s.Length <= max) return s;
            return s.Substring(0, max) + "...";
        }

        private static string ExtractCommandExe(string cmd)
        {
            if (string.IsNullOrEmpty(cmd)) return "";
            string s = cmd.Trim();
            if (s.StartsWith("\"", StringComparison.Ordinal))
            {
                int idx = s.IndexOf('"', 1);
                if (idx > 1) return s.Substring(1, idx - 1);
                return s.Trim('"');
            }
            int sp = s.IndexOf(' ');
            string p = sp > 0 ? s.Substring(0, sp) : s;
            return p.Trim('"');
        }

        private static bool MatchesDisplay(string display)
        {
            if (string.IsNullOrEmpty(display)) return false;
            if (display.IndexOf("Eureka Agent", StringComparison.OrdinalIgnoreCase) >= 0) return true;
            if (display.IndexOf("EurekaAgent", StringComparison.OrdinalIgnoreCase) >= 0) return true;
            if (display.IndexOf("com.eurekaagent.app", StringComparison.OrdinalIgnoreCase) >= 0) return true;
            return false;
        }

        private static string MakeDedupeKey(RegistryHive hive, RegistryView view, string parent, string leaf)
        {
            // HKCU 的 Classes/Uninstall 在两视图下多数共享同一物理键，避免重复计划/重复删除
            string viewPart = hive == RegistryHive.CurrentUser ? "0" : ((int)view).ToString();
            return ((int)hive).ToString() + "|" + viewPart + "|" + parent + "|" + leaf;
        }

        public static List<string> FindInstallLocationsFromRegistry()
        {
            List<string> locs = new List<string>();
            RegistryHive[] hives = new RegistryHive[] { RegistryHive.LocalMachine, RegistryHive.CurrentUser };
            RegistryView[] views = new RegistryView[] { RegistryView.Registry64, RegistryView.Registry32 };
            foreach (RegistryHive hive in hives)
            {
                foreach (RegistryView view in views)
                {
                    RegistryKey baseKey = null;
                    try
                    {
                        baseKey = RegistryKey.OpenBaseKey(hive, view);
                        using (RegistryKey parent = baseKey.OpenSubKey(UninstallBase, false))
                        {
                            if (parent == null) continue;
                            string[] names = parent.GetSubKeyNames();
                            foreach (string sub in names)
                            {
                                string display = "";
                                string loc = "";
                                try
                                {
                                    using (RegistryKey child = parent.OpenSubKey(sub, false))
                                    {
                                        if (child == null) continue;
                                        object dv = child.GetValue("DisplayName");
                                        display = dv as string ?? "";
                                        object lv = child.GetValue("InstallLocation");
                                        loc = lv as string ?? "";
                                    }
                                }
                                catch
                                {
                                    continue;
                                }
                                bool match = MatchesDisplay(display)
                                    || loc.IndexOf("Eureka Agent", StringComparison.OrdinalIgnoreCase) >= 0
                                    || loc.IndexOf("EurekaAgent", StringComparison.OrdinalIgnoreCase) >= 0
                                    || loc.IndexOf("com.eurekaagent.app", StringComparison.OrdinalIgnoreCase) >= 0;
                                if (!match) continue;
                                string locNorm = PathUtil.TryNorm(loc);
                                if (locNorm == null) continue;
                                bool dup = false;
                                foreach (string x in locs)
                                {
                                    if (string.Equals(x, locNorm, StringComparison.OrdinalIgnoreCase)) { dup = true; break; }
                                }
                                if (!dup) locs.Add(locNorm);
                            }
                        }
                    }
                    catch
                    {
                    }
                    finally
                    {
                        if (baseKey != null) baseKey.Dispose();
                    }
                }
            }
            return locs;
        }

        public static void EnumerateRegistryMatches(Plan plan, string installDir)
        {
            HashSet<string> seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            RegistryHive[] hives = new RegistryHive[] { RegistryHive.LocalMachine, RegistryHive.CurrentUser };
            RegistryView[] views = new RegistryView[] { RegistryView.Registry64, RegistryView.Registry32 };
            foreach (RegistryHive hive in hives)
            {
                foreach (RegistryView view in views)
                {
                    RegistryKey baseKey = null;
                    try
                    {
                        baseKey = RegistryKey.OpenBaseKey(hive, view);
                        EnumerateUninstall(plan, baseKey, hive, view, installDir, seen);
                        EnumerateProtocol(plan, baseKey, hive, view, installDir, seen);
                    }
                    catch
                    {
                    }
                    finally
                    {
                        if (baseKey != null) baseKey.Dispose();
                    }
                }
            }
        }

        private static void EnumerateUninstall(Plan plan, RegistryKey baseKey, RegistryHive hive, RegistryView view, string installDir, HashSet<string> seen)
        {
            try
            {
                using (RegistryKey parent = baseKey.OpenSubKey(UninstallBase, false))
                {
                    if (parent == null) return;
                    string[] names = parent.GetSubKeyNames();
                    foreach (string sub in names)
                    {
                        string display = "";
                        string loc = "";
                        try
                        {
                            using (RegistryKey child = parent.OpenSubKey(sub, false))
                            {
                                if (child == null) continue;
                                object dv = child.GetValue("DisplayName");
                                display = dv as string ?? "";
                                object lv = child.GetValue("InstallLocation");
                                loc = lv as string ?? "";
                            }
                        }
                        catch
                        {
                            continue;
                        }
                        bool match = MatchesDisplay(display);
                        if (!match && loc.Trim().Length > 0)
                        {
                            string locNorm = PathUtil.TryNorm(loc);
                            if (locNorm != null && PathUtil.IsSameOrUnder(locNorm, installDir)) match = true;
                        }
                        if (!match) continue;
                        string keyId = MakeDedupeKey(hive, view, UninstallBase, sub);
                        if (!seen.Add(keyId)) continue;
                        plan.RegistryTargets.Add(new RegTarget
                        {
                            Hive = hive,
                            View = view,
                            ParentPath = UninstallBase,
                            LeafName = sub,
                            Display = "卸载项 [" + HiveName(hive) + " " + ViewName(view) + "]: " + display
                                + (loc.Trim().Length > 0 ? " | InstallLocation=" + loc.Trim() : "")
                        });
                    }
                }
            }
            catch
            {
            }
        }

        private static void EnumerateProtocol(Plan plan, RegistryKey baseKey, RegistryHive hive, RegistryView view, string installDir, HashSet<string> seen)
        {
            try
            {
                string protoPath = ProtoClasses + @"\" + ProtoLeaf;
                using (RegistryKey proto = baseKey.OpenSubKey(protoPath, false))
                {
                    if (proto == null) return;
                    string cmd = "";
                    using (RegistryKey cmdKey = baseKey.OpenSubKey(protoPath + @"\shell\open\command", false))
                    {
                        if (cmdKey != null)
                        {
                            object v = cmdKey.GetValue(null);
                            cmd = v as string ?? "";
                        }
                    }
                    if (cmd.Trim().Length == 0)
                    {
                        object v = proto.GetValue(null);
                        cmd = v as string ?? "";
                    }
                    string cmdTrim = cmd.Trim();
                    bool ours = false;
                    string token = ExtractCommandExe(cmdTrim);
                    if (token.Length > 0 && PathUtil.IsSameOrUnder(token, installDir)) ours = true;
                    if (!ours && installDir.Length > 0 && cmdTrim.IndexOf(installDir, StringComparison.OrdinalIgnoreCase) >= 0) ours = true;
                    if (ours)
                    {
                        string keyId = MakeDedupeKey(hive, view, ProtoClasses, ProtoLeaf);
                        if (seen.Add(keyId))
                        {
                            plan.RegistryTargets.Add(new RegTarget
                            {
                                Hive = hive,
                                View = view,
                                ParentPath = ProtoClasses,
                                LeafName = ProtoLeaf,
                                Display = "协议 [" + HiveName(hive) + " " + ViewName(view) + "]: eurekaagent -> " + Truncate(cmdTrim, 140)
                            });
                        }
                    }
                    else
                    {
                        PathUtil.AddInfo(plan, "跳过协议键 eurekaagent（" + HiveName(hive) + " " + ViewName(view) + "，命令不指向本安装根）: " + Truncate(cmdTrim, 140));
                    }
                }
            }
            catch
            {
            }
        }

        public static bool DeleteRegistryTarget(RegTarget t, out string error)
        {
            error = "";
            RegistryKey baseKey = null;
            try
            {
                baseKey = RegistryKey.OpenBaseKey(t.Hive, t.View);
                using (RegistryKey parent = baseKey.OpenSubKey(t.ParentPath, true))
                {
                    if (parent == null) return true;
                    using (RegistryKey child = parent.OpenSubKey(t.LeafName, false))
                    {
                        if (child == null) return true; // 已被同物理键的前一次删除清掉
                    }
                    parent.DeleteSubKeyTree(t.LeafName, false);
                }
                return true;
            }
            catch (Exception ex)
            {
                error = ex.Message;
                return false;
            }
            finally
            {
                if (baseKey != null) baseKey.Dispose();
            }
        }
    }
}
