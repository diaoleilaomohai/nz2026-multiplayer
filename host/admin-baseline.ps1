#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateSet('Ordinary','NativeWorld','ListenWorld')][string]$Mode='Ordinary',
    [ValidateRange(15,600)][int]$Seconds=180,
    [ValidateRange(1,65535)][int]$ZonePort=55106,
    [uint32]$Uin=0,
    [string]$ImageSamplePython,
    [switch]$SourceCatalog,
    [switch]$ExperimentalSingleOwnerUi,
    [string]$SingleOwnerPython,
    [switch]$ObserveOldDsUdp,
    [switch]$ObserveAfterMap540Start,
    [switch]$TimeoutCausalityProbe,
    [switch]$DryRun,
    [switch]$ValidateOnly
)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'entry-ownership.ps1')
$root=Split-Path $PSScriptRoot -Parent
$instance=Join-Path $root 'sandbox\host-pve-01'
$client=Join-Path $instance 'Client'
$entry=Join-Path $instance 'client-entry.exe'
$game=Join-Path $client 'Binaries\Win64\TGame.exe'
$catalogRoot=if($SourceCatalog){Join-Path ((Get-Content -LiteralPath (Join-Path $instance 'instance.json') -Raw | ConvertFrom-Json).source_root) 'Client'}else{$client}
if($SourceCatalog -and $Mode -ne 'Ordinary'){throw 'SourceCatalog is only supported for the ordinary client with native-disabled smoke infrastructure.'}
if($ExperimentalSingleOwnerUi -and ($Mode -ne 'Ordinary' -or -not $SourceCatalog -or $Uin -notin @(0,100001))) { throw 'Private UI experiment requires Ordinary, SourceCatalog and the dedicated owner UIN.' }
if($ObserveOldDsUdp -and -not $ExperimentalSingleOwnerUi){throw 'Old-DS observer is limited to the reviewed one-owner UI experiment.'}
if($ObserveAfterMap540Start -and (-not $ExperimentalSingleOwnerUi -or $ObserveOldDsUdp -or $ImageSamplePython -or $TimeoutCausalityProbe)){
    throw 'Post-start observation requires the one-owner Ordinary run without a second diagnostic observer.'
}
if($TimeoutCausalityProbe -and (-not $ExperimentalSingleOwnerUi -or $ObserveOldDsUdp)){throw 'Timeout timing probe requires one-owner UI mode with the endpoint observer disabled.'}
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$run=Join-Path $instance "Logs\admin-$($Mode.ToLower())-$stamp"
$nativeLog=Join-Path $run 'native.log'
$gameArgs=if($Mode -eq 'Ordinary') { @('-windowed','-ResX=1280','-ResY=720',"-abslog=$nativeLog") } elseif($Mode -eq 'ListenWorld') {
    @('AD34-Capital_340_Main?listen?MaxPlayers=8?Port=55108?ModeId=260?MapId=457?SubModeId=4097?Flags=0','-unattended','-nosound',"-abslog=$nativeLog")
} else {
    @('server','AD34-Capital_340_Main?Port=55108?ModeId=260?MapId=457?SubModeId=4097?Flags=0','-unattended','-nosound',"-abslog=$nativeLog")
}
$identityArgs=if($Uin){@('-uin',"$Uin")}else{@('-account','COOP26_baseline')}
$entryArgs=@('-game-root',$client)+$identityArgs+@('-server','127.0.0.1','-port','55105','-panel','http://127.0.0.1:55180','-wait=true','--')+$gameArgs
$plan=[ordered]@{
    project='COOP26'; mode=$Mode; instance=$instance; entry=$entry; entry_args=$entryArgs; engine=$game
    engine_working_directory=(Split-Path $game -Parent); seconds=$Seconds; log_directory=$run
    host_command=@('host.ps1','-Action','Start','-GameRoot',$catalogRoot,'-ZonePort',[string]$ZonePort)
    catalog_game_root=$catalogRoot
    catalog_read_only=$true
    host_mode='infrastructure-only-smoke; native world is a separate direct engine probe'
    ports=@{role_tcp=55105;zone_tcp=$ZonePort;panel_tcp=55180;native_probe_udp=55108}
    effects=@('Uses only copied runtime, dedicated Data and task-owned processes.','Read-only use of CookedPC/Movies/Splash resource junctions.','No original Data, system settings, firewall or existing VM changes.','Stops its own engine, entry and host when the bounded probe finishes.')
    native_multiplayer_verified=$false
    experimentalSingleOwnerUi=[bool]$ExperimentalSingleOwnerUi
    observeOldDsUdp=[bool]$ObserveOldDsUdp
    timeoutCausalityProbe=[bool]$TimeoutCausalityProbe
    lifecycle_controls=@('A candidate process is assigned ownership only after mapping, parent, name and held-handle creation-time checks.','Game, entry, descendants and host cleanup are independent error-handled steps.','Unknown ownership is reported as unresolved; invisible image paths are not counted as zero.','No preexisting game/entry/managed host is reused or terminated.')
}
if($ObserveAfterMap540Start) {
    $plan.post_start_observation=@{
        lobby_seconds=$Seconds; post_start_seconds=210; hard_sampling_seconds=$Seconds+210
        room_map=540; mode=260; submode=4097; uin=100001
    }
}

function Find-Map540Start($Text) {
    $start = [regex]::Match($Text, '(?m)^\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2} \[zone\] room (\d+) start match by uin=100001 map=AD43-Europe_AD43_PBR_Main mode=260 submode=4097 port=65008 members=1 local-smoke=true\r?$')
    if($start.Success) {
        $roomId = $start.Groups[1].Value
        $created = "(?m)^\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2} \[zone\] room $roomId created by uin=100001 [^\r\n]* mode=260 map=540 submode=4097\r?$"
        if($Text.Substring(0,$start.Index) -match $created) { return $start.Value.TrimEnd() }
    }
}
if($ImageSamplePython) {
    if($Mode -ne 'Ordinary') { throw 'Image sampling is supported only on the ordinary isolated baseline.' }
    if(-not (Test-Path -LiteralPath $ImageSamplePython -PathType Leaf)) { throw 'Explicit verified Python executable is missing.' }
    $plan.image_sample=@{python=$ImageSamplePython;tool=(Join-Path $root 'core\sample_owned_image.py');trigger='first observed ZONE activity with an attested held game handle';timeout_seconds=30;access='QUERY_INFORMATION | VM_READ';output_private=$true;once=$true}
}
if($DryRun) { $plan | ConvertTo-Json -Depth 6; exit 0 }
foreach($path in @($entry,$game,(Join-Path $client 'TGame\Config'),(Join-Path $client 'TGame\Logs'))) {
    $item=Get-Item -LiteralPath $path
    if($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Writable/runtime path must be physical: $path" }
}
# Reject a junction in any executable ancestor. Resource-only junctions are intentionally separate.
$cursor=Get-Item -LiteralPath (Split-Path $game -Parent)
while($cursor -and $cursor.FullName.StartsWith($instance,[StringComparison]::OrdinalIgnoreCase)) {
    if($cursor.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Executable ancestor is a junction: $($cursor.FullName)" }
    $cursor=$cursor.Parent
}
$before=@(Get-Process -Name 'TGame','client-entry' -ErrorAction SilentlyContinue)
if($before.Count) { throw 'An existing game/entry is running. Baseline refuses to risk overlapping a user session; no process was changed.' }
$statePath=Join-Path $instance 'host-state.json'
if(Test-Path -LiteralPath $statePath) {
    $previous=Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
    $previousProcess=Get-Process -Id $previous.pid -ErrorAction SilentlyContinue
    if($previousProcess -and $previousProcess.Path -eq $previous.executable -and $previousProcess.StartTime.ToUniversalTime().Ticks -eq ([datetime]$previous.started_utc).ToUniversalTime().Ticks) {
        throw 'A managed host already exists. This baseline run will not reuse or stop it.'
    }
}
if($ExperimentalSingleOwnerUi) {
    if(-not $SingleOwnerPython -or -not (Test-Path -LiteralPath $SingleOwnerPython -PathType Leaf)) { throw 'Explicit Python runtime is required for read-only owner-count preflight.' }
    $ownerCheck=& $SingleOwnerPython -B (Join-Path $PSScriptRoot 'check-single-owner.py')
    if($LASTEXITCODE -ne 0){throw 'Private UI owner-account preflight failed.'}
    $plan.single_owner_preflight=($ownerCheck | ConvertFrom-Json)
}
if($TimeoutCausalityProbe) {
    $timeoutConfig=Join-Path $client 'Engine\Config\BaseEngine.ini'
    $timeoutManifest=Get-Content -LiteralPath (Join-Path $root 'sandbox\timeout-probe-v1\manifest.json') -Raw | ConvertFrom-Json
    if((Get-FileHash -LiteralPath $timeoutConfig -Algorithm SHA256).Hash -ne $timeoutManifest.candidate_sha256){throw 'Timeout timing probe config hash does not match the reviewed single-value artifact.'}
    if((Get-FileHash -LiteralPath (Join-Path $root 'sandbox\asset-overlay-listen-v1\UTGame.u') -Algorithm SHA256).Hash -ne '0BABA026A48C8AF157DD02AD2978DC2012FE8F82597BBA79BEC2439B0A64627C'){throw 'Timeout timing probe package differs from the existing UI candidate.'}
    $plan.timeout_probe=@{section='IpDrv.TcpNetDriver';property='InitialConnectTimeout';before=180;after=15;config_sha256=$timeoutManifest.candidate_sha256;package_unchanged=$true;endpoint_observer_disabled=$true;purpose='Causal timing diagnostic; faster failure is not PVE success'}
}
if($ValidateOnly) { $plan.validation_passed=$true; $plan | ConvertTo-Json -Depth 6; exit 0 }
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Administrator context required by the original installation instructions and TGame manifest. No UAC prompt was opened. Run this reviewed script in an administrator PowerShell 7 session.'
}
New-Item -ItemType Directory -Path $run,(Join-Path $instance 'Temp') -Force | Out-Null
$stdout=Join-Path $run 'entry-stdout.log';$stderr=Join-Path $run 'entry-stderr.log'
$hostStarted=$false;$entryProcess=$null;$ownedGame=$null;$ownedGameHandle=$null;$ownedHostPid=0;$fatal=$null;$cleanupErrors=@();$sampleProcess=$null;$sampleAttempted=$false;$dsObserverProcess=$null;$dsObserverAttempted=$false
$sourceSave=Join-Path ((Get-Content -LiteralPath (Join-Path $instance 'instance.json') -Raw | ConvertFrom-Json).source_root) 'Data\save.sqlite3'
$sourceSaveBefore=(Get-FileHash -LiteralPath $sourceSave -Algorithm SHA256).Hash
$controllerStarted=[DateTime]::UtcNow
$report=[ordered]@{plan=$plan; elevated_admin=$true; samples=@();monitoring_warnings=@(); ordinary_baseline_verified=$false; native_multiplayer_verified=$false; lifecycle_validation=@{preflight_rejected_preexisting_sessions=$true;candidate_committed_only_after_held_identity_check=$true;cleanup_stages_independent=$true;actual_owned_exit_verified=$null}}
try {
    & (Join-Path $PSScriptRoot 'host.ps1') -Action Start -GameRoot $catalogRoot -ZonePort $ZonePort | Out-Host
    $hostStarted=$true
    $ownedHostPid=[int]((Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json).pid)
    $hostDeadline=[DateTime]::UtcNow.AddSeconds(15)
    do {
        $listeners=@(Get-NetTCPConnection -State Listen -LocalPort 55105,$ZonePort,55180 -ErrorAction SilentlyContinue | Where-Object OwningProcess -EQ $ownedHostPid)
        if($listeners.Count -eq 3) { break }
        if(-not (Get-Process -Id $ownedHostPid -ErrorAction SilentlyContinue)) { throw 'Isolated infrastructure process exited before becoming ready.' }
        Start-Sleep -Milliseconds 200
    } while([DateTime]::UtcNow -lt $hostDeadline)
    if($listeners.Count -ne 3) { throw 'Isolated infrastructure did not acquire all three required loopback TCP ports.' }
    $environment=@{NZ_GAME_ROOT=$instance;NZ_NATIVE_SANDBOX_ROOT=$instance;TEMP=(Join-Path $instance 'Temp');TMP=(Join-Path $instance 'Temp');__COMPAT_LAYER=$null}
    foreach($arg in $entryArgs) { if($arg.Contains('"')) { throw 'Unsupported quoted argument.' } }
    $quoted=($entryArgs | ForEach-Object {'"'+$_.TrimEnd('\')+'"'}) -join ' '
    $entryProcess=Start-Process -FilePath $entry -ArgumentList $quoted -WorkingDirectory $instance -WindowStyle Hidden -PassThru -Environment $environment -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    $report.entry_pid=$entryProcess.Id
    $deadline=[DateTime]::UtcNow.AddSeconds($Seconds)
    $postStart=$null
    if($ObserveAfterMap540Start) {
        $postStart=[ordered]@{
            lobby_deadline_utc=$deadline.ToString('o'); hard_deadline_utc=$deadline.AddSeconds(210).ToString('o')
            start_marker=$null; first_observed_utc=$null; sample_deadline_utc=$null
            last_game_alive_utc=$null; covered_seconds=0; status='no_verified_start'
        }
        $report.post_start_observation=$postStart
    }
    do {
        if(-not $ownedGameHandle) {
            $ownership=Get-CoopOwnedGame $entryProcess $game $stdout
            if($ownership){$ownedGameHandle=$ownership.Process;$ownedGame=$ownership.Snapshot;$report.owned_game_identity=$ownership.Identity}
        }
        if($ObserveOldDsUdp -and $ownedGameHandle -and -not $dsObserverAttempted) {
            $dsObserverAttempted=$true
            $observerOutput=Join-Path $run 'owned-ds-observer.json'
            $observerArgs=@('-X','utf8','-B',(Join-Path $PSScriptRoot 'observe-owned-ds.py'),'--pid',[string]$ownedGameHandle.Id,'--parent-pid',[string]$entryProcess.Id,'--host-pid',[string]$ownedHostPid,'--created-utc',$ownedGameHandle.StartTime.ToUniversalTime().ToString('o'),'--entry-log',$stdout,'--output',$observerOutput,'--seconds',[string]$Seconds)
            foreach($arg in $observerArgs){if($arg.Contains('"')){throw 'Unsupported quoted observer argument.'}}
            $observerQuoted=($observerArgs | ForEach-Object {'"'+$_.TrimEnd('\')+'"'}) -join ' '
            $dsObserverProcess=Start-Process -FilePath $SingleOwnerPython -ArgumentList $observerQuoted -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $run 'observer-stdout.log') -RedirectStandardError (Join-Path $run 'observer-stderr.log')
            $dsObserverProcess.Handle | Out-Null
            $report.old_ds_observer=@{pid=$dsObserverProcess.Id;parent_pid=$PID;created_utc=$dsObserverProcess.StartTime.ToUniversalTime().ToString('o');process_handle_held=$true;output_private=$observerOutput;receive_only=$true;udp='127.0.0.1:65008';tcp='Only owned PID remote127.0.0.1:65008 state snapshots';raw_payload_stored=$false}
        }
        if($dsObserverProcess -and $dsObserverProcess.HasExited -and -not $ownedGameHandle.HasExited -and -not $entryProcess.HasExited){throw 'Receive-only observer exited during the active experiment; inspect its private status.'}
        if($ImageSamplePython -and $ownedGameHandle -and -not $sampleAttempted -and (Read-CoopLiveText (Join-Path $instance 'Logs\host-stderr.log')) -match '\[zone\].*uin=') {
            $sampleAttempted=$true
            $sampleArgs=@('-X','utf8','-B',(Join-Path $root 'core\sample_owned_image.py'),'--pid',[string]$ownedGameHandle.Id,'--parent-pid',[string]$entryProcess.Id,'--created-utc',$ownedGameHandle.StartTime.ToUniversalTime().ToString('o'),'--expected-exe',$game,'--entry-log',$stdout,'--output-root',(Join-Path $run 'image-sample'),'--sandbox-root',$instance)
            foreach($arg in $sampleArgs) { if($arg.Contains('"')) { throw 'Unsupported quoted sampling argument.' } }
            $sampleQuoted=($sampleArgs | ForEach-Object {'"'+$_.TrimEnd('\')+'"'}) -join ' '
            $report.image_sample=@{started_utc=[DateTime]::UtcNow.ToString('o');timeout_seconds=30;private_directory=(Join-Path $run 'image-sample');trigger='observed ZONE uin activity';process_writes=$false;heap_read=$false}
            $sampleProcess=Start-Process -FilePath $ImageSamplePython -ArgumentList $sampleQuoted -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $run 'sample-stdout.log') -RedirectStandardError (Join-Path $run 'sample-stderr.log')
            $sampleProcess.Handle | Out-Null
            $report.image_sample.sampler_identity=@{pid=$sampleProcess.Id;parent_pid=$PID;created_utc=$sampleProcess.StartTime.ToUniversalTime().ToString('o');executable=$ImageSamplePython;handle_held=$true}
            $report.image_sample.timed_out=(-not $sampleProcess.WaitForExit(30000))
            if(-not $sampleProcess.HasExited) {$sampleProcess.Kill();$sampleProcess.WaitForExit(5000) | Out-Null}
            $report.image_sample.exited=$sampleProcess.HasExited
            $report.image_sample.exit_code=if($sampleProcess.HasExited){$sampleProcess.ExitCode}else{$null}
            $report.image_sample.completed_utc=[DateTime]::UtcNow.ToString('o')
        }
        $udp=@(Get-NetUDPEndpoint -LocalPort 55108 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess)
        if($ExperimentalSingleOwnerUi) {
            # SourceCatalog uses loopback-only, native-disabled single-owner smoke.
            # Stop through the same held finally lifecycle on any scope expansion.
            $scopeText=Read-CoopLiveText (Join-Path $instance 'Logs\host-stderr.log')
            $scopeUins=@([regex]::Matches($scopeText,'\[zone\].*?uin=(\d+)') | ForEach-Object { $_.Groups[1].Value } | Select-Object -Unique)
            if(@($scopeUins | Where-Object { $_ -ne '100001' }).Count){throw 'Single-owner UI experiment observed an unrelated authenticated UIN.'}
            $scopeStarts=@([regex]::Matches($scopeText,'room (\d+) start match by uin=(\d+).*?members=(\d+) local-smoke=(true|false)'))
            foreach($scopeStart in $scopeStarts) {
                if($scopeStart.Groups[2].Value -ne '100001' -or $scopeStart.Groups[3].Value -ne '1' -or $scopeStart.Groups[4].Value -ne 'true') {throw 'Single-owner UI experiment requires exactly one owner member and smoke mode.'}
                $scopeCreated='room '+[regex]::Escape($scopeStart.Groups[1].Value)+' created by uin=100001 '
                if($scopeText -notmatch $scopeCreated){throw 'Started room does not have the attested dedicated owner.'}
            }
            $scopeGames=@(Get-Process -Name 'TGame','client-entry' -ErrorAction SilentlyContinue)
            if($scopeGames.Count -gt 2){throw 'A second game/entry was observed; single-owner UI experiment aborted.'}
            $report.single_owner_scope=[ordered]@{experimentalSingleOwnerUi=$true;authenticated_uins=$scopeUins;start_count=$scopeStarts.Count;single_member_smoke_owner_verified=($scopeStarts.Count -gt 0);checked_utc=[DateTime]::UtcNow.ToString('o')}
            if($postStart) {
                if($scopeStarts.Count -gt 1) { throw 'Post-start observation requires exactly one start.' }
                $now=[DateTime]::UtcNow
                if(-not $postStart.start_marker -and $now -lt $deadline) {
                    $marker=Find-Map540Start $scopeText
                    if($marker) {
                        $postStart.start_marker=$marker
                        $postStart.first_observed_utc=$now.ToString('o')
                        $deadline=$now.AddSeconds(210)
                        $postStart.sample_deadline_utc=$deadline.ToString('o')
                        $postStart.status='incomplete'
                    }
                }
                if($postStart.start_marker -and $ownedGameHandle -and -not $ownedGameHandle.HasExited -and -not $entryProcess.HasExited) {
                    $postStart.last_game_alive_utc=$now.ToString('o')
                    $postStart.covered_seconds=[Math]::Round(($now-([datetime]$postStart.first_observed_utc).ToUniversalTime()).TotalSeconds,3)
                    if($postStart.covered_seconds -ge 210) { $postStart.status='complete' }
                }
            }
        }
        $report.samples+=@{at_utc=[DateTime]::UtcNow.ToString('o');entry_alive=(-not $entryProcess.HasExited);game_pid=if($ownedGame){$ownedGame.ProcessId}else{$null};udp=$udp}
        $progress=@{at_utc=[DateTime]::UtcNow.ToString('o');mode=$Mode;entry_pid=$entryProcess.Id;owned_game=$report.owned_game_identity;latest_sample=$report.samples[-1];native_multiplayer_verified=$false}
        if($postStart){ $progress.post_start_observation=$postStart }
        try{[IO.File]::WriteAllText((Join-Path $run 'progress.json'),($progress | ConvertTo-Json -Depth 6))}catch [IO.IOException]{$report.monitoring_warnings+=$_.Exception.Message}
        if($entryProcess.HasExited -or ($postStart -and $ownedGameHandle -and $ownedGameHandle.HasExited)) { break }
        if($postStart) {
            $remaining=[Math]::Ceiling(($deadline-[DateTime]::UtcNow).TotalMilliseconds)
            if($remaining -le 0) { break }
            Start-Sleep -Milliseconds ([Math]::Min(1000,$remaining))
        } else {
            Start-Sleep -Milliseconds 1000
        }
    } while($postStart -or [DateTime]::UtcNow -lt $deadline)
    $report.entry_exited=$entryProcess.HasExited
    $report.entry_exit_code=if($entryProcess.HasExited){$entryProcess.ExitCode}else{$null}
    $report.native_log_present=(Test-Path -LiteralPath $nativeLog)
    $report.note='Evidence collection only. Review engine/ROLE logs for actual authentication and map load; process survival is insufficient. NativeWorld is a direct probe, not a joined multiplayer room.'
} catch { $fatal=$_; $report.error=$_.Exception.Message } finally {
    try {if($sampleProcess -and -not $sampleProcess.HasExited){$sampleProcess.Kill();$sampleProcess.WaitForExit(5000) | Out-Null;if(-not $sampleProcess.HasExited){throw 'Owned sampler did not confirm exit.'}}}catch{$cleanupErrors+=$_.Exception.Message}
    if($entryProcess -and -not $ownedGameHandle) {
        try{$ownership=Get-CoopOwnedGame $entryProcess $game $stdout;if($ownership){$ownedGameHandle=$ownership.Process;$ownedGame=$ownership.Snapshot;$report.owned_game_identity=$ownership.Identity}}catch{$cleanupErrors+=$_.Exception.Message}
    }
    # Restrict cleanup by both parent identity and the exact isolated executable path.
    try { if($entryProcess) {
        $snapshot=@(Get-CimInstance Win32_Process)
        $parents=@($entryProcess.Id);$owned=@()
        do {
            $next=@($snapshot | Where-Object { $parents -contains [int]$_.ParentProcessId -and (($_.ExecutablePath -and $_.ExecutablePath.StartsWith($instance+'\',[StringComparison]::OrdinalIgnoreCase)) -or ($ownedGameHandle -and $_.ProcessId -eq $ownedGameHandle.Id)) })
            $owned+=$next;$parents=@($next | ForEach-Object { [int]$_.ProcessId })
        } while($parents.Count)
        [array]::Reverse($owned)
        foreach($child in $owned) {
            if($ownedGameHandle -and $child.ProcessId -eq $ownedGameHandle.Id) { continue }
            $live=Get-Process -Id $child.ProcessId -ErrorAction SilentlyContinue
            if($live -and $live.Path -eq $child.ExecutablePath -and [Math]::Abs($live.StartTime.ToUniversalTime().Ticks-$child.CreationDate.ToUniversalTime().Ticks) -lt 10000) {
                Stop-Process -Id $live.Id -ErrorAction SilentlyContinue
                $live.WaitForExit(5000) | Out-Null
            }
        }
    } } catch { $cleanupErrors+=$_.Exception.Message }
    try {
        if($ownedGameHandle -and -not $ownedGameHandle.HasExited) {
            $ownedGameHandle.Kill();$ownedGameHandle.WaitForExit(10000) | Out-Null
            if(-not $ownedGameHandle.HasExited){throw 'Owned game did not confirm exit.'}
        }
    } catch { $cleanupErrors+=$_.Exception.Message }
    try {
        if($entryProcess -and -not $entryProcess.HasExited) {
            $entryProcess.Kill();$entryProcess.WaitForExit(5000) | Out-Null
            if(-not $entryProcess.HasExited){throw 'Owned entry did not confirm exit.'}
        }
    } catch { $cleanupErrors+=$_.Exception.Message }
    try {
        if($dsObserverProcess) {
            # Its loop exits when the independently held game exits. Give it a
            # bounded chance to flush metadata, then clean only this held child.
            $dsObserverProcess.WaitForExit(5000) | Out-Null
            if(-not $dsObserverProcess.HasExited){$dsObserverProcess.Kill();$dsObserverProcess.WaitForExit(5000) | Out-Null}
            if(-not $dsObserverProcess.HasExited){throw 'Owned UDP observer did not confirm exit.'}
            $report.old_ds_observer.exited=$true
            $report.old_ds_observer.exit_code=$dsObserverProcess.ExitCode
            $dsObserverProcess.Dispose()
        }
    } catch { $cleanupErrors+=$_.Exception.Message }
    try { if($hostStarted) { & (Join-Path $PSScriptRoot 'host.ps1') -Action Stop -ExpectedPid $ownedHostPid | Out-Host } } catch { $cleanupErrors+=$_.Exception.Message }
    foreach($name in @('host-stdout.log','host-stderr.log')) {
        $path=Join-Path $instance ('Logs\'+$name)
        try { if(Test-Path -LiteralPath $path) { Copy-Item -LiteralPath $path -Destination (Join-Path $run $name) } } catch { $cleanupErrors+=$_.Exception.Message }
    }
    $report.source_save_unchanged=((Get-FileHash -LiteralPath $sourceSave -Algorithm SHA256).Hash -eq $sourceSaveBefore)
    $report.owned_game_exited=if($ownedGameHandle){$ownedGameHandle.HasExited}else{$null}
    $report.lifecycle_validation.actual_owned_exit_verified=$report.owned_game_exited
    $report.ownership_unresolved=(-not [bool]$ownedGameHandle)
    $report.residual_instance_game_processes=if($ownedGameHandle){[int](-not $ownedGameHandle.HasExited)}else{$null}
    if($ownedGameHandle){$ownedGameHandle.Dispose()}
    $report.tcp_listeners_after_stop=@(Get-NetTCPConnection -LocalPort 55105,$ZonePort,55180 -State Listen -ErrorAction SilentlyContinue).Count
    $report.cleanup_errors=$cleanupErrors
    $report.controller_elapsed_seconds=[Math]::Round(([DateTime]::UtcNow-$controllerStarted).TotalSeconds,3)
    $text=$report | ConvertTo-Json -Depth 10
    [IO.File]::WriteAllText((Join-Path $run 'report.json'),$text)
    [IO.File]::WriteAllText((Join-Path $root "reports\admin-$($Mode.ToLower())-$stamp.json"),$text)
    Write-Output "Evidence saved: $run\report.json"
}
if($fatal) { throw $fatal }
if($cleanupErrors.Count) { throw ('Cleanup errors: '+($cleanupErrors -join '; ')) }
