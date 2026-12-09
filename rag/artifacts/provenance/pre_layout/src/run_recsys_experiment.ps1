param(
    [string]$Python = "$PSScriptRoot\..\.venv\Scripts\python.exe"
)

$ErrorActionPreference = "Stop"
$projectRag = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path

function Invoke-RecSysStep {
    param([string[]]$StepArguments)
    & $Python @StepArguments
    if ($LASTEXITCODE -ne 0) { throw "RecSys step failed with code $LASTEXITCODE" }
}

if (!(Test-Path -LiteralPath "$projectRag\recsys_features\manifest.json")) {
    Invoke-RecSysStep -StepArguments @("-B", "$PSScriptRoot\build_recsys_features.py")
}
if (!(Test-Path -LiteralPath "$projectRag\evaluation\results_recsys\experiment.json")) {
    Invoke-RecSysStep -StepArguments @("-B", "$PSScriptRoot\train_recsys.py")
}
Write-Host "Results: $projectRag\evaluation\results_recsys\recsys_evaluation_report.md"
