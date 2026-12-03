#requires -Version 7.0
[CmdletBinding()]
param([switch]$DryRun)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$instance=Join-Path $root 'sandbox\host-pve-01'
$log=Join-Path $instance 'Logs\admin-ordinary-20261203-183847-538\entry-stdout.log'
$targetPid=36588;$parentPid=41880;$created=[datetime]'2026-12-03T18:38:49.470303+08:00'
$expectedGame=Join-Path $instance 'Client\Binaries\Win64\TGame.exe'
$text=Get-Content -LiteralPath $log -Raw
if($text -notmatch '(?m)^game\s+: '+[regex]::Escape($expectedGame)+'\s*$' -or $text -notmatch 'game pid=36588 mapping=TCLS_SHAREDMEMEMORY36588 blob=4077B') { throw 'Recorded executable/mapping identity does not match.' }
$cim=Get-CimInstance Win32_Process -Filter "ProcessId=$targetPid"
if(-not $cim) { throw 'Recorded process no longer exists. No process was targeted.' }
if($cim.Name -ne 'TGame.exe' -or [int]$cim.ParentProcessId -ne $parentPid -or [math]::Abs($cim.CreationDate.ToUniversalTime().Ticks-$created.ToUniversalTime().Ticks) -ge 10000) { throw 'PID/parent/name/creation identity differs. Refusing cleanup.' }
$proc=Get-Process -Id $targetPid
if(-not $DryRun){$handle=$proc.Handle}
if($proc.ProcessName -ne 'TGame' -or [math]::Abs($proc.StartTime.ToUniversalTime().Ticks-$created.ToUniversalTime().Ticks) -ge 10000) { throw 'Live process identity differs.' }
$plan=[ordered]@{target_pid=$targetPid;parent_pid=$parentPid;creation_time=$created.ToString('o');process_name=$proc.ProcessName;mapping_log=$log;expected_executable=$expectedGame;executable_visibility=$cim.ExecutablePath;identity_verified=$true;dryrun=[bool]$DryRun;operation='Terminate only the verified task-owned game process; no host/user/VM targets.'}
if($DryRun) { $plan | ConvertTo-Json; exit 0 }
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Administrator context required; this script does not open UAC.'}
try {
    # Hold the verified process handle through termination so PID reuse cannot redirect it.
    if($proc.HasExited){throw 'Process exited before cleanup; no termination performed.'}
    $proc.Kill();$proc.WaitForExit(10000) | Out-Null
    $plan.exited=$proc.HasExited
    $plan.success=$proc.HasExited
} catch { $plan.success=$false;$plan.error=$_.Exception.Message } finally {
    $plan | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $root 'reports\admin-ordinary-owned-game-cleanup.json') -Encoding utf8
    if($proc){$proc.Dispose()}
}
if(-not $plan.success){throw 'Verified game cleanup failed; see report.'}
