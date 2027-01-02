# Temporary stores, redacted logs, paired production client and restoration of normal API target.
& "$PSScriptRoot/verify.ps1" -Only build,engineer,normal
exit $LASTEXITCODE
