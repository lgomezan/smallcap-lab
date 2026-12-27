# Finds Python 3.12+ and runs scripts/tasks.py. Used by dev.ps1, check.ps1 and user.ps1.
# ASCII only: Windows PowerShell 5.1 misreads UTF-8 files without BOM.
$taskArguments = $args
$ErrorActionPreference = 'Continue'
$probe = 'import sys; sys.exit(sys.version_info < (3, 12))'
$candidates = @(@('py', '-3'), @('python'), @('python3'), @('python3.12'))
foreach ($candidate in $candidates) {
    $exe = $candidate[0]
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
    $prefix = @($candidate | Select-Object -Skip 1)
    & $exe @prefix -c $probe 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { continue }
    & $exe @prefix (Join-Path $PSScriptRoot 'tasks.py') @taskArguments
    exit $LASTEXITCODE
}
Write-Host 'ERROR: hace falta Python 3.12 o superior: https://www.python.org/downloads/'
exit 1
