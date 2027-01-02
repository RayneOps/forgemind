param([string[]]$Only=@())
$ErrorActionPreference="Stop"
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    python -u tests/verify.py @Only
    $result=$LASTEXITCODE
} finally {
    Pop-Location
}
exit $result
