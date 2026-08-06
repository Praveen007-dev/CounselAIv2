# ============================================================
#  CounselAI -- One-Click Launcher
#  Double-click START CounselAI.bat to run
# ============================================================

$ProjectRoot = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
$Venv        = "$ProjectRoot\.venv\Scripts\python.exe"
$Frontend    = "$ProjectRoot\frontend"
$BackendPort = 8000
$FrontendUrl = "http://localhost:5173"
$IndexFile   = "$ProjectRoot\backend\vector_db\faiss_index\metadata.json"

# -------------------------------------------------------
function Write-Header($msg) {
    Write-Host ""
    Write-Host "  >> $msg" -ForegroundColor Cyan
    Write-Host ""
}

function Write-Ok($msg)   { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "  [WARN] $msg" -ForegroundColor Yellow }
function Write-Err($msg)  { Write-Host "  [ERR]  $msg" -ForegroundColor Red }

Clear-Host
Write-Host ""
Write-Host "  ==========================================" -ForegroundColor Magenta
Write-Host "         CounselAI - AI Legal Assistant      " -ForegroundColor Magenta
Write-Host "  ==========================================" -ForegroundColor Magenta
Write-Host ""

# -------------------------------------------------------
# 1. Check .venv
# -------------------------------------------------------
Write-Header "Checking Python environment..."
if (-not (Test-Path $Venv)) {
    Write-Err "Virtual environment not found at .venv\"
    Write-Warn "Run this first:"
    Write-Host "    python -m venv .venv" -ForegroundColor Gray
    Write-Host "    .venv\Scripts\pip install -r requirements.txt" -ForegroundColor Gray
    Write-Host ""
    pause
    exit 1
}
Write-Ok "Python venv found"

# -------------------------------------------------------
# 2. Check Node / npm
# -------------------------------------------------------
Write-Header "Checking Node.js..."
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Err "npm not found. Install Node.js from https://nodejs.org"
    pause
    exit 1
}
Write-Ok "Node.js / npm found"

# -------------------------------------------------------
# 3. Check frontend node_modules
# -------------------------------------------------------
if (-not (Test-Path "$Frontend\node_modules")) {
    Write-Warn "node_modules missing -- running npm install..."
    Push-Location $Frontend
    npm install --silent
    Pop-Location
    Write-Ok "npm install complete"
} else {
    Write-Ok "node_modules present"
}

# -------------------------------------------------------
# 4. Check FAISS index
# -------------------------------------------------------
Write-Header "Checking vector database..."
$chunkCount = 0
if (Test-Path $IndexFile) {
    try {
        $meta = Get-Content $IndexFile -Raw | ConvertFrom-Json
        if ($meta.chunks) { $chunkCount = $meta.chunks.Count }
    } catch { $chunkCount = 0 }
}

if ($chunkCount -eq 0) {
    Write-Warn "Vector index is empty! Running GPU ingestion first (~3 min on GPU)..."
    Write-Host "  This only runs once." -ForegroundColor DarkGray
    Write-Host ""
    & $Venv "$ProjectRoot\scripts\gpu_ingest.py"
    if ($LASTEXITCODE -ne 0) {
        Write-Err "Ingestion failed. Check scripts/gpu_ingest.py"
        pause
        exit 1
    }
    Write-Ok "Ingestion complete!"
} else {
    Write-Ok "Vector index ready -- $chunkCount chunks indexed"
}

# -------------------------------------------------------
# 5. Launch Backend
# -------------------------------------------------------
Write-Header "Starting Backend (FastAPI on port $BackendPort)..."
$backendCmd = "& '$Venv' -m uvicorn backend.main:app --reload --port $BackendPort --log-level info"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCmd -WorkingDirectory $ProjectRoot
Write-Ok "Backend launching at http://127.0.0.1:$BackendPort"

Start-Sleep -Seconds 3

# -------------------------------------------------------
# 6. Launch Frontend
# -------------------------------------------------------
Write-Header "Starting Frontend (React + Vite)..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "npm run dev" -WorkingDirectory $Frontend
Write-Ok "Frontend launching at $FrontendUrl"

Start-Sleep -Seconds 4

# -------------------------------------------------------
# 7. Open Browser
# -------------------------------------------------------
Start-Process $FrontendUrl
Write-Ok "Browser opened"

# -------------------------------------------------------
# Done
# -------------------------------------------------------
Write-Host ""
Write-Host "  ==========================================" -ForegroundColor Green
Write-Host "   CounselAI is running!                    " -ForegroundColor Green
Write-Host "                                            " -ForegroundColor Green
Write-Host "   Frontend  ->  http://localhost:5173      " -ForegroundColor Green
Write-Host "   Backend   ->  http://127.0.0.1:8000     " -ForegroundColor Green
Write-Host "   API Docs  ->  http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "                                            " -ForegroundColor Green
Write-Host "   Close the two terminal windows to stop.  " -ForegroundColor Green
Write-Host "  ==========================================" -ForegroundColor Green
Write-Host ""
