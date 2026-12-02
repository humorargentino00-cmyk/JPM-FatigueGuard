param([string]$ReportDirectory = 'dist/path-helper-validation')
$ErrorActionPreference = 'Stop'
$destination = [IO.Path]::GetFullPath($ReportDirectory)
[IO.Directory]::CreateDirectory($destination) | Out-Null
$helper = Join-Path $PSScriptRoot 'manage-path.ps1'
$windowsPowerShell32 = Join-Path $env:WINDIR 'SysWOW64/WindowsPowerShell/v1.0/powershell.exe'
if (-not (Test-Path $windowsPowerShell32)) { throw '32-bit Windows PowerShell required to reproduce the NSIS helper context.' }
$directory = Join-Path $env:TEMP ('FGPathPreflight-' + [guid]::NewGuid().ToString('N'))
$before = [Environment]::GetEnvironmentVariable('Path', 'User')
$summary = @{ passed = $false; context = 'Windows PowerShell 32-bit used by NSIS'; checks = @() }
try {
    foreach ($action in @('Add', 'Remove')) {
        $stdout = Join-Path $destination ($action + '-stdout.txt')
        $stderr = Join-Path $destination ($action + '-stderr.txt')
        $log = Join-Path $destination ($action + '-stages.txt')
        $arguments = @('-NonInteractive','-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$helper+'"'),'-Action',$action,'-Directory',('"'+$directory+'"'),'-Scope','User','-LogPath',('"'+$log+'"'))
        $process = Start-Process -FilePath $windowsPowerShell32 -ArgumentList $arguments -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
        if (-not $process.WaitForExit(30000)) { $process.Kill(); throw "PATH helper $action timed out before installer compilation." }
        Get-Content $stdout, $stderr, $log -ErrorAction SilentlyContinue | Write-Output
        if ($process.ExitCode -ne 0) { throw "PATH helper $action failed with exit code $($process.ExitCode)." }
        $current = [Environment]::GetEnvironmentVariable('Path', 'User')
        if ($action -eq 'Add' -and -not ($current.Split(';') -icontains $directory)) { throw 'PATH helper did not persist directory.' }
        $summary.checks += @{ action = $action; passed = $true }
    }
    if ([string][Environment]::GetEnvironmentVariable('Path','User') -cne [string]$before) { throw 'PATH helper did not restore prior PATH.' }
    $summary.passed = $true
} catch {
    $summary.error = $_.Exception.Message
    throw
} finally {
    # Remove only this test's entry if a partial operation left it behind.
    $current = [Environment]::GetEnvironmentVariable('Path','User')
    if ($current -and ($current.Split(';') -icontains $directory)) {
        try { & $helper -Action Remove -Directory $directory -Scope User }
        catch { $summary.cleanup_error = $_.Exception.Message }
    }
    $summary | ConvertTo-Json -Depth 6 | Out-File (Join-Path $destination 'path-helper-smoke.json') -Encoding utf8
}
