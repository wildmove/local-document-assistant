$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force runtime | Out-Null
function Get-VerifiedFile($Url, $Path, $Sha) {
    if (!(Test-Path $Path)) {
        curl.exe -fLsS --retry 3 -o $Path $Url
        if ($LASTEXITCODE) { throw "Download failed: $Path" }
    }
    if ((Get-FileHash $Path).Hash -ne $Sha) { throw "Checksum mismatch: $Path" }
}
Get-VerifiedFile "https://github.com/ggml-org/llama.cpp/releases/download/b13494/llama-b13494-bin-win-cpu-x64.zip" "runtime/llama.zip" "60d3182c9ef369847771545e47a28904823e3309ca5c36044f1ab503c00acf9f"
Expand-Archive runtime/llama.zip runtime/llama -Force
Get-VerifiedFile "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf" "runtime/open.gguf" "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
if (!(Test-Path .venv/Scripts/python.exe)) { python -m venv .venv }
.venv/Scripts/python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE) { throw "Installation failed" }
.venv/Scripts/python.exe -c "from transformers import AutoModel, AutoTokenizer; m='intfloat/multilingual-e5-small'; r='614241f622f53c4eeff9890bdc4f31cfecc418b3'; AutoTokenizer.from_pretrained(m,revision=r); AutoModel.from_pretrained(m,revision=r)"
if ($LASTEXITCODE) { throw "Embedding model failed" }
