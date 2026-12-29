Add-Type -AssemblyName UIAutomationClient
Add-Type 'using System; using System.Runtime.InteropServices; public class WinSA { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }'
[void][WinSA]::SetProcessDPIAware()
$U=[System.Windows.Automation.AutomationElement]
$cond=New-Object System.Windows.Automation.PropertyCondition($U::ControlTypeProperty,[System.Windows.Automation.ControlType]::Edit)
$lang='auto'
$probe=0
while ($true) {
  $found=$false
  foreach($p in (Get-Process ChatGPT,Codex -ErrorAction SilentlyContinue)){
    if(!$p.MainWindowHandle.ToInt64() -or $p.Path -notlike '*OpenAI.Codex*'){continue}
    try {
      $w=$U::FromHandle($p.MainWindowHandle)
      foreach($e in $w.FindAll([System.Windows.Automation.TreeScope]::Descendants,$cond)){
        $c=$e.Current
        $b=$c.BoundingRectangle
        if($c.ClassName -like 'ProseMirror*' -and !$c.IsOffscreen -and $b.Width -gt 200){
          $top=$b.Top-21
          $parent=[System.Windows.Automation.TreeWalker]::RawViewWalker.GetParent($e)
          if($parent.Current.ClassName -like 'ComposerLayoutBody*'){
            $top=$parent.Current.BoundingRectangle.Top
          }
          if(($probe++ % 8) -eq 0){
            foreach($title in @('Share',([string][char]0x5206+[char]0x4eab),'Copy',([string][char]0x590d+[char]0x5236))){
              $match=New-Object System.Windows.Automation.PropertyCondition($U::NameProperty,$title)
              $button=$w.FindFirst([System.Windows.Automation.TreeScope]::Descendants,$match)
              if($button -and $button.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button){
                if($title -match '^[A-Za-z]'){$lang='en'}else{$lang='zh'}
                break
              }
            }
          }
          "$($p.MainWindowHandle) $([int]$b.Right) $([int]$top) $lang"
          $found=$true
          break
        }
      }
    } catch {}
    if($found){break}
  }
  if(!$found){'0 0 0'}
  Start-Sleep -Milliseconds 850
}
