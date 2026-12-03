#requires -Version 7.0
[CmdletBinding()]
param([ValidateSet('Prepare','Restore')][string]$Action='Prepare',[switch]$DryRun)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$instance=Join-Path $root 'sandbox\host-pve-01'
$source=Join-Path ((Get-Content -LiteralPath (Join-Path $instance 'instance.json') -Raw | ConvertFrom-Json).source_root) 'Client\TGame\CookedPC'
$candidate=Join-Path $root 'sandbox\listen-candidate-v2\UTGame.listen.u'
$overlay=Join-Path $root 'sandbox\asset-overlay-listen-v1'
$cooked=Join-Path $instance 'Client\TGame\CookedPC'
$savedLink=Join-Path $instance 'Client\TGame\CookedPC.source-link'
$original=Join-Path $source 'UTGame.u'
$expectedSource='3cb93b6907601755cea433a6bc7406e7f5ad64d89353f355f38dfc93ffaf748b'
$expectedCandidate='2af8c4d175571ca4d91e41a7b76491f03c251d0db1975fa97b703582257f3d96'
$report=[ordered]@{project='COOP26';level='Private stopped asset overlay preparation; no engine claim';source=$source;candidate=$candidate;overlay=$overlay;workspace_link=$cooked;saved_source_link=$savedLink;prepared=$false;activated=$false}
if(@(Get-Process -Name TGame,client-entry,nzserver-gm -ErrorAction SilentlyContinue).Count){throw 'All experiment processes must be stopped before asset overlay changes.'}
$current=Get-Item -LiteralPath $cooked
if($Action -eq 'Restore') {
    $previous=Get-Item -LiteralPath $savedLink
    if($current.LinkType -ne 'Junction' -or $current.Target -ne $overlay -or $previous.LinkType -ne 'Junction' -or $previous.Target -ne $source){throw 'Only the exact stopped workspace overlay can be restored.'}
    if($DryRun){$report.action='Restore';$report | ConvertTo-Json -Depth 5;exit 0}
    # This exact verified junction itself is removed; no recursive deletion.
    Remove-Item -LiteralPath $cooked -Force
    Rename-Item -LiteralPath $savedLink -NewName 'CookedPC'
    $report.restored=((Get-Item -LiteralPath $cooked).Target -eq $source)
    $report.source_unchanged=((Get-FileHash -LiteralPath $original).Hash.ToLowerInvariant() -eq $expectedSource)
    $report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $root 'reports\listen-overlay-restoration.json') -Encoding utf8
    exit 0
}
if($current.LinkType -ne 'Junction' -or $current.Target -ne $source){throw 'Expected the unmodified workspace CookedPC source junction.'}
if((Test-Path -LiteralPath $overlay) -or (Test-Path -LiteralPath $savedLink)){throw 'Overlay or preserved source link already exists; refusing to overwrite.'}
if((Get-FileHash -LiteralPath $original).Hash.ToLowerInvariant() -ne $expectedSource){throw 'Original package hash differs.'}
if((Get-FileHash -LiteralPath $candidate).Hash.ToLowerInvariant() -ne $expectedCandidate){throw 'Candidate package hash differs.'}
$cursor=Get-Item -LiteralPath $candidate
while($cursor -and $cursor.FullName.StartsWith((Join-Path $root 'sandbox'),[StringComparison]::OrdinalIgnoreCase)){
    if($cursor.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Candidate must have physical sandbox ancestry.'}
    $cursor=if($cursor.PSIsContainer){$cursor.Parent}else{$cursor.Directory}
}
if($DryRun){$report | ConvertTo-Json -Depth 5;exit 0}
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Normal administrator context is required for file symbolic links; no security setting is changed.'}
try {
    New-Item -ItemType Directory -Path $overlay | Out-Null
    $files=0;$directories=0
    foreach($item in Get-ChildItem -LiteralPath $source -Force){
        $destination=Join-Path $overlay $item.Name
        if($item.Name -eq 'UTGame.u'){Copy-Item -LiteralPath $candidate -Destination $destination}
        elseif($item.PSIsContainer){New-Item -ItemType Junction -Path $destination -Target $item.FullName | Out-Null;$directories++}
        else{New-Item -ItemType SymbolicLink -Path $destination -Target $item.FullName | Out-Null;$files++}
    }
    $physical=Get-Item -LiteralPath (Join-Path $overlay 'UTGame.u')
    if($physical.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Overlay UTGame.u is not physical.'}
    if((Get-Item -LiteralPath $overlay).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Overlay root is not physical.'}
    if((Get-FileHash -LiteralPath $physical.FullName).Hash.ToLowerInvariant() -ne $expectedCandidate){throw 'Overlay read-back hash mismatch.'}
    $report.file_symlinks=$files;$report.directory_junctions=$directories
    $report.source_package_sha256=(Get-FileHash -LiteralPath $original).Hash.ToLowerInvariant()
    $report.overlay_package_sha256=(Get-FileHash -LiteralPath $physical.FullName).Hash.ToLowerInvariant()
    $report.source_file_identity=(& fsutil.exe file queryfileid $original | Out-String).Trim()
    if($LASTEXITCODE){throw 'Source file identity query failed.'}
    $report.overlay_file_identity=(& fsutil.exe file queryfileid $physical.FullName | Out-String).Trim()
    if($LASTEXITCODE){throw 'Overlay file identity query failed.'}
    $report.source_volume=[IO.Path]::GetPathRoot($original);$report.overlay_volume=[IO.Path]::GetPathRoot($physical.FullName)
    $report.distinct_file_identity=($report.source_volume -ne $report.overlay_volume -or $report.source_file_identity -ne $report.overlay_file_identity)
    if(-not $report.distinct_file_identity){throw 'Candidate file identity is not distinct from the original.'}
    $report.prepared=$true
    Rename-Item -LiteralPath $cooked -NewName 'CookedPC.source-link'
    try {New-Item -ItemType Junction -Path $cooked -Target $overlay | Out-Null}
    catch {Rename-Item -LiteralPath $savedLink -NewName 'CookedPC';throw}
    $report.activated=((Get-Item -LiteralPath $cooked).Target -eq $overlay)
    $report.source_unchanged=((Get-FileHash -LiteralPath $original).Hash.ToLowerInvariant() -eq $expectedSource)
    if(-not $report.source_unchanged){throw 'Original package integrity verification failed.'}
    $report.resolved_workspace_package=(Resolve-Path -LiteralPath (Join-Path $cooked 'UTGame.u')).Path
    $report.rollback='Stop this experiment; remove only the CookedPC junction itself without recursion, then rename preserved CookedPC.source-link to CookedPC. Never delete or write linked asset targets.'
} catch {$report.error=$_.Exception.Message;throw} finally {
    $report.at=(Get-Date).ToString('o')
    $report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $root 'reports\listen-overlay-preparation.json') -Encoding utf8
}
