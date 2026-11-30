param([string]$out)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class WRC { [StructLayout(LayoutKind.Sequential)] public struct R { public int L,T,Rt,B; } [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r); [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f); public delegate bool P(IntPtr h, IntPtr l); [DllImport("user32.dll")] static extern bool EnumWindows(P p, IntPtr l); [DllImport("user32.dll")] static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n); public static IntPtr Find(){ IntPtr f=IntPtr.Zero; EnumWindows((h,l)=>{var sb=new System.Text.StringBuilder(256); GetWindowText(h,sb,256); if(sb.ToString().Contains("| RABAZZ")) f=h; return true;},IntPtr.Zero); return f;}}
"@
$h=[WRC]::Find()
$r=New-Object WRC+R; [WRC]::GetWindowRect($h,[ref]$r)|Out-Null
$bmp=New-Object Drawing.Bitmap ($r.Rt-$r.L),($r.B-$r.T); $gr=[Drawing.Graphics]::FromImage($bmp); $dc=$gr.GetHdc(); [WRC]::PrintWindow($h,$dc,2)|Out-Null; $gr.ReleaseHdc($dc); $bmp.Save($out)
Get-Process Dolphin | Select -Expand MainWindowTitle
