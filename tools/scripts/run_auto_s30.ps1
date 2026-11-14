param([string]$Scenario='perf',[string]$Tag='perf',[int]$ResX=1280,[int]$ResY=720,[int]$TimeoutSec=600,[int]$Sec=40,[string]$Extra='',[switch]$Window)
# Stage 30: s19 runner; C: watchdog lowered to 250 MB (C: is nearly full, the game writes to D:/E:), also prints story lines.
# it only refuses to start when another -game instance is already running.
# Stage 37: E: watchdog lowered from 3000 to 1500 MB - Windows grew E:\pagefile.sys to 16 GB during the first run with the new
# assets (derived data builds), which left E: with ~3 GB free; the game itself writes almost nothing to E:.
$__busy = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | ? { $_.CommandLine -match '-game' }
if($__busy){ "BLOCKER: a -game instance is already running"; $__busy | % { "pid $($_.ProcessId)" }; exit 3 }
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="D:\dvor2007_work\logs\auto_${Tag}_$ts.log"; $out="D:\dvor2007_work\auto\${Tag}_$ts"
New-Item -ItemType Directory -Force $out | Out-Null
$env:TEMP='D:\dvor2007_work\tmp'; $env:TMP='D:\dvor2007_work\tmp'
$a=@('"E:\dvor2007\Dvor2007\Dvor2007.uproject"','-game','-DisablePython','-windowed',"-ResX=$ResX","-ResY=$ResY",'-nosplash',"-DvorAuto=$Scenario","-DvorAutoOut=`"$out`"","-DvorAutoSec=$Sec","-abslog=`"$log`"",'-LocalDataCachePath="D:\UE_DDC"','-DvorFilter=0')
# Stage 37d: the game runs off screen. Started the old way (-WindowStyle Hidden alone) its window was invisible but took the
# input focus: whatever the author typed or did with the mouse during a run went into the game (the hero walked off, the view
# turned, checks failed - and the author's own typing went nowhere). -RenderOffScreen never activates a window; -ForceRes
# keeps the frames at ResX x ResY (without it they shrink to the scaled desktop, 888x500). -Window brings the old way back.
if(-not $Window){ $a += '-RenderOffScreen','-ForceRes' }
if($Extra){ $a += $Extra }
# Stage 38: the engine can stop on a message box that nobody sees (the game has no window). The one met so far: "Wait for
# ZenServer to be ready?" - the cache server on the hard disk D: takes over a minute to start when the disk is busy (after
# a reboot, or while something downloads to D:), and the game then waits for an answer for ever: the run looked hung and
# timed out. The runner answers that one box ("yes") in its own game process and reports any other box by its title.
if(-not ('DvorDlg' -as [type])){ Add-Type @'
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public class DvorDlg {
 delegate bool EnumProc(IntPtr h, IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc cb, IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr p, EnumProc cb, IntPtr l);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
 // Message boxes of process `pid`: the one whose title contains `needle` gets its first button pressed (the default one,
 // "yes" of a yes/no box); the others are only listed.
 public static List<string> Answer(uint pid, string needle){
  var r=new List<string>();
  EnumWindows((h,l)=>{ uint p; GetWindowThreadProcessId(h,out p); if(p!=pid) return true;
    var c=new StringBuilder(256); GetClassName(h,c,256); if(c.ToString()!="#32770") return true;
    var t=new StringBuilder(512); GetWindowText(h,t,512);
    if(t.ToString().IndexOf(needle,StringComparison.OrdinalIgnoreCase)<0){ r.Add("unanswered message box: "+t); return true; }
    IntPtr first=IntPtr.Zero;
    EnumChildWindows(h,(ch,l2)=>{ var cc=new StringBuilder(64); GetClassName(ch,cc,64); if(first==IntPtr.Zero && cc.ToString()=="Button") first=ch; return true; },IntPtr.Zero);
    if(first!=IntPtr.Zero){ PostMessage(first,0x00F5,IntPtr.Zero,IntPtr.Zero); r.Add("answered yes: "+t); }
    return true; },IntPtr.Zero);
  return r; }
}
'@ }
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $a -WindowStyle Hidden -PassThru
"pid=$($p.Id) log=$log out=$out"
$dl=(Get-Date).AddSeconds($TimeoutSec); $said=@{}; $dog=$false
# Stage 38: a run the watchdog ends is waited for like a timed-out one (it used to leave at once: the game was still dying,
# the next scenario found "a -game instance is already running" and a whole regression fell like dominoes). The line also
# says how much memory Windows had left to give: a full C: here means the page file grew, i.e. memory ran out, not disk.
while(-not $p.WaitForExit(3000)){ $c=[int]((Get-PSDrive C).Free/1MB); $e=[int]((Get-PSDrive E).Free/1MB)
 if($c -lt 250 -or $e -lt 1500){ $fc=[int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1KB); "WATCHDOG C=$c E=$e free_commit_mb=$fc"; $dog=$true; Stop-Process -Id $p.Id -Force; $p.WaitForExit(30000) | Out-Null; break }
 foreach($d in [DvorDlg]::Answer([uint32]$p.Id,'ZenServer')){ if(-not $said.ContainsKey($d)){ $said[$d]=1; "DIALOG $d" } }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Stop-Process -Id $p.Id -Force; $p.WaitForExit(20000) | Out-Null; break } }
"exit=$($p.ExitCode) Cfree=$([int]((Get-PSDrive C).Free/1MB)) Efree=$([int]((Get-PSDrive E).Free/1MB))"
# Stage 38: a crashed run leaves its crash reporter behind; it keeps the module DLL open (the next build cannot link) and
# the next scenario would be refused. Only the reporters started by this run are stopped.
Get-Process CrashReportClientEditor -ErrorAction SilentlyContinue | ? { $_.StartTime -ge $p.StartTime.AddSeconds(-2) } | Stop-Process -Force -ErrorAction SilentlyContinue
if($dog){ exit 125 }
Select-String -Path $log -Pattern 'DVOR_AUTO|DVOR_STORY|DVOR_KIT|: Error:|Fatal' | ? { $_.Line -notmatch 'Bad MeshDescription' } | % { $_.Line.Substring(0,[Math]::Min(700,$_.Line.Length)) }



