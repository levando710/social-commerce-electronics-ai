param([string]$Python = "$PSScriptRoot\..\.venv\Scripts\python.exe", [switch]$Resume)
$ErrorActionPreference = "Stop"
$jointArgs = @("-B", "$PSScriptRoot\train_conversational_joint.py")
if ($Resume) { $jointArgs += "--resume" }
& $Python @jointArgs
if ($LASTEXITCODE -ne 0) { throw "Conversational training failed; inspect the saved checkpoint." }
$auditArgs = @("-B", "$PSScriptRoot\audit_conversational_results.py")
if (Test-Path -LiteralPath "$PSScriptRoot\..\evaluation\results_conversational_joint_analysis_v1") {
    $auditOutput = "$PSScriptRoot\..\evaluation\results_conversational_joint_audit_$(Get-Date -Format 'yyyyMMdd_HHmmss_fff')"
    $auditArgs += @("--output", $auditOutput)
}
& $Python @auditArgs
if ($LASTEXITCODE -ne 0) { throw "Checkpoint audit failed; do not report the run as verified." }
