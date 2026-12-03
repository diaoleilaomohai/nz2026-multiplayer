#requires -Version 7.0
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$instance = Join-Path $root 'sandbox\host-pve-01'
$manifest = Get-Content -LiteralPath (Join-Path $instance 'instance.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$sourceSave = Join-Path $manifest.source_root 'Data\save.sqlite3'
$before = (Get-FileHash -LiteralPath $sourceSave -Algorithm SHA256).Hash
$report = [ordered]@{ tested_at=[DateTimeOffset]::Now.ToString('o'); shell=$PSVersionTable.PSVersion.ToString(); isolated_data=$true; original_save_copied=$false; native_ds_disabled=$true; native_multiplayer_verified=$false }
try {
    & (Join-Path $PSScriptRoot 'host.ps1') -Action Start -GameRoot (Join-Path $instance 'Client') | Out-Host
    $record = Get-Content -LiteralPath (Join-Path $instance 'host-state.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $deadline = [DateTime]::UtcNow.AddSeconds(10)
    do {
        $listeners = @(Get-NetTCPConnection -State Listen -LocalPort 55105,55106,55180 -ErrorAction SilentlyContinue)
        if ($listeners.Count -eq 3) { break }
        Start-Sleep -Milliseconds 250
    } while ([DateTime]::UtcNow -lt $deadline)
    $report.pid = $record.pid
    $report.listeners = @($listeners | Select-Object LocalAddress,LocalPort,OwningProcess)
    $report.listener_ownership_ok = ($listeners.Count -eq 3 -and @($listeners | Where-Object OwningProcess -NE $record.pid).Count -eq 0)
    $report.process_identity_status = (& (Join-Path $PSScriptRoot 'host.ps1') -Action Status | ConvertFrom-Json)
    if (-not $report.listener_ownership_ok -or -not $report.process_identity_status.running) { throw 'Independent socket ownership or managed identity check failed.' }
} finally {
    & (Join-Path $PSScriptRoot 'host.ps1') -Action Stop | Out-Host
    $report.process_remaining = [bool](Get-Process -Id $record.pid -ErrorAction SilentlyContinue)
    $report.listener_count_after_stop = @(Get-NetTCPConnection -State Listen -LocalPort 55105,55106,55180 -ErrorAction SilentlyContinue).Count
    $report.source_save_unchanged = ((Get-FileHash -LiteralPath $sourceSave -Algorithm SHA256).Hash -eq $before)
    $report.passed = ($report.listener_ownership_ok -and -not $report.process_remaining -and $report.listener_count_after_stop -eq 0 -and $report.source_save_unchanged)
    $text = $report | ConvertTo-Json -Depth 6
    [IO.File]::WriteAllText((Join-Path $root 'reports\host-infrastructure-ps7.json'),$text)
    Write-Output $text
}
if (-not $report.passed) { exit 1 }
