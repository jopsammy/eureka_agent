using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Threading;

namespace EurekaBetaCleanup
{
    internal static class DeleteUtil
    {
        public static string ToLongPath(string full)
        {
            if (full.StartsWith(@"\\?\", StringComparison.Ordinal)) return full;
            if (full.StartsWith(@"\\", StringComparison.Ordinal)) return @"\\?\UNC\" + full.Substring(2);
            return @"\\?\" + full;
        }

        public static bool DeleteFileWithRetry(string path, out string error)
        {
            error = "";
            string p = path;
            if (!p.StartsWith(@"\\?\", StringComparison.Ordinal))
            {
                p = ToLongPath(p);
            }
            for (int attempt = 0; attempt < 4; attempt++)
            {
                try
                {
                    FileAttributes attr = File.GetAttributes(p);
                    if ((attr & FileAttributes.ReadOnly) != 0)
                    {
                        File.SetAttributes(p, attr & ~FileAttributes.ReadOnly);
                    }
                    File.Delete(p);
                    if (!File.Exists(p)) return true;
                }
                catch (Exception ex)
                {
                    if (!File.Exists(p)) return true;
                    if (attempt == 3)
                    {
                        error = ex.Message;
                        return false;
                    }
                }
                Thread.Sleep(150);
            }
            if (!File.Exists(p)) return true;
            error = "文件仍存在（可能被占用）";
            return false;
        }

        // 递归删除目录：不跟随重解析点（junction/symlink 只删链接本身）；失败重试并汇总错误
        public static bool DeleteTree(string dirPath, out string error)
        {
            error = "";
            string full = PathUtil.TryNorm(dirPath);
            if (full == null)
            {
                error = "无效路径";
                return false;
            }
            if (!Directory.Exists(full))
            {
                if (File.Exists(full)) return DeleteFileWithRetry(full, out error);
                return true;
            }
            List<string> errors = new List<string>();
            string lp = ToLongPath(full);
            List<string> dirs = new List<string>();
            Stack<string> stack = new Stack<string>();
            stack.Push(lp);
            while (stack.Count > 0)
            {
                string d = stack.Pop();
                dirs.Add(d);
                string[] entries;
                try
                {
                    entries = Directory.GetFileSystemEntries(d);
                }
                catch (Exception ex)
                {
                    errors.Add(d + ": " + ex.Message);
                    continue;
                }
                foreach (string e in entries)
                {
                    FileAttributes attr;
                    try
                    {
                        attr = File.GetAttributes(e);
                    }
                    catch (Exception ex)
                    {
                        errors.Add(e + ": " + ex.Message);
                        continue;
                    }
                    bool isDir = (attr & FileAttributes.Directory) != 0;
                    bool isReparse = (attr & FileAttributes.ReparsePoint) != 0;
                    if (isDir && !isReparse)
                    {
                        stack.Push(e);
                    }
                    else if (isDir && isReparse)
                    {
                        try { Directory.Delete(e, false); }
                        catch (Exception ex) { errors.Add(e + ": " + ex.Message); }
                    }
                    else
                    {
                        string ferr;
                        if (!DeleteFileWithRetry(e, out ferr)) errors.Add(e + ": " + ferr);
                    }
                }
            }
            // 子目录先删（dirs 为父在前、子在后）
            for (int i = dirs.Count - 1; i >= 0; i--)
            {
                string d = dirs[i];
                bool done = false;
                for (int attempt = 0; attempt < 4 && !done; attempt++)
                {
                    try
                    {
                        Directory.Delete(d, false);
                        done = true;
                    }
                    catch (Exception ex)
                    {
                        if (!Directory.Exists(d))
                        {
                            done = true;
                            break;
                        }
                        if (attempt == 3)
                        {
                            errors.Add(d + ": " + ex.Message);
                        }
                        else
                        {
                            Thread.Sleep(150);
                        }
                    }
                }
            }
            if (errors.Count > 0)
            {
                error = string.Join(" | ", errors.ToArray());
                return false;
            }
            if (Directory.Exists(full))
            {
                error = "目录仍存在";
                return false;
            }
            return true;
        }

        // 临时副本自删：cmd 延迟约 2 秒后删除自身 exe（当前进程退出后执行）
        public static void ScheduleSelfDelete(string selfPath)
        {
            try
            {
                string args = "/c ping -n 3 127.0.0.1 >nul & del /f /q \"" + selfPath + "\"";
                ProcessStartInfo psi = new ProcessStartInfo("cmd.exe", args);
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;
                psi.WindowStyle = ProcessWindowStyle.Hidden;
                Process.Start(psi);
            }
            catch
            {
            }
        }
    }
}
