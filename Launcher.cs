using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using System.Windows.Forms;
using System.Net;

class Launcher {
    static string FindPython(string command, string args) {
        try {
            var p = new Process();
            p.StartInfo = new ProcessStartInfo(command, args);
            p.StartInfo.UseShellExecute = false;
            p.StartInfo.CreateNoWindow = true;
            p.StartInfo.RedirectStandardOutput = true;
            p.StartInfo.RedirectStandardError = true;
            p.Start();
            string output = p.StandardOutput.ReadToEnd().Trim();
            p.StandardError.ReadToEnd();
            p.WaitForExit();
            if (p.ExitCode != 0 || !File.Exists(output)) return null;
            string windowed = Path.Combine(Path.GetDirectoryName(output), "pythonw.exe");
            return File.Exists(windowed) ? windowed : output;
        } catch { return null; }
    }
    static string InstallPython() {
        var answer = MessageBox.Show("Python이 없습니다. Python 공식 설치 파일을 인터넷에서 내려받아 현재 사용자 계정에 설치할까요?", "MyAI Studio", MessageBoxButtons.YesNo);
        if (answer != DialogResult.Yes) return null;
        string dir = Path.Combine(Path.GetTempPath(), "MyAIPython-" + Guid.NewGuid().ToString("N"));
        string target = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "MyAIStudio", "Python311");
        Directory.CreateDirectory(dir);
        try {
            string installer = Path.Combine(dir, "python-installer.exe");
            ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;
            using (var client = new WebClient()) {
                client.DownloadFile("https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe", installer);
            }
            var p = Process.Start(new ProcessStartInfo(installer,
                "/quiet InstallAllUsers=0 Include_launcher=0 Include_test=0 Include_pip=1 Include_tcltk=1 PrependPath=0 TargetDir=\"" + target + "\"") {
                UseShellExecute = false, CreateNoWindow = true
            });
            p.WaitForExit();
            if (p.ExitCode != 0 && p.ExitCode != 3010) throw new Exception("Python 설치 오류: " + p.ExitCode);
            string pythonw = Path.Combine(target, "pythonw.exe");
            if (!File.Exists(pythonw)) throw new Exception("Python 설치 파일을 찾을 수 없습니다.");
            return pythonw;
        } finally { try { Directory.Delete(dir, true); } catch {} }
    }
    [STAThread]
    static void Main() {
        string dir = null;
        try {
            string bundled = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "MyAIStudio", "Python311", "pythonw.exe");
            string python = File.Exists(bundled) ? bundled : FindPython("py.exe", "-3 -c \"import sys; print(sys.executable)\"")
                ?? FindPython("python.exe", "-c \"import sys; print(sys.executable)\"");
            if (python == null) {
                python = InstallPython();
                if (python == null) return;
            }
            dir = Path.Combine(Path.GetTempPath(), "MyAISetup-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            string script = Path.Combine(dir, "MyAI-Installer.pyw");
            using (Stream input = Assembly.GetExecutingAssembly().GetManifestResourceStream("MyAIInstaller"))
            using (FileStream output = File.Create(script)) input.CopyTo(output);
            var p = Process.Start(new ProcessStartInfo(python, "\"" + script + "\"") {
                UseShellExecute = false, CreateNoWindow = true
            });
            p.WaitForExit();
        } catch (Exception e) {
            MessageBox.Show(e.Message, "MyAI Studio Setup");
        } finally {
            if (dir != null) { try { Directory.Delete(dir, true); } catch {} }
        }
    }
}
