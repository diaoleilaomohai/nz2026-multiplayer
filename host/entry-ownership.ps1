#requires -Version 7.0
function Read-CoopLiveText([string]$Path) {
    $stream=$null;$reader=$null
    try {
        $stream=[IO.FileStream]::new($Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
        $reader=[IO.StreamReader]::new($stream,[Text.Encoding]::UTF8,$true)
        return [string]$reader.ReadToEnd()
    } catch [IO.IOException] { return '' } finally {
        if($reader){$reader.Dispose()}elseif($stream){$stream.Dispose()}
    }
}
function Get-CoopHandoff([string]$Text,[string]$GamePath) {
    if([string]::IsNullOrEmpty($Text)){return $null}
    if($Text -notmatch ('(?m)^game\s+: '+[regex]::Escape($GamePath)+'\s*$')){return $null}
    $match=[regex]::Match($Text,'(?m)^game pid=(\d+) mapping=TCLS_SHAREDMEMEMORY\1 blob=4077B\s*$')
    if(-not $match.Success){return $null}
    return [int]$match.Groups[1].Value
}
function Get-CoopOwnedGame([Diagnostics.Process]$EntryProcess,[string]$GamePath,[string]$StdoutPath) {
    $childPid=Get-CoopHandoff (Read-CoopLiveText $StdoutPath) $GamePath
    if(-not $childPid){return $null}
    $candidate=Get-CimInstance Win32_Process -Filter "ProcessId=$childPid" -ErrorAction SilentlyContinue
    if(-not $candidate){return $null}
    if($candidate.Name -ne 'TGame.exe' -or $candidate.ParentProcessId -ne $EntryProcess.Id -or $candidate.CreationDate.ToUniversalTime() -lt $EntryProcess.StartTime.ToUniversalTime().AddMilliseconds(-1)) { throw 'Handoff child identity differs; refusing ownership.' }
    $handle=Get-Process -Id $childPid -ErrorAction SilentlyContinue
    if(-not $handle){return $null}
    try {
        $held=$handle.Handle
        if($handle.HasExited){$handle.Dispose();return $null}
        if($handle.ProcessName -ne 'TGame' -or [Math]::Abs($handle.StartTime.ToUniversalTime().Ticks-$candidate.CreationDate.ToUniversalTime().Ticks) -ge 10000) { throw 'Held game handle differs from the verified handoff child.' }
    } catch {
        $errorRecord=$_
        $exited=$false;try{$exited=$handle.HasExited}catch{}
        $handle.Dispose()
        if($exited){return $null}
        throw $errorRecord
    }
    return [pscustomobject]@{Process=$handle;Snapshot=$candidate;Identity=@{pid=$childPid;parent_pid=$EntryProcess.Id;created=$candidate.CreationDate.ToString('o');mapping_verified=$true;logged_executable=$GamePath;image_path_visible=[bool]$candidate.ExecutablePath;process_handle_held=$true}}
}
