param([switch]$SkipTests)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not $IsWindows -and $env:OS -ne 'Windows_NT') { throw 'Se requiere Windows x64.' }
function Check-Native { if ($LASTEXITCODE -ne 0) { throw "Falló el comando anterior: $LASTEXITCODE" } }
python -m pip install --require-hashes --only-binary=:all: --requirement requirements-windows.lock
Check-Native
python -m pip install 'pyinstaller==6.11.1'
Check-Native
if (-not $SkipTests) {
    python -m unittest discover -s tests -v
    Check-Native
}
python scripts/gather-legal.py
Check-Native
python -m PyInstaller --noconfirm --clean packaging/fatigueguard.spec
Check-Native
$binary = Join-Path $PWD 'dist/JPM-FatigueGuard/JPM-FatigueGuard.exe'
if (-not (Test-Path $binary)) { throw 'No se generó el ejecutable.' }
$nsis = Get-Command makensis.exe -ErrorAction SilentlyContinue
if ($nsis) { $nsis = $nsis.Source }
if (-not $nsis) {
    $candidate = Join-Path ${env:ProgramFiles(x86)} 'NSIS/makensis.exe'
    if (Test-Path $candidate) { $nsis = $candidate }
}
if (-not $nsis) { throw 'No se encontró NSIS. El ejecutable portable está en dist/JPM-FatigueGuard.' }
& $nsis packaging/installer.nsi
Check-Native
Get-FileHash dist/JPM-FatigueGuard-1.0.0-Setup.exe -Algorithm SHA256 |
    Format-List | Out-File dist/SHA256.txt -Encoding utf8
