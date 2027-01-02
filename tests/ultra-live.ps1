param([switch]$FreeVerified,[int]$Ceiling=0)
if (!$FreeVerified -or $Ceiling -ne 15 -or !$env:RAYNEOPS_AI_API_KEY) {throw 'Verify free eligibility, dedicated key and ceiling 15.'}
$env:ULTRA_FREE_VERIFIED='YES'
try {
    python "$PSScriptRoot/engineering/engineer_bridge.py" --free-ceiling=15
    if ($LASTEXITCODE) {throw 'Smoke incomplete.'}
} finally { $env:ULTRA_FREE_VERIFIED=$null }
