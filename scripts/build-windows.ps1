param([switch]$SkipTests)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not $IsWindows -and $env:OS -ne 'Windows_NT') { throw 'Se requiere Windows x64.' }
function Check-Native { if ($LASTEXITCODE -ne 0) { throw "Falló el comando anterior: $LASTEXITCODE" } }
function Save-InstallerDiagnostics([string]$Directory) {
    $target = Join-Path $PWD 'dist/installer-logs'
    [IO.Directory]::CreateDirectory($target) | Out-Null
    foreach ($name in @('installer-progress.log', 'installer-path.log')) {
        $source = Join-Path $Directory $name
        if (Test-Path $source) {
            Copy-Item $source (Join-Path $target $name) -Force
            Get-Content $source | Write-Output
        } else { Write-Output "Installer diagnostic not created yet: $name" }
    }
}
python -m pip install --require-hashes --only-binary=:all: --requirement requirements-windows.lock
Check-Native
python -m pip install 'pyinstaller==6.11.1'
Check-Native
python -m pip install --no-deps .
Check-Native
if (-not $SkipTests) {
    python -m unittest discover -s tests -v
    Check-Native
}
python scripts/gather-legal.py
Check-Native
python -m PyInstaller --noconfirm --clean packaging/fatigueguard.spec
Check-Native
$binary = Join-Path $PWD 'dist/JPM-FatigueGuard/fatigueguard.exe'
if (-not (Test-Path $binary)) { throw 'No se generó el ejecutable.' }
$desktop = Join-Path $PWD 'dist/JPM-FatigueGuard/fatigueguard-desktop.exe'
if (-not (Test-Path $desktop)) { throw 'Missing windowless desktop launcher.' }
# Verify PE subsystem is Windows GUI (2), not console (3).
$pe = [IO.File]::ReadAllBytes($desktop)
$peOffset = [BitConverter]::ToInt32($pe, 60)
$subsystem = [BitConverter]::ToUInt16($pe, $peOffset + 24 + 68)
if ($subsystem -ne 2) { throw 'Desktop launcher is not a Windows GUI subsystem executable.' }
$desktopReport = Join-Path $PWD 'dist/desktop-smoke.json'
$desktopCheck = Start-Process -FilePath $desktop -ArgumentList @('--self-test', ('"' + $desktopReport + '"')) -PassThru
if (-not $desktopCheck.WaitForExit(30000)) { $desktopCheck.Kill(); throw 'Desktop self-test timeout.' }
if ($desktopCheck.ExitCode -ne 0 -or -not (Test-Path $desktopReport)) { throw 'Desktop frozen controller smoke failed.' }
$desktopResult = Get-Content $desktopReport -Raw | ConvertFrom-Json
if (-not $desktopResult.passed) { throw 'Desktop controller report failed.' }
$smokeReport = Join-Path $PWD 'dist/frozen-smoke.json'
$smoke = Start-Process -FilePath $binary -ArgumentList @('--self-test', ('"' + $smokeReport + '"')) -PassThru
if (-not $smoke.WaitForExit(120000)) { $smoke.Kill(); throw 'La prueba empaquetada excedió 120 segundos.' }
if ($smoke.ExitCode -ne 0 -or -not (Test-Path $smokeReport)) {
    if (Test-Path $smokeReport) { Get-Content $smokeReport }
    throw "La prueba del ejecutable empaquetado falló: $($smoke.ExitCode)"
}
$smokeResult = Get-Content $smokeReport -Raw | ConvertFrom-Json
if (-not $smokeResult.passed -or -not $smokeResult.frozen) { throw 'Informe de prueba empaquetada inválido.' }
python scripts/smoke-transports.py --executable $binary --report (Join-Path $PWD 'dist/transports-smoke.json')
Check-Native
$nsis = Get-Command makensis.exe -ErrorAction SilentlyContinue
if ($nsis) { $nsis = $nsis.Source }
if (-not $nsis) {
    $candidate = Join-Path ${env:ProgramFiles(x86)} 'NSIS/makensis.exe'
    if (Test-Path $candidate) { $nsis = $candidate }
}
if (-not $nsis) { throw 'No se encontró NSIS. El ejecutable portable está en dist/JPM-FatigueGuard.' }
& $nsis packaging/installer.nsi
Check-Native
$setup = Join-Path $PWD 'dist/JPM-FatigueGuard-1.1.0-Setup.exe'
$testInstall = Join-Path $env:TEMP ('FGSmoke-' + [guid]::NewGuid().ToString('N'))
$pathBefore = [Environment]::GetEnvironmentVariable('Path', 'User')
$install = Start-Process -FilePath $setup -ArgumentList ('/S /D=' + $testInstall) -PassThru
if (-not $install.WaitForExit(120000)) {
    Save-InstallerDiagnostics $testInstall
    & taskkill.exe /PID $install.Id /T /F | Out-Null
    throw 'La instalación silenciosa excedió 120 segundos; revisar etapas y stderr del auxiliar en installer-logs.'
}
Save-InstallerDiagnostics $testInstall
if ($install.ExitCode -ne 0) { throw "Falló la instalación por usuario: $($install.ExitCode)" }
$pathInstalled = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not ($pathInstalled.Split(';') -icontains $testInstall)) { throw 'El instalador no agregó el comando al PATH por usuario.' }
$installedBinary = Join-Path $testInstall 'fatigueguard.exe'
if (-not (Test-Path $installedBinary)) { throw 'El instalador no copió el ejecutable.' }
$shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'JPM-FatigueGuard\JPM-FatigueGuard.lnk'
$shell = New-Object -ComObject WScript.Shell
if (-not (Test-Path -LiteralPath $shortcut)) { throw "Start shortcut was not created at $shortcut" }
$env:FG_SHORTCUT_TARGET = $shell.CreateShortcut($shortcut).TargetPath
$env:FG_EXPECTED_TARGET = Join-Path $testInstall 'fatigueguard-desktop.exe'
Write-Output "Shortcut target: $env:FG_SHORTCUT_TARGET; expected: $env:FG_EXPECTED_TARGET"
# Windows Shell may resolve a long temporary path to its 8.3 alias. Compare
# actual file identity, retaining a strict check of the real launch target.
python -c "import os; a=os.environ['FG_SHORTCUT_TARGET']; b=os.environ['FG_EXPECTED_TARGET']; assert os.path.samefile(a,b), (a,b)"
Check-Native
Remove-Item Env:FG_SHORTCUT_TARGET
Remove-Item Env:FG_EXPECTED_TARGET
# Exercise update with the installed idle daemon running; update must stop it.
$probe = Start-Process -FilePath $installedBinary -ArgumentList 'status' -PassThru
if (-not $probe.WaitForExit(30000)) { $probe.Kill(); throw 'Installed idle daemon probe timeout.' }
if ($probe.ExitCode -ne 0) { throw 'Installed idle daemon failed.' }
$upgrade = Start-Process -FilePath $setup -ArgumentList ('/S /D=' + $testInstall) -PassThru
if (-not $upgrade.WaitForExit(120000)) { $upgrade.Kill(); throw 'Candidate upgrade timeout.' }
if ($upgrade.ExitCode -ne 0) { throw 'Candidate upgrade with active idle daemon failed.' }
$installedReport = Join-Path $PWD 'dist/installed-smoke.json'
$installedCheck = Start-Process -FilePath $installedBinary -ArgumentList @('--self-test', ('"' + $installedReport + '"')) -PassThru
if (-not $installedCheck.WaitForExit(120000)) { $installedCheck.Kill(); throw 'La prueba instalada excedió 120 segundos.' }
if ($installedCheck.ExitCode -ne 0 -or -not (Test-Path $installedReport)) { throw 'Falló la prueba del ejecutable instalado.' }
$installedResult = Get-Content $installedReport -Raw | ConvertFrom-Json
if (-not $installedResult.passed -or -not $installedResult.frozen) { throw 'Informe de prueba instalada inválido.' }
python scripts/smoke-transports.py --executable $installedBinary --report (Join-Path $PWD 'dist/installed-transports-smoke.json')
Check-Native
$registered = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\JPM-FatigueGuard'
if ($registered.InstallLocation -ne $testInstall) { throw 'No coincide el registro de instalación por usuario.' }
$uninstall = Start-Process -FilePath (Join-Path $testInstall 'Uninstall.exe') -ArgumentList '/S' -PassThru
if (-not $uninstall.WaitForExit(120000)) { $uninstall.Kill(); throw 'La desinstalación excedió 120 segundos.' }
for ($i=0; $i -lt 30 -and (Test-Path $testInstall); $i++) { Start-Sleep -Seconds 1 }
if (Test-Path $testInstall) { throw 'La desinstalación no eliminó la carpeta de prueba.' }
if (Test-Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\JPM-FatigueGuard') { throw 'La desinstalación dejó el registro de aplicación.' }
$pathAfter = [Environment]::GetEnvironmentVariable('Path', 'User')
if ([string]$pathAfter -cne [string]$pathBefore) { throw 'La desinstalación no restauró el PATH por usuario.' }
@{ passed = $true; scope = 'current-user'; silent_install = $true; installed_binary_smoke = $true; windowless_pe = $true; start_shortcut = $true; upgrade_idle_daemon = $true; uninstall = $true; webcam_tested = $false } |
    ConvertTo-Json | Out-File dist/installer-smoke.json -Encoding utf8
Get-FileHash dist/JPM-FatigueGuard-1.1.0-Setup.exe -Algorithm SHA256 |
    Format-List | Out-File dist/SHA256.txt -Encoding utf8
