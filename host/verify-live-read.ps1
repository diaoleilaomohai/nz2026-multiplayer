#requires -Version 7.0
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'entry-ownership.ps1')
$root=Split-Path $PSScriptRoot -Parent
$temp=Join-Path $root 'sandbox\live-read-verification'
New-Item -ItemType Directory -Path $temp -Force|Out-Null
$path=Join-Path $temp 'entry.log'
$game='D:\work\nz2026-multiplayer\sandbox\host-pve-01\Client\Binaries\Win64\TGame.exe'
$checks=[ordered]@{}
$checks.missing_returns_empty=((Read-CoopLiveText (Join-Path $temp 'does-not-exist.log')) -eq '')
[IO.File]::WriteAllText($path,'')
$checks.empty_returns_empty=((Read-CoopLiveText $path) -eq '')
$checks.empty_handoff_absent=($null -eq (Get-CoopHandoff (Read-CoopLiveText $path) $game))
$checks.null_handoff_absent=($null -eq (Get-CoopHandoff $null $game))
$stream=[IO.FileStream]::new($path,[IO.FileMode]::Open,[IO.FileAccess]::Write,[IO.FileShare]::None)
try{$checks.locked_returns_empty=((Read-CoopLiveText $path) -eq '')}finally{$stream.Dispose()}
[IO.File]::WriteAllText($path,"game    : $game`ngame pid=12345 mapping=TCLS_SHAREDMEM")
$checks.partial_handoff_absent=($null -eq (Get-CoopHandoff (Read-CoopLiveText $path) $game))
[IO.File]::WriteAllText($path,"game    : $game`ngame pid=12345 mapping=TCLS_SHAREDMEMEMORY12345 blob=4077B`n")
$checks.complete_handoff_exact=((Get-CoopHandoff (Read-CoopLiveText $path) $game) -eq 12345)
[IO.File]::WriteAllText($path,"game    : $game`ngame pid=12345 mapping=TCLS_SHAREDMEMEMORY12346 blob=4077B`n")
$checks.mismatched_mapping_refused=($null -eq (Get-CoopHandoff (Read-CoopLiveText $path) $game))
$checks.wrong_path_refused=($null -eq (Get-CoopHandoff "game : C:\other\TGame.exe`ngame pid=12345 mapping=TCLS_SHAREDMEMEMORY12345 blob=4077B`n" $game))
$report=@{shell=$PSVersionTable.PSVersion.ToString();game_started=$false;checks=$checks;passed=(@($checks.Values|Where-Object{-not $_}).Count -eq 0)}
$report|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $root 'reports\live-read-verification.json') -Encoding utf8
$report|ConvertTo-Json -Depth 5
if(-not $report.passed){exit 1}
