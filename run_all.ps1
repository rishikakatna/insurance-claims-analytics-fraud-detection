Param(
    [switch]$SkipWarehouse
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (-not (Test-Path (Join-Path $Root ".env"))) {
    Copy-Item (Join-Path $Root ".env.example") (Join-Path $Root ".env")
}

$Env:PYTHONPATH = $Root
$Env:PYTHONUNBUFFERED = "1"

$dockerCli = Get-Command docker -ErrorAction SilentlyContinue
$WarehouseDisabled = $SkipWarehouse.IsPresent -or (-not $dockerCli)

Write-Host "[1/4] Installing Python dependencies..."
python -m pip install --upgrade pip | Out-Host
pip install -r "$Root\requirements.txt" | Out-Host

if ($WarehouseDisabled) {
    Write-Warning "Skipping Postgres load (Docker missing or `-SkipWarehouse` set). Generate parquet artifacts only."
}
else {
    Write-Host "[2/4] Starting PostgreSQL via Docker Compose..."
    docker compose -f "$Root\docker-compose.yml" up -d | Out-Host
    Write-Host "Waiting for database health..."
    Start-Sleep -Seconds 20
}

Write-Host "[3/4] Running medallion pipeline, ML jobs, optional warehouse load..."
& python "$Root\etl\ingest_cms_claims.py"
& python "$Root\etl\ingest_naic.py"
& python "$Root\etl\silver_claims.py"
& python "$Root\etl\silver_policies.py"
& python "$Root\etl\gold_claims_mart.py"
& python "$Root\etl\gold_actuarial_mart.py"

& python "$Root\ml\fraud_detection.py"
& python "$Root\ml\denial_predictor.py"
& python "$Root\ml\premium_risk.py"
& python "$Root\ml\claims_forecast.py"

if (-not $WarehouseDisabled) {
    & python "$Root\scripts\init_db.py"
    & python "$Root\scripts\load_star_schema.py"
}
else {
    Write-Warning "Warehouse scripts skipped."
}

& python "$Root\load_to_bigquery.py"

Write-Host "[4/4] Running pytest..."
pytest "$Root\tests" -q

Write-Host "`nDone. Inspect gold/*.parquet ml_outputs/*.json artifacts/*.png postgres views."
