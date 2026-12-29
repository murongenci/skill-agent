param([long]$handle)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient
$u=[System.Windows.Automation.AutomationElement]
$w=$u::FromHandle([IntPtr]$handle)
if((Get-Process -Id $w.Current.ProcessId).Path -notlike '*OpenAI.Codex*'){exit}
$cond=New-Object System.Windows.Automation.PropertyCondition($u::ControlTypeProperty,[System.Windows.Automation.ControlType]::Edit)
$edits=@($w.FindAll([System.Windows.Automation.TreeScope]::Descendants,$cond) | Where-Object {$_.Current.ClassName -like 'ProseMirror*' -and !$_.Current.IsOffscreen})
if($edits.Count -ne 1){exit}
$e=$edits[0]
$e.SetFocus()
$tp=$e.GetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern)
foreach($sel in $tp.GetSelection()){if($sel.GetText(1).Length){exit}}
if($e.Current.HasKeyboardFocus){'OK'}
