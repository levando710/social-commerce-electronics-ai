param(
    [string]$Python = ".\.venv\Scripts\python.exe",
    [int]$Limit = 50,
    [double]$Sleep = 0.8,
    [int]$Timeout = 20,
    [int]$Retries = 2
)

$ErrorActionPreference = "Stop"

Write-Host "[1/5] Analyze product images with Gemini Vision"
& $Python scripts\analyze_product_images.py --limit $Limit --sleep $Sleep --timeout $Timeout --retries $Retries --retry-errors

Write-Host "[2/5] Prepare corpus with visual evidence"
& $Python scripts\prepare_corpus.py

Write-Host "[3/5] Build BM25 index"
& $Python scripts\build_index.py

Write-Host "[4/5] Audit multimodal coverage"
& $Python scripts\audit_multimodal_coverage.py

Write-Host "[5/5] Evaluate retrieval"
& $Python scripts\evaluate_retrieval.py

Write-Host ""
Write-Host "Done. Main outputs:"
Write-Host "- multimodal_ready\image_analysis.jsonl"
Write-Host "- rag_ready\documents.jsonl"
Write-Host "- evaluation\results\multimodal_coverage.json"
Write-Host "- evaluation\results\retrieval_evaluation_report.md"
