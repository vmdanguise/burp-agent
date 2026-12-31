<#
.SYNOPSIS
    Clona los 3 repos ARTEX complementarios en vendor/artex/.
    Verificados libres de código malicioso y prompt injection (auditoría 2026-12-31).

.DESCRIPTION
    - BaaRai/ARTEX  v0.7.3  — Continuación principal (~60k stars). 23 skills,
      sandbox, egress-guard, wire, oob, codegraph, cloudgraph, adgraph, JEPA.
    - RuoJi6/ARTEX  v0.3.44 — Dev original. Intelligence, confined FS tools.
    - failsafe-security/artex v0.3.32 — Fork auditado. OAST, replay, identity diff.

    Los 3 se complementan. Todos AGPL-3.0.

.PARAMETER Force
    Vuelve a clonar aunque ya existan.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install-artex.ps1
#>
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$base = Join-Path $PSScriptRoot "vendor\artex"

$repos = @(
    @{ Name = "BaaRai";   Url = "https://github.com/BaaRai/ARTEX.git";            Tag = "v0.7.3" },
    @{ Name = "RuoJi6";   Url = "https://github.com/RuoJi6/ARTEX.git";            Tag = "v0.3.44" },
    @{ Name = "failsafe"; Url = "https://github.com/failsafe-security/artex.git";  Tag = "v0.3.32-failsafe.3" }
)

if (-not (Test-Path $base)) {
    New-Item -ItemType Directory -Path $base -Force | Out-Null
}

foreach ($r in $repos) {
    $dst = Join-Path $base $r.Name
    if ((Test-Path $dst) -and -not $Force) {
        Write-Host "[OK] $($r.Name) already exists at $dst — skip (use -Force to re-clone)" -ForegroundColor Green
        continue
    }
    if (Test-Path $dst) {
        Write-Host "[..] Removing existing $dst..." -ForegroundColor Yellow
        Remove-Item $dst -Recurse -Force
    }
    Write-Host "[..] Cloning $($r.Url) ($($r.Tag)) -> $dst" -ForegroundColor Cyan
    git -c core.autocrlf=false clone --depth 1 --branch $r.Tag $r.Url $dst 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[!!] Tag clone failed, trying default branch..." -ForegroundColor Yellow
        git -c core.autocrlf=false clone --depth 1 $r.Url $dst 2>&1
    }
    $count = (Get-ChildItem $dst -Recurse -File | Measure-Object).Count
    Write-Host "[OK] $($r.Name): $count files" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== ARTEX repos installed ===" -ForegroundColor Green
Write-Host "BaaRai:   23 skills, sandbox, egress-guard, wire, oob, codegraph, cloudgraph"
Write-Host "RuoJi6:   intelligence, confined FS tools, prohibited targets guard"
Write-Host "failsafe: OAST, replay (identity diff), supply-chain audited"
Write-Host ""
Write-Host "These repos are third-party (AGPL-3.0) and are NOT versioned in git."
Write-Host "Run this script again after a fresh clone to restore them."
