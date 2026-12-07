$ErrorActionPreference = "Stop"

$RepoUrl = "https://github.com/wind7vn/tro-ly-phap-ly-duoc.git"
$TargetDir = if ($args.Count -ge 1) { $args[0] } else { Join-Path $HOME "tro-ly-phap-ly-duoc" }

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  CAI DAT TRO LY AI TRA CUU PHAP LUAT DUOC & Y TE" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "[LOI] May chua cai Git. Tai tai: https://git-scm.com/download/win" -ForegroundColor Red
    exit 1
}

$PythonCmd = $null
if (Get-Command python -ErrorAction SilentlyContinue) { $PythonCmd = "python" }
elseif (Get-Command py -ErrorAction SilentlyContinue) { $PythonCmd = "py" }
elseif (Get-Command python3 -ErrorAction SilentlyContinue) { $PythonCmd = "python3" }

if (-not $PythonCmd) {
    Write-Host "[LOI] May chua cai Python 3. Tai tai: https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}

if (Test-Path (Join-Path $TargetDir ".git")) {
    Write-Host "[1/3] Thu muc da ton tai -> dang cap nhat ban moi nhat tai: $TargetDir"
    git -C $TargetDir pull --ff-only
} else {
    Write-Host "[1/3] Dang tai du lieu & bo skill ve: $TargetDir"
    git clone $RepoUrl $TargetDir
}

Write-Host "[2/3] Dang kiem tra chi muc tra cuu phap luat (SQLite FTS5)..."
$ScriptPath = Join-Path $TargetDir ".agents\skills\tra-luat\scripts\search_law.py"
& $PythonCmd $ScriptPath --doc qd-168-qd-ubnd-2025 --dieu 1 | Out-Null

Write-Host "[3/3] Cai dat hoan tat!" -ForegroundColor Green
Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  DA SAN SANG SU DUNG!" -ForegroundColor Green
Write-Host "  Thu muc du an : $TargetDir"
Write-Host "  Huong dan     : $(Join-Path $TargetDir 'HUONG-DAN-SU-DUNG.md')"
Write-Host ""
Write-Host "  Cach dung:"
Write-Host "  1. Mo Antigravity -> Open Folder -> chon thu muc:"
Write-Host "     $TargetDir"
Write-Host "  2. Trong o chat, go dau / de chon 1 trong 7 lenh:"
Write-Host "     /kiem-tra | /tra-luat | /xu-phat | /ho-so | /gpp | /soan-van-ban | /them-luat"
Write-Host "============================================================" -ForegroundColor Green
