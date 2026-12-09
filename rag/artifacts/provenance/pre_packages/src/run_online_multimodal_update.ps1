param(
    [string]$Python = "$PSScriptRoot\..\..\.venvs\rag\Scripts\python.exe",
    [int]$Limit = 50,
    [double]$Sleep = 0.8,
    [int]$Timeout = 20,
    [int]$Retries = 2
)

$ErrorActionPreference = "Stop"

Write-Host "[1/5] Analyze product images with Gemini Vision"
& $Python src\analyze_product_images.py --limit $Limit --sleep $Sleep --timeout $Timeout --retries $Retries --retry-errors

Write-Host "[2/5] Prepare corpus with visual evidence"
& $Python src\prepare_corpus.py

Write-Host "[3/5] Build BM25 index"
& $Python src\build_index.py

Write-Host "[4/5] Audit multimodal coverage"
& $Python src\audit_multimodal_coverage.py

Write-Host "[5/5] Evaluate retrieval"
& $Python src\evaluate_retrieval.py

Write-Host ""
Write-Host "Done. Main outputs:"
Write-Host "- multimodal_ready\image_analysis.jsonl"
Write-Host "- rag_ready\documents.jsonl"
Write-Host "- evaluation\results\multimodal_coverage.json"
Write-Host "- evaluation\results\retrieval_evaluation_report.md"
