param([switch]$Install)
$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
$pythonPath = Join-Path $projectRoot ".venv\Scripts\python.exe"
Push-Location $projectRoot
try {
    if (-not (Test-Path -LiteralPath $pythonPath)) {
        if (-not $Install) {
            throw "Virtual environment missing. Install Python 3.10+ and run: .\start.ps1 -Install"
        }
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw "Could not create .venv. Check the Python installation." }
    }
    if ($Install) {
        & $pythonPath -m pip install -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
    }
    & $pythonPath main.py
    if ($LASTEXITCODE -ne 0) { throw "Application exited with code $LASTEXITCODE." }
}
finally {
    Pop-Location
}
