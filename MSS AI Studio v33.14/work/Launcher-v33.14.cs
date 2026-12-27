using System;
using System.IO;
using System.Diagnostics;
using System.Reflection;
using System.Windows.Forms;
using System.Collections.Generic;
class Launcher {
 static string Probe(string file,string prefix) {
  try {
   var p=new Process();p.StartInfo=new ProcessStartInfo(file,prefix+" -c \"import sys, tkinter; print(sys.executable)\"");
   p.StartInfo.UseShellExecute=false;p.StartInfo.CreateNoWindow=true;p.StartInfo.RedirectStandardOutput=true;p.StartInfo.RedirectStandardError=true;
   p.Start();if(!p.WaitForExit(15000)){p.Kill();return null;}
   string s=p.StandardOutput.ReadToEnd().Trim();return p.ExitCode==0 && File.Exists(s)?s:null;
  }catch{return null;}
 }
 [STAThread] static void Main() {
  string temp=null;
  try {
   var candidates=new List<string>();
   string local=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","Python");
   if(Directory.Exists(local))foreach(string dir in Directory.GetDirectories(local,"Python*"))candidates.Add(Path.Combine(dir,"python.exe"));
   candidates.Add("python.exe");string python=Probe("py.exe","-3.13");if(python==null)python=Probe("py.exe","-3");
   if(python==null)foreach(string c in candidates){python=Probe(c,"");if(python!=null)break;}
   if(python==null){MessageBox.Show("Python 3 (tkinter 포함)을 먼저 설치한 뒤 다시 실행하세요.","MSS AI Studio v33.14");return;}
   temp=Path.Combine(Path.GetTempPath(),"MSSAI-Setup-"+Guid.NewGuid().ToString("N")+".py");
   using(var source=Assembly.GetExecutingAssembly().GetManifestResourceStream("setup.py"))using(var dest=File.Create(temp))source.CopyTo(dest);
   var info=new ProcessStartInfo(python,"\""+temp+"\"");info.UseShellExecute=false;info.CreateNoWindow=true;
   var proc=Process.Start(info);proc.WaitForExit();
   if(proc.ExitCode!=0)MessageBox.Show("설치 프로그램이 종료되었습니다. 설치 폴더의 setup-error.log를 확인하세요.","MSS AI Studio v33.14");
  }catch(Exception e){MessageBox.Show(e.Message,"MSS AI Studio v33.14");}
  finally{if(temp!=null && File.Exists(temp))try{File.Delete(temp);}catch{}}
 }
}
