param([string]$tag,[string]$tv,[int]$secs=240)
Get-CimInstance Win32_Process -Filter "name='python.exe'" | ? CommandLine -match 'hunt' | % { Stop-Process -Id $_.ProcessId -Force }
Get-Process Dolphin -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 1
$a = '-d','-C','Dolphin.General.GDBPort=2345','-C','Dolphin.Core.CPUCore=1','-C','Dolphin.Core.CPUThread=False','-C','Dolphin.Core.RAMOverrideEnable=True','-C','Dolphin.Core.MEM1Size=25165824','-C','Dolphin.Core.MEM2Size=54657024','-C','Dolphin.Core.PAL60=True','-C','GFX.Hacks.EFBToTextureEnable=False','-C','GFX.Hacks.XFBToTextureEnable=False','-e','"D:\Dolphin-x64\out\RABAZZ.iso"'
$p = Start-Process -FilePath D:\Dolphin-x64\Dolphin.exe -WorkingDirectory D:\Dolphin-x64 -ArgumentList $a -PassThru
$j = Start-Job -ArgumentList $tag,$tv { param($t,$v) python D:\Dolphin-x64\debug_tools\hunt16.py $t $v }
Start-Sleep $secs
Get-Content "D:\Dolphin-x64\debug_tools\hunt16_$tag.log" | Select -Last 3
Add-Type -AssemblyName UIAutomationClient
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Text;
public class W4 { public delegate bool E(IntPtr h, IntPtr l); [DllImport("user32.dll")] public static extern bool EnumWindows(E e, IntPtr l); [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p); [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n); [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);}
"@
$ids=(Get-Process Dolphin).Id; $script:res=@()
[W4]::EnumWindows({param($h,$l) $q=0; [void][W4]::GetWindowThreadProcessId($h,[ref]$q); if($ids -contains $q -and [W4]::IsWindowVisible($h)){$sb=New-Object Text.StringBuilder 256; [void][W4]::GetWindowText($h,$sb,256); $script:res += "WINDOW: $($sb.ToString())"; if($sb.ToString() -eq 'Avertissement'){ $e=[System.Windows.Automation.AutomationElement]::FromHandle($h); $script:res += ($e.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition) | % { $_.Current.Name } | ? {$_}) } }; $true}, [IntPtr]::Zero) | Out-Null
$script:res
