#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateSet('Prepare','Start','Status','Stop')][string]$Action = 'Status',
    [string]$SourceRoot,
    [string]$InstanceRoot,
    [string]$GameRoot,
    [string]$HostAddress = '127.0.0.1',
    [ValidateRange(1,65535)][int]$RolePort = 55105,
    [ValidateRange(1,65535)][int]$ZonePort = 55106,
    [ValidateRange(1,65504)][int]$DsPort = 55108,
    [ValidateRange(1,65535)][int]$PanelPort = 55180,
    [ValidateRange(1,65535)][int]$RegisterPort = 55181,
    [switch]$Native,
    [string]$Python,
    [int]$ExpectedPid=0
)
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($InstanceRoot)) { $InstanceRoot = Join-Path (Split-Path $PSScriptRoot -Parent) 'sandbox\host-pve-01' }
$instance = [IO.Path]::GetFullPath($InstanceRoot).TrimEnd('\')
$statePath = Join-Path $instance 'host-state.json'
$manifestPath = Join-Path $instance 'instance.json'
function Write-Json($Path, $Value) {
    [IO.File]::WriteAllText($Path, ($Value | ConvertTo-Json -Depth 8), (New-Object Text.UTF8Encoding($false)))
}
function Read-Json($Path) { Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json }
function Quote-Argument([string]$Value) {
    if ($Value.Contains('"')) { throw 'Arguments containing double quotes are unsupported.' }
    '"' + $Value.TrimEnd('\') + '"'
}
function Test-Port([int]$Port) {
    $client = New-Object Net.Sockets.TcpClient
    try {
        $pending = $client.BeginConnect($HostAddress, $Port, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne(500)) { return $false }
        $client.EndConnect($pending)
        return $true
    } catch { return $false } finally { $client.Close() }
}
function Get-OwnedProcess($Record) {
    $proc = Get-Process -Id ([int]$Record.pid) -ErrorAction SilentlyContinue
    if (-not $proc) { return $null }
    if ($proc.Path -ne $Record.executable) { return $null }
    if ($proc.StartTime.ToUniversalTime().Ticks -ne ([datetime]$Record.started_utc).ToUniversalTime().Ticks) { return $null }
    $proc
}
if ($Action -eq 'Prepare') {
    if ([string]::IsNullOrWhiteSpace($SourceRoot)) { throw '-SourceRoot is required for Prepare.' }
    $source = [IO.Path]::GetFullPath($SourceRoot).TrimEnd('\')
    if ($instance -eq $source -or $instance.StartsWith($source + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Use a separate instance outside the source installation.'
    }
    if (Test-Path -LiteralPath $manifestPath) { throw 'Instance already prepared; use another InstanceRoot.' }
    if (Test-Path -LiteralPath $instance) {
        if (Get-ChildItem -LiteralPath $instance -Force | Select-Object -First 1) { throw 'InstanceRoot must be empty.' }
    }
    $serverSource = Join-Path $source 'Server'
    if (-not (Test-Path -LiteralPath (Join-Path $serverSource 'nzserver-gm.exe'))) { throw 'Server/nzserver-gm.exe missing.' }
    New-Item -ItemType Directory -Path $instance,(Join-Path $instance 'Data'),(Join-Path $instance 'Logs') -Force | Out-Null
    Copy-Item -LiteralPath $serverSource -Destination (Join-Path $instance 'Server') -Recurse
    $configSource = Join-Path $source 'Data\server_config.json'
    if (Test-Path -LiteralPath $configSource) { Copy-Item -LiteralPath $configSource -Destination (Join-Path $instance 'Data\server_config.json') }
    else { Write-Json (Join-Path $instance 'Data\server_config.json') @{} }
    Write-Json $manifestPath ([ordered]@{ source_root=$source; prepared_utc=[DateTime]::UtcNow.ToString('o'); personal_save_copied=$false; native_ds_verified=$false })
    Write-Output "Prepared isolated instance: $instance. Personal saves were not copied."
    exit 0
}
if (-not (Test-Path -LiteralPath $manifestPath)) { throw 'Run Prepare first.' }
$manifest = Read-Json $manifestPath
if ($Action -eq 'Stop') {
    if (-not (Test-Path -LiteralPath $statePath)) { Write-Output 'No managed host state.'; exit 0 }
    $state = Read-Json $statePath
    if($ExpectedPid -and [int]$state.pid -ne $ExpectedPid) { throw 'Host ownership changed; refusing to stop another run.' }
    $proc = Get-OwnedProcess $state
    $runtime = Join-Path $instance 'nz-re\runtime'
    if (Test-Path -LiteralPath $runtime) {
        foreach ($launch in Get-ChildItem -LiteralPath $runtime -Filter '*.launch.json' -File) {
            try {
                $match = Read-Json $launch.FullName
                if ($match.stop_file) {
                    $stopPath = [IO.Path]::GetFullPath($match.stop_file)
                    if ($stopPath.StartsWith($instance + '\', [StringComparison]::OrdinalIgnoreCase)) { [IO.File]::WriteAllText($stopPath,'stop') }
                }
            } catch { Write-Warning "Could not signal match manifest $($launch.Name): $_" }
        }
        # Give cooperative helpers time to stop their own engine children.
        Start-Sleep -Milliseconds 800
    }
    if ($proc) {
        # Only descendants of this recorded process with executable paths inside the isolated instance.
        $processes = @(Get-CimInstance Win32_Process)
        $parents = @([int]$proc.Id)
        $owned = @()
        do {
            $next = @($processes | Where-Object { $parents -contains [int]$_.ParentProcessId -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith($instance + '\', [StringComparison]::OrdinalIgnoreCase) })
            $owned += $next
            $parents = @($next | ForEach-Object { [int]$_.ProcessId })
        } while ($parents.Count -gt 0)
        [array]::Reverse($owned)
        foreach ($child in $owned) { Stop-Process -Id $child.ProcessId -ErrorAction SilentlyContinue }
        Stop-Process -Id $proc.Id -ErrorAction SilentlyContinue
        $proc.WaitForExit(5000) | Out-Null
    }
    $state | Add-Member -NotePropertyName stopped_utc -NotePropertyValue ([DateTime]::UtcNow.ToString('o')) -Force
    Write-Json $statePath $state
    Write-Output 'Managed host stopped. No external processes were targeted.'
    exit 0
}
if ($Action -eq 'Status') {
    if (-not (Test-Path -LiteralPath $statePath)) { Write-Output 'Prepared; host not started. Native multiplayer unverified.'; exit 0 }
    $state = Read-Json $statePath
    $alive = [bool](Get-OwnedProcess $state)
    $HostAddress = $state.host_address
    $status = [ordered]@{
        running=$alive; pid=$state.pid; role_tcp=(Test-Port $state.role_port); zone_tcp=(Test-Port $state.zone_port)
        panel_tcp=(Test-Port $state.panel_port); register_tcp=(Test-Port $state.register_port)
        requested_mode=$state.requested_mode; native_multiplayer_verified=$false
        gameplay='UNVERIFIED: player replication, enemies, damage, death and progression require two-client tests.'
    }
    $status | ConvertTo-Json
    exit 0
}
$ip = $null
if (-not [Net.IPAddress]::TryParse($HostAddress, [ref]$ip) -or $ip.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork -or $HostAddress -eq '0.0.0.0') {
    throw 'HostAddress must be a concrete local IPv4 address advertised to clients.'
}
if (@($RolePort,$ZonePort,$PanelPort,$RegisterPort | Select-Object -Unique).Count -ne 4) { throw 'TCP ports must differ.' }
if (Test-Path -LiteralPath $statePath) { if (Get-OwnedProcess (Read-Json $statePath)) { throw 'Managed host is already running.' } }
foreach ($port in @($RolePort,$ZonePort,$PanelPort,$RegisterPort)) {
    $listener = New-Object Net.Sockets.TcpListener ([Net.IPAddress]::Any),$port
    try { $listener.Start() } finally { $listener.Stop() }
}
if ([string]::IsNullOrWhiteSpace($GameRoot)) { $GameRoot = Join-Path $manifest.source_root 'Client' }
$GameRoot = [IO.Path]::GetFullPath($GameRoot)
if ($Native) {
    # Refuse to advertise native readiness before the missing helper/engine path is recovered.
    $readiness = Join-Path (Split-Path $PSScriptRoot -Parent) 'core\native-readiness.json'
    if (-not (Test-Path -LiteralPath $readiness)) { throw 'Native DS blocked: core/native-readiness.json is absent. Infrastructure mode only is available.' }
    $ready = Read-Json $readiness
    if ($ready.native_start_verified -ne $true) { throw 'Native DS blocked: native start has not been verified.' }
    if (-not $GameRoot.StartsWith($instance + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Native GameRoot must be a physical isolated runtime under InstanceRoot.' }
    $cursor = Get-Item -LiteralPath (Join-Path $GameRoot 'Binaries\Win64\TGame.exe')
    while ($cursor -and $cursor.FullName.StartsWith($instance, [StringComparison]::OrdinalIgnoreCase)) {
        if ($cursor.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Native executable and its parent directories must be physical copies.' }
        $cursor = $cursor.Parent
        if (-not $cursor) { break }
    }
    if ([string]::IsNullOrWhiteSpace($Python) -or -not (Test-Path -LiteralPath $Python)) { throw 'Native mode requires an explicit verified Python executable.' }
}
$exe = Join-Path $instance 'Server\nzserver-gm.exe'
$config = Join-Path $instance 'Server\Config'
$argv = @('-role-port',"$RolePort",'-zone-port',"$ZonePort",'-ds-port',"$DsPort",'-panel-addr',"${HostAddress}:$PanelPort",'-register-addr',"${HostAddress}:$RegisterPort",'-public-host',$HostAddress,'-game-root',$GameRoot,'-db',(Join-Path $instance 'Data\save.sqlite3'),'-config',(Join-Path $instance 'Data\server_config.json'))
$tables = [ordered]@{tdr='proto_c2zn_x64.tdr';catalog='current-client-item-catalog.json';'epic-config'='epic_growth_config.json';'epic-rules'='epic_rules.json';'epic-weapons'='epic_growth_weapons.json';'heaven-draw-config'='heaven_draw_config.json';'pack-config'='pack_config.json';'soulbox-config'='soulbox_config.json';'spar-config'='spar_config.json';'welfare-xml'='Net_S_ResourceActivity.xml'}
foreach ($flag in $tables.Keys) { $argv += @("-$flag", (Join-Path $config $tables[$flag])) }
if (-not $Native) { $argv += '-local-match-smoke' }
if ($Python) { $argv += @('-python',$Python) }
$arguments = ($argv | ForEach-Object { Quote-Argument $_ }) -join ' '
$environment = @{ NZ_GAME_ROOT=$instance; NZ_NATIVE_SANDBOX_ROOT=$instance; TEMP=(Join-Path $instance 'Temp'); TMP=(Join-Path $instance 'Temp'); __COMPAT_LAYER=$null }
New-Item -ItemType Directory -Path $environment.TEMP -Force | Out-Null
$proc = Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory (Join-Path $instance 'Server') -Environment $environment -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $instance 'Logs\host-stdout.log') -RedirectStandardError (Join-Path $instance 'Logs\host-stderr.log')
Write-Json $statePath ([ordered]@{ pid=$proc.Id; executable=$exe; started_utc=$proc.StartTime.ToUniversalTime().ToString('o'); host_address=$HostAddress;role_port=$RolePort;zone_port=$ZonePort;ds_port=$DsPort;panel_port=$PanelPort;register_port=$RegisterPort;requested_mode=if($Native){'native-experimental'}else{'infrastructure-only-smoke'};local_match_smoke=(-not [bool]$Native);arguments=$argv;native_multiplayer_verified=$false })
Write-Output "Started isolated host PID $($proc.Id). Mode: $(if($Native){'native-experimental'}else{'infrastructure-only-smoke; native DS disabled'})."
