using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;

namespace EurekaBetaCleanup
{
    internal static class ProcessUtil
    {
        // 只收集可执行文件路径位于安装根下的进程；不按进程名泛匹配
        public static List<ProcessTarget> FindProcesses(string installDir)
        {
            List<ProcessTarget> list = new List<ProcessTarget>();
            int selfPid = Process.GetCurrentProcess().Id;
            Process[] procs = null;
            try
            {
                procs = Process.GetProcesses();
            }
            catch
            {
                return list;
            }
            foreach (Process p in procs)
            {
                try
                {
                    if (p.Id == selfPid) continue;
                    string path = "";
                    try
                    {
                        path = p.MainModule.FileName;
                    }
                    catch
                    {
                        continue;
                    }
                    if (string.IsNullOrEmpty(path)) continue;
                    if (PathUtil.IsSameOrUnder(path, installDir))
                    {
                        string name = "";
                        try { name = p.ProcessName; }
                        catch { }
                        list.Add(new ProcessTarget
                        {
                            Pid = p.Id,
                            Name = name,
                            ExePath = PathUtil.TryNorm(path) ?? path
                        });
                    }
                }
                catch
                {
                }
                finally
                {
                    try { p.Dispose(); }
                    catch { }
                }
            }
            return list;
        }

        // 终止占用安装根的进程（必要时多轮直到消失）；返回终止数量，存活者写入 residuals
        public static int StopProcesses(string installDir, List<string> residuals)
        {
            HashSet<int> killed = new HashSet<int>();
            for (int round = 0; round < 3; round++)
            {
                List<ProcessTarget> current = FindProcesses(installDir);
                if (current.Count == 0) break;
                foreach (ProcessTarget pt in current)
                {
                    try
                    {
                        using (Process p = Process.GetProcessById(pt.Pid))
                        {
                            Console.WriteLine("  [终止] PID=" + pt.Pid + " " + pt.Name + " -> " + pt.ExePath);
                            p.Kill();
                            p.WaitForExit(2000);
                            killed.Add(pt.Pid);
                        }
                    }
                    catch (ArgumentException)
                    {
                        // 进程已退出
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine("  [终止失败] PID=" + pt.Pid + ": " + ex.Message);
                    }
                }
                Thread.Sleep(300);
            }
            List<ProcessTarget> remaining = FindProcesses(installDir);
            foreach (ProcessTarget pt in remaining)
            {
                string msg = "进程仍存活: PID=" + pt.Pid + " " + pt.Name + " " + pt.ExePath;
                if (!residuals.Contains(msg)) residuals.Add(msg);
                Console.WriteLine("  [残留] " + msg);
            }
            return killed.Count;
        }
    }
}
