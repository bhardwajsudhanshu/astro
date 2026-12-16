# Activates the AstroAI root virtual environment and pins all SDKs/caches to F:
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvRoot = Join-Path $ProjectRoot ".venv"

& (Join-Path $VenvRoot "Scripts\Activate.ps1")

$env:PIP_CACHE_DIR = Join-Path $VenvRoot "caches\pip"
$env:npm_config_cache = Join-Path $VenvRoot "caches\npm"
$env:PUB_CACHE = Join-Path $VenvRoot "sdks\pub-cache"

$FlutterBin = Join-Path $VenvRoot "sdks\flutter\bin"
if ($env:PATH -notlike "*$FlutterBin*") {
    $env:PATH = "$FlutterBin;$env:PATH"
}

Write-Host "AstroAI .venv active (Python + Flutter + Pub + pip/npm caches on F:)" -ForegroundColor Yellow
