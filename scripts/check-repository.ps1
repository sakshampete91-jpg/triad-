param()
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

Write-Host "=== TRIAD Repository Hygiene Check ==="

$branch = (git branch --show-current).Trim()
$branches = (git branch --format='%(refname:short)')
if ($branch -ne 'main') {
  Write-Error "Expected branch 'main', found '$branch'."
}
if (($branches | Measure-Object).Count -gt 1) {
  Write-Error "Repository must contain only the 'main' branch. Found: $($branches -join ', ')"
}

$tracked = git ls-files
$forbiddenNames = $tracked | Where-Object {
  $_ -match '(^|/)\.env($|\.)' -and $_ -notmatch '\.env\.example$' -or
  $_ -match '\.(pem|key|p12)$' -or
  $_ -match 'service-account|credentials\.json'
}
if ($forbiddenNames) {
  Write-Error "Forbidden credential/env files tracked in Git: $($forbiddenNames -join ', ')"
}

$forbiddenDirs = $tracked | Where-Object {
  $_ -match '(^|/)(node_modules|\.venv|__pycache__|frontend/dist|\.pytest_cache|\.ruff_cache|\.mypy_cache)(/|$)'
}
if ($forbiddenDirs) {
  Write-Error "Generated or dependency directories are tracked in Git: $($forbiddenDirs -join ', ')"
}

$secretHits = git grep -nE '(AIza[0-9A-Za-z\-_]{25,}|-----BEGIN (RSA |EC |)PRIVATE KEY-----|GEMINI_API_KEY=AIza[A-Za-z0-9_\-]+)' -- . ':!.env.example'
if ($LASTEXITCODE -eq 0 -and $secretHits) {
  Write-Error "Potential secret pattern detected in tracked files:`n$secretHits"
}

$totalBytes = 0
foreach ($file in $tracked) {
  if (Test-Path $file) {
    $len = (Get-Item $file).Length
    $totalBytes += $len
    if ($len -gt 2MB) {
      Write-Error "Tracked file exceeds 2 MB threshold: $file ($([math]::Round($len / 1MB, 2)) MB)"
    }
  }
}

$gitSizeBytes = 0
if (Test-Path '.git') {
  $gitSizeBytes = (Get-ChildItem '.git' -Recurse -File | Measure-Object -Property Length -Sum).Sum
}

$totalMb = [math]::Round($totalBytes / 1MB, 3)
$gitMb = [math]::Round($gitSizeBytes / 1MB, 3)

Write-Host "Branch check: OK (main only)"
Write-Host "Secret/credential check: OK"
Write-Host "Tracked working files: $totalMb MB ($totalBytes bytes)"
Write-Host ".git object directory: $gitMb MB ($gitSizeBytes bytes)"

if (($totalBytes + $gitSizeBytes) -ge 10MB) {
  Write-Error "Combined repository size exceeds 10 MB limit!"
}

git status --short
Write-Host "Repository check PASSED."
