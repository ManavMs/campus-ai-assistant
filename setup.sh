#!/usr/bin/env bash
set -euo pipefail

echo "=== CampusVault AI — Local Setup (macOS / Linux) ==="

# 1. Create Python 3.12+ virtual environment
if [ ! -d ".venv" ]; then
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 .venv
  else
    python3 -m venv .venv
  fi
fi

# 2. Install lightweight CPU-only dependencies
if command -v uv >/dev/null 2>&1; then
  uv pip install --python .venv/bin/python -r requirements.txt
else
  .venv/bin/python -m pip install -r requirements.txt
fi

# 3. Verify llama-server is available (install via Homebrew on macOS or llama.cpp release)
if ! command -v llama-server >/dev/null 2>&1 && [ ! -f "bin/llama/llama-server" ]; then
  echo "WARNING: 'llama-server' not found in PATH or bin/llama/."
  echo "  macOS:  brew install llama.cpp"
  echo "  Linux:  Download release binary from https://github.com/ggml-org/llama.cpp/releases"
  exit 1
fi

# 4. Download Qwen2.5-1.5B-Instruct Q4_K_M GGUF (~1.12 GB, Apache-2.0)
mkdir -p models
if [ ! -f "models/qwen2.5-1.5b-instruct-q4_k_m.gguf" ]; then
  echo "Downloading Qwen2.5-1.5B-Instruct Q4_K_M GGUF..."
  .venv/bin/python -c "from huggingface_hub import hf_hub_download; hf_hub_download('Qwen/Qwen2.5-1.5B-Instruct-GGUF', 'qwen2.5-1.5b-instruct-q4_k_m.gguf', local_dir='models')"
fi

# 5. Build local PDF chunks + BGE-small-en-v1.5 ONNX embeddings index
echo "Building document index (BM25 + BGE-small ONNX)..."
.venv/bin/python -m src.ingest

echo ""
echo "Setup complete! Launch the web app with:"
echo "  .venv/bin/uvicorn src.server:app --host 127.0.0.1 --port 8000"
echo "Then open http://127.0.0.1:8000"
