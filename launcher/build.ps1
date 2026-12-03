param([switch]$SkipTests)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $compiler)) { throw '.NET Framework C# compiler is not available.' }
$source = Join-Path $root 'src\PlayerLauncher.cs'
$bin = Join-Path $root 'bin'
[void][IO.Directory]::CreateDirectory($bin)
$references = @('/r:System.dll','/r:System.Core.dll','/r:System.Drawing.dll','/r:System.Windows.Forms.dll','/r:System.Runtime.Serialization.dll')
& $compiler /nologo /optimize+ /platform:x64 /target:winexe ('/out:' + (Join-Path $root 'NZ26联机玩家端.exe')) @references $source
if ($LASTEXITCODE -ne 0) { throw 'GUI build failed.' }
& $compiler /nologo /optimize+ /platform:x64 /target:exe ('/out:' + (Join-Path $bin 'nz26-player-cli.exe')) @references $source
if ($LASTEXITCODE -ne 0) { throw 'CLI build failed.' }
if (-not $SkipTests) {
    & (Join-Path $bin 'nz26-player-cli.exe') --self-test
    if ($LASTEXITCODE -ne 0) { throw 'Self-test failed.' }
}
Write-Output 'Launcher build complete.'
