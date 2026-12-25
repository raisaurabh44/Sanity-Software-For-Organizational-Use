$ErrorActionPreference = 'Stop'

# Run from the project root in PowerShell.
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Python Launcher (py) was not found. Install Python 3.10+ and enable the Python Launcher.'
}

if (-not (Test-Path '.venv\Scripts\python.exe')) {
    py -3.11 -m venv .venv
}

$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not upgrade pip.' }

& $Python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    throw 'Dependency installation failed. Check internet/proxy access to PyPI, then rerun this script.'
}

& $Python -c "import streamlit; print('Streamlit', streamlit.__version__)"
if ($LASTEXITCODE -ne 0) { throw 'Streamlit import failed after requirements installation.' }

& $Python -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw 'Playwright Chromium installation failed.' }

Write-Host ''
Write-Host 'Setup complete. Activate with: .\.venv\Scripts\Activate.ps1' -ForegroundColor Green
Write-Host 'Start dashboard with: streamlit run dashboard_phase3.py'
Write-Host 'Run report with: python scripts/run_full_test_report.py'
