param(
    [Parameter(Mandatory=$true)][string]$ArtifactDirectory,
    [string]$ReportDirectory = 'global-validation',
    [string]$SourceRunId = '',
    [string]$SourceSha = ''
)
$ErrorActionPreference = 'Stop'
$artifact = (Resolve-Path $ArtifactDirectory).Path
$reports = [IO.Path]::GetFullPath($ReportDirectory)
[IO.Directory]::CreateDirectory($reports) | Out-Null
$summaryPath = Join-Path $reports 'global-installer-smoke.json'
$summary = [ordered]@{
    passed = $false
    validation = 'not-validated'
    operating_system = [Environment]::OSVersion.VersionString
    source_run_id = $SourceRunId
    source_sha = $SourceSha
    administrator = $false
    scope = 'all-users'
    checks = @()
    webcam_tested = $false
    interactive_uac_tested = $false
    independent_second_user_tested = $false
    windows_10_11_physical_tested = $false
    limitation = 'Disposable Windows Server runner; elevated token only. This does not validate interactive UAC, a second user account, webcam or Windows 10/11 hardware.'
}
$registry = 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\JPM-FatigueGuard'
$userRegistry = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\JPM-FatigueGuard'
$expectedDirectory = Join-Path $env:ProgramFiles 'JPM-FatigueGuard'
$createdByTest = $false
$installAttempted = $false
$success = $false
$oldHome = $env:FATIGUEGUARD_HOME
$isolatedHome = Join-Path $env:TEMP ('FGGlobalSmoke-' + [guid]::NewGuid().ToString('N'))
$machinePathBefore = $null

function Invoke-BoundedProcess([string]$File, [string[]]$Arguments, [int]$Timeout = 180000) {
    $process = Start-Process -FilePath $File -ArgumentList $Arguments -PassThru
    if (-not $process.WaitForExit($Timeout)) {
        $process.Kill()
        throw "Process timed out: $([IO.Path]::GetFileName($File))"
    }
    if ($process.ExitCode -ne 0) { throw "Process failed: $([IO.Path]::GetFileName($File)) exit $($process.ExitCode)" }
}

function Add-Check([string]$Name) {
    $summary.checks += @{ name = $Name; passed = $true }
}

try {
    if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitProcess) { throw 'Requires a Windows x64 PowerShell host.' }
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identity)
    $summary.administrator = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $summary.administrator) {
        $summary.reason = 'No elevated administrator token; all-users installation was not attempted.'
        throw $summary.reason
    }
    # Never modify or uninstall a pre-existing product on a shared machine.
    if ((Test-Path $registry) -or (Test-Path $userRegistry) -or (Test-Path $expectedDirectory)) {
        throw 'Pre-existing product detected; refusing to modify this machine.'
    }
    $oldStartup = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'JPM-FatigueGuard' -ErrorAction SilentlyContinue
    $commonShortcut = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) 'JPM-FatigueGuard'
    $machinePathBefore = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    if ($oldStartup -or (Test-Path $commonShortcut) -or ($machinePathBefore.Split(';') -icontains $expectedDirectory)) {
        throw 'Pre-existing startup, shortcut or PATH entry detected; refusing to overwrite it.'
    }
    Add-Check 'elevated_clean_disposable_host'
    $setupFiles = @(Get-ChildItem $artifact -Filter 'JPM-FatigueGuard-*-Setup.exe' -File)
    if ($setupFiles.Count -ne 1) { throw 'Expected exactly one real product installer artifact.' }
    $setup = $setupFiles[0].FullName
    $hashText = Get-Content (Join-Path $artifact 'SHA256.txt') -Raw
    $match = [regex]::Match($hashText, '(?im)^\s*Hash\s*:\s*([a-f0-9]{64})\s*$')
    if (-not $match.Success) { throw 'Cannot read expected installer SHA256.' }
    $actualHash = (Get-FileHash $setup -Algorithm SHA256).Hash
    if ($actualHash -ine $match.Groups[1].Value) { throw 'Installer artifact SHA256 mismatch.' }
    $summary.installer_sha256 = $actualHash.ToLowerInvariant()
    Add-Check 'downloaded_installer_sha256'
    $env:FATIGUEGUARD_HOME = $isolatedHome
    $installAttempted = $true
    Invoke-BoundedProcess $setup @('/ALLUSERS', '/S')
    $installed = Get-ItemProperty $registry
    if ($installed.InstallLocation.TrimEnd('\') -ine $expectedDirectory.TrimEnd('\')) { throw 'Unexpected global install location.' }
    if (Test-Path $userRegistry) { throw 'All-users installation registered as current-user.' }
    $createdByTest = $true
    $machinePathInstalled = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    if (-not ($machinePathInstalled.Split(';') -icontains $expectedDirectory)) { throw 'Global command directory missing from machine PATH.' }
    Add-Check 'real_all_users_install_hklm_programfiles_and_machine_path'
    $binary = Join-Path $expectedDirectory 'fatigueguard.exe'
    if (-not (Test-Path $binary)) { throw 'Installed global CLI missing.' }
    $nativeReport = Join-Path $reports 'global-frozen-smoke.json'
    Invoke-BoundedProcess $binary @('--self-test', ('"' + $nativeReport + '"'))
    $native = Get-Content $nativeReport -Raw | ConvertFrom-Json
    if (-not $native.passed -or -not $native.frozen) { throw 'Global native executable smoke did not pass.' }
    Add-Check 'global_frozen_cli_models_and_legal_resources'
    # Inspect real Windows DACLs without logging credentials or account SIDs.
    Invoke-BoundedProcess $binary @('status')
    Invoke-BoundedProcess $binary @('configure', '--sensitivity', 'normal')
    $allowedSids = @($identity.User.Value, 'S-1-5-18')
    foreach ($privatePath in @($isolatedHome, (Join-Path $isolatedHome 'api-token.json'), (Join-Path $isolatedHome 'runtime.json'), (Join-Path $isolatedHome 'service-settings.json'))) {
        if (-not (Test-Path $privatePath)) { throw 'Expected private daemon file was not created.' }
        $acl = Get-Acl -LiteralPath $privatePath
        if (-not $acl.AreAccessRulesProtected) { throw 'Private daemon DACL still inherits parent access.' }
        $seen = @()
        foreach ($rule in $acl.Access) {
            $sid = $rule.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value
            if ($sid -notin $allowedSids -or $rule.AccessControlType -ne 'Allow') { throw 'Private DACL grants an unexpected principal or rule.' }
            $seen += $sid
        }
        if (@($seen | Select-Object -Unique).Count -ne 2) { throw 'Private DACL must allow only current user and LocalSystem.' }
    }
    $summary.private_acl = @{ protected = $true; only_current_user_and_system = $true; files_checked = 3; independent_login_tested = $false }
    Add-Check 'windows_private_directory_token_and_config_dacl_composition'
    Invoke-BoundedProcess $binary @('daemon', '--stop')
    # A directory junction must be rejected before any runtime/token is written.
    $junction = Join-Path $env:TEMP ('FGJunctionSmoke-' + [guid]::NewGuid().ToString('N'))
    $junctionTarget = Join-Path $isolatedHome 'junction-target'
    New-Item -ItemType Directory -Path $junctionTarget | Out-Null
    try {
        New-Item -ItemType Junction -Path $junction -Target $junctionTarget | Out-Null
        $env:FATIGUEGUARD_HOME = $junction
        $deniedOut = Join-Path $isolatedHome 'junction-stdout.txt'
        $deniedErr = Join-Path $isolatedHome 'junction-stderr.txt'
        $denied = Start-Process -FilePath $binary -ArgumentList 'status' -RedirectStandardOutput $deniedOut -RedirectStandardError $deniedErr -PassThru
        if (-not $denied.WaitForExit(30000)) { $denied.Kill(); throw 'Junction refusal timed out.' }
        if ($denied.ExitCode -eq 0) { throw 'CLI accepted a junction as its private configuration directory.' }
        if (@(Get-ChildItem $junctionTarget -Force).Count -ne 0) { throw 'Junction target received private runtime files.' }
        Add-Check 'windows_real_junction_configuration_fails_closed'
    } finally {
        $env:FATIGUEGUARD_HOME = $isolatedHome
        if (Test-Path $junction) { [IO.Directory]::Delete($junction) }
    }
    $transportReport = Join-Path $reports 'global-transports-smoke.json'
    $transportScript = Join-Path $PSScriptRoot 'smoke-transports.py'
    & python $transportScript --executable $binary --report $transportReport
    if ($LASTEXITCODE -ne 0) { throw 'Global official SDK/API smoke failed.' }
    $transport = Get-Content $transportReport -Raw | ConvertFrom-Json
    if (-not $transport.passed) { throw 'Global transport report did not pass.' }
    Add-Check 'global_cli_private_api_official_mcp_default_camera_denied'
    Invoke-BoundedProcess (Join-Path $expectedDirectory 'Uninstall.exe') @('/S')
    for ($i = 0; $i -lt 30 -and (Test-Path $expectedDirectory); $i++) { Start-Sleep -Seconds 1 }
    if ((Test-Path $expectedDirectory) -or (Test-Path $registry)) { throw 'Global uninstall left product files or HKLM registration.' }
    if ([string][Environment]::GetEnvironmentVariable('Path', 'Machine') -cne [string]$machinePathBefore) { throw 'Global uninstall did not restore machine PATH exactly.' }
    Add-Check 'global_uninstall_registration_files_and_machine_path_restored'
    $createdByTest = $false
    $summary.passed = $true
    $summary.validation = 'passed-on-elevated-windows-server-runner'
    $success = $true
} catch {
    $summary.error = $_.Exception.Message
    if ($installAttempted) { $summary.validation = 'failed' }
} finally {
    # Cleanup is limited to a clean-host installation this test attempted.
    if ($installAttempted -and (Test-Path $expectedDirectory)) {
        try {
            $ownsLocation = -not (Test-Path $registry)
            if (Test-Path $registry) {
                $own = Get-ItemProperty $registry
                $ownsLocation = $own.InstallLocation.TrimEnd('\') -ieq $expectedDirectory.TrimEnd('\')
            }
            if ($ownsLocation) {
                $uninstaller = Join-Path $expectedDirectory 'Uninstall.exe'
                if (Test-Path $uninstaller) { Invoke-BoundedProcess $uninstaller @('/S') }
                for ($i = 0; $i -lt 30 -and (Test-Path $expectedDirectory); $i++) { Start-Sleep -Seconds 1 }
                $summary.cleanup_attempted = $true
            }
        } catch { $summary.cleanup_error = $_.Exception.Message }
    }
    if ($installAttempted) {
        $summary.cleanup_files_absent = -not (Test-Path $expectedDirectory)
        $summary.cleanup_hklm_absent = -not (Test-Path $registry)
        $summary.cleanup_machine_path_restored = [string][Environment]::GetEnvironmentVariable('Path', 'Machine') -ceq [string]$machinePathBefore
    }
    $env:FATIGUEGUARD_HOME = $oldHome
    try {
        if (Test-Path $isolatedHome) { Remove-Item $isolatedHome -Recurse -Force }
    } catch {
        $summary.cleanup_private_config_error = $_.Exception.Message
        $summary.passed = $false
        $summary.validation = 'failed'
        $success = $false
    }
    $summary | ConvertTo-Json -Depth 12 | Out-File $summaryPath -Encoding utf8
}
if (-not $success) { throw "Global installation was not validated successfully. See $summaryPath" }
