# ============================================================
#  CounselAI — One-Click Launcher
#  Double-click this file OR right-click → "Run with PowerShell"
# ============================================================

$ProjectRoot = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }

$Venv        = "$ProjectRoot\.venv\Scripts\python.exe"
$Frontend    = "$ProjectRoot\frontend"
$BackendPort = 8000
$FrontendUrl = "http://localhost:5173"
$IndexFile   = "$ProjectRoot\backend\vector_db\faiss_index\metadata.json"

# ── Helper ────────────────────────────────────────────────────
function Write-Header($msg) {
    Write-Host ""
    Write-Host "  $msg" -ForegroundColor Cyan
    Write-Host ""
}

function Write-Ok($msg)   { Write-Host "  ✅ $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "  ⚠️  $msg" -ForegroundColor Yellow }
function Write-Err($msg)  { Write-Host "  ❌ $msg" -ForegroundColor Red }

Clear-Host
Write-Host ""
Write-Host "  ╔══════════════════════════════════════╗" -ForegroundColor Magenta
Write-Host "  ║          ⚖️  CounselAI Launcher        ║" -ForegroundColor Magenta
Write-Host "  ╚══════════════════════════════════════╝" -ForegroundColor Magenta
Write-Host ""

# ── 1. Check .venv ───────────────────────────────────────────
Write-Header "Checking Python environment..."
if (-not (Test-Path $Venv)) {
    Write-Err "Virtual environment not found at .venv\"
    Write-Warn "Run this first:  python -m venv .venv  &&  .venv\Scripts\pip install -r requirements.txt"
    pause; exit 1
}
Write-Ok "Python venv found"

# ── 2. Check Node / npm ──────────────────────────────────────
Write-Header "Checking Node.js..."
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Err "npm not found. Install Node.js from https://nodejs.org"
    pause; exit 1
}
Write-Ok "Node.js / npm found"

# ── 3. Check frontend node_modules ──────────────────────────
if (-not (Test-Path "$Frontend\node_modules")) {
    Write-Warn "node_modules missing — running npm install..."
    Push-Location $Frontend
    npm install --silent
    Pop-Location
    Write-Ok "npm install complete"
} else {
    Write-Ok "node_modules present"
}

# ── 4. Check FAISS index ────────────────────────────────────
Write-Header "Checking vector database..."
$indexExists = Test-Path $IndexFile
if ($indexExists) {
    $meta = Get-Content $IndexFile -Raw | ConvertFrom-Json -ErrorAction SilentlyContinue
    $chunkCount = if ($meta.chunks) { $meta.chunks.Count } else { 0 }
} else {
    $chunkCount = 0
}

if ($chunkCount -eq 0) {
    Write-Warn "Vector index is empty! Running GPU ingestion first (~3 min on RTX GPU)..."
    Write-Host "  This only runs once. Coffee time ☕" -ForegroundColor DarkGray
    Write-Host ""
    & $Venv "$ProjectRoot\scripts\gpu_ingest.py"
    if ($LASTEXITCODE -ne 0) {
        Write-Err "Ingestion failed. Check scripts/gpu_ingest.py"
        pause; exit 1
    }
    Write-Ok "Ingestion complete!"
} else {
    Write-Ok "Vector index ready — $chunkCount chunks indexed"
}

# ── 5. Launch Backend ────────────────────────────────────────
Write-Header "Starting Backend (FastAPI)..."
$backendArgs = "-NoExit -Command `"& '$Venv' -m uvicorn backend.main:app --reload --port $BackendPort --log-level info`""
Start-Process powershell `
    -ArgumentList $backendArgs `
    -WorkingDirectory $ProjectRoot `
    -WindowStyle Normal
Write-Ok "Backend launching on http://127.0.0.1:$BackendPort"

# Wait a moment for backend to bind
Start-Sleep -Seconds 3

# ── 6. Launch Frontend ───────────────────────────────────────
Write-Header "Starting Frontend (React + Vite)..."
$frontendArgs = "-NoExit -Command `"npm run dev`""
Start-Process powershell `
    -ArgumentList $frontendArgs `
    -WorkingDirectory $Frontend `
    -WindowStyle Normal
Write-Ok "Frontend launching on $FrontendUrl"

# ── 7. Open Browser ─────────────────────────────────────────
Start-Sleep -Seconds 4
Write-Header "Opening browser..."
Start-Process $FrontendUrl
Write-Ok "Browser opened at $FrontendUrl"

# ── Done ─────────────────────────────────────────────────────
Write-Host ""
Write-Host "  ╔══════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "  ║   CounselAI is running!                      ║" -ForegroundColor Green
Write-Host "  ║                                              ║" -ForegroundColor Green
Write-Host "  ║   Frontend  →  http://localhost:5173         ║" -ForegroundColor Green
Write-Host "  ║   Backend   →  http://127.0.0.1:8000        ║" -ForegroundColor Green
Write-Host "  ║   API Docs  →  http://127.0.0.1:8000/docs   ║" -ForegroundColor Green
Write-Host "  ║                                              ║" -ForegroundColor Green
Write-Host "  ║   Close the two terminal windows to stop.   ║" -ForegroundColor Green
Write-Host "  ╚══════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host ""
