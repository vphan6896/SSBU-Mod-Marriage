param(
    [Parameter(Mandatory = $true)][string]$ModsRoot,
    [Parameter(Mandatory = $true)][string]$BackupRoot,
    [switch]$Apply
)

$arguments = @(
    (Join-Path $PSScriptRoot 'rollback_slot_deployment.py'),
    '--mods', $ModsRoot,
    '--backup', $BackupRoot
)
if ($Apply) { $arguments += '--apply' }
python @arguments
