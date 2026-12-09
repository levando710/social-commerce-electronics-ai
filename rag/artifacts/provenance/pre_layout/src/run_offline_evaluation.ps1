param(
    [string]$Python = ".\.venv\Scripts\python.exe"
)

$ErrorActionPreference = "Stop"

Write-Host "[1/4] Prepare multimodal-aware corpus"
& $Python scripts\prepare_corpus.py

Write-Host "[2/4] Build BM25 index"
& $Python scripts\build_index.py

Write-Host "[3/4] Audit multimodal coverage"
& $Python scripts\audit_multimodal_coverage.py

Write-Host "[4/4] Evaluate retrieval baselines"
& $Python scripts\evaluate_retrieval.py

Write-Host ""
Write-Host "Done. Reports:"
Write-Host "- evaluation\results\multimodal_coverage.json"
Write-Host "- evaluation\results\retrieval_evaluation_report.md"
Write-Host "- evaluation\results\retrieval_metrics_by_query.csv"
Write-Host "- evaluation\results\retrieval_top_results.csv"
