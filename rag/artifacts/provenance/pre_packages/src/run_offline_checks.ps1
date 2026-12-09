param()
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$pythonExe = Join-Path $projectRoot '.venvs/rag/Scripts/python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
Push-Location $projectRoot
try {
    & $pythonExe -B -m unittest discover -s rag/tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Offline tests failed' }
    & $pythonExe -B rag/src/offline_doctor.py
    if ($LASTEXITCODE -ne 0) { throw 'Offline artifact audit failed' }
} finally { Pop-Location }
