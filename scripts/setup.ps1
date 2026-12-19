[CmdletBinding()]
param(
    [switch]$CheckOnly,
    [switch]$NoLaunch,
    [switch]$Offline
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
Set-Location -LiteralPath (Split-Path -Path $PSScriptRoot -Parent)
$python = Join-Path $PWD '.venv\Scripts\python.exe'

function Invoke-SetupStep {
    param([string]$Program, [string[]]$Arguments, [string]$Recovery)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Recovery (exit code $LASTEXITCODE)"
    }
}

function Test-Python311 {
    param([string]$Program, [string[]]$Options = @())
    $ErrorActionPreference = 'Continue'
    & $Program @Options -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3,11) and sys.maxsize > 2**32 else 1)' 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

$existing = Test-Path -LiteralPath $python -PathType Leaf
$launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
$manager = Get-Command pymanager.exe -CommandType Application -ErrorAction SilentlyContinue
$ollama = Get-Command ollama.exe -CommandType Application -ErrorAction SilentlyContinue
$helpText = 'Install 64-bit Python 3.11 with py install 3.11 or use https://www.python.org/downloads/windows/ and reopen PowerShell.'
if ($existing) {
    if (-not (Test-Python311 $python)) {
        throw 'Existing .venv is incompatible or blocked. Keep your current Python. Use a fresh project folder or rename .venv before retrying.'
    }
    Write-Host 'Using existing Python 3.11 environment.'
} else {
    if ($Offline) { throw 'Offline mode requires a completed online setup.' }
    if (-not $launcher -and -not $manager) { throw $helpText }
    $exe = if ($launcher) { $launcher.Source } else { $manager.Source }
    $selector = @('-V:3.11')
    if (-not (Test-Python311 $exe $selector)) {
        if ($CheckOnly) { throw $helpText }
        if (-not $manager) {
            # The legacy launcher interprets "install" as a local filename.
            # Only use a confirmed install manager for automatic downloads.
            throw $helpText
        }
        Write-Host 'Installing Python 3.11 alongside your current version.'
        Invoke-SetupStep $manager.Source @('install','3.11') $helpText
        $exe = $manager.Source
        if (-not (Test-Python311 $exe $selector)) { throw $helpText }
    }
    Write-Host 'Python 3.11 x64 available.'
    if (-not $CheckOnly) {
        if (Test-Path -LiteralPath '.venv') { throw 'Incomplete .venv detected. Rename it or use a fresh checkout.' }
        Invoke-SetupStep $exe ($selector + @('-m','venv','.venv')) 'Could not create .venv. Check write permissions.'
        if (-not (Test-Python311 $python)) { throw 'Unable to run .venv Python 3.11 x64. Check Windows application policy.' }
    }
}
if (-not $ollama) { throw 'Install Ollama from https://ollama.com/download/windows, start it and reopen PowerShell.' }
Invoke-SetupStep $ollama.Source @('list') 'Start the Ollama app or run ollama serve in a separate terminal.'
if ($CheckOnly) { Write-Host 'Python and Ollama checks passed.'; return }
if ($Offline) { Invoke-SetupStep $ollama.Source @('show','qwen2.5:3b') 'Download the model online with ollama pull qwen2.5:3b.' }

if (-not $Offline) {
    Invoke-SetupStep $python @('-m','pip','install','--upgrade','pip') 'Check your internet connection and pip installation.'
    Invoke-SetupStep $python @('-m','pip','install','-r','requirements.txt') 'Dependency installation failed. Inspect the package error above.'
    Invoke-SetupStep $python @('-m','pip','check') 'Resolve the dependency conflicts shown above.'
    Invoke-SetupStep $ollama.Source @('pull','qwen2.5:3b') 'Check your network and available disk space.'
    Invoke-SetupStep $python @('scripts/prepare.py') 'MiniLM download failed. Reconnect and rerun setup.'
    Invoke-SetupStep $python @('scripts/generate_demo_data.py') 'Demo indexing failed. Check storage permissions and close other writers.'
} elseif (-not (Test-Path -LiteralPath 'storage/encoder/modules.json')) {
    throw 'Missing local MiniLM encoder. Run setup once online.'
}
if (-not $NoLaunch) {
    Invoke-SetupStep $python @('-m','streamlit','run','app.py','--server.address=127.0.0.1') 'Streamlit stopped. Check port 8501 and the error above.'
}
