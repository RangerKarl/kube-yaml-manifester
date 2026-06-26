# Build a portable Windows executable for GUI Manifester.
#
# Usage:
#   .\scripts\build.ps1              # single-file .exe (default)
#   .\scripts\build.ps1 -Clean       # remove prior build artifacts first
#   .\scripts\build.ps1 -OneDir      # folder distribution (faster startup)
#
# Output:
#   dist\GUI-Manifester.exe          (onefile)
#   dist\GUI-Manifester\             (onedir)

[CmdletBinding()]
param(
    [switch]$Clean,
    [switch]$OneDir
)

$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$DistExe = Join-Path $Root "dist\GUI-Manifester.exe"
$DistDir = Join-Path $Root "dist\GUI-Manifester"

function Invoke-BuildPython {
    param([string[]]$Arguments)
    if (Test-Path $VenvPython) {
        & $VenvPython @Arguments
    } else {
        $launcher = Get-Command py -ErrorAction SilentlyContinue
        if ($launcher) {
            & py -3 @Arguments
        } else {
            & python @Arguments
        }
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed (exit $LASTEXITCODE): $($Arguments -join ' ')"
    }
}

Push-Location $Root
try {
    Write-Host "==> Ensuring virtual environment" -ForegroundColor Cyan
    if (-not (Test-Path $VenvPython)) {
        Invoke-BuildPython @("-m", "venv", ".venv")
    }

    Write-Host "==> Installing package and build tools" -ForegroundColor Cyan
    & $VenvPython -m pip install --upgrade pip | Out-Null
    & $VenvPython -m pip install -e ".[build]" | Out-Null

    if ($Clean) {
        Write-Host "==> Cleaning build artifacts" -ForegroundColor Cyan
        foreach ($path in @("build", "dist")) {
            $full = Join-Path $Root $path
            if (Test-Path $full) {
                Remove-Item $full -Recurse -Force
            }
        }
    }

    Write-Host "==> Running PyInstaller" -ForegroundColor Cyan
    $spec = Join-Path $Root "gui-manifester.spec"
    if ($OneDir) {
        & $VenvPython -m PyInstaller $spec --noconfirm --onedir
    } else {
        & $VenvPython -m PyInstaller $spec --noconfirm
    }
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE"
    }

    Write-Host ""
    Write-Host "Build complete." -ForegroundColor Green
    if ($OneDir) {
        $exe = Join-Path $DistDir "GUI-Manifester.exe"
        if (Test-Path $exe) {
            $sizeMb = [math]::Round((Get-Item $exe).Length / 1MB, 1)
            Write-Host "  $exe ($sizeMb MB; copy entire folder to distribute)"
        }
    } elseif (Test-Path $DistExe) {
        $sizeMb = [math]::Round((Get-Item $DistExe).Length / 1MB, 1)
        Write-Host "  $DistExe ($sizeMb MB)"
    }
}
finally {
    Pop-Location
}
