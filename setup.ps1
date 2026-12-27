# One-command Windows setup for CampusVault AI (100% local, < 10 minutes)
$ErrorActionPreference = "Stop"

Write-Host "=== CampusVault AI — Local Setup (Windows) ===" -ForegroundColor Cyan

# 1. Create Python 3.12 virtual environment
if (-not (Test-Path ".venv")) {
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        uv venv --python 3.12 .venv
    } else {
        py -3.12 -m venv .venv
    }
}

# 2. Install lightweight CPU-only dependencies (no PyTorch bloat)
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv pip install --python .venv\Scripts\python.exe -r requirements.txt
} else {
    .venv\Scripts\python.exe -m pip install -r requirements.txt
}

# 3. Download official llama.cpp Windows CPU binary (multi-ISA safe, no compiler needed)
$llamaServer = "bin\llama\llama-server.exe"
if (-not (Test-Path $llamaServer)) {
    Write-Host "Downloading official llama.cpp CPU runtime (b13731)..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Force -Path "bin\llama" | Out-Null
    $zipPath = "bin\llama.zip"
    Invoke-WebRequest -Uri "https://github.com/ggml-org/llama.cpp/releases/download/b13731/llama-b13731-bin-win-cpu-x64.zip" -OutFile $zipPath
    Expand-Archive -Path $zipPath -DestinationPath "bin\llama" -Force
    Remove-Item $zipPath
}

# 4. Download Qwen2.5-1.5B-Instruct Q4_K_M GGUF (~1.12 GB, Apache-2.0)
New-Item -ItemType Directory -Force -Path "models" | Out-Null
if (-not (Test-Path "models\qwen2.5-1.5b-instruct-q4_k_m.gguf")) {
    Write-Host "Downloading Qwen2.5-1.5B-Instruct Q4_K_M GGUF (~1.12 GB)..." -ForegroundColor Yellow
    .venv\Scripts\python.exe -c "from huggingface_hub import hf_hub_download; hf_hub_download('Qwen/Qwen2.5-1.5B-Instruct-GGUF', 'qwen2.5-1.5b-instruct-q4_k_m.gguf', local_dir='models')"
}

# 5. Build local PDF chunks + BGE-small-en-v1.5 ONNX embeddings index
Write-Host "Building document index (BM25 + BGE-small ONNX)..." -ForegroundColor Yellow
.venv\Scripts\python.exe -m src.ingest

Write-Host "`nSetup complete! Launch the web app with:" -ForegroundColor Green
Write-Host "  .venv\Scripts\uvicorn.exe src.server:app --host 127.0.0.1 --port 8000" -ForegroundColor White
Write-Host "Then open http://127.0.0.1:8000" -ForegroundColor White
