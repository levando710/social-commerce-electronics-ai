param(
    [string]$Python = "$PSScriptRoot\..\..\.venvs\rag\Scripts\python.exe",
    [int]$Limit = 200
)

$ErrorActionPreference = "Stop"

Write-Host "[1/5] Extract local visual features from product images"
& $Python src\analyze_product_images.py --local-only --limit $Limit --retry-errors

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
