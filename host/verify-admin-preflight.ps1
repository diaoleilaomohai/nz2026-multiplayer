#requires -Version 7.0
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$instance=Join-Path $root 'sandbox\host-pve-01'
$report=[ordered]@{shell=$PSVersionTable.PSVersion.ToString();uac_triggered=$false;game_started=$false}
$ownedPid=0
try {
    & (Join-Path $PSScriptRoot 'host.ps1') -Action Start -GameRoot (Join-Path $instance 'Client') | Out-Host
    $ownedPid=[int]((Get-Content -LiteralPath (Join-Path $instance 'host-state.json') -Raw | ConvertFrom-Json).pid)
    $deadline=[DateTime]::UtcNow.AddSeconds(10)
    do { $listening=@(Get-NetTCPConnection -LocalPort 55180 -State Listen -ErrorAction SilentlyContinue).Count; if($listening){break};Start-Sleep -Milliseconds 200 } while([DateTime]::UtcNow -lt $deadline)
    $blob=Join-Path $instance 'Data\COOP26-baseline.handoff.bin'
    $output=& (Join-Path $instance 'client-entry.exe') -game-root (Join-Path $instance 'Client') -server 127.0.0.1 -port 55105 -panel http://127.0.0.1:55180 -account COOP26_baseline -dump-blob $blob 2>&1 | Out-String
    $report.registration_exit_code=$LASTEXITCODE
    $report.registration_output=$output
    $report.handoff_bytes=if(Test-Path -LiteralPath $blob){(Get-Item -LiteralPath $blob).Length}else{0}
    $report.dedicated_identity_ready=($LASTEXITCODE -eq 0 -and $report.handoff_bytes -eq 4077)
    try { & (Join-Path $PSScriptRoot 'admin-baseline.ps1') -ValidateOnly | Out-Null; $report.preexisting_host_refused=$false } catch { $report.preexisting_host_refused=($_.Exception.Message -like '*host already exists*') }
    try { & (Join-Path $PSScriptRoot 'host.ps1') -Action Stop -ExpectedPid ($ownedPid+1) | Out-Null; $report.foreign_pid_refused=$false } catch { $report.foreign_pid_refused=($_.Exception.Message -like '*ownership changed*') }
    $report.original_host_still_alive=[bool](Get-Process -Id $ownedPid -ErrorAction SilentlyContinue)
} finally {
    if($ownedPid){& (Join-Path $PSScriptRoot 'host.ps1') -Action Stop -ExpectedPid $ownedPid | Out-Host}
}
try { & (Join-Path $PSScriptRoot 'admin-baseline.ps1') -Seconds 15 | Out-Null; $report.non_admin_refused=$false } catch { $report.non_admin_refused=($_.Exception.Message -like '*Administrator context required*') }
$report.remaining_host=[bool](Get-Process -Id $ownedPid -ErrorAction SilentlyContinue)
$report.passed=($report.dedicated_identity_ready -and $report.preexisting_host_refused -and $report.foreign_pid_refused -and $report.original_host_still_alive -and $report.non_admin_refused -and -not $report.remaining_host)
$text=$report | ConvertTo-Json -Depth 6
[IO.File]::WriteAllText((Join-Path $root 'reports\admin-preflight-verification.json'),$text)
Write-Output $text
if(-not $report.passed){exit 1}
