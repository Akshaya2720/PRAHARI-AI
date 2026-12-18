$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Failed with exit code $LASTEXITCODE" } }
py -3.11 -m venv .venv
Check-Exit
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
Check-Exit
& $python -m pip install -r requirements.txt
Check-Exit
& $python -m pip check
Check-Exit
ollama pull qwen2.5:3b
Check-Exit
& $python scripts/prepare.py
Check-Exit
& $python scripts/generate_demo_data.py
Check-Exit
& $python -m streamlit run app.py
