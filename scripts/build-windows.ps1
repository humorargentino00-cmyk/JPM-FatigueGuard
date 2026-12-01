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
$smokeReport = Join-Path $PWD 'dist/frozen-smoke.json'
$smoke = Start-Process -FilePath $binary -ArgumentList @('--self-test', ('"' + $smokeReport + '"')) -PassThru
if (-not $smoke.WaitForExit(120000)) { $smoke.Kill(); throw 'La prueba empaquetada excedió 120 segundos.' }
if ($smoke.ExitCode -ne 0 -or -not (Test-Path $smokeReport)) {
    if (Test-Path $smokeReport) { Get-Content $smokeReport }
    throw "La prueba del ejecutable empaquetado falló: $($smoke.ExitCode)"
}
$smokeResult = Get-Content $smokeReport -Raw | ConvertFrom-Json
if (-not $smokeResult.passed -or -not $smokeResult.frozen) { throw 'Informe de prueba empaquetada inválido.' }
$nsis = Get-Command makensis.exe -ErrorAction SilentlyContinue
if ($nsis) { $nsis = $nsis.Source }
if (-not $nsis) {
    $candidate = Join-Path ${env:ProgramFiles(x86)} 'NSIS/makensis.exe'
    if (Test-Path $candidate) { $nsis = $candidate }
}
if (-not $nsis) { throw 'No se encontró NSIS. El ejecutable portable está en dist/JPM-FatigueGuard.' }
& $nsis packaging/installer.nsi
Check-Native
$setup = Join-Path $PWD 'dist/JPM-FatigueGuard-1.0.0-Setup.exe'
$testInstall = Join-Path $env:TEMP ('FGSmoke-' + [guid]::NewGuid().ToString('N'))
$install = Start-Process -FilePath $setup -ArgumentList ('/S /D=' + $testInstall) -PassThru
if (-not $install.WaitForExit(120000)) { $install.Kill(); throw 'La instalación silenciosa excedió 120 segundos.' }
if ($install.ExitCode -ne 0) { throw "Falló la instalación por usuario: $($install.ExitCode)" }
$installedBinary = Join-Path $testInstall 'JPM-FatigueGuard.exe'
if (-not (Test-Path $installedBinary)) { throw 'El instalador no copió el ejecutable.' }
$installedReport = Join-Path $PWD 'dist/installed-smoke.json'
$installedCheck = Start-Process -FilePath $installedBinary -ArgumentList @('--self-test', ('"' + $installedReport + '"')) -PassThru
if (-not $installedCheck.WaitForExit(120000)) { $installedCheck.Kill(); throw 'La prueba instalada excedió 120 segundos.' }
if ($installedCheck.ExitCode -ne 0 -or -not (Test-Path $installedReport)) { throw 'Falló la prueba del ejecutable instalado.' }
$installedResult = Get-Content $installedReport -Raw | ConvertFrom-Json
if (-not $installedResult.passed -or -not $installedResult.frozen) { throw 'Informe de prueba instalada inválido.' }
$registered = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\JPM-FatigueGuard'
if ($registered.InstallLocation -ne $testInstall) { throw 'No coincide el registro de instalación por usuario.' }
$uninstall = Start-Process -FilePath (Join-Path $testInstall 'Uninstall.exe') -ArgumentList '/S' -PassThru
if (-not $uninstall.WaitForExit(120000)) { $uninstall.Kill(); throw 'La desinstalación excedió 120 segundos.' }
for ($i=0; $i -lt 30 -and (Test-Path $testInstall); $i++) { Start-Sleep -Seconds 1 }
if (Test-Path $testInstall) { throw 'La desinstalación no eliminó la carpeta de prueba.' }
if (Test-Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\JPM-FatigueGuard') { throw 'La desinstalación dejó el registro de aplicación.' }
@{ passed = $true; scope = 'current-user'; silent_install = $true; installed_binary_smoke = $true; uninstall = $true; webcam_tested = $false } |
    ConvertTo-Json | Out-File dist/installer-smoke.json -Encoding utf8
Get-FileHash dist/JPM-FatigueGuard-1.0.0-Setup.exe -Algorithm SHA256 |
    Format-List | Out-File dist/SHA256.txt -Encoding utf8
