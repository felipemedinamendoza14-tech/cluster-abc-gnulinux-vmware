param([string]$Title = 'ABC-Master', [string]$Shot = '')
Add-Type @"
using System; using System.Runtime.InteropServices;
public class WinH { [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int c);
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out RECT r);
[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
public struct RECT{public int L,T,R,B;} }
"@
[WinH]::SetProcessDPIAware() | Out-Null
$p = Get-Process vmware -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "$Title*" } | Select-Object -First 1
if (-not $p) { "no window for $Title"; exit 1 }
$h = $p.MainWindowHandle
[WinH]::ShowWindow($h, 3) | Out-Null
[WinH]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 600
if ($Shot) {
  Add-Type -AssemblyName System.Drawing
  $r = New-Object WinH+RECT; [WinH]::GetWindowRect($h, [ref]$r) | Out-Null
  $l = [Math]::Max(0, $r.L); $t = [Math]::Max(0, $r.T)
  Add-Type -AssemblyName System.Windows.Forms
  $sb = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $w = [Math]::Min($r.R, $sb.Width) - $l; $hh = [Math]::Min($r.B, $sb.Height) - $t
  $bmp = New-Object System.Drawing.Bitmap $w, $hh
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($l, $t, 0, 0, $bmp.Size)
  $bmp.Save($Shot, [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
  "saved $Shot ($w x $hh)"
} else { "front: $($p.MainWindowTitle)" }
