#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory)][string]$ProgressPath)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'entry-ownership.ps1')
$root=Split-Path $PSScriptRoot -Parent
trap {$_ | Out-String | Set-Content -LiteralPath (Join-Path $root 'sandbox\stop-owned-preflight-error.txt');break}
$instance=Join-Path $root 'sandbox\host-pve-01'
$full=[IO.Path]::GetFullPath($ProgressPath)
if(-not $full.StartsWith((Join-Path $instance 'Logs')+'\',[StringComparison]::OrdinalIgnoreCase) -or [IO.Path]::GetFileName($full) -ne 'progress.json'){throw 'Only a current private baseline progress file is accepted.'}
$progress=Get-Content -LiteralPath $full -Raw | ConvertFrom-Json
$expectedGame=Join-Path $instance 'Client\Binaries\Win64\TGame.exe'
$entry=Get-Process -Id $progress.entry_pid
$entry.Handle | Out-Null
$ownership=Get-CoopOwnedGame $entry $expectedGame (Join-Path (Split-Path $full -Parent) 'entry-stdout.log')
if(-not $ownership -or $ownership.Identity.pid -ne $progress.owned_game.pid -or ([datetime]$ownership.Identity.created).ToUniversalTime().Ticks -ne ([datetime]$progress.owned_game.created).ToUniversalTime().Ticks){throw 'Live held game differs from the exact progress identity.'}
$report=[ordered]@{at=(Get-Date).ToString('o');progress=$full;owned_game=$ownership.Identity;operation='Stop only the attested held game so the waiting entry exits and its original controller runs finally cleanup';success=$false}
try {
    if(-not $ownership.Process.HasExited){$ownership.Process.Kill();$ownership.Process.WaitForExit(10000)|Out-Null}
    $report.game_exit_verified=$ownership.Process.HasExited
    $report.entry_exit_observed=$entry.WaitForExit(10000)
    $report.success=$report.game_exit_verified
} finally {
    $ownership.Process.Dispose();$entry.Dispose()
    $runName=Split-Path (Split-Path $full -Parent) -Leaf
    $report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $root ('reports\owned-stop-'+$runName+'.json')) -Encoding utf8
}
if(-not $report.success){throw 'Verified owned game did not exit.'}
