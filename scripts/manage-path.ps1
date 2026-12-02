param(
    [Parameter(Mandatory=$true)][ValidateSet('Add','Remove')][string]$Action,
    [Parameter(Mandatory=$true)][string]$Directory,
    [ValidateSet('User','Machine')][string]$Scope = 'User'
)
$ErrorActionPreference = 'Stop'
$root = if ($Scope -eq 'Machine') { [Microsoft.Win32.Registry]::LocalMachine } else { [Microsoft.Win32.Registry]::CurrentUser }
$keyPath = if ($Scope -eq 'Machine') { 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment' } else { 'Environment' }
$key = $root.CreateSubKey($keyPath)
try {
    $raw = [string]$key.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    $parts = @(if ($raw -ne '') { $raw.Split(';') | Where-Object { $_.TrimEnd('\') -ine $Directory.TrimEnd('\') })
    if ($Action -eq 'Add') { $parts += $Directory }
    $key.SetValue('Path', ($parts -join ';'), [Microsoft.Win32.RegistryValueKind]::ExpandString)
} finally { $key.Dispose() }
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class FatigueGuardEnvironment {
 [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
 public static extern IntPtr SendMessageTimeout(IntPtr h, uint m, UIntPtr w, string l, uint f, uint t, out UIntPtr r);
}
'@
$result = [UIntPtr]::Zero
[void][FatigueGuardEnvironment]::SendMessageTimeout([IntPtr]0xffff,0x1a,[UIntPtr]::Zero,'Environment',2,3000,[ref]$result)
